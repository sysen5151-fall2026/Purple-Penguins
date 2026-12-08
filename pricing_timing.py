"""Opt-in, request-scoped timing records for pricing benchmarks."""

from __future__ import annotations

from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime, timezone
from time import perf_counter_ns
from typing import Iterator
from uuid import uuid4


@dataclass(frozen=True)
class StageTiming:
    stage: str
    duration_ns: int
    status: str
    error_type: str = ""
    attempt_number: int | None = None


@dataclass
class PricingMeasurement:
    scenario: str
    mode: str
    input_dataset_id: str
    model: str = ""
    run_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp_utc: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    stage_timings: list[StageTiming] = field(default_factory=list)
    attempt_count: int = 0
    retry_attempts: int = 0
    run_status: str = "running"
    failure_type: str = ""
    provider_status_code: int | None = None

    @contextmanager
    def measure(self, stage: str) -> Iterator[None]:
        started_ns = perf_counter_ns()
        error_type = ""
        try:
            yield
        except BaseException as error:
            error_type = _error_type(error)
            self.failure_type = error_type
            self.run_status = "failure"
            raise
        finally:
            self.stage_timings.append(
                StageTiming(
                    stage=stage,
                    duration_ns=perf_counter_ns() - started_ns,
                    status="failure" if error_type else "success",
                    error_type=error_type,
                )
            )

    @contextmanager
    def measure_attempt(self) -> Iterator[int]:
        attempt_number = self.attempt_count + 1
        started_ns = perf_counter_ns()
        error_type = ""
        try:
            yield attempt_number
        except BaseException as error:
            error_type = _error_type(error)
            self.failure_type = error_type
            self.run_status = "failure"
            raise
        finally:
            self.attempt_count += 1
            self.retry_attempts = max(0, self.attempt_count - 1)
            self.stage_timings.append(
                StageTiming(
                    stage="llm_pricing_attempt",
                    duration_ns=perf_counter_ns() - started_ns,
                    status="failure" if error_type else "success",
                    error_type=error_type,
                    attempt_number=attempt_number,
                )
            )

    def mark_failure(
        self,
        error: BaseException,
        *,
        provider_status_code: int | None = None,
    ) -> None:
        self.run_status = "failure"
        self.failure_type = _error_type(error)
        self.provider_status_code = provider_status_code

    def mark_success(self) -> None:
        self.run_status = "success"


@dataclass
class Chapter14Measurement:
    request_started_ns: int | None = None
    initial_recipe_dispatch_ns: int | None = None
    request_processing_latency_ns: int | None = None
    recipe_generation_attempt_count: int = 0
    pricing_request_attempt_count: int = 0

    def start_request(self) -> None:
        self.request_started_ns = perf_counter_ns()

    def mark_initial_recipe_dispatch(self) -> None:
        if self.initial_recipe_dispatch_ns is not None:
            return
        self.initial_recipe_dispatch_ns = perf_counter_ns()
        if self.request_started_ns is not None:
            self.request_processing_latency_ns = (
                self.initial_recipe_dispatch_ns - self.request_started_ns
            )

    def record_recipe_generation_attempt(self) -> None:
        self.recipe_generation_attempt_count += 1

    def record_pricing_request_attempt(self) -> None:
        self.pricing_request_attempt_count += 1


_ACTIVE_MEASUREMENT: ContextVar[PricingMeasurement | None] = ContextVar(
    "active_pricing_measurement",
    default=None,
)

_ACTIVE_CHAPTER14_MEASUREMENT: ContextVar[
    Chapter14Measurement | None
] = ContextVar(
    "active_chapter14_measurement",
    default=None,
)


@contextmanager
def activate_measurement(
    measurement: PricingMeasurement,
) -> Iterator[PricingMeasurement]:
    token = _ACTIVE_MEASUREMENT.set(measurement)
    try:
        yield measurement
    finally:
        _ACTIVE_MEASUREMENT.reset(token)


def measure_stage(stage: str):
    """Return a timer when a benchmark is active, otherwise a no-op context."""
    measurement = _ACTIVE_MEASUREMENT.get()
    if measurement is None:
        return nullcontext()
    return measurement.measure(stage)


@contextmanager
def activate_chapter14_measurement(
    measurement: Chapter14Measurement,
) -> Iterator[Chapter14Measurement]:
    token = _ACTIVE_CHAPTER14_MEASUREMENT.set(measurement)
    try:
        yield measurement
    finally:
        _ACTIVE_CHAPTER14_MEASUREMENT.reset(token)


def start_chapter14_request() -> None:
    measurement = _ACTIVE_CHAPTER14_MEASUREMENT.get()
    if measurement is not None:
        measurement.start_request()


def mark_initial_recipe_dispatch() -> None:
    measurement = _ACTIVE_CHAPTER14_MEASUREMENT.get()
    if measurement is not None:
        measurement.mark_initial_recipe_dispatch()


def record_recipe_generation_attempt() -> None:
    measurement = _ACTIVE_CHAPTER14_MEASUREMENT.get()
    if measurement is not None:
        measurement.record_recipe_generation_attempt()


def record_pricing_request_attempt() -> None:
    measurement = _ACTIVE_CHAPTER14_MEASUREMENT.get()
    if measurement is not None:
        measurement.record_pricing_request_attempt()


def _error_type(error: BaseException) -> str:
    return str(getattr(error, "failure_code", type(error).__name__))
