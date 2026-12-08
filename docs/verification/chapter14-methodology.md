# Chapter 14 Verification Methodology

## Scope

This methodology implements the live, manually authorized verification
activities for VA.3 and VA.4. It exercises the actual Flask
`POST /api/v1/recipes` endpoint in OpenAI mode. It does not execute during
ordinary pytest discovery or GitHub CI.

## Normal operating conditions

- Sequential application requests; no concurrent user load.
- Active internet connection.
- A valid `OPENAI_API_KEY`.
- `RECIPE_GENERATION_MODE=openai`.
- A configured accessible OpenAI model or the application's default model.
- Python 3.12 in the repository virtual environment.
- The OpenAI timeout and retry configuration printed or observed by the run.
- No warm-up request is performed.
- The recipe-generation adapter uses its existing maximum of ten total
  attempts and zero SDK retries.
- The pricing adapter makes one provider call per attempt and does not retry.

The live script does not suppress warm-up status, failures, unusually slow
responses, or provider retries. It is intended to run as a plain local
process using the Flask test client.

## Representative workload

The 30 scenarios are stored at
`fixtures/chapter14/representative-requests.json`. They vary:

- available ingredients and ingredient count;
- monetary budgets;
- dietary restrictions;
- grocery-store selection;
- ZIP code.

Every fixture payload is valid under `contracts/api-v1.yaml`.

## VA.3 — End-to-End Performance Verification

The end-to-end timer begins immediately before submitting the request through
the Flask test client and ends after the complete HTTP response is received.

Measured boundaries include:

1. test-client request submission;
2. JSON parsing and API validation;
3. request preparation;
4. owned-ingredient context preparation;
5. live OpenAI recipe generation;
6. live OpenAI pricing estimation;
7. recipe cost calculation;
8. JSON response construction and receipt.

Browser rendering and browser/network interactions are excluded because this
activity uses the REST API directly.

Acceptance criteria:

- exactly 30 application-level trials;
- mean end-to-end response time at or below 10.0 seconds;
- usable completion at or above 99%.

Usability is structural, not semantic. An HTTP 200 is not sufficient. The
response must contain at least one contract-shaped recipe, with a nonblank
recipe name, nonempty ingredient array, finite nonnegative prices, boolean
ownership fields, finite nonnegative cost fields, and boolean budget status.

Structural usability does not establish dietary compliance or actual retailer
pricing accuracy.

The software baseline now includes deterministic dietary semantic containment.
A structurally valid HTTP 200 is usable only if the complete recipe response
also passes the supported dietary rules. Semantic rejection is an unsuccessful
trial and is never followed by a user-submission repeat or semantic retry.

## VA.4 — Request Processing Latency

VA.4 starts when the Flask route begins receiving the request. It ends when
the first outbound recipe-generation `responses.create()` call is dispatched
to OpenAI.

The boundary includes incoming request parsing, API validation, request
preparation, owned-ingredient context preparation, external request
construction, and initial submission.

It excludes:

- OpenAI inference time;
- waiting for the provider response;
- later retry delays;
- pricing estimation;
- cost calculation;
- browser rendering.

If transport instrumentation is incomplete or no provider dispatch occurs,
the trial's VA.4 timing remains explicitly missing.

## Live execution safeguards

Run only after separate team authorization:

```powershell
$env:RECIPE_GENERATION_MODE = "openai"
$env:OPENAI_API_KEY = "<set through Read-Host; never commit or print the key>"
$env:OPENAI_MODEL = "<configured accessible model>"
$env:OPENAI_TIMEOUT_SECONDS = "30"

.\.venv\Scripts\python.exe -m scripts.verify_chapter14 --live --runs 30 --max-requests 30
```

The script refuses to run unless:

- `--live` is present;
- `--runs 30` and `--max-requests 30` are present;
- `OPENAI_API_KEY` exists;
- `RECIPE_GENERATION_MODE=openai`;
- the operator types `I AUTHORIZE 30 PAID LIVE REQUESTS`.

The script submits no warm-up request, performs exactly 30 application-level
trials, and does not repeat a failed trial. Existing recipe-generation retries
remain in effect. A live run can therefore send more than 30 provider requests:
each trial may make a separate recipe request and one pricing request, and
recipe generation may retry.

## Evidence

The raw CSV is one row per application-level trial. The summary CSV reports
VA.3 and VA.4 statistics independently.

Missing timing measurements are never silently dropped. They are represented
as blank CSV values and excluded only from the numerical distribution,
which is then reported by timing-measurement count. A missing VA.3 or VA.4
measurement makes that latency result inconclusive for the 30-trial required
sample.

VA.3 reports:

- total submitted trials;
- successful usable trials;
- failed trials;
- successful usable trials ÷ 30 × 100;
- latency PASS/FAIL/INCONCLUSIVE;
- completion PASS/FAIL;
- overall PASS/FAIL/INCONCLUSIVE.

Thirty successes out of 30 satisfy the observed sample criterion but do not
independently demonstrate population-level reliability at 99% with statistical
confidence.
