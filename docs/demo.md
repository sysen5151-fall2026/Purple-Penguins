# Recipe Roulette grader demonstration

## Offline demonstration

Complete the Windows setup in the [README](../README.md), then start the
application from the repository root in PowerShell:

```powershell
$env:RECIPE_GENERATION_MODE = "stub"
Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m app
```

1. Open [http://127.0.0.1:5000](http://127.0.0.1:5000).
2. Enter `pasta, eggs` in **Ingredients you already own**.
3. Enter `14850` for the **ZIP code** and select **Wegmans** for **Store**.
4. Enter `20` for **Budget** and leave **Dietary restrictions** blank.
5. Select **Spin for Recipes**.

The page displays two recipes, both within the $20 budget:

| Recipe | Ingredients and prices | Full recipe cost | Additional purchase cost |
| --- | --- | ---: | ---: |
| Pasta Carbonara | pasta $1.99 (owned), eggs $3.49 (owned), bacon $5.99 (buy) | $11.47 | $5.99 |
| Vegetable Stir-Fry | broccoli $2.49, bell peppers $1.99, onions $0.99, soy sauce $2.99 (all buy) | $8.46 | $8.46 |

Offline mode returns predetermined recipes and prices; it does not use the
selected store or ZIP code for pricing and does not tailor the recipes to the
entered ingredients or restrictions. Owned ingredients affect the additional
purchase cost. Results are not filtered by budget; the page marks whether the
additional cost is within budget. The login prerequisite is simulated.

Stop Flask with **Ctrl+C** in its PowerShell window.

## Optional live OpenAI demonstration

This separate procedure requires network connectivity, a valid OpenAI API key,
billing, and access to a model supporting the Responses API and structured
outputs. **API requests may incur costs**, including bounded recipe-generation
retries. Do not use this procedure if paid requests are not authorized.

1. Stop the offline server with **Ctrl+C**.
2. Follow the [README's live OpenAI configuration](../README.md#optional-openai-recipe-generation)
   and start the server. Enter the key at its hidden prompt; do not put it in
   source files, browser code, or a shared terminal.
3. Open or refresh [http://127.0.0.1:5000](http://127.0.0.1:5000), enter
   the same ingredients, ZIP, store, budget, and blank restrictions as above,
   and select **Spin for Recipes**.
4. Inspect the returned recipes, ownership, costs, and the OpenAI pricing
   disclosure. Results vary, so the offline result table is not an expected
   live response.
5. Stop the server with **Ctrl+C** and remove the key from the PowerShell
   environment as shown in the README.

The server sends the selected store and ZIP with ingredient names to OpenAI
for approximate pricing. These are **not verified retailer prices** or live
inventory, package, or checkout quotes. Dietary or allergen safety is not
guaranteed; verify ingredients yourself. Supported restrictions are checked
deterministically against generated ingredient names before pricing. This does
not inspect product labels or account for cross-contamination.
