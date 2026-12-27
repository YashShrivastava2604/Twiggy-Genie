from types import SimpleNamespace as NS

import pytest

from app.guardrails.food import allowed


@pytest.mark.parametrize(
    "diet,kind,jain,expected",
    [
        ("veg", "nonveg", False, False),
        ("veg", "egg", False, False),
        ("veg", "veg", False, True),
        ("jain", "veg", False, False),
        ("jain", "veg", True, True),
        ("eggetarian", "egg", False, True),
        ("eggetarian", "nonveg", False, False),
        ("nonveg", "nonveg", False, True),
    ],
)
def test_diet(diet, kind, jain, expected):
    assert (
        allowed(
            NS(diet=diet, allergens=[]),
            NS(veg_type=kind, jain_friendly=jain, allergens=[]),
        )
        == expected
    )


def test_allergen():
    assert not allowed(
        NS(diet="nonveg", allergens=["peanut"]),
        NS(veg_type="veg", jain_friendly=True, allergens=["peanut"]),
    )
