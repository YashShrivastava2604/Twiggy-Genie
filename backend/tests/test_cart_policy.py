import pytest

from app.guardrails.cart_policy import item_violation, merge_restrictions


def test_cart_policy_narrows():
    assert merge_restrictions(
        {"exclude": ["peanut"], "max_eta": 30, "diet": "veg"},
        {"exclude": ["soy"], "max_eta": 40, "diet": "nonveg"},
    ) == {"exclude": ["peanut", "soy"], "max_eta": 30, "diet": "veg"}


def test_exact_conflict():
    with pytest.raises(ValueError):
        merge_restrictions({"exact_spice": 3}, {"exact_spice": 4})


@pytest.mark.parametrize(
    "restriction",
    [
        {"exclude": ["soy"]},
        {"diet": "jain"},
        {"max_eta": 20},
        {"exact_spice": 2},
        {"min_spice": 4},
    ],
)
def test_cart_restrictions(restriction):
    item = dict(
        allergens=["soy"],
        veg_type="veg",
        jain_friendly=False,
        eta_minutes=25,
        spice_level=3,
    )
    assert item_violation(item, restriction)
    assert (
        item_violation(
            item,
            {"diet": "veg", "max_eta": 25, "exact_spice": 3, "exclude": ["peanut"]},
        )
        is None
    )


def test_explicit_soft_change_cannot_remove_allergy_or_diet():
    assert merge_restrictions(
        {"exclude": ["peanut"], "diet": "veg", "min_spice": 4, "max_eta": 30},
        {"max_spice": 2, "max_eta": 40},
        replace_spice=True,
        replace_eta=True,
    ) == {"exclude": ["peanut"], "diet": "veg", "max_spice": 2, "max_eta": 40}
