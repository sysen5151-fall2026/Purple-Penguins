"""Manually invoke the live Chapter 14 verification activities."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter_ns
from typing import Iterable

import app
from llm_api_interface.openai_adapter import DEFAULT_MODEL
from pricing_timing import (
    Chapter14Measurement,
    activate_chapter14_measurement,
)
from recipe_service import format_and_validate_api_request


ROOT_DIR = Path(__file__).resolve().parents[1]
FIXTURE_PATH = (
    ROOT_DIR / "fixtures" / "chapter14" / "representative-requests.json"
)
RESULTS_DIR = ROOT_DIR / "results" / "chapter14"
TRIAL_COUNT = 30
CONFIRMATION_PHRASE = "I AUTHORIZE 30 PAID LIVE REQUESTS"

RAW_FIELDS = [
    "trial_id",
    "scenario_id",
    "timestamp",
    "configured_openai_model",
    "end_to_end_response_time_s",
    "request_processing_latency_s",
    "http_response_status",
    "usable_response_status",
    "recipe_count",
    "recipe_generation_attempt_count",
    "pricing_request_attempt_count",
    "error_classification",
    "error_description",
    "verification_notes",
]

SUMMARY_FIELDS = [
    "activity",
    "total_attempted_trials",
    "successful_trials",
    "failed_trials",
    "timing_measurement_count",
    "mean_s",
    "median_s",
    "minimum_s",
    "maximum_s",
    "sample_standard_deviation_s",
    "applicable_threshold",
    "observed_completion_rate_percent",
    "latency_result",
    "completion_result",
    "overall_result",
]


def calculate_stats(values: Iterable[float]) -> dict[str, object]:
    available = [value for value in values if math.isfinite(value)]
    if not available:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "minimum": None,
            "maximum": None,
            "sample_standard_deviation": None,
        }
    return {
        "count": len(available),
        "mean": statistics.mean(available),
        "median": statistics.median(available),
        "minimum": min(available),
        "maximum": max(available),
        "sample_standard_deviation": (
            statistics.stdev(available) if len(available) > 1 else None
        ),
    }


def calculate_completion_rate(successful: int, submitted: int) -> float:
    if submitted == 0:
        return 0.0
    return successful / submitted * 100.0


def evaluate_mean(values: Iterable[float], threshold: float) -> str:
    available = [value for value in values if math.isfinite(value)]
    if not available:
        return "INCONCLUSIVE"
    mean = statistics.mean(available)
    return "PASS" if mean <= threshold else "FAIL"


def is_usable_recipe_response(status: int | None, body: object) -> bool:
    if status != 200 or not isinstance(body, dict):
        return False
    recipes = body.get("recipes")
    if not isinstance(recipes, list) or not recipes:
        return False

    for recipe in recipes:
        if not isinstance(recipe, dict):
            return False
        if set(recipe) != {
            "name",
            "ingredients",
            "estimated_total_cost",
            "additional_purchase_cost",
            "within_budget",
        }:
            return False
        if not isinstance(recipe["name"], str) or not recipe["name"].strip():
            return False

        ingredients = recipe["ingredients"]
        if not isinstance(ingredients, list) or not ingredients:
            return False
        for ingredient in ingredients:
            if not isinstance(ingredient, dict):
                return False
            if set(ingredient) != {"name", "estimated_price", "owned"}:
                return False
            if (
                not isinstance(ingredient["name"], str)
                or not ingredient["name"].strip()
                or isinstance(ingredient["estimated_price"], bool)
                or not isinstance(ingredient["estimated_price"], (int, float))
                or not math.isfinite(float(ingredient["estimated_price"]))
                or float(ingredient["estimated_price"]) < 0
                or not isinstance(ingredient["owned"], bool)
            ):
                return False

        for field in ("estimated_total_cost", "additional_purchase_cost"):
            value = recipe[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or float(value) < 0
            ):
                return False
        if not isinstance(recipe["within_budget"], bool):
            return False
    return True


def load_scenarios(path: Path = FIXTURE_PATH) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8") as file:
        document = json.load(file)
    scenarios = document.get("scenarios")
    if not isinstance(scenarios, list) or len(scenarios) != TRIAL_COUNT:
        raise ValueError(
            f"Fixture must contain exactly {TRIAL_COUNT} scenarios."
        )

    seen: set[str] = set()
    for scenario in scenarios:
        if not isinstance(scenario, dict):
            raise ValueError("Every fixture scenario must be a JSON object.")
        scenario_id = scenario.get("scenario_id")
        if not isinstance(scenario_id, str) or not scenario_id:
            raise ValueError("Every fixture scenario requires a scenario_id.")
        if scenario_id in seen:
            raise ValueError(f"Duplicate fixture scenario_id: {scenario_id}")
        seen.add(scenario_id)
        payload = {
            key: scenario[key]
            for key in (
                "ingredients",
                "budget",
                "dietary_restrictions",
                "store",
                "zip_code",
            )
        }
        format_and_validate_api_request(payload)
    return scenarios


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run 30 live Chapter 14 verification trials."
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Required explicit opt-in for paid OpenAI requests.",
    )
    parser.add_argument("--runs", type=int, default=TRIAL_COUNT)
    parser.add_argument("--max-requests", type=int, default=TRIAL_COUNT)
    parser.add_argument(
        "--fixture",
        type=Path,
        default=FIXTURE_PATH,
        help="Representative request fixture.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Raw CSV output path.",
    )
    args = parser.parse_args(argv)

    if not args.live:
        parser.error("Chapter 14 live verification requires --live.")
    if args.runs != TRIAL_COUNT:
        parser.error("--runs must be exactly 30.")
    if args.max_requests != TRIAL_COUNT:
        parser.error("--max-requests must be exactly 30.")
    return args


def _confirm_live_run() -> bool:
    print(
        "Live mode sends 30 application-level requests. "
        "Recipe generation and pricing are separate provider calls; "
        "recipe retries can create more than 30 provider attempts."
    )
    print("Provider charges may apply.")
    return (
        input(f"Type '{CONFIRMATION_PHRASE}' to continue: ").strip()
        == CONFIRMATION_PHRASE
    )


def _safe_error_description(error: object) -> str:
    public_message = getattr(error, "public_message", "")
    if isinstance(public_message, str) and public_message:
        return public_message
    return type(error).__name__


def _write_raw_csv(
    path: Path,
    rows: list[dict[str, object]],
) -> None:
    with path.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=RAW_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _summary_row(
    activity: str,
    rows: list[dict[str, object]],
    timing_field: str,
    threshold: float,
) -> dict[str, object]:
    timings = [
        float(row[timing_field])
        for row in rows
        if row[timing_field] != ""
    ]
    stats = calculate_stats(timings)
    if activity == "VA.3":
        successful = sum(
            1 for row in rows if row["usable_response_status"] == "yes"
        )
        failed = len(rows) - successful
        completion = calculate_completion_rate(successful, len(rows))
        completion_result = "PASS" if completion >= 99.0 else "FAIL"
        latency_result = evaluate_mean(timings, threshold)
        if stats["count"] != len(rows):
            latency_result = "INCONCLUSIVE"
        overall = (
            "PASS"
            if latency_result == "PASS" and completion_result == "PASS"
            else (
                "INCONCLUSIVE"
                if latency_result == "INCONCLUSIVE"
                else "FAIL"
            )
        )
        threshold_text = "<= 10.0 seconds and >= 99% usable completion"
    else:
        successful = sum(
            1 for row in rows if row[timing_field] != ""
        )
        failed = len(rows) - successful
        completion = ""
        completion_result = ""
        latency_result = evaluate_mean(timings, threshold)
        if stats["count"] != len(rows):
            latency_result = "INCONCLUSIVE"
        overall = latency_result
        threshold_text = "<= 1.0 second"

    return {
        "activity": activity,
        "total_attempted_trials": len(rows),
        "successful_trials": successful,
        "failed_trials": failed,
        "timing_measurement_count": stats["count"],
        "mean_s": stats["mean"],
        "median_s": stats["median"],
        "minimum_s": stats["minimum"],
        "maximum_s": stats["maximum"],
        "sample_standard_deviation_s": (
            stats["sample_standard_deviation"]
        ),
        "applicable_threshold": threshold_text,
        "observed_completion_rate_percent": completion,
        "latency_result": latency_result,
        "completion_result": completion_result,
        "overall_result": overall,
    }


def _write_summary_csv(
    path: Path,
    rows: list[dict[str, object]],
) -> dict[str, object]:
    summary = [
        _summary_row("VA.3", rows, "end_to_end_response_time_s", 10.0),
        _summary_row(
            "VA.4",
            rows,
            "request_processing_latency_s",
            1.0,
        ),
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SUMMARY_FIELDS)
        writer.writeheader()
        writer.writerows(summary)
    return {
        "va3": summary[0],
        "va4": summary[1],
    }


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        print(
            "Live verification requires OPENAI_API_KEY.",
            file=sys.stderr,
        )
        return 2
    if os.getenv("RECIPE_GENERATION_MODE", "").strip().casefold() != "openai":
        print(
            "Set RECIPE_GENERATION_MODE=openai before live verification.",
            file=sys.stderr,
        )
        return 2
    if not _confirm_live_run():
        print("Live Chapter 14 verification cancelled; no request was sent.")
        return 2

    try:
        scenarios = load_scenarios(args.fixture.resolve())
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(
            f"Invalid verification fixture: {type(error).__name__}",
            file=sys.stderr,
        )
        return 2

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_path = (
        args.output
        or RESULTS_DIR / f"live-raw-{timestamp}.csv"
    ).resolve()
    summary_stem = raw_path.stem.replace("raw", "summary")
    if summary_stem == raw_path.stem:
        summary_stem = f"{raw_path.stem}-summary"
    summary_path = raw_path.with_name(summary_stem + ".csv")
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        raw_file = raw_path.open("x", newline="", encoding="utf-8")
    except FileExistsError:
        print(
            f"Refusing to overwrite existing output: {raw_path}",
            file=sys.stderr,
        )
        return 2
    raw_file.close()

    model = os.getenv("OPENAI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    flask_app = app.create_app({"TESTING": True})
    client = flask_app.test_client()
    rows: list[dict[str, object]] = []

    with raw_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=RAW_FIELDS)
        writer.writeheader()

        for trial_number, scenario in enumerate(scenarios, start=1):
            payload = {
                key: scenario[key]
                for key in (
                    "ingredients",
                    "budget",
                    "dietary_restrictions",
                    "store",
                    "zip_code",
                )
            }
            measurement = Chapter14Measurement()
            started_ns = perf_counter_ns()
            status: int | None = None
            body: object = None
            error_classification = ""
            error_description = ""
            unusable_notes = ""

            try:
                with activate_chapter14_measurement(measurement):
                    response = client.post("/api/v1/recipes", json=payload)
                status = response.status_code
                body = response.get_json(silent=True)
            except Exception as error:
                error_classification = "transport_or_application_exception"
                error_description = type(error).__name__

            elapsed_s = (perf_counter_ns() - started_ns) / 1_000_000_000
            usable = is_usable_recipe_response(status, body)

            recipe_count = 0
            if isinstance(body, dict) and isinstance(body.get("recipes"), list):
                recipe_count = len(body["recipes"])

            if status is not None and status != 200:
                error_body = body if isinstance(body, dict) else {}
                error = error_body.get("error")
                if isinstance(error, dict):
                    error_classification = str(
                        error.get("code", "http_error")
                    )
                    error_description = str(
                        error.get("message", "")
                    )
                else:
                    error_classification = "http_error"
                    error_description = f"HTTP {status}"
            elif status == 200 and not usable:
                error_classification = "malformed_or_unusable_response"
                error_description = "Response failed structural usability checks."
            elif usable:
                unusable_notes = (
                    "Structural usability only; no dietary or retailer "
                    "pricing accuracy claim."
                )

            request_latency_s: float | object = ""
            if measurement.request_processing_latency_ns is not None:
                request_latency_s = (
                    measurement.request_processing_latency_ns
                    / 1_000_000_000
                )

            row = {
                "trial_id": f"TRIAL-{trial_number:02d}",
                "scenario_id": str(scenario["scenario_id"]),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "configured_openai_model": model,
                "end_to_end_response_time_s": elapsed_s,
                "request_processing_latency_s": request_latency_s,
                "http_response_status": status if status is not None else "",
                "usable_response_status": "yes" if usable else "no",
                "recipe_count": recipe_count,
                "recipe_generation_attempt_count": (
                    measurement.recipe_generation_attempt_count
                ),
                "pricing_request_attempt_count": (
                    measurement.pricing_request_attempt_count
                ),
                "error_classification": error_classification,
                "error_description": error_description,
                "verification_notes": unusable_notes,
            }
            rows.append(row)
            writer.writerow(row)
            file.flush()
            print(
                f"Trial {trial_number}/{TRIAL_COUNT}: "
                f"{'usable' if usable else 'failed'}; "
                f"e2e={elapsed_s:.6f}s"
            )

    summary = _write_summary_csv(
        summary_path,
        rows,
    )
    print(f"Raw results CSV: {raw_path}")
    print(f"Summary CSV: {summary_path}")
    print(
        "VA.3: "
        f"{summary['va3']['overall_result']}; "
        "VA.4: "
        f"{summary['va4']['overall_result']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
