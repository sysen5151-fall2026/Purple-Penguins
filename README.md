# README for SYSEN5151 Semester Project

## Project Name - Recipe Roulette
### Team Members - Zachary Adornato, Jacob Brown, Ethan Gates, Stephen Gyurits

## Operational Concept
Meal planning is a time-consuming laborious process that everyone deals with. Dietary constraints and budget can complicate recipe selection and make the process even more difficult. The Recipe Roulette app is a system that generates relevant recipes while keeping budget, dietary restrictions, budget, and preferences in mind. 

Individuals that struggle with the previously mentioned constraints are the primary audience to experience meal planning issues. Existing meal planning leads to a non-nutritional diet, improper budgeting, and meals that take longer to shop for than they do to cook. There is a clear difficulty in balancing: cost, dietary restrictions, and preferences while maintaining a nutritional and healthy diet.

<p align="center">
<img src="OPSCON_img.png" alt="Diagram" width="500">
</p>

## Windows setup

Prerequisites: Git, Python 3.12 available as `py -3.12`, and internet access
to clone the repository and install packages. Port 5000 must be available.
The final submission branch is `master`. In PowerShell, clone it and create a
virtual environment:

```powershell
git clone --branch master --single-branch https://github.com/sysen5151-fall2026/Purple-Penguins.git
Set-Location .\Purple-Penguins
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

The installation uses pinned direct dependencies in `requirements.txt` and
the Python 3.12 dependency constraints in `requirements-lock.txt`. The commands
below use the virtual environment directly; PowerShell activation is not needed.

## Primary use case demonstration — AI-generated recipes and pricing

The main Recipe Roulette demonstration uses OpenAI to generate recipes from
user preferences and estimate ingredient prices using the selected store and
ZIP code. Complete the Windows setup above before proceeding.

***Note for Grader:*** Open AI key is available in comments section of submission due to security concerns over having it in the repository.
If this key is not present, please default to the Offline Demonstration (fallback) section of this Readme.md

<a id="optional-openai-recipe-generation"></a>

### 1. Configure OpenAI and start the application

Live mode requires network access, an OpenAI project with billing enabled, a
valid API key, and access to a compatible model. **API requests may incur
charges.** Proceed only if paid requests are authorized. If another instance
of Flask is running, stop it with **Ctrl+C** first. In PowerShell, from the
repository root, enter the key at the hidden prompt (do not paste it into a
file or a shared terminal):

```powershell
$env:RECIPE_GENERATION_MODE = "openai"
$key = Read-Host "OpenAI API key" -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", $key).Password
Remove-Variable key
$env:OPENAI_MODEL = "gpt-6-luna"
.\.venv\Scripts\python.exe -m app
```

Choose an accessible model that supports the Responses API and structured
outputs if the example model is unavailable to your account. The optional
`OPENAI_TIMEOUT_SECONDS` defaults to 30 and must be greater than 0 and at
most 120. Keep the key in the server process environment; never commit it or
put it in browser code. `.env` files are ignored and are not loaded by the
application.

### 2. Run through the primary use case

1. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser.
2. Enter `pasta, eggs` in **Ingredients you already own**.
3. Enter `14850` in **ZIP code** and select **Wegmans** for **Store**.
4. Enter `20` in **Budget** and leave **Dietary restrictions** blank for this
   example, or enter a dietary preference to demonstrate that input.
5. Select **Spin for Recipes** to request AI-generated recipes and ingredient
   price estimates.
6. Review the generated recipe names and ingredients, estimated prices,
   already-owned ingredients, full recipe costs, additional purchase costs,
   and budget status. Inspect the AI pricing disclosure on the page.

### 3. Expected results and demonstration limitations

The application displays generated recipe recommendations and estimated
ingredient prices. Already-owned ingredient matches reduce the additional
purchase cost, which is compared with the submitted budget. Results are not
filtered by budget. Because OpenAI responses are nondeterministic, recipe
names, ingredients, prices, and budget outcomes may vary between runs.

Live mode makes a recipe-generation request and a separate price-estimation
request when store and ZIP are provided; generation retries are bounded. The
application does not enforce a cumulative spend limit or cache recommendations.
Ingredients, budget, and dietary restrictions are sent to OpenAI for recipes;
generated ingredient names, selected store, and ZIP are sent for pricing.
Estimates are not verified retailer prices, inventory, package sizes, or
checkout fees. Recipe generation is not guaranteed to enforce dietary
restrictions; verify ingredients and allergens yourself. Login is simulated
and does not authenticate users.

### 4. Stop the application

Stop Flask with **Ctrl+C** in the PowerShell window. Remove the API key from
the session and reset the generation mode:

```powershell
Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
$env:RECIPE_GENERATION_MODE = "stub"
```

## Offline demonstration (fallback)

Use this alternative when an OpenAI API key, network access, or authorization
for paid requests is unavailable. It demonstrates the same browser workflow
using deterministic recipes and prices rather than AI-generated results.

From the repository root, explicitly select the offline stub and start Flask:

```powershell
$env:RECIPE_GENERATION_MODE = "stub"
Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m app
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser. Follow
the [grader demonstration](docs/demo.md) for example inputs and expected
results. Stop the application with **Ctrl+C** in the PowerShell window.

Stub mode uses predetermined recipes and prices and does not use the selected
store or ZIP. The initial package installation requires internet access, but
the stub application does not require OpenAI credentials or an OpenAI request.

## Run automated tests

From the repository root, in a PowerShell window:

```powershell
$env:RECIPE_GENERATION_MODE = "stub"
Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m pytest
```

Tests use stub or mocked provider responses and do not require paid API requests.

## Run the Console Walking Skeleton

The original interactive console workflow remains available explicitly:

```powershell
.\.venv\Scripts\python.exe -m app --cli
```

## Chapter 10.4 Pricing Benchmarks

The local benchmark measures the existing in-memory ingredient-price lookup
and Python processing using the same fixed ingredient names as the isolated
LLM pricing experiment. It does not execute recipe generation, browser input,
web scraping, or a database query.

Run 30 local measurements:

```powershell
.\.venv\Scripts\python.exe -m scripts.benchmark_pricing --mode local --runs 30 --max-requests 30
```

The app's OpenAI mode can request unverified, store/ZIP-contextualized price
estimates; these are not live retailer prices. The separate Chapter 10.4
benchmark measures the estimator independently. Benchmark live requests
require `--mode llm --live`, an explicit per-invocation cap, and
typing the confirmation phrase. The SDK retry count is zero, so a 30-run
benchmark sends at most 30 API requests. Each request may incur charges.

After separately reviewing and approving the live experiment, configure
`OPENAI_API_KEY` and, optionally, `OPENAI_MODEL` in the process environment,
then run:

```powershell
.\.venv\Scripts\python.exe -m scripts.benchmark_pricing --mode llm --live --runs 30 --max-requests 30 --output results/chapter10-4/llm-pricing-30.csv
```

The benchmark refuses to overwrite a result CSV. Its output path is printed
after each run; local and live timings use nanoseconds and include per-stage
status and retry counts. Summarize and compare one or more result files with
the team-provided Innoslate simulation reference:

```powershell
$localCsv = Get-ChildItem results\chapter10-4\local-*.csv |
  Sort-Object LastWriteTime |
  Select-Object -Last 1 -ExpandProperty FullName
.\.venv\Scripts\python.exe -m scripts.analyze_pricing_benchmark --input $localCsv
```

See [the Chapter 10.4 methodology](docs/performance/chapter10-4-methodology.md)
for modeled action traceability, CSV columns, simulation values, and comparison
limitations. The benchmark mapping was documented against the earlier XML export, which
contained no S.3 pricing sequence. Do not treat the isolated experimental LLM
benchmark as verification of the implemented end-to-end pricing workflow.

## Chapter 14 Live Verification

The Chapter 14 verification runs are manually invoked and are not included in
ordinary pytest or GitHub CI. They exercise 30 valid requests against the live
Flask `/api/v1/recipes` endpoint in OpenAI mode.

See [the Chapter 14 methodology](docs/verification/chapter14-methodology.md)
and [the results template](docs/verification/chapter14-results-template.md).
The representative fixture is
`fixtures/chapter14/representative-requests.json`.

Only after separate authorization, set the server environment in PowerShell:

```powershell
$env:RECIPE_GENERATION_MODE = "openai"
$key = Read-Host "OpenAI API key" -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new("", $key).Password
Remove-Variable key
$env:OPENAI_MODEL = "<configured accessible model>"
$env:OPENAI_TIMEOUT_SECONDS = "30"
```

Do not print or persist the key. Run exactly 30 live application submissions:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_chapter14 --live --runs 30 --max-requests 30
```

The script requires the exact confirmation:

```text
I AUTHORIZE 30 PAID LIVE REQUESTS
```

It refuses to run in stub mode, refuses missing credentials, refuses a run
count other than 30, refuses output overwrite, and does not repeat failed
trials. Recipe generation and AI pricing are separate provider calls, and
recipe generation may retry, so provider attempt count can exceed 30.

Output locations default to `results/chapter14/`:

- raw trial CSV: `live-raw-<UTC timestamp>.csv`;
- summary CSV: `live-summary-<UTC timestamp>.csv`.

An explicit `--output` path controls the raw CSV location and creates a
matching `-summary.csv` file. The script returns nonzero for setup or
confirmation cancellation, but the CSV summary states observed verification
PASS, FAIL, or INCONCLUSIVE results.

### Dietary semantic containment

Recipe Roulette applies deterministic, application-side validation after
provider response structure is accepted and before pricing. It supports
vegetarian, vegan, gluten-free, explicit `no`/`avoid` ingredient exclusions,
and the documented peanut, tree-nut, milk/dairy, egg, wheat, soy, fish,
shellfish, and sesame rules.

A supported conflict rejects the whole response through the established HTTP
502 `backend_failure` contract. Unsupported or ambiguous hard restrictions
are rejected from the request through HTTP 400. Semantic rejection does not
retry and never enters the pricing workflow.

This guardrail evaluates only ingredient names and supported rules. It does
not verify product labels, medical safety, hidden ingredients, or
cross-contamination. Verify ingredients and allergens independently.
