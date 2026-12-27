from datetime import UTC, datetime, timedelta
from math import asin, ceil, cos, radians, sin, sqrt
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import delete, select

from app.core.config import settings
from app.guardrails.cart_policy import item_violation, merge_restrictions
from app.guardrails.food import allowed, require_allowed
from app.guardrails.request_policy import conflict_reply
from app.models import (
    Address,
    Cart,
    CartItem,
    Dish,
    Order,
    OrderConfirmation,
    OrderItem,
    OrderStatusEvent,
    Restaurant,
    User,
)


def fail(message, status=409):
    raise HTTPException(status, message)


def eta(restaurant, dish, address):
    a, b = radians(restaurant.lat), radians(address.lat)
    x = (
        sin((b - a) / 2) ** 2
        + cos(a) * cos(b) * sin(radians(address.lng - restaurant.lng) / 2) ** 2
    )
    km = 6371 * 2 * asin(sqrt(min(1, x)))
    return dish.prep_minutes + max(5, ceil(km * 1.3 / 20 * 60))


async def address_for(db, user, required=True):
    address = await db.scalar(
        select(Address)
        .where(
            Address.user_id == user.id,
            Address.city == user.city,
            Address.is_default.is_(True),
        )
        .order_by(Address.id)
        .limit(1)
    )
    if not address and required:
        fail("Set a delivery address first")
    return address


async def lock_cart(db, user):
    user = await db.scalar(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    cart = await db.scalar(
        select(Cart).where(Cart.user_id == user.id).with_for_update()
    )
    if not cart:
        fail("Cart not found", 404)
    return user, cart


def dish_data(dish, restaurant, address):
    return dict(
        id=dish.id,
        restaurant_id=restaurant.id,
        name=dish.name,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        allergens=dish.allergens,
        spice_level=dish.spice_level,
        price=dish.price_paise / 100,
        price_paise=dish.price_paise,
        rating=dish.rating,
        eta_minutes=eta(restaurant, dish, address) if address else 0,
    )


async def search(
    db,
    user,
    query="",
    cuisine="",
    max_price=None,
    max_eta=None,
    min_rating=0,
    exclude=(),
    min_spice=1,
    limit=20,
    restaurant_id=None,
    diet=None,
    exact_spice=None,
    max_spice=None,
):
    # A specific dish query incompatible with the saved profile is not a
    # catalogue outage. Broad menu browsing remains profile-filtered.
    if query and (
        reason := conflict_reply(
            {"diet": user.diet, "allergens": user.allergens}, query
        )
    ):
        fail(reason)
    address = await address_for(db, user)
    stmt = (
        select(Restaurant, Dish)
        .join(Dish, Dish.restaurant_id == Restaurant.id)
        .where(
            Restaurant.city == user.city,
            Restaurant.is_open.is_(True),
            Restaurant.rating >= min_rating,
        )
    )
    if restaurant_id:
        stmt = stmt.where(Restaurant.id == restaurant_id)
    if cuisine:
        stmt = stmt.where(Restaurant.cuisine.ilike("%" + cuisine + "%"))
    rows = (await db.execute(stmt)).all()
    groups = {}
    for restaurant, dish in rows:
        if not allowed(user, dish, exclude) or dish.spice_level < min_spice:
            continue
        if max_spice is not None and dish.spice_level > max_spice:
            continue
        if exact_spice is not None and dish.spice_level != exact_spice:
            continue
        if diet in ("veg", "jain") and dish.veg_type != "veg":
            continue
        if diet == "jain" and not dish.jain_friendly:
            continue
        if diet == "eggetarian" and dish.veg_type == "nonveg":
            continue
        if (
            query
            and query.casefold()
            not in (
                " ".join((restaurant.name, restaurant.cuisine, dish.name))
            ).casefold()
        ):
            continue
        data = dish_data(dish, restaurant, address)
        if max_price is not None and data["price"] > max_price:
            continue
        if max_eta is not None and data["eta_minutes"] > max_eta:
            continue
        group = groups.setdefault(
            restaurant.id,
            dict(
                id=restaurant.id,
                name=restaurant.name,
                cuisine=restaurant.cuisine,
                rating=restaurant.rating,
                city=restaurant.city,
                dishes=[],
            ),
        )
        group["dishes"].append(data)
    for group in groups.values():
        group["dishes"].sort(key=lambda d: (-d["rating"], d["price"], d["id"]))
    return sorted(groups.values(), key=lambda r: (-r["rating"], r["id"]))[:limit]


async def snapshot(db, user, cart, validate=False):
    rows = (
        await db.execute(
            select(CartItem, Dish, Restaurant)
            .join(Dish, Dish.id == CartItem.dish_id)
            .join(Restaurant, Restaurant.id == Dish.restaurant_id)
            .where(CartItem.cart_id == cart.id)
            .order_by(Dish.id)
        )
    ).all()
    address = await address_for(db, user, required=validate) if rows else None
    items = []
    for item, dish, restaurant in rows:
        if validate:
            require_allowed(user, dish)
            if (
                not restaurant.is_open
                or restaurant.city != user.city
                or restaurant.id != cart.restaurant_id
            ):
                fail("Restaurant unavailable")
        data = dict(
            **dish_data(dish, restaurant, address),
            quantity=item.quantity,
            subtotal_paise=item.quantity * dish.price_paise,
        )
        if validate and (reason := item_violation(data, cart.restrictions)):
            fail(reason)
        items.append(data)
    total = sum(i["subtotal_paise"] for i in items)
    if validate and cart.budget_paise is not None and total > cart.budget_paise:
        fail("Cart exceeds explicit budget")
    return dict(
        cart_id=str(cart.id),
        version=cart.version,
        restaurant_id=cart.restaurant_id,
        items=items,
        total_paise=total,
        total=total / 100,
        budget_paise=cart.budget_paise,
        eta_minutes=max((i["eta_minutes"] for i in items), default=0),
        restrictions=cart.restrictions or {},
        address=dict(
            id=str(address.id),
            address=address.address,
            city=address.city,
            lat=address.lat,
            lng=address.lng,
        )
        if address
        else None,
    )


async def view_cart(db, user):
    user, cart = await lock_cart(db, user)
    return await snapshot(db, user, cart)


async def add_to_cart(
    db,
    user,
    dish_id,
    quantity=1,
    operation="add",
    budget=None,
    expected_version=None,
    restrictions=None,
    replace_dish_id=None,
    replace_spice=False,
    replace_eta=False,
):
    user, cart = await lock_cart(db, user)
    if expected_version is not None and cart.version != expected_version:
        fail("Cart changed. Refresh and try again.")
    if operation == "clear":
        await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
        cart.restaurant_id = None
        cart.budget_paise = None
        cart.restrictions = {}
    else:
        dish = await db.get(Dish, dish_id)
        if not dish:
            fail("Dish not found", 404)
        item = await db.get(CartItem, (cart.id, dish_id))
        if operation == "swap":
            if not replace_dish_id or replace_dish_id == dish_id:
                fail("Choose a different replacement dish", 422)
            old = await db.get(CartItem, (cart.id, replace_dish_id))
            if old is None:
                fail("Dish to replace is not in cart", 404)
            require_allowed(user, dish)
            restaurant = await db.get(Restaurant, dish.restaurant_id)
            if not restaurant.is_open or restaurant.city != user.city:
                fail("Replacement restaurant unavailable")
            if cart.restaurant_id != dish.restaurant_id:
                another = await db.scalar(
                    select(CartItem.dish_id)
                    .where(
                        CartItem.cart_id == cart.id, CartItem.dish_id != replace_dish_id
                    )
                    .limit(1)
                )
                if another:
                    fail("Cannot swap across restaurants while other items remain")
            if not 1 <= quantity <= 100:
                fail("Quantity must be between 1 and 100", 422)
            await db.delete(old)
            cart.restaurant_id = dish.restaurant_id
            if item:
                item.quantity += quantity
                if item.quantity > 100:
                    fail("Quantity must be between 1 and 100", 422)
            else:
                db.add(CartItem(cart_id=cart.id, dish_id=dish_id, quantity=quantity))
        elif operation == "remove" or operation == "set" and quantity == 0:
            if item:
                await db.delete(item)
        else:
            require_allowed(user, dish)
            restaurant = await db.get(Restaurant, dish.restaurant_id)
            if not restaurant.is_open or restaurant.city != user.city:
                fail("Restaurant unavailable")
            if cart.restaurant_id not in (None, restaurant.id):
                fail("Clear existing restaurant cart first")
            cart.restaurant_id = restaurant.id
            qty = (
                quantity + (item.quantity if item else 0)
                if operation == "add"
                else quantity
            )
            if not 1 <= qty <= 100:
                fail("Quantity must be between 1 and 100", 422)
            if item:
                item.quantity = qty
            else:
                db.add(CartItem(cart_id=cart.id, dish_id=dish_id, quantity=qty))
    if restrictions is not None and operation != "clear":
        try:
            cart.restrictions = merge_restrictions(
                cart.restrictions, restrictions, replace_spice, replace_eta
            )
        except ValueError as exc:
            fail(str(exc), 422)
    if budget is not None and operation != "clear":
        cart.budget_paise = round(budget * 100)
    cart.version += 1
    await db.flush()
    result = await snapshot(
        db,
        user,
        cart,
        validate=operation not in ("remove", "clear")
        and not (operation == "set" and quantity == 0),
    )
    if not result["items"]:
        cart.restaurant_id = None
        result["restaurant_id"] = None
        cart.budget_paise = None
        result["budget_paise"] = None
        cart.restrictions = {}
        result["restrictions"] = {}
    await db.commit()
    return result


async def preview_order(db, user, expected_version=None):
    user, cart = await lock_cart(db, user)
    if expected_version is not None and cart.version != expected_version:
        fail("Cart changed. Refresh and review again.")
    data = await snapshot(db, user, cart, True)
    if not data["items"]:
        fail("Cart is empty")
    confirmation = OrderConfirmation(
        user_id=user.id,
        cart_id=cart.id,
        cart_version=cart.version,
        snapshot=data,
        total_paise=data["total_paise"],
        expires_at=datetime.now(UTC)
        + timedelta(seconds=settings.confirmation_expiry_seconds),
    )
    db.add(confirmation)
    await db.commit()
    return dict(
        **data,
        confirmation_id=str(confirmation.id),
        expires_at=confirmation.expires_at.isoformat(),
        requires_extra_confirmation=data["total_paise"]
        > settings.high_value_threshold * 100,
    )


async def place_order(
    db, user, confirmation_id, confirmed=False, high_value_confirmed=False
):
    user, cart = await lock_cart(db, user)
    confirmation = await db.scalar(
        select(OrderConfirmation)
        .where(
            OrderConfirmation.id == confirmation_id,
            OrderConfirmation.user_id == user.id,
        )
        .with_for_update()
    )
    now = datetime.now(UTC)
    if (
        not confirmation
        or confirmation.consumed_at
        or confirmation.expires_at <= now
        or confirmation.cart_id != cart.id
        or confirmation.cart_version != cart.version
    ):
        fail("Invalid, expired, consumed or stale confirmation")
    if not confirmed:
        fail("Explicit user approval required")
    data = await snapshot(db, user, cart, True)
    if data != confirmation.snapshot:
        fail("Cart changed; preview again")
    if (
        data["total_paise"] > settings.high_value_threshold * 100
        and not high_value_confirmed
    ):
        fail("Additional approval required above high value threshold")
    order = Order(
        user_id=user.id,
        restaurant_id=cart.restaurant_id,
        confirmation_id=confirmation.id,
        address_snapshot=data["address"],
        total_paise=data["total_paise"],
        eta_minutes=data["eta_minutes"],
        status="PLACED",
    )
    db.add(order)
    await db.flush()
    for item in data["items"]:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item["id"],
                name=item["name"],
                quantity=item["quantity"],
                unit_price_paise=item["price_paise"],
            )
        )
    db.add(OrderStatusEvent(order_id=order.id, status="PLACED"))
    confirmation.consumed_at = now
    await db.execute(delete(CartItem).where(CartItem.cart_id == cart.id))
    cart.restaurant_id = None
    cart.budget_paise = None
    cart.restrictions = {}
    cart.version += 1
    await db.commit()
    return await track_order(db, user, order.id)


async def track_order(db, user, order_id=None):
    stmt = select(Order).where(Order.user_id == user.id)
    if order_id:
        stmt = stmt.where(Order.id == order_id)
    order = await db.scalar(stmt.order_by(Order.created_at.desc()).limit(1))
    if not order:
        fail("Order not found", 404)
    events = (
        await db.scalars(
            select(OrderStatusEvent)
            .where(OrderStatusEvent.order_id == order.id)
            .order_by(OrderStatusEvent.created_at)
        )
    ).all()
    return dict(
        order_id=str(order.id),
        status=order.status,
        total=order.total_paise / 100,
        eta_minutes=order.eta_minutes,
        events=[dict(status=e.status, at=e.created_at.isoformat()) for e in events],
    )


async def cancel_order(db, user, order_id: UUID):
    order = await db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.user_id == user.id)
        .with_for_update()
    )
    if not order:
        fail("Order not found", 404)
    if order.status not in ("PLACED", "ACCEPTED", "PREPARING"):
        fail("Order cannot be cancelled at this stage")
    order.status = "CANCELLED"
    db.add(OrderStatusEvent(order_id=order.id, status="CANCELLED"))
    await db.commit()
    return await track_order(db, user, order_id)


async def reorder_to_cart(db, user, order_id: UUID, expected_version: int):
    """Copy an owned historical order into an empty cart, using today's catalogue.

    No old prices or confirmation IDs are reused. Entire write is transactional.
    """
    user, cart = await lock_cart(db, user)
    if cart.version != expected_version:
        fail("Cart changed. Refresh and try again.")
    order = await db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == user.id)
    )
    if order is None:
        fail("Order not found", 404)
    if await db.scalar(
        select(CartItem.dish_id).where(CartItem.cart_id == cart.id).limit(1)
    ):
        fail("Clear the existing cart before reordering.")
    restaurant = await db.get(Restaurant, order.restaurant_id)
    if not restaurant or not restaurant.is_open or restaurant.city != user.city:
        fail("Previous restaurant is unavailable in your current city")
    items = (
        await db.scalars(select(OrderItem).where(OrderItem.order_id == order.id))
    ).all()
    if not items:
        fail("No items in that order")
    # Validate all historical items before writing anything.
    for item in items:
        dish = await db.get(Dish, item.dish_id)
        if (
            not dish
            or dish.restaurant_id != restaurant.id
            or not 1 <= item.quantity <= 100
        ):
            fail("A previous item is no longer available")
        require_allowed(user, dish)
    cart.restaurant_id = restaurant.id
    for item in items:
        db.add(CartItem(cart_id=cart.id, dish_id=item.dish_id, quantity=item.quantity))
    cart.version += 1
    await db.flush()
    result = await snapshot(db, user, cart, validate=True)
    await db.commit()
    return result
