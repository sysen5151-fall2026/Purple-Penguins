"""Deterministic validation of recipe ingredients against supported restrictions."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedRestrictions:
    vegetarian: bool = False
    vegan: bool = False
    gluten_free: bool = False
    allergen_exclusions: frozenset[str] = frozenset()
    ingredient_exclusions: frozenset[str] = frozenset()
    unsupported: tuple[str, ...] = ()


_WORD_PATTERN = re.compile(r"[a-z0-9]+")
_HARD_RESTRICTION_MARKERS = (
    "allergy",
    "allergen",
    "kosher",
    "halal",
    "pescatarian",
    "keto",
    "ketogenic",
    "paleo",
    "low carb",
    "low sodium",
    "sugar-free",
    "sugar free",
)

MEAT_WORDS = frozenset({
    "bacon", "beef", "bison", "chicken", "duck", "goat", "ham", "lamb",
    "pork", "rabbit", "turkey", "veal", "venison", "meat", "pepperoni",
    "prosciutto", "sausage", "salami", "anchovy", "anchovies",
})
ANIMAL_WORDS = frozenset({
    "fish", "shellfish", "shrimp", "crab", "lobster", "clam", "clams",
    "mussel", "mussels", "oyster", "oysters", "squid", "octopus",
    "gelatin", "tallow", "lard",
})
EGG_WORDS = frozenset({"egg", "eggs", "eggplant"})
DAIRY_WORDS = frozenset({
    "butter", "buttermilk", "cheese", "cream", "custard", "ghee",
    "milk", "milkpowder", "yogurt", "whey",
})
GLUTEN_WORDS = frozenset({
    "barley", "bulgur", "farro", "malt", "rye", "seitan", "spelt",
    "triticale", "wheat",
})
GLUTEN_COMPOUNDS = frozenset({
    "bread", "breadcrumbs", "couscous", "cracker", "crackers", "croissant",
    "pasta", "pizza", "soy sauce", "teriyaki sauce",
})
ALLERGEN_ALIASES = {
    "peanut": "peanuts",
    "peanuts": "peanuts",
    "nut": "tree nuts",
    "nuts": "tree nuts",
    "tree nut": "tree nuts",
    "tree nuts": "tree nuts",
    "almond": "tree nuts",
    "almonds": "tree nuts",
    "cashew": "tree nuts",
    "cashews": "tree nuts",
    "walnut": "tree nuts",
    "walnuts": "tree nuts",
    "pistachio": "tree nuts",
    "pistachios": "tree nuts",
    "dairy": "milk",
    "milk": "milk",
    "egg": "eggs",
    "eggs": "eggs",
    "wheat": "wheat",
    "soy": "soy",
    "fish": "fish",
    "shellfish": "shellfish",
    "sesame": "sesame",
}


def normalize_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    ascii_text = "".join(
        character for character in decomposed
        if not unicodedata.combining(character)
    )
    return " ".join(_WORD_PATTERN.findall(ascii_text))


def parse_restrictions(restrictions: list[str]) -> ParsedRestrictions:
    result = ParsedRestrictions()
    vegetarian = False
    vegan = False
    gluten_free = False
    allergen_exclusions: set[str] = set()
    ingredient_exclusions: set[str] = set()
    unsupported: list[str] = []

    for raw in restrictions:
        text = normalize_text(raw)
        words = set(text.split())

        if text in {"vegetarian", "lacto ovo vegetarian", "lacto vegetarian",
                    "ovo vegetarian"}:
            vegetarian = True
        elif text in {"vegan", "plant based", "plant based diet"}:
            vegan = True
            vegetarian = True
        elif text in {"gluten free", "glutenfree", "no gluten"}:
            gluten_free = True
        else:
            matched_allergen = False
            for alias, canonical in ALLERGEN_ALIASES.items():
                alias_text = normalize_text(alias)
                if (
                    text == f"no {alias_text}"
                    or text == f"{alias_text} allergy"
                    or text == f"{alias_text} allergen"
                    or text == f"{alias_text} free"
                    or text == f"allergy to {alias_text}"
                    or text == f"avoid {alias_text}"
                ):
                    allergen_exclusions.add(canonical)
                    matched_allergen = True

            if not matched_allergen:
                no_match = re.fullmatch(r"no (.+)", text)
                avoid_match = re.fullmatch(r"avoid (.+)", text)
                exclusion_match = no_match or avoid_match
                if exclusion_match:
                    ingredient_exclusions.add(
                        normalize_text(exclusion_match.group(1))
                    )
                elif any(marker in text for marker in _HARD_RESTRICTION_MARKERS):
                    unsupported.append(raw)

    return ParsedRestrictions(
        vegetarian=vegetarian,
        vegan=vegan,
        gluten_free=gluten_free,
        allergen_exclusions=frozenset(allergen_exclusions),
        ingredient_exclusions=frozenset(ingredient_exclusions),
        unsupported=tuple(dict.fromkeys(unsupported)),
    )


def _contains_phrase(normalized_ingredient: str, phrase: str) -> bool:
    padded_ingredient = f" {normalized_ingredient} "
    padded_phrase = f" {normalize_text(phrase)} "
    return padded_phrase in padded_ingredient


def _ingredient_conflicts(
    normalized_ingredient: str,
    forbidden_words: frozenset[str],
) -> bool:
    ingredient_words = set(normalized_ingredient.split())
    return bool(ingredient_words & forbidden_words)


def _gluten_conflict(normalized_ingredient: str) -> bool:
    words = set(normalized_ingredient.split())
    if words & GLUTEN_WORDS:
        return True

    plant_flour = (
        "rice flour" in normalized_ingredient
        or "corn flour" in normalized_ingredient
        or "chickpea flour" in normalized_ingredient
        or "almond flour" in normalized_ingredient
        or "gluten free flour" in normalized_ingredient
    )
    if plant_flour:
        return False
    if " flour " in f" {normalized_ingredient} ":
        return True

    for compound in GLUTEN_COMPOUNDS:
        if _contains_phrase(normalized_ingredient, compound):
            if "gluten free" in normalized_ingredient:
                return False
            return True
    return False


def _allergen_conflict(
    ingredient: str,
    allergen_exclusions: frozenset[str],
) -> bool:
    normalized = normalize_text(ingredient)
    words = set(normalized.split())

    if "peanuts" in allergen_exclusions:
        if words & {"peanut", "peanuts"} or "peanut butter" in normalized:
            return True
    if "tree nuts" in allergen_exclusions:
        if words & {"almond", "almonds", "cashew", "cashews", "walnut",
                    "walnuts", "pistachio", "pistachios"}:
            return True
    if "milk" in allergen_exclusions:
        milk_words = words & DAIRY_WORDS
        plant_milk = any(
            phrase in normalized
            for phrase in ("almond milk", "coconut milk", "oat milk", "soy milk")
        )
        if milk_words and not plant_milk:
            return True
    if "eggs" in allergen_exclusions:
        if _ingredient_conflicts(normalized, frozenset({"egg", "eggs"})):
            return True
    if "wheat" in allergen_exclusions and ("wheat" in words):
        return True
    if "soy" in allergen_exclusions:
        if words & {"soy", "tofu", "tempeh", "edamame"}:
            return True
    if "fish" in allergen_exclusions:
        if words & {"fish", "anchovy", "anchovies", "cod", "salmon",
                    "tuna", "tilapia"}:
            return True
    if "shellfish" in allergen_exclusions:
        if words & {"shellfish", "shrimp", "crab", "lobster", "clam",
                    "clams", "mussel", "mussels", "oyster", "oysters",
                    "squid", "octopus"}:
            return True
    if "sesame" in allergen_exclusions:
        if words & {"sesame", "tahini"}:
            return True
    return False


def validate_recipes_against_restrictions(
    recipes: list[dict],
    restrictions: list[str],
) -> None:
    """Raise a fail-closed ValueError with a stable conflict reason."""
    parsed = parse_restrictions(restrictions)
    if parsed.unsupported:
        raise ValueError(
            "unsupported_or_ambiguous_restrictions: "
            + ", ".join(parsed.unsupported)
        )

    for recipe in recipes:
        recipe_ingredients = recipe.get("ingredients", [])
        if not isinstance(recipe_ingredients, list):
            raise ValueError("unverifiable_recipe_ingredients")

        for raw_ingredient in recipe_ingredients:
            if not isinstance(raw_ingredient, str) or not raw_ingredient.strip():
                raise ValueError("unverifiable_recipe_ingredients")
            ingredient = normalize_text(raw_ingredient)

            if parsed.vegetarian:
                if _ingredient_conflicts(
                    ingredient,
                    MEAT_WORDS | ANIMAL_WORDS,
                ):
                    raise ValueError(
                        f"vegetarian_conflict: {raw_ingredient}"
                    )

            if parsed.vegan:
                plant_milk = any(
                    phrase in ingredient
                    for phrase in (
                        "almond milk",
                        "coconut milk",
                        "oat milk",
                        "soy milk",
                    )
                )
                if _ingredient_conflicts(
                    ingredient,
                    EGG_WORDS | DAIRY_WORDS,
                ) and not (
                    "eggplant" in ingredient
                    or "plant based" in ingredient
                    or plant_milk
                ):
                    raise ValueError(f"vegan_conflict: {raw_ingredient}")
                if "honey" in ingredient.split():
                    raise ValueError(f"vegan_conflict: {raw_ingredient}")

            if parsed.gluten_free and _gluten_conflict(ingredient):
                raise ValueError(
                    f"gluten_free_conflict: {raw_ingredient}"
                )

            if _allergen_conflict(
                raw_ingredient,
                parsed.allergen_exclusions,
            ):
                raise ValueError(
                    f"allergen_conflict: {raw_ingredient}"
                )

            for exclusion in parsed.ingredient_exclusions:
                if _contains_phrase(ingredient, exclusion):
                    raise ValueError(
                        f"ingredient_exclusion_conflict: {raw_ingredient}"
                    )
