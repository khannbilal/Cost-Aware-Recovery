"""Tests for exhaustive 4-component latency accounting and cold/warm telemetry."""

from __future__ import annotations

import time
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from pydantic import ValidationError

from src.recovery.interceptor import SafetyInterceptor
from src.recovery.slm_sidecar import LocalSLMSidecar
from src.runtime.state import RecoveryAction, create_initial_state
from src.telemetry.logger import (
    CLOSURE_TOLERANCE_MS,
    LatencyAccountingError,
    TelemetryEvent,
    TelemetryLogger,
)


def test_latency_span_enforces_four_component_closure(tmp_path: Path) -> None:
    """abs(L_e2e - (L_queue + L_net + L_inf + L_local_exec)) < 0.1 ms across all events."""
    jsonl_file = tmp_path / "events.jsonl"
    parquet_file = tmp_path / "events.parquet"
    logger = TelemetryLogger(jsonl_path=jsonl_file, parquet_path=parquet_file)
    slm = LocalSLMSidecar(model_name="Qwen/Qwen3-4B", backend="mock_offline")

    for step in range(4):
        span = logger.start_span()
        with span:
            with span.measure("ast_repair"):
                time.sleep(0.001)
            slm_res = slm.generate_patch({"amount": "$12.50"}, "type mismatch")
            span.record_queue(slm_res.L_queue_ms)
            span.record_net(slm_res.L_net_ms)
            span.record_inf(slm_res.L_inf_ms)
            with span.measure("pydantic_validation"):
                time.sleep(0.0005)
            with span.measure("stage4_invariant"):
                time.sleep(0.0005)

        metrics = span.finalize_metrics()
        ev = TelemetryEvent(
            task_id="lat_test_task",
            seed=1,
            step_t=step,
            action="LocalSLMPatch",
            error_taxonomy="ValueType",
            tool_mutability="mutating_non_idempotent",
            L_e2e_ms=metrics["L_e2e_ms"],
            L_queue_ms=metrics["L_queue_ms"],
            L_net_ms=metrics["L_net_ms"],
            L_inf_ms=metrics["L_inf_ms"],
            L_local_exec_ms=metrics["L_local_exec_ms"],
            local_exec_breakdown=metrics["local_exec_breakdown"],
            is_cold_start=slm_res.is_cold_start,
            clock_source=metrics["clock_source"],
            gpu_available=metrics["gpu_available"],
            gpu_vram_used_mb=metrics["gpu_vram_used_mb"],
            gpu_vram_total_mb=metrics["gpu_vram_total_mb"],
            gpu_util_pct=metrics["gpu_util_pct"],
            recovery_succeeded=True,
        )
        logger.log_event(ev)

    assert len(logger.events) == 4
    assert logger.events[0].is_cold_start is True
    assert all(ev.is_cold_start is False for ev in logger.events[1:])
    for ev in logger.events:
        assert isinstance(ev.is_cold_start, bool)
        assert ev.closure_error_ms < CLOSURE_TOLERANCE_MS
        assert ev.L_local_exec_ms > 0.0

    # Verify All-Traffic vs Warm-Only reporting
    summary = logger.summarize_latencies()
    assert summary["all_traffic"]["count"] == 4
    assert summary["warm_only"]["count"] == 3
    assert summary["cold_only"]["count"] == 1
    assert summary["all_traffic"]["max_closure_error_ms"] < CLOSURE_TOLERANCE_MS

    # Verify atomic JSONL + Parquet persistence round-trip
    read_back = TelemetryLogger.read_jsonl(jsonl_file)
    assert len(read_back) == 4
    out_pq = logger.flush_parquet()
    assert out_pq is not None and out_pq.exists()
    table = pq.read_table(out_pq)
    assert table.num_rows == 4


def test_latency_closure_violation_rejected() -> None:
    """TelemetryEvent must reject >= 0.1 ms discrepancy or negative latency segments."""
    with pytest.raises((LatencyAccountingError, ValidationError)):
        TelemetryEvent(
            task_id="bad_closure",
            seed=1,
            step_t=0,
            action="DeterministicASTFix",
            error_taxonomy="Syntax",
            tool_mutability="read_only",
            L_e2e_ms=10.0,
            L_queue_ms=1.0,
            L_net_ms=1.0,
            L_inf_ms=1.0,
            L_local_exec_ms=1.0,  # sum = 4.0, diff = 6.0 >= 0.1
            is_cold_start=False,
        )

    with pytest.raises((LatencyAccountingError, ValidationError)):
        TelemetryEvent(
            task_id="negative_component",
            seed=1,
            step_t=0,
            action="DeterministicASTFix",
            error_taxonomy="Syntax",
            tool_mutability="read_only",
            L_e2e_ms=5.0,
            L_queue_ms=-1.0,
            L_net_ms=2.0,
            L_inf_ms=2.0,
            L_local_exec_ms=2.0,
            is_cold_start=False,
        )


def test_separated_memory_accounting_and_slm_invoked_flag(tmp_path: Path) -> None:
    """Live CPU host_baseline_cuda_mb == 0.0 across AST/Frontier/SLM; profile VRAM is not blended on CPU."""
    prof = tmp_path / "t4_profile.json"
    prof.write_text(
        '{"cold_start_ms": 1820.0, "warm_queue_ms": 4.2, "warm_net_ms": 1.4, "warm_inf_ms": 58.0, "cascade_retry_inf_ms": 345.0, "gpu_vram_used_mb": 447.312}',
        encoding="utf-8",
    )
    slm = LocalSLMSidecar(backend="calibrated_profile", profile_path=str(prof))
    interceptor = SafetyInterceptor(slm_sidecar=slm)

    st = create_initial_state("mem_test", 1, "get_order_details", {"user_id": "alice", "order_id": "ord_1"})
    st["pending_error"] = {"error_taxonomy": "Syntax", "message": "json"}

    out_ast = interceptor.run_pipeline(st, action=RecoveryAction.DETERMINISTIC_AST_FIX.value)
    assert out_ast.telemetry_event.slm_invoked is False
    assert out_ast.telemetry_event.metadata["is_complex_repair"] is None
    assert out_ast.telemetry_event.closure_error_ms < CLOSURE_TOLERANCE_MS
    if not out_ast.telemetry_event.gpu_available:
        assert out_ast.telemetry_event.host_baseline_cuda_mb == 0.0

    out_front = interceptor.run_pipeline(st, action=RecoveryAction.FRONTIER_REPROMPT.value)
    assert out_front.telemetry_event.slm_invoked is False
    assert out_front.telemetry_event.closure_error_ms < CLOSURE_TOLERANCE_MS
    if not out_front.telemetry_event.gpu_available:
        assert out_front.telemetry_event.host_baseline_cuda_mb == 0.0

    # Simple SLM repair (Syntax) -> is_complex_repair=False
    slm_simple = slm.generate_patch({"user_id": "alice", "order_id": "ord_1"}, "SyntaxError: json", context_key="simple_ctx")
    assert slm_simple.is_complex_repair is False
    out_slm = interceptor.run_pipeline(st, action=RecoveryAction.LOCAL_SLM_PATCH.value)
    assert out_slm.telemetry_event.slm_invoked is True
    assert out_slm.telemetry_event.metadata["is_complex_repair"] is False
    assert out_slm.telemetry_event.closure_error_ms < CLOSURE_TOLERANCE_MS
    if not out_slm.telemetry_event.gpu_available:
        assert slm_simple.host_baseline_cuda_mb == 0.0
        assert out_slm.telemetry_event.host_baseline_cuda_mb == 0.0

    # Complex SLM repair (SemanticConstraint / ownership) -> is_complex_repair=True
    st_sem = create_initial_state("mem_test_sem", 2, "get_order_details", {"user_id": "alice", "order_id": "ord_1"})
    st_sem["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "SemanticInvariantError: caller_id ownership mismatch"}
    out_slm_complex = interceptor.run_pipeline(st_sem, action=RecoveryAction.LOCAL_SLM_PATCH.value)
    assert out_slm_complex.telemetry_event.slm_invoked is True
    assert out_slm_complex.telemetry_event.metadata["is_complex_repair"] is True
    if not out_slm_complex.telemetry_event.gpu_available:
        assert out_slm_complex.telemetry_event.host_baseline_cuda_mb == 0.0
