"""Telemetry package for exhaustive four-component latency and VRAM instrumentation."""

from src.telemetry.logger import (
    CLOSURE_TOLERANCE_MS,
    GPUProfiler,
    LatencyAccountingError,
    LatencySpan,
    TelemetryEvent,
    TelemetryLogger,
    get_clock_source,
    monotonic_raw_ns,
)

__all__ = [
    "CLOSURE_TOLERANCE_MS",
    "GPUProfiler",
    "LatencyAccountingError",
    "LatencySpan",
    "TelemetryEvent",
    "TelemetryLogger",
    "get_clock_source",
    "monotonic_raw_ns",
]
