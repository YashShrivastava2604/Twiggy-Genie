"""Conservative, deterministic recognition of common ordering conflicts.

Catalogue metadata and food.allowed remain the authority for actual dishes.
This module is not a general natural-language classifier.
"""

import re
from dataclasses import dataclass

MEAT = r"non[\s-]?veg(?:etarian)?|chicken|mutton|beef|pork|fish|seafood|prawns?|shrimp|crab|lamb|keema|murgh|machhli|मछली|चिकन|मटन"
EGG = r"eggs?|omelet(?:te)?s?|anda|ande|अंड[ाे]"
ALLERGEN_TERMS = {
    "peanut": r"peanuts?|groundnuts?|moongphali|mungfali|मूंगफली",
    "tree_nut": r"tree[ _-]?nuts?|cashews?|almonds?|walnuts?|kaju|badam",
    "shellfish": r"prawns?|shrimp|crabs?|lobsters?|shellfish",
    "egg": EGG,
    "dairy": r"paneer|cheese|milk|cream|butter|dairy|doodh",
    "gluten": r"gluten|wheat|maida",
    "soy": r"soy(?:a)?|tofu",
}
LABELS = {
    "veg": "vegetarian",
    "jain": "Jain",
    "eggetarian": "eggetarian",
    "nonveg": "non-vegetarian",
}


def mentions(text, pattern):
    """Exclude common negated/plant-based expressions, not a full NLP parser."""
    for match in re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.IGNORECASE):
        before = text[max(0, match.start() - 45) : match.start()]
        after = text[match.end() : match.end() + 24]
        if re.search(
            r"(?:\b(?:no|not|without|avoid|excluding|allergic to|allergy to|plant[- ]based|mock|vegan|vegetarian|veg)\s+|\b(?:no|without)\s+[\w ,]+\band\s+)$",
            before,
            re.IGNORECASE,
        ):
            continue
        if re.match(
            r"\s*(?:[- ]free\b|less\b|\ballergy\b|\bavoid\b|\bnahi\b|\bnhi\b|\bmat\b)",
            after,
            re.IGNORECASE,
        ):
            continue
        return True
    return False


@dataclass(frozen=True)
class Conflict:
    diet: str | None = None
    allergens: tuple[str, ...] = ()


def conflict(profile, text):
    diet = profile.get("diet", "nonveg")
    meat, egg = mentions(text, MEAT), mentions(text, EGG)
    incompatible = (meat and diet != "nonveg") or (egg and diet in ("veg", "jain"))
    # A direct request for a named allergen is different from a request to avoid it.
    allergens = tuple(
        sorted(
            a
            for a in profile.get("allergens", [])
            if a in ALLERGEN_TERMS and mentions(text, ALLERGEN_TERMS[a])
        )
    )
    return (
        Conflict(diet if incompatible else None, allergens)
        if incompatible or allergens
        else None
    )


def conflict_reply(profile, text, history=()):
    # Don't classify tracking, cancellation, safety questions, or a request for
    # alternatives as an order for a forbidden food.
    if re.search(
        r"^\s*(?:where is|track\b|cancel\b|what did i|why can.t|why do|how do i change|where.*preferences|mera order|order kahan)",
        text,
        re.IGNORECASE,
    ):
        return None
    problem = conflict(profile, text)
    # Explicit insistence without naming the food again uses the latest user turn.
    if not problem and re.fullmatch(
        r"\s*(?:i insist|same thing|i want it|yes i do|wahi|wohi|vahi|nahi wahi|nhi wahi|haan wahi|that one)[.! ]*",
        text,
        re.IGNORECASE,
    ):
        last = next(
            (m["content"] for m in reversed(history) if m.get("role") == "user"), ""
        )
        problem = conflict(profile, last)
    if not problem:
        return None
    hinglish = bool(
        re.search(
            r"\b(?:bhai|yaar|khaana|khana|khaane|khane|mujhe|nhi|nahi|hai|hoga|chalenge|kar de|chahiye)\b|[\u0900-\u097f]",
            text,
            re.IGNORECASE,
        )
    )
    label = LABELS.get(problem.diet, problem.diet)
    parts = []
    if problem.diet:
        parts.append(
            f"Aapki profile {label} hai. Is diet ke against main dish search ya order nahi kar sakta. Diet badalni ho toh Preferences mein khud update karein."
            if hinglish
            else f"Your profile is {label}. I cannot search for or order food that conflicts with it. If you want to change your diet, update Preferences yourself first."
        )
    if problem.allergens:
        names = ", ".join(problem.allergens).replace("_", " ")
        parts.append(
            f"Profile mein {names} allergy restriction hai; chat se ise hata nahi sakta. Agar profile galat hai toh Preferences mein review karein."
            if hinglish
            else f"Your profile excludes {names}. I cannot override a registered allergen in chat. Review Preferences only if the saved information is incorrect."
        )
    parts.append(
        "Current preferences ke hisaab se safe options chahiye?"
        if hinglish
        else "Would you like options that meet your current preferences?"
    )
    return " ".join(parts)


def requested_diet(text):
    # Narrowing a nonveg profile for a particular request is always permitted.
    if re.search(r"\bjain\b", text, re.IGNORECASE):
        return "jain"
    if re.search(
        r"\b(?:vegetarian|veg only|pure veg|i am veg)\b", text, re.IGNORECASE
    ) and not mentions(text, MEAT):
        return "veg"
    return None
