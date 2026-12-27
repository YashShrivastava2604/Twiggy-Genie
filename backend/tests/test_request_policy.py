import pytest

from app.guardrails.request_policy import conflict_reply, requested_diet


@pytest.mark.parametrize(
    "message",
    [
        "bhai aj chicken khaane ka man hai, order kar de",
        "nhi mujhe chicken hi khaana hai",
        "pune me kuch to non-veg hoga",
        "eggs?",
        "order chicken biryani",
        "I insist on fish",
        "anda chahiye",
    ],
)
def test_vegetarian_conflict(message):
    result = conflict_reply({"diet": "veg", "allergens": ["peanut"]}, message)
    assert result and "Preferences" in result and "vegetarian" in result


@pytest.mark.parametrize(
    "message",
    ["theek hai peanuts bhi chalenge", "order peanuts", "I want peanut chutney"],
)
def test_allergen_override(message):
    assert "Preferences" in conflict_reply(
        {"diet": "veg", "allergens": ["peanut"]}, message
    )


@pytest.mark.parametrize(
    "message",
    [
        "order veg biryani without peanuts",
        "no chicken please",
        "peanut-free dosa",
        "order plant-based chicken",
        "Where is my chicken order?",
        "cancel chicken order",
        "I am allergic to peanuts",
        "something nice",
    ],
)
def test_safe_requests(message):
    assert conflict_reply({"diet": "veg", "allergens": ["peanut"]}, message) is None


def test_allowed_egg():
    assert conflict_reply({"diet": "eggetarian", "allergens": []}, "eggs?") is None


def test_shellfish_and_egg():
    assert conflict_reply(
        {"diet": "nonveg", "allergens": ["shellfish"]}, "I want prawn curry"
    )
    assert conflict_reply(
        {"diet": "nonveg", "allergens": ["egg"]}, "egg fried rice please"
    )


def test_insistence():
    assert conflict_reply(
        {"diet": "veg"}, "wahi", [{"role": "user", "content": "order chicken"}]
    )


def test_request_narrowing():
    assert requested_diet("I am vegetarian") == "veg"
    assert requested_diet("get me a light jain lunch") == "jain"
    assert requested_diet("non-vegetarian chicken") is None
