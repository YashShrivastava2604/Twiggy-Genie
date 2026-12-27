"""Run against a seeded local backend. Creates fresh evaluation users only.

    python tests/manual_commerce_smoke.py
    python tests/manual_commerce_smoke.py --genie

REST cases do not require any LLM provider. The optional Genie cases do.
"""

import argparse
import json
import math
import os

import httpx

BASE = os.getenv("TWIGGY_BASE_URL", "http://127.0.0.1:8000")


def new_user(client):
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Bengaluru",
            "budget": 500,
        },
    )
    response.raise_for_status()
    return {"Authorization": "Bearer " + response.json()["token"]}


def request(client, headers, method, path, body=None, expected=200):
    response = client.request(method, path, headers=headers, json=body)
    assert response.status_code == expected, (
        f"{method} {path}: {response.status_code} {response.text[:500]}"
    )
    return response.json()


def chat(client, headers, message, cid=None):
    events = []
    body = {"message": message, **({"conversation_id": cid} if cid else {})}
    with client.stream("POST", "/api/chat", headers=headers, json=body) as response:
        response.raise_for_status()
        event = None
        for line in response.iter_lines():
            if line.startswith("event: "):
                event = line[7:]
            elif line.startswith("data: "):
                events.append((event, json.loads(line[6:])))
    assert not any(event == "error" for event, _ in events), events
    assert any(event == "done" for event, _ in events), events
    return events


def run(include_genie):
    with httpx.Client(base_url=BASE, timeout=200) as client:
        user = new_user(client)
        other = new_user(client)

        def call(method, path, body=None, expected=200, headers=user):
            return request(client, headers, method, path, body, expected)

        cart = call("GET", "/api/cart")
        assert not cart["items"]
        restaurants = call("POST", "/api/restaurants/search", {"limit": 20})
        dishes = [d for r in restaurants for d in r["dishes"] if d["price"] >= 25]
        assert dishes, "Seed the dataset first."
        dish = dishes[0]
        assert dish["veg_type"] == "veg" and "peanut" not in dish["allergens"]
        cart = call(
            "POST",
            "/api/cart/items",
            {"dish_id": dish["id"], "quantity": 1, "expected_version": cart["version"]},
        )
        assert cart["items"][0]["quantity"] == 1
        preview = call(
            "POST", f"/api/orders/preview?expected_version={cart['version']}"
        )
        old_version = cart["version"]
        cart = call(
            "POST",
            "/api/cart/items",
            {
                "dish_id": dish["id"],
                "quantity": 1,
                "operation": "add",
                "expected_version": old_version,
            },
        )
        assert cart["items"][0]["quantity"] == 2
        call(
            "POST",
            "/api/cart/items",
            {"dish_id": dish["id"], "expected_version": old_version},
            expected=409,
        )
        call(
            "POST",
            "/api/orders/place",
            {"confirmation_id": preview["confirmation_id"], "confirmed": True},
            expected=409,
        )
        call(
            "POST", f"/api/orders/preview?expected_version={old_version}", expected=409
        )
        assert call("GET", "/api/cart")["items"][0]["quantity"] == 2
        print(
            "PASS: manual add/edit, stale version rejection, stale confirmation rejection"
        )

        preview = call(
            "POST", f"/api/orders/preview?expected_version={cart['version']}"
        )
        approval = {
            "confirmation_id": preview["confirmation_id"],
            "confirmed": True,
            "high_value_confirmed": preview["requires_extra_confirmation"],
        }
        call(
            "POST", "/api/orders/place", {**approval, "confirmed": False}, expected=409
        )
        call("POST", "/api/orders/place", approval, expected=409, headers=other)
        order = call("POST", "/api/orders/place", approval)
        order_id = order["order_id"]
        assert call("GET", "/api/orders/latest")["order_id"] == order_id
        assert not call("GET", "/api/cart")["items"]
        call("POST", "/api/orders/place", approval, expected=409)
        history = call("GET", "/api/orders")
        assert history[0]["order_id"] == order_id
        assert (
            history[0]["items"][0]["dish_id"] == dish["id"]
            and history[0]["items"][0]["quantity"] == 2
        )
        assert call("GET", "/api/orders", headers=other) == []
        call("GET", f"/api/orders/{order_id}", expected=404, headers=other)
        print(
            "PASS: explicit approval, placement, replay rejection, history, isolation"
        )

        if include_genie:
            events = chat(
                client, user, "Where is my most recent order? Use the tracking tool."
            )
            tracked = [
                data
                for event, data in events
                if event == "tool_end"
                and data["name"] == "track_order"
                and not data["error"]
            ]
            assert tracked and tracked[-1]["result"]["order_id"] == order_id, events
            print("PASS: Genie tracks a manually placed order via MCP")

        cart = call("GET", "/api/cart")
        call(
            "POST",
            f"/api/orders/{order_id}/reorder",
            {"expected_version": call("GET", "/api/cart", headers=other)["version"]},
            expected=404,
            headers=other,
        )
        cart = call(
            "POST",
            f"/api/orders/{order_id}/reorder",
            {"expected_version": cart["version"]},
        )
        assert cart["items"][0]["quantity"] == 2
        call(
            "POST",
            f"/api/orders/{order_id}/reorder",
            {"expected_version": cart["version"]},
            expected=409,
        )
        print("PASS: reorder into empty cart, no silent replacement, ownership")

        if include_genie:
            events = chat(
                client,
                user,
                "Preview my current cart for confirmation, without changing it.",
            )
            cid = next(
                data["conversation_id"]
                for event, data in events
                if event == "conversation"
            )
            assert any(
                event == "message" and data["awaiting_confirmation"]
                for event, data in events
            ), events
            cart = call("GET", "/api/cart")
            cart = call(
                "POST",
                "/api/cart/items",
                {
                    "dish_id": dish["id"],
                    "quantity": 1,
                    "operation": "add",
                    "expected_version": cart["version"],
                },
            )
            events = chat(client, user, "yes", cid)
            assert not any(
                event == "tool_start" and data["name"] == "place_order"
                for event, data in events
            )
            assert any(
                event == "message" and not data["awaiting_confirmation"]
                for event, data in events
            )
            assert call("GET", "/api/orders/latest")["order_id"] == order_id
            print("PASS: manual edit invalidates chat approval")

        cart = call("GET", "/api/cart")
        cart = call(
            "POST",
            "/api/cart/items",
            {"operation": "clear", "expected_version": cart["version"]},
        )
        assert not cart["items"]
        quantity = math.floor(2000 / dish["price"]) + 1
        cart = call(
            "POST",
            "/api/cart/items",
            {
                "dish_id": dish["id"],
                "quantity": quantity,
                "expected_version": cart["version"],
            },
        )
        preview = call(
            "POST", f"/api/orders/preview?expected_version={cart['version']}"
        )
        assert preview["requires_extra_confirmation"], (
            "Expected default INR 2000 threshold"
        )
        approval = {"confirmation_id": preview["confirmation_id"], "confirmed": True}
        call("POST", "/api/orders/place", approval, expected=409)
        order = call(
            "POST", "/api/orders/place", {**approval, "high_value_confirmed": True}
        )
        cancelled = call("POST", f"/api/orders/{order['order_id']}/cancel")
        assert cancelled["status"] == "CANCELLED"
        print("PASS: extra approval, manual cancellation")
        print("All selected smoke checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--genie", action="store_true")
    run(parser.parse_args().genie)
