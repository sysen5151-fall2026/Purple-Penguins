import csv
import json

import pytest

from scripts import verify_chapter14


def test_calculate_stats_and_sample_standard_deviation():
    stats = verify_chapter14.calculate_stats([1.0, 2.0, 3.0])

    assert stats["count"] == 3
    assert stats["mean"] == 2.0
    assert stats["median"] == 2.0
    assert stats["minimum"] == 1.0
    assert stats["maximum"] == 3.0
    assert stats["sample_standard_deviation"] == 1.0


def test_missing_timing_measurements_are_reported_not_silently_dropped():
    stats = verify_chapter14.calculate_stats([1.0, float("nan")])

    assert stats["count"] == 1
    assert stats["mean"] == 1.0
    assert stats["sample_standard_deviation"] is None


def test_completion_rate_and_latency_evaluation():
    assert verify_chapter14.calculate_completion_rate(30, 30) == 100.0
    assert verify_chapter14.calculate_completion_rate(29, 30) == pytest.approx(
        96.6666666667
    )
    assert verify_chapter14.evaluate_mean([9.0, 10.0], 10.0) == "PASS"
    assert verify_chapter14.evaluate_mean([10.1], 10.0) == "FAIL"
    assert verify_chapter14.evaluate_mean([], 10.0) == "INCONCLUSIVE"


def test_representative_fixture_contains_exactly_30_valid_scenarios():
    scenarios = verify_chapter14.load_scenarios()

    assert len(scenarios) == 30
    assert len({scenario["scenario_id"] for scenario in scenarios}) == 30


def test_usable_recipe_response_requires_contract_shape_and_values():
    usable = {
        "recipes": [
            {
                "name": "Test Recipe",
                "ingredients": [
                    {
                        "name": "pasta",
                        "estimated_price": 1.25,
                        "owned": True,
                    }
                ],
                "estimated_total_cost": 1.25,
                "additional_purchase_cost": 0.0,
                "within_budget": True,
            }
        ]
    }
    malformed = {
        "recipes": [
            {
                "name": "Test Recipe",
                "ingredients": [],
                "estimated_total_cost": 0.0,
                "additional_purchase_cost": 0.0,
                "within_budget": True,
            }
        ]
    }

    assert verify_chapter14.is_usable_recipe_response(200, usable)
    assert not verify_chapter14.is_usable_recipe_response(200, malformed)
    assert not verify_chapter14.is_usable_recipe_response(503, usable)


def test_csv_generation_writes_raw_and_summary(tmp_path):
    raw_path = tmp_path / "live-raw-test.csv"
    verify_chapter14._write_raw_csv(
        raw_path,
        [
            {
                "trial_id": "TRIAL-01",
                "scenario_id": "VA3-001",
                "timestamp": "2026-12-06T00:00:00+00:00",
                "configured_openai_model": "test-model",
                "end_to_end_response_time_s": 2.0,
                "request_processing_latency_s": 0.2,
                "http_response_status": 200,
                "usable_response_status": "yes",
                "recipe_count": 1,
                "recipe_generation_attempt_count": 1,
                "pricing_request_attempt_count": 1,
                "error_classification": "",
                "error_description": "",
                "verification_notes": "",
            }
        ],
    )

    rows = verify_chapter14._read_csv(raw_path)
    assert len(rows) == 1
    assert set(rows[0]) == set(verify_chapter14.RAW_FIELDS)

    summary_path = tmp_path / "live-summary-test.csv"
    summary = verify_chapter14._write_summary_csv(summary_path, [
        {
            "usable_response_status": "yes",
            "end_to_end_response_time_s": 2.0,
            "request_processing_latency_s": 0.2,
        }
    ])
    with summary_path.open(newline="", encoding="utf-8") as file:
        summary_rows = list(csv.DictReader(file))

    assert len(summary_rows) == 2
    assert set(summary_rows[0]) == set(verify_chapter14.SUMMARY_FIELDS)
    assert summary["va3"]["overall_result"] == "PASS"
    assert summary["va4"]["overall_result"] == "PASS"


def test_live_mode_requires_explicit_opt_in():
    with pytest.raises(SystemExit):
        verify_chapter14._parse_args([])
    with pytest.raises(SystemExit):
        verify_chapter14._parse_args(
            ["--live", "--runs", "29", "--max-requests", "30"]
        )


def test_live_mode_requires_key_and_openai_mode(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("RECIPE_GENERATION_MODE", "stub")

    assert verify_chapter14.main(["--live"]) == 2

    monkeypatch.setenv("OPENAI_API_KEY", "test-only-key")
    monkeypatch.setenv("RECIPE_GENERATION_MODE", "stub")
    assert verify_chapter14.main(["--live"]) == 2


def test_cancelled_confirmation_creates_no_output(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "test-only-key")
    monkeypatch.setenv("RECIPE_GENERATION_MODE", "openai")
    monkeypatch.setattr(
        verify_chapter14,
        "_confirm_live_run",
        lambda: False,
    )

    def forbidden_app():
        pytest.fail("No Flask app or provider client may be created.")

    monkeypatch.setattr(verify_chapter14.app, "create_app", forbidden_app)
    output = tmp_path / "live.csv"

    result = verify_chapter14.main(
        [
            "--live",
            "--output",
            str(output),
        ]
    )

    assert result == 2
    assert not output.exists()


def test_summary_separates_va3_and_va4_incomplete_results():
    rows = [
        {
            "usable_response_status": "yes",
            "end_to_end_response_time_s": 2.0,
            "request_processing_latency_s": 0.2,
        }
        for _ in range(29)
    ]
    rows.append(
        {
            "usable_response_status": "no",
            "end_to_end_response_time_s": "",
            "request_processing_latency_s": "",
        }
    )
    va3 = verify_chapter14._summary_row(
        "VA.3",
        rows,
        "end_to_end_response_time_s",
        10.0,
    )
    va4 = verify_chapter14._summary_row(
        "VA.4",
        rows,
        "request_processing_latency_s",
        1.0,
    )

    assert va3["latency_result"] == "INCONCLUSIVE"
    assert va3["completion_result"] == "FAIL"
    assert va3["overall_result"] == "INCONCLUSIVE"
    assert va4["latency_result"] == "INCONCLUSIVE"
    assert va4["overall_result"] == "INCONCLUSIVE"
