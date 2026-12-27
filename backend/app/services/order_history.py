"""Read-only transaction history shared by REST and Genie. No LLM required."""

from sqlalchemy import select

from app.models import Order, OrderItem, Restaurant


async def recent_orders(db, user_id, limit=20, offset=0):
    rows = (
        await db.execute(
            select(Order, Restaurant.name)
            .join(Restaurant, Restaurant.id == Order.restaurant_id)
            .where(Order.user_id == user_id)
            .order_by(Order.created_at.desc(), Order.id.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()
    if not rows:
        return []
    items = (
        await db.scalars(
            select(OrderItem)
            .where(OrderItem.order_id.in_([order.id for order, _ in rows]))
            .order_by(OrderItem.dish_id)
        )
    ).all()
    grouped = {}
    for item in items:
        grouped.setdefault(item.order_id, []).append(
            {
                "dish_id": item.dish_id,
                "name": item.name,
                "quantity": item.quantity,
                "unit_price_paise": item.unit_price_paise,
            }
        )
    return [
        {
            "order_id": str(order.id),
            "restaurant_id": order.restaurant_id,
            "restaurant_name": name,
            "status": order.status,
            "total_paise": order.total_paise,
            "total": order.total_paise / 100,
            "created_at": order.created_at.isoformat(),
            "eta_minutes": order.eta_minutes,
            "items": grouped.get(order.id, []),
        }
        for order, name in rows
    ]
