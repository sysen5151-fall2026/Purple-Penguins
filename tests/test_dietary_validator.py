import pytest

from llm_api_interface.dietary_validator import (
    normalize_text,
    parse_restrictions,
    validate_recipes_against_restrictions,
)


def recipe(*ingredients):
    return [{"name": "Test Recipe", "ingredients": list(ingredients)}]


@pytest.mark.parametrize(
    ("restriction", "ingredients"),
    [
        ("vegetarian", ["pasta", "eggs", "bacon"]),
        ("VEGETARIAN", ["chicken broth", "rice"]),
        ("vegan", ["pasta", "eggs"]),
        ("vegan", ["oatmeal", "milk"]),
        ("gluten-free", ["wheat flour", "tomatoes"]),
        ("gluten free", ["soy sauce", "rice"]),
        ("peanut allergy", ["peanut butter", "bread"]),
        ("no peanuts", ["peanuts", "rice"]),
        ("no beef", ["beef stew"]),
    ],
)
def test_supported_restriction_conflicts_are_rejected(restriction, ingredients):
    with pytest.raises(ValueError):
        validate_recipes_against_restrictions(
            recipe(*ingredients),
            [restriction],
        )


@pytest.mark.parametrize(
    ("restriction", "ingredients"),
    [
        ("vegetarian", ["pasta", "spinach", "tomatoes"]),
        ("vegan", ["rice", "coconut milk", "curry"]),
        ("gluten-free", ["rice", "rice flour", "vegetables"]),
        ("peanut allergy", ["graham crackers", "eggs"]),
        ("no beef", ["tofu", "broccoli"]),
    ],
)
def test_compatible_recipes_are_accepted(restriction, ingredients):
    validate_recipes_against_restrictions(
        recipe(*ingredients),
        [restriction],
    )


@pytest.mark.parametrize(
    ("restriction", "ingredient"),
    [
        ("dairy-free", "cheese"),
        ("no eggs", "scrambled eggs"),
        ("no dairy", "milk"),
        ("nut-free", "almonds"),
        ("sesame allergy", "tahini"),
    ],
)
def test_common_alias_and_allergen_rules(restriction, ingredient):
    with pytest.raises(ValueError):
        validate_recipes_against_restrictions(
            recipe(ingredient),
            [restriction],
        )


def test_case_whitespace_and_compound_aliases_are_normalized():
    with pytest.raises(ValueError):
        validate_recipes_against_restrictions(
            recipe("  Chicken  Broth "),
            ["  VEGETARIAN  "],
        )
    assert normalize_text("Gluten---Free!") == "gluten free"


def test_false_positive_ham_in_graham_crackers_is_prevented():
    validate_recipes_against_restrictions(
        recipe("graham crackers"),
        ["vegetarian"],
    )


def test_multiple_restrictions_and_mixed_response_are_rejected():
    recipes = [
        {"name": "Safe", "ingredients": ["rice", "tofu"]},
        {"name": "Unsafe", "ingredients": ["milk", "rice"]},
    ]
    with pytest.raises(ValueError):
        validate_recipes_against_restrictions(
            recipes,
            ["vegan", "gluten-free"],
        )


@pytest.mark.parametrize(
    "restriction",
    ["keto", "kosher", "pescatarian", "low sodium"],
)
def test_unsupported_or_ambiguous_restrictions_fail_closed(restriction):
    parsed = parse_restrictions([restriction])
    assert parsed.unsupported
    with pytest.raises(ValueError):
        validate_recipes_against_restrictions(
            recipe("rice"),
            [restriction],
        )


def test_no_dietary_restrictions_preserves_recipe():
    validate_recipes_against_restrictions(
        recipe("pasta", "eggs", "bacon"),
        [],
    )
