# README for SYSEN5151 Semester Project

## Project Name - Recipe Roulette
### Team Members - Zachary Adornato, Jacob Brown, Ethan Gates, Stephen Gyurits

## Operational Concept
Meal planning is a time-consuming laborious process that everyone deals with. Dietary constraints and budget can complicate recipe selection and make the process even more difficult. The Recipe Roulette app is a system that generates relevant recipes while keeping budget, dietary restrictions, budget, and preferences in mind. 

Individuals that struggle with the previously mentioned constraints are the primary audience to experience meal planning issues. Existing meal planning leads to a non-nutritional diet, improper budgeting, and meals that take longer to shop for than they do to cook. There is a clear difficulty in balancing: cost, dietary restrictions, and preferences while maintaining a nutritional and healthy diet.

<p align="center">
<img src="OPSCON_img.png" alt="Diagram" width="500">
</p>

## Windows setup and offline demonstration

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

### Optional OpenAI recipe generation

Live mode requires network access, an OpenAI project with billing enabled, a
valid API key, and access to a compatible model. It can incur API charges.
Stop the stub server first. In the server's PowerShell session, enter the key
at the hidden prompt (do not paste it into a file or a shared terminal):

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
application. After stopping the server, remove the key from the session:

```powershell
Remove-Item Env:OPENAI_API_KEY -ErrorAction SilentlyContinue
$env:RECIPE_GENERATION_MODE = "stub"
```

Live mode makes a recipe-generation request and a separate price-estimation
request when store and ZIP are provided; generation retries are bounded. The
application does not enforce a cumulative spend limit or cache recommendations.
Ingredients, budget, and dietary restrictions are sent to OpenAI for recipes;
generated ingredient names, selected store, and ZIP are sent for pricing.
Estimates are not verified retailer prices, inventory, package sizes, or
checkout fees. Recipe generation is not guaranteed to enforce dietary
restrictions; verify ingredients and allergens yourself. Login is simulated
and does not authenticate users.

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
limitations. The current XML export contains no S.3 pricing sequence; do not
treat the experimental LLM run as an implemented or simulated S.3 scenario.