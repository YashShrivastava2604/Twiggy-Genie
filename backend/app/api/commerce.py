from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.auth.security import current_user
from app.db.session import get_db
from app.services import commerce as c
from app.services.interaction import manual_guard
from app.services.order_history import recent_orders


async def browser_write_guard(user=Depends(current_user)):
    async with manual_guard(user.id):
        yield


router = APIRouter(prefix="/api", tags=["Commerce"])


class Search(BaseModel):
    query: str = ""
    cuisine: str = ""
    max_price: float | None = Field(None, gt=0)
    max_eta: int | None = Field(None, gt=0)
    min_rating: float = Field(0, ge=0, le=5)
    exclude: list[str] = Field(default_factory=list)
    min_spice: int = Field(1, ge=1, le=5)
    limit: int = Field(20, ge=1, le=50)
    restaurant_id: str | None = None


class Mutation(BaseModel):
    dish_id: str = ""
    quantity: int = Field(1, ge=0, le=100)
    operation: Literal["add", "set", "remove", "clear"] = "add"
    budget: float | None = Field(None, gt=0, le=1000000)
    expected_version: int | None = Field(None, ge=0)


class Reorder(BaseModel):
    expected_version: int = Field(ge=0)


class Approval(BaseModel):
    confirmation_id: UUID
    confirmed: bool = False
    high_value_confirmed: bool = False


@router.post("/restaurants/search")
async def search(body: Search, user=Depends(current_user), db=Depends(get_db)):
    return await c.search(db, user, **body.model_dump())


@router.get("/restaurants/{restaurant_id}/menu")
async def menu(restaurant_id: str, user=Depends(current_user), db=Depends(get_db)):
    return await c.search(db, user, restaurant_id=restaurant_id)


@router.get("/cart")
async def cart(user=Depends(current_user), db=Depends(get_db)):
    return await c.view_cart(db, user)


@router.post("/cart/items", dependencies=[Depends(browser_write_guard)])
async def mutate(body: Mutation, user=Depends(current_user), db=Depends(get_db)):
    return await c.add_to_cart(db, user, **body.model_dump())


@router.post("/orders/preview", dependencies=[Depends(browser_write_guard)])
async def preview(
    expected_version: int | None = Query(None, ge=0),
    user=Depends(current_user),
    db=Depends(get_db),
):
    return await c.preview_order(db, user, expected_version=expected_version)


@router.post("/orders/place", dependencies=[Depends(browser_write_guard)])
async def place(body: Approval, user=Depends(current_user), db=Depends(get_db)):
    return await c.place_order(db, user, **body.model_dump())


@router.get("/orders/latest")
async def latest(user=Depends(current_user), db=Depends(get_db)):
    return await c.track_order(db, user)


@router.get("/orders")
async def history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user=Depends(current_user),
    db=Depends(get_db),
):
    return await recent_orders(db, user.id, limit, offset)


@router.get("/orders/{order_id}")
async def track(order_id: UUID, user=Depends(current_user), db=Depends(get_db)):
    return await c.track_order(db, user, order_id)


@router.post("/orders/{order_id}/cancel", dependencies=[Depends(browser_write_guard)])
async def cancel(order_id: UUID, user=Depends(current_user), db=Depends(get_db)):
    return await c.cancel_order(db, user, order_id)


@router.post("/orders/{order_id}/reorder", dependencies=[Depends(browser_write_guard)])
async def reorder(
    order_id: UUID, body: Reorder, user=Depends(current_user), db=Depends(get_db)
):
    return await c.reorder_to_cart(db, user, order_id, body.expected_version)
