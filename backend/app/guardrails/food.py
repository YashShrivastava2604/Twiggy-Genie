from fastapi import HTTPException


def allowed(user, dish, exclude=()):
    diet = user.diet
    return not (set(user.allergens) | set(exclude)) & set(dish.allergens) and (
        diet == "nonveg"
        or diet == "eggetarian"
        and dish.veg_type in ("veg", "egg")
        or diet == "veg"
        and dish.veg_type == "veg"
        or diet == "jain"
        and dish.veg_type == "veg"
        and dish.jain_friendly
    )


def require_allowed(user, dish):
    if not allowed(user, dish):
        raise HTTPException(409, "Dish conflicts with dietary or allergen restrictions")
