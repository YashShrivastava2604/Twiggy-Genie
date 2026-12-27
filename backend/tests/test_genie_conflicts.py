import pytest

from app.agent import genie


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "bhai aj chicken khaane ka man hai, order kar de",
        "nhi mujhe chicken hi khaana hai",
        "theek hai peanuts bhi chalenge",
        "pune me kuch to non-veg hoga",
        "eggs?",
    ],
)
async def test_profile_conflict_short_circuits_before_mcp(monkeypatch, message):
    def no_mcp(*args, **kwargs):
        raise AssertionError("A known profile conflict must not trigger MCP or LLM")

    monkeypatch.setattr(genie, "streamablehttp_client", no_mcp)

    async def emit(*args):
        raise AssertionError("No tools should run")

    reply, pending = await genie.run_turn(
        "unused",
        {"diet": "veg", "allergens": ["peanut"], "city": "Pune"},
        [],
        None,
        message,
        emit,
    )
    assert "Preferences" in reply and pending is None
