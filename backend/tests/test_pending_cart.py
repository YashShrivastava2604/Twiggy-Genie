from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

from app.services.pending import pending_matches_cart, visible_pending


def setup_cart():
    cart = SimpleNamespace(id=uuid4(), version=3)
    pending = {
        "cart_id": str(cart.id),
        "version": 3,
        "expires_at": (datetime.now(UTC) + timedelta(minutes=5)).isoformat(),
    }
    return cart, pending


def test_matching_preview():
    cart, pending = setup_cart()
    assert visible_pending(pending, cart) == "confirmation"


def test_manual_mutation_invalidates_preview():
    cart, pending = setup_cart()
    cart.version += 1
    assert not pending_matches_cart(pending, cart)
    assert visible_pending(pending, cart) is None


def test_other_cart():
    cart, pending = setup_cart()
    cart.id = uuid4()
    assert not pending_matches_cart(pending, cart)


def test_expired_preview():
    cart, pending = setup_cart()
    pending["expires_at"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    assert pending_matches_cart(pending, cart)
    assert visible_pending(pending, cart) is None


def test_alternative_version():
    cart, _ = setup_cart()
    pending = {
        "kind": "alternatives",
        "_cart_id": str(cart.id),
        "_cart_version": cart.version,
    }
    assert visible_pending(pending, cart) == "alternatives"
    cart.version += 1
    assert visible_pending(pending, cart) is None


def test_old_alternative_without_version_is_stale():
    cart, _ = setup_cart()
    assert visible_pending({"kind": "alternatives"}, cart) is None
