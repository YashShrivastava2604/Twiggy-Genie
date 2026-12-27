"""Process-local inference throttling and opt-in provider failover."""

import asyncio
import os
import time
from collections import deque

from dotenv import dotenv_values

from app.core.config import ROOT_DIR

_windows = {}
_cooldowns = {}
_lock = asyncio.Lock()
DEFAULTS = {
    "google": "gemini-2.5-flash",
    "groq": "llama-3.3-70b-versatile",
    "openai": "gpt-4o-mini",
}
KEYS = {"google": "GEMINI_API_KEY", "groq": "GROQ_API_KEY", "openai": "OPENAI_API_KEY"}


def config():
    return {**dotenv_values(ROOT_DIR / ".env"), **os.environ}


async def reserve(provider, tokens, cfg):
    rpm = int(cfg.get(f"{provider.upper()}_RPM", "5"))
    tpm = int(cfg.get(f"{provider.upper()}_TPM", "100000"))
    if rpm < 1 or tpm < tokens:
        raise RuntimeError(f"{provider}: request exceeds configured inference limits")
    deadline = time.monotonic() + 65
    while True:
        async with _lock:
            now = time.monotonic()
            window = _windows.setdefault(provider, deque())
            while window and now - window[0][0] >= 60:
                window.popleft()
            if (
                now >= _cooldowns.get(provider, 0)
                and len(window) < rpm
                and sum(t for _, t in window) + tokens <= tpm
            ):
                window.append((now, tokens))
                return
        if time.monotonic() >= deadline:
            raise TimeoutError(f"{provider}: local inference capacity exhausted")
        await asyncio.sleep(0.5)


def build(provider, name, cfg, output):
    common = dict(model=name, temperature=0, max_retries=0, max_tokens=output)
    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(google_api_key=cfg[KEYS[provider]], **common)
    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(api_key=cfg[KEYS[provider]], **common)
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(api_key=cfg[KEYS[provider]], **common)


def transient(exc):
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    return (
        isinstance(exc, TimeoutError)
        or str(status)
        in {
            "429",
            "500",
            "502",
            "503",
            "504",
            "RESOURCE_EXHAUSTED",
            "UNAVAILABLE",
            "StatusCode.RESOURCE_EXHAUSTED",
            "StatusCode.UNAVAILABLE",
        }
        or type(exc).__name__
        in {
            "RateLimitError",
            "ResourceExhausted",
            "ServiceUnavailable",
            "APITimeoutError",
            "APIConnectionError",
            "InternalServerError",
        }
    )


async def infer(messages, tools, emit):
    cfg = config()
    primary = cfg.get("LLM_PROVIDER", "google")
    providers = list(
        dict.fromkeys(
            [
                primary,
                *[
                    p.strip()
                    for p in cfg.get("LLM_FALLBACK_PROVIDERS", "").split(",")
                    if p.strip()
                ],
            ]
        )
    )
    output = int(cfg.get("LLM_MAX_OUTPUT_TOKENS", "2048"))
    # Conservative heuristic, not provider tokenization.
    estimate = len(str(messages).encode()) + len(str(tools).encode()) + output
    last = None
    for provider in providers:
        if provider not in KEYS:
            raise ValueError("Unknown LLM provider: " + provider)
        if not cfg.get(KEYS[provider]):
            continue
        name = (
            cfg.get(f"{provider.upper()}_MODEL")
            or (cfg.get("LLM_MODEL") if provider == primary else None)
            or DEFAULTS[provider]
        )
        for attempt in range(2):
            try:
                await reserve(provider, estimate, cfg)
                response = await asyncio.wait_for(
                    build(provider, name, cfg, output)
                    .bind_tools(tools)
                    .ainvoke(messages),
                    timeout=40,
                )
            except Exception as exc:
                if not transient(exc):
                    raise
                last = exc
                async with _lock:
                    _cooldowns[provider] = time.monotonic() + 10
                await emit(
                    "usage",
                    {
                        "provider": provider,
                        "model": name,
                        "input_tokens": None,
                        "output_tokens": None,
                        "failed": True,
                    },
                )
                # Prefer available fallback over waiting for a second attempt.
                if provider != providers[-1]:
                    break
                continue
            usage = response.usage_metadata or {}
            await emit(
                "usage",
                {
                    "provider": provider,
                    "model": name,
                    "input_tokens": usage.get("input_tokens"),
                    "output_tokens": usage.get("output_tokens"),
                },
            )
            return response
    raise RuntimeError("No configured inference provider available") from last
