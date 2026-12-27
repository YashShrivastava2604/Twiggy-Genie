import asyncio
import json
import logging
import re
from datetime import datetime
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.agent.genie import approval, run_turn
from app.auth.security import bearer, current_user
from app.core.limits import client_key, enforce
from app.db.session import AsyncSessionLocal
from app.models import Cart, User
from app.models.conversation import Conversation
from app.services.interaction import manual_guard, try_user_lock
from app.services.order_history import recent_orders
from app.services.pending import pending_matches_cart, visible_pending

router = APIRouter(prefix="/api/chat", tags=["Genie"])
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: UUID | None = None


class RenameRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)


async def owned(db, uid, cid, lock=False):
    stmt = select(Conversation).where(
        Conversation.id == cid, Conversation.user_id == uid
    )
    row = await db.scalar(stmt.with_for_update() if lock else stmt)
    if row is None:
        raise HTTPException(404, "Conversation not found")
    return row


def pending_metadata(pending, cart):
    kind = visible_pending(pending, cart)
    return {
        "pending": kind,
        "pending_cart_id": str(cart.id) if kind else None,
        "pending_cart_version": cart.version if kind else None,
        "pending_expires_at": pending.get("expires_at")
        if kind == "confirmation"
        else None,
    }


def serialize(row, cart):
    messages = [{**m, "pending": None} for m in (row.messages or [])]
    if messages and messages[-1]["role"] == "assistant":
        messages[-1].update(pending_metadata(row.pending, cart))
    return {
        "key": str(row.id),
        "cid": str(row.id),
        "title": row.title,
        "messages": messages,
        "updated_at": row.updated_at.isoformat(),
    }


@router.get("/conversations")
async def list_conversations(user: User = Depends(current_user)):
    async with AsyncSessionLocal() as db:
        rows = await db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user.id)
            .order_by(Conversation.updated_at.desc())
            .limit(100)
        )
        cart = await db.scalar(select(Cart).where(Cart.user_id == user.id))
        return [serialize(row, cart) for row in rows]


@router.patch("/conversations/{cid}")
async def rename(cid: UUID, body: RenameRequest, user: User = Depends(current_user)):
    async with AsyncSessionLocal() as db:
        row = await owned(db, user.id, cid, True)
        row.title = body.title.strip() or "Conversation"
        await db.commit()
        return {"title": row.title}


@router.delete("/conversations/{cid}")
async def delete(cid: UUID, user: User = Depends(current_user)):
    async with AsyncSessionLocal() as db:
        row = await owned(db, user.id, cid, True)
        await db.delete(row)
        await db.commit()
        return {"deleted": True}


@router.post("/conversations/{cid}/dismiss")
async def dismiss(cid: UUID, user: User = Depends(current_user)):
    async with manual_guard(user.id), AsyncSessionLocal() as db:
        row = await owned(db, user.id, cid, True)
        row.pending = None
        row.messages = [{**m, "pending": None} for m in (row.messages or [])]
        await db.commit()
        return {"dismissed": True}


@router.post("")
async def chat(
    body: ChatRequest,
    request: Request,
    user: User = Depends(current_user),
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
):
    uid, cid = user.id, body.conversation_id or uuid4()
    enforce("chat-user:" + str(uid), 20)
    enforce("chat-ip:" + client_key(request), 90)
    token = credentials.credentials
    async with AsyncSessionLocal() as db:
        if body.conversation_id:
            await owned(db, uid, cid)
        else:
            db.add(
                Conversation(id=cid, user_id=uid, title=body.message[:80], messages=[])
            )
            await db.commit()

    async def stream():
        queue = asyncio.Queue()
        traces = []

        async def emit(event, data):
            if event == "tool_start":
                traces.append({"name": data["name"], "args": data.get("arguments", {})})
            elif event == "tool_end":
                for trace in reversed(traces):
                    if trace["name"] == data["name"] and "result" not in trace:
                        trace.update(
                            result=data.get("result"), error=data.get("error", False)
                        )
                        break
            await queue.put((event, data))

        async def work():
            try:
                async with AsyncSessionLocal() as db:
                    # Separate advisory lock namespace from commerce row locks.
                    acquired = await try_user_lock(db, uid)
                    if not acquired:
                        await emit(
                            "error",
                            {
                                "message": "Another conversation is processing. Please wait."
                            },
                        )
                        return
                    row = await owned(db, uid, cid, True)
                    history = row.messages or []
                    pending = row.pending
                    cart = await db.scalar(select(Cart).where(Cart.user_id == uid))
                    stale = bool(pending and not pending_matches_cart(pending, cart))
                    # Do not reinterpret an approval of an obsolete preview as a new intent.
                    if stale and (
                        approval(body.message)
                        or (
                            pending.get("kind") == "alternatives"
                            and re.fullmatch(
                                r"(?:option\s*)?\d+[.! ]*",
                                body.message.strip(),
                                re.IGNORECASE,
                            )
                        )
                    ):
                        answer, pending = (
                            "Your cart has changed since that request. No order was placed. Please review the current cart or ask Genie for a fresh recommendation.",
                            None,
                        )
                    else:
                        current = await db.get(User, uid, populate_existing=True)
                        current_profile = {
                            "diet": current.diet,
                            "allergens": current.allergens,
                            "city": current.city,
                            "budget": current.budget_paise / 100,
                        }
                        context = {
                            **current_profile,
                            "recent_orders": await recent_orders(db, uid, limit=20),
                            "cart_version": cart.version if cart else None,
                            "local_time": datetime.now(
                                ZoneInfo("Asia/Kolkata")
                            ).isoformat(),
                        }
                        answer, pending = await asyncio.wait_for(
                            run_turn(
                                token,
                                context,
                                history[-20:],
                                None if stale else pending,
                                body.message,
                                emit,
                            ),
                            timeout=180,
                        )
                    # MCP calls commit in other sessions; refresh the version before saving.
                    cart = await db.scalar(
                        select(Cart)
                        .where(Cart.user_id == uid)
                        .execution_options(populate_existing=True)
                    )
                    if pending and pending.get("kind") == "alternatives" and cart:
                        pending = {
                            **pending,
                            "_cart_id": str(cart.id),
                            "_cart_version": cart.version,
                        }
                    metadata = pending_metadata(pending, cart)
                    kind = metadata["pending"]
                    row.pending = pending
                    row.messages = [
                        *history,
                        {"role": "user", "content": body.message},
                        {
                            "id": str(uuid4()),
                            "role": "assistant",
                            "content": answer,
                            "traces": traces,
                            **metadata,
                        },
                    ]
                    await db.commit()
                    await emit(
                        "message",
                        {
                            "content": answer,
                            "awaiting_confirmation": kind == "confirmation",
                            "pending_kind": kind,
                            **metadata,
                        },
                    )
            except Exception:
                logger.exception("Genie turn failed")
                await emit(
                    "error",
                    {
                        "message": "Request interrupted. Check your cart and latest order before retrying."
                    },
                )
            finally:
                await emit("done", {})

        yield f"event: conversation\ndata: {json.dumps({'conversation_id': str(cid)})}\n\n"
        task = asyncio.create_task(work())
        try:
            while True:
                try:
                    event, data = await asyncio.wait_for(queue.get(), timeout=15)
                except TimeoutError:
                    yield ": heartbeat\n\n"
                    continue
                yield f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"
                if event == "done":
                    break
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
