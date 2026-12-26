import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db.session import AsyncSessionLocal, engine
from app.models import Order, OrderStatusEvent

NEXT = {
    "PLACED": "ACCEPTED",
    "ACCEPTED": "PREPARING",
    "PREPARING": "OUT_FOR_DELIVERY",
    "OUT_FOR_DELIVERY": "DELIVERED",
}

STATUS_DELAY = 20
POLL_INTERVAL = 3

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)

logger = logging.getLogger(__name__)


async def tick():
    async with AsyncSessionLocal() as db:
        logger.info("Checking for pending orders...")

        now = datetime.now(UTC)

        statement = (
            select(Order)
            .where(
                Order.status.in_(NEXT),
                Order.updated_at <= now - timedelta(seconds=STATUS_DELAY),
            )
            .with_for_update(skip_locked=True)
        )

        rows = (await db.scalars(statement)).all()

        if not rows:
            logger.info("No orders ready for status update.")
            return

        transitions = []

        for order in rows:
            old_status = order.status
            new_status = NEXT[old_status]

            order.status = new_status
            order.updated_at = now

            db.add(
                OrderStatusEvent(
                    order_id=order.id,
                    status=new_status,
                )
            )

            transitions.append(
                (order.id, old_status, new_status)
            )

        await db.commit()

        for order_id, old_status, new_status in transitions:
            logger.info(
                "Order %s: %s -> %s",
                order_id,
                old_status,
                new_status,
            )

        logger.info("Successfully updated %d order(s).", len(rows))


async def main():
    logger.info("Twiggy Genie Order Simulator started")
    logger.info("Polling interval: %d seconds", POLL_INTERVAL)
    logger.info("Status transition delay: %d seconds", STATUS_DELAY)

    try:
        while True:
            try:
                await tick()

            except Exception:
                logger.exception("Simulator tick failed")

            await asyncio.sleep(POLL_INTERVAL)

    finally:
        await engine.dispose()
        logger.info("Order simulator stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        pass