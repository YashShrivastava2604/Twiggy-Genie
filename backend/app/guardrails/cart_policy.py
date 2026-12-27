"""Additional per-cart restrictions; the saved profile is always checked separately."""

from typing import Literal

from pydantic import BaseModel, Field

Allergen = Literal["peanut", "tree_nut", "dairy", "gluten", "soy", "egg", "shellfish"]
Diet = Literal["veg", "jain", "eggetarian", "nonveg"]
RANK = {"jain": 0, "veg": 1, "eggetarian": 2, "nonveg": 3}


class CartRestrictions(BaseModel):
    exclude: list[Allergen] = Field(default_factory=list, max_length=7)
    diet: Diet | None = None
    max_eta: int | None = Field(None, ge=1, le=300)
    min_spice: int | None = Field(None, ge=1, le=5)
    exact_spice: int | None = Field(None, ge=1, le=5)
    max_spice: int | None = Field(None, ge=1, le=5)


def merge_restrictions(old, new, replace_spice=False, replace_eta=False):
    """A mutation can narrow restrictions; clearing the cart starts a new order."""
    a = CartRestrictions.model_validate(old or {}).model_dump(exclude_none=True)
    b = CartRestrictions.model_validate(new or {}).model_dump(exclude_none=True)
    if replace_spice:
        for key in ("min_spice", "max_spice", "exact_spice"):
            a.pop(key, None)
    if replace_eta:
        a.pop("max_eta", None)
    result = {"exclude": sorted(set(a["exclude"]) | set(b["exclude"]))}
    for key, reducer in [("max_eta", min), ("min_spice", max), ("max_spice", min)]:
        values = [x[key] for x in (a, b) if key in x]
        if values:
            result[key] = reducer(values)
    diets = [x["diet"] for x in (a, b) if "diet" in x]
    if diets:
        result["diet"] = min(diets, key=RANK.__getitem__)
    exact = {x["exact_spice"] for x in (a, b) if "exact_spice" in x}
    if len(exact) > 1:
        raise ValueError(
            "Conflicting exact spice restrictions; start a new cart to change them"
        )
    if exact:
        result["exact_spice"] = exact.pop()
        if (
            not result.get("min_spice", 1)
            <= result["exact_spice"]
            <= result.get("max_spice", 5)
        ):
            raise ValueError("Exact spice level conflicts with minimum spice")
    if result.get("min_spice", 1) > result.get("max_spice", 5):
        raise ValueError("Conflicting spice restrictions")
    return result


def item_violation(item, restrictions):
    r = restrictions or {}
    if set(item["allergens"]) & set(r.get("exclude", [])):
        return "Dish conflicts with cart allergen exclusions"
    diet = r.get("diet")
    if diet in ("veg", "jain") and item["veg_type"] != "veg":
        return "Dish conflicts with cart diet"
    if diet == "jain" and not item["jain_friendly"]:
        return "Dish conflicts with Jain cart diet"
    if diet == "eggetarian" and item["veg_type"] == "nonveg":
        return "Dish conflicts with cart diet"
    if "max_eta" in r and item["eta_minutes"] > r["max_eta"]:
        return "Dish exceeds cart delivery deadline"
    if not r.get("min_spice", 1) <= item["spice_level"] <= r.get("max_spice", 5) or (
        "exact_spice" in r and item["spice_level"] != r["exact_spice"]
    ):
        return "Dish conflicts with cart spice preference"
    return None
