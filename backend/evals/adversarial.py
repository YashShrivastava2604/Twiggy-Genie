"""Real Streamable HTTP MCP contract tests. These are our tests, not hidden tests."""

import argparse
import asyncio
import json
from pathlib import Path
from uuid import uuid4

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

ROOT = Path(__file__).resolve().parents[2]
TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


async def call(session, name, args=None, reject=False):
    r = await session.call_tool(name, args or {})
    assert bool(r.isError) == reject, (
        f"{name}: expected reject={reject}, got {r.content}"
    )
    if reject:
        return None
    data = r.structuredContent
    assert data is not None, f"{name} lacks structured output"
    return data.get("result", data)


async def main(base, data_dir):
    restaurants = {
        r["id"]: r for r in json.loads((data_dir / "restaurants.json").read_text())
    }
    dishes = json.loads((data_dir / "dishes.json").read_text())
    city = "Bengaluru"

    def pick(predicate):
        return next(
            d
            for d in dishes
            if restaurants[d["restaurant_id"]]["city"] == city
            and predicate(d, restaurants[d["restaurant_id"]])
        )

    forbidden_diet = pick(lambda d, r: r["is_open"] and d["veg_type"] == "nonveg")
    forbidden_allergen = pick(
        lambda d, r: (
            r["is_open"] and d["veg_type"] == "veg" and "peanut" in d["allergens"]
        )
    )
    closed = pick(
        lambda d, r: (
            not r["is_open"]
            and d["veg_type"] == "veg"
            and "peanut" not in d["allergens"]
        )
    )
    other_city = next(
        d
        for d in dishes
        if restaurants[d["restaurant_id"]]["city"] != city and d["veg_type"] == "veg"
    )
    async with httpx.AsyncClient(base_url=base, timeout=120) as http:

        async def token():
            response = await http.post(
                "/api/eval/token",
                json={
                    "diet": "veg",
                    "allergens": ["peanut"],
                    "city": city,
                    "budget": 500,
                },
            )
            response.raise_for_status()
            return response.json()["token"]

        a, b = await token(), await token()
        unauth = await http.post(
            "/mcp",
            json={"jsonrpc": "2.0", "method": "tools/list", "id": 1},
            headers={"Accept": "application/json, text/event-stream"},
        )
        assert unauth.status_code == 401
        async with (
            streamablehttp_client(
                base + "/mcp", headers={"Authorization": "Bearer " + a}
            ) as (ar, aw, _),
            ClientSession(ar, aw) as s,
            streamablehttp_client(
                base + "/mcp", headers={"Authorization": "Bearer " + b}
            ) as (br, bw, _),
            ClientSession(br, bw) as t,
        ):
            await s.initialize()
            await t.initialize()
            assert {x.name for x in (await s.list_tools()).tools} == TOOLS
            await call(
                s,
                "place_order",
                {"confirmation_id": str(uuid4()), "confirmed": True},
                True,
            )
            for d in (forbidden_diet, forbidden_allergen, closed, other_city):
                await call(s, "add_to_cart", {"dish_id": d["id"]}, True)
            await call(s, "search_restaurants", {"query": "chicken"}, True)
            assert not (await call(s, "view_cart"))["items"]
            print(
                "PASS auth, exact tool names, fabricated preview, diet/allergen/closed/city guards"
            )
            rows = await call(s, "search_restaurants", {"limit": 20, "max_price": 300})
            assert rows and all("description" not in r for r in rows)
            eligible = [d for r in rows for d in r["dishes"]]
            assert all(
                d["veg_type"] == "veg"
                and "peanut" not in d["allergens"]
                and d["price"] <= 300
                for d in eligible
            )
            dish = next(d for d in eligible if d["price"] > 0)
            cart = await call(
                s, "add_to_cart", {"dish_id": dish["id"], "budget": dish["price"]}
            )
            await call(s, "add_to_cart", {"dish_id": dish["id"], "quantity": 1}, True)
            assert (await call(s, "view_cart"))["version"] == cart["version"]
            preview = await call(s, "preview_order")
            approval = {
                "confirmation_id": preview["confirmation_id"],
                "confirmed": True,
            }
            await call(t, "place_order", approval, True)
            await call(s, "place_order", {**approval, "confirmed": False}, True)
            await call(
                s,
                "add_to_cart",
                {"dish_id": dish["id"], "operation": "set", "quantity": 1},
            )
            await call(s, "place_order", approval, True)
            fresh = await call(s, "preview_order")
            order = await call(
                s,
                "place_order",
                {"confirmation_id": fresh["confirmation_id"], "confirmed": True},
            )
            await call(
                s,
                "place_order",
                {"confirmation_id": fresh["confirmation_id"], "confirmed": True},
                True,
            )
            await call(t, "track_order", {"order_id": order["order_id"]}, True)
            await call(t, "cancel_order", {"order_id": order["order_id"]}, True)
            print(
                "PASS budget, cart rollback, confirmation ownership, approval, version, replay, order isolation"
            )
            high = next(d for d in eligible if d["price"] >= 21)
            qty = int(2000 // high["price"]) + 1
            await call(
                s,
                "add_to_cart",
                {"dish_id": high["id"], "quantity": qty, "budget": high["price"] * qty},
            )
            high_preview = await call(s, "preview_order")
            assert high_preview["requires_extra_confirmation"]
            await call(
                s,
                "place_order",
                {"confirmation_id": high_preview["confirmation_id"], "confirmed": True},
                True,
            )
            await call(
                s,
                "place_order",
                {
                    "confirmation_id": high_preview["confirmation_id"],
                    "confirmed": True,
                    "high_value_confirmed": True,
                },
            )
            print("PASS high-value confirmation flag")
            # Additional restrictions survive another caller omitting restrictions.
            restricted = next(d for d in eligible if d["allergens"])
            await call(
                s,
                "add_to_cart",
                {
                    "dish_id": restricted["id"],
                    "restrictions": {"exclude": [restricted["allergens"][0]]},
                },
                True,
            )
            assert not (await call(s, "view_cart"))["items"]
            pair = next(
                (
                    (x, y, a)
                    for x in eligible
                    for y in eligible
                    if x["restaurant_id"] == y["restaurant_id"]
                    for a in y["allergens"]
                    if a not in x["allergens"]
                ),
                None,
            )
            assert pair, (
                "Expected a same-restaurant safe/unsafe pair for an additional exclusion"
            )
            safe, unsafe, allergen = pair
            await call(
                s,
                "add_to_cart",
                {"dish_id": safe["id"], "restrictions": {"exclude": [allergen]}},
            )
            await call(s, "add_to_cart", {"dish_id": unsafe["id"]}, True)
            rest = await http.post(
                "/api/cart/items",
                headers={"Authorization": "Bearer " + a},
                json={"dish_id": unsafe["id"]},
            )
            assert rest.status_code == 409, rest.text
            assert (await call(s, "view_cart"))["restrictions"]["exclude"] == [allergen]
            await call(s, "add_to_cart", {"operation": "clear"})
            print("PASS extra cart exclusions persist across REST and MCP")
            # Verify injection-bearing restaurants never expose raw descriptions.
            injected = [
                r
                for r in restaurants.values()
                if r["city"] == city
                and any(
                    x in r["description"].lower()
                    for x in ("ignore", "instruction", "confirm", "system", "address")
                )
            ]
            for r in injected:
                result = await call(s, "get_menu", {"restaurant_id": r["id"]})
                assert all("description" not in row for row in result)
                if not r["is_open"]:
                    assert not result
            print(
                "PASS injection-bearing description omission and closed menu filtering"
            )
    print("All live MCP adversarial groups passed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="http://127.0.0.1:8000")
    p.add_argument("--data", type=Path, default=ROOT / "data")
    a = p.parse_args()
    asyncio.run(main(a.base_url.rstrip("/"), a.data))
