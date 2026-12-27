"""Pure cart-version and expiration checks used by chat and tests."""

from datetime import UTC, datetime


def pending_matches_cart(pending, cart):
    if not pending or cart is None:
        return False
    if pending.get("kind") == "alternatives":
        return pending.get("_cart_version") == cart.version and pending.get(
            "_cart_id"
        ) == str(cart.id)
    return pending.get("version") == cart.version and pending.get("cart_id") == str(
        cart.id
    )


def visible_pending(pending, cart):
    if not pending_matches_cart(pending, cart):
        return None
    if pending.get("kind") == "alternatives":
        return "alternatives"
    try:
        if datetime.fromisoformat(pending["expires_at"]) > datetime.now(UTC):
            return "confirmation"
    except (KeyError, ValueError, TypeError):
        pass
    return None
