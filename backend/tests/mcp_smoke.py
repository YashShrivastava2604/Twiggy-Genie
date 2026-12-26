import asyncio
import json

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

BASE_URL = "http://localhost:8000"


async def create_token():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 500,
            },
        )
        response.raise_for_status()
        return response.json()["token"]


async def call(session, name, arguments=None, expect_error=False):
    result = await session.call_tool(name, arguments or {})

    print(f"\n{'=' * 50}")
    print(f"TOOL: {name}")
    print(f"ERROR: {result.isError}")

    assert bool(result.isError) == expect_error, result

    if expect_error:
        print("Expected rejection verified")
        return None

    data = result.structuredContent

    if data is None:
        values = [
            json.loads(item.text) for item in result.content if item.type == "text"
        ]
        data = values[0] if len(values) == 1 else values

    print(json.dumps(data, indent=2, default=str)[:1800])
    return data


async def main():
    token = await create_token()

    async with streamablehttp_client(
        f"{BASE_URL}/mcp",
        headers={"Authorization": f"Bearer {token}"},
    ) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            names = {tool.name for tool in tools.tools}

            expected = {
                "search_restaurants",
                "get_menu",
                "add_to_cart",
                "view_cart",
                "preview_order",
                "place_order",
                "track_order",
                "cancel_order",
            }

            assert names == expected
            print("All eight mandatory MCP tools discovered")

            restaurants = await call(
                session,
                "search_restaurants",
                {"max_price": 300, "limit": 1},
            )

            if isinstance(restaurants, dict):
                restaurants = restaurants["result"]

            assert restaurants, "No eligible restaurants"

            restaurant = restaurants[0]
            dish = restaurant["dishes"][0]

            assert dish["veg_type"] == "veg"
            assert "peanut" not in dish["allergens"]

            await call(
                session,
                "get_menu",
                {"restaurant_id": restaurant["id"]},
            )

            await call(
                session,
                "add_to_cart",
                {
                    "dish_id": dish["id"],
                    "quantity": 1,
                    "budget": 300,
                },
            )

            await call(session, "view_cart")

            preview = await call(session, "preview_order")
            confirmation_id = preview["confirmation_id"]

            await call(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": False,
                },
                expect_error=True,
            )

            order = await call(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True,
                },
            )

            order_id = order["order_id"]

            await call(
                session,
                "track_order",
                {"order_id": order_id},
            )

            await call(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True,
                },
                expect_error=True,
            )

            await call(
                session,
                "cancel_order",
                {"order_id": order_id},
            )

            await call(
                session,
                "add_to_cart",
                {"dish_id": "D0002", "quantity": 1},
                expect_error=True,
            )

            print("\nALL MCP SMOKE TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
