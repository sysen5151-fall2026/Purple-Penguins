# ADR 0002 - Deterministic Dietary Containment

- Date: 2026-12-07
- Status: proposed

## Context

Chapter 13 interface verification identified that the OpenAI adapter's
structural JSON validation accepted Pasta Carbonara with bacon for a
vegetarian request. The existing test propagated the vegetarian preference but
did not independently establish that the returned ingredients were compatible.

## Decision

Add an application-side deterministic semantic validator between structural
provider parsing and recipe pricing.

The validator supports:

- vegetarian
- vegan
- gluten-free
- explicit ingredient exclusions
- peanuts, tree nuts, milk/dairy, eggs, wheat, soy, fish, shellfish, and sesame

Restriction vocabulary is normalized for case, whitespace, punctuation, and
documented aliases. Ingredient matching uses normalized words and phrases to
avoid false positives such as matching "ham" inside "graham."

Any identifiable conflict rejects the whole recipe response. Unsupported or
ambiguous hard restrictions fail closed. Unsupported request restrictions are
returned as HTTP 400 field errors; incompatible provider or stub output is
returned as HTTP 502 through `RecipeGenerationServiceError`.

Semantic rejection does not trigger an additional recipe-generation attempt.
Existing transient-provider retries remain unchanged.

## Consequences

- Rejected recipes never enter ownership, pricing, cost, or browser-rendering
  workflows.
- Stub mode preserves its fixed recipes for unrestricted requests and applies
  the same deterministic guardrail for restricted requests.
- The successful API response schema is unchanged.
- No additional LLM call is used for validation.

## Limitations

The guardrail considers only recipe ingredient-name text and an explicit
bounded rule set. It cannot establish medical or allergen safety, inspect
complete product labels, identify every hidden ingredient, or account for
cross-contamination or preparation methods. Users must independently verify
ingredients and allergens.

## Proposed Model Mapping

This implementation does not add or claim an Innoslate entity ID. It proposes
an application-side semantic-validation function between provider response
validation and recipe pricing, with:

- Inputs: structurally valid recipe list and normalized dietary restrictions.
- Output: accepted whole recipe list or controlled rejection.
- Allocation: C.2/C.3 application boundary associated with existing
  F.2.4.4, C.2.4.4, F.3.2, C.3.2, and F.2.7 workflows.

Existing TR-009 and TR-020 remain relevant. These repository changes do not
modify or claim implementation of the Innoslate model.
