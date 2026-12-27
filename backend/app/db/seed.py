import asyncio
import json
import os
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.db.session import AsyncSessionLocal, engine
from app.models import Dish, Restaurant


def load_catalogue(directory: Path):
    restaurants = json.loads((directory / "restaurants.json").read_text())
    dishes = json.loads((directory / "dishes.json").read_text())
    restaurant_ids = {r["id"] for r in restaurants}
    if len(restaurants) != 120 or len(restaurant_ids) != 120:
        raise ValueError("Expected 120 unique restaurants")
    if len(dishes) != 3000 or len({d["id"] for d in dishes}) != 3000:
        raise ValueError("Expected 3000 unique dishes")
    for dish in dishes:
        if dish["restaurant_id"] not in restaurant_ids:
            raise ValueError(f"Unknown restaurant for {dish['id']}")
        price = dish.pop("price")
        if type(price) is not int or price <= 0:
            raise ValueError(f"Invalid price for {dish['id']}")
        dish["price_paise"] = price * 100
    return restaurants, dishes


async def seed():
    directory = Path(
        os.environ.get("DATA_DIR", Path(__file__).resolve().parents[3] / "data")
    )
    restaurants, dishes = load_catalogue(directory)
    try:
        async with AsyncSessionLocal.begin() as session:
            for model, rows in [(Restaurant, restaurants), (Dish, dishes)]:
                for start in range(0, len(rows), 250):
                    statement = insert(model).values(rows[start : start + 250])
                    # Preserve existing catalogue rows on repeated startup.
                    await session.execute(
                        statement.on_conflict_do_nothing(index_elements=["id"])
                    )
            for model in (Restaurant, Dish):
                count = await session.scalar(select(func.count()).select_from(model))
                print(f"{model.__tablename__}: {count}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
