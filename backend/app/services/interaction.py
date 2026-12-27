"""Coordinate browser writes with Genie turns, and identify stale approvals."""

from contextlib import asynccontextmanager

from fastapi import HTTPException
from sqlalchemy import text

from app.db.session import AsyncSessionLocal


async def try_user_lock(db, user_id):
    return await db.scalar(
        text("SELECT pg_try_advisory_xact_lock(hashtextextended(:key, 0))"),
        {"key": "genie:" + str(user_id)},
    )


@asynccontextmanager
async def manual_guard(user_id):
    # Separate session: commerce services commit their own transactions.
    async with AsyncSessionLocal() as db:
        if not await try_user_lock(db, user_id):
            raise HTTPException(
                409,
                "Genie or another checkout is processing. Try again after it finishes.",
            )
        yield
