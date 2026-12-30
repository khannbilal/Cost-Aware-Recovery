"""Regression & anti-leakage test suite for System 1 v2.3 (revised pass):
observable signatures, direct-routing boundary, 144-payload truncation regression,
task-clustered conformal calibration, full CRN parity (a)-(e), and bridge isolation.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from src.governor.conformal import StratifiedConformalCalibrator
from src.governor.cost_model import CompositeCostModel
from src.governor.primal_dual import (
    LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES,
    ContextFeatures,
    ContextualSuccessEstimator,
    ContextualTailLatencyEstimator,
    PrimalDualGovernor,
    build_comparator_policy,
    compute_crn_jitter,
    compute_episode_attribution,
    extract_error_signature,
)
from src.recovery.interceptor import DEFAULT_TOOL_SCHEMAS, DeterministicASTRepairer, SafetyInterceptor, SemanticInvariantRegistry
from src.runtime.chaos_harness import ChaosFault, ChaosHarness
from src.runtime.graph import run_bounded_episode
from src.runtime.snapshot_env import CopyOnWriteRegistryEnv, SQLiteTransactionalEnv
from src.runtime.state import (
    BudgetBounds,
    EpisodeStatus,
    RecoveryAction,
    ToolMutability,
    create_initial_state,
)
from src.telemetry.logger import CLOSURE_TOLERANCE_MS, TelemetryEvent, TelemetryLogger

REPO_CODE = Path(__file__).resolve().parents[1]
REPO_ROOT = REPO_CODE.parent

_DOMAIN_FIXTURES = {
    "issue_refund": {"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
    "cancel_order": {"user_id": "alice", "order_id": "ord_102", "reason": "changed_mind"},
    "update_shipping_address": {"user_id": "alice", "order_id": "ord_102", "shipping_address": "742 Evergreen Ter"},
    "get_order_details": {"user_id": "alice", "order_id": "ord_101"},
    "transfer_funds": {"user_id": "alice", "source_account": "acct_1", "target_account": "acct_2", "amount": 50.0},
    "get_user_balance": {"user_id": "alice", "account_id": "acct_1"},
    "search_flights": {"user_id": "alice", "origin": "SFO", "destination": "JFK", "date": "2026-12-20"},
    "cancel_flight_reservation": {"user_id": "alice", "reservation_id": "res_901"},
    "book_flight_segment": {"user_id": "alice", "flight_id": "fl_303", "seat_class": "economy", "fare_usd": 310.0},
    "get_telecom_plan": {"user_id": "alice", "line_id": "line_555"},
    "update_telecom_roaming": {"user_id": "alice", "line_id": "line_555", "roaming_enabled": True},
    "read_file_registry": {"user_id": "alice", "path": "/workspace/report.json"},
    "write_file_registry": {"user_id": "alice", "path": "/workspace/output.json", "content": "ok"},
    "move_file_registry": {"user_id": "alice", "src_path": "/workspace/report.json", "dst_path": "/workspace/archive.json"},
}


def _make_dummy_v23_governor(use_v23_features: bool = True) -> PrimalDualGovernor:
    """Build a small deterministic governor where LocalSLMPatch/AST wins learned selection."""
    cm = CompositeCostModel.from_yaml(REPO_CODE / "configs/budget_and_slos.yaml")
    recs = []
    for i in range(15):
        recs.append({
            "error_taxonomy": "Syntax", "tool_mutability": "read_only",
            "error_signature": "recoverable_syntax", "retry_count": 0, "tool_call_count": 1,
            "payload_bytes": 64, "accumulated_recovery_ms": 0.0, "remaining_token_frac": 1.0,
            "remaining_wall_frac": 1.0, "is_cold_start": 0, "prior_fault_count_in_episode": 0,
            "action": RecoveryAction.DETERMINISTIC_AST_FIX.value, "y": 1 if i < 12 else 0,
            "L_e2e_ms": 1.5, "cost_usd": 0.0,
        })
        recs.append({
            "error_taxonomy": "Syntax", "tool_mutability": "read_only",
            "error_signature": "unknown_or_ambiguous", "retry_count": 0, "tool_call_count": 1,
            "payload_bytes": 64, "accumulated_recovery_ms": 0.0, "remaining_token_frac": 1.0,
            "remaining_wall_frac": 1.0, "is_cold_start": 0, "prior_fault_count_in_episode": 0,
            "action": RecoveryAction.LOCAL_SLM_PATCH.value, "y": 1 if i < 13 else 0,
            "L_e2e_ms": 50.0, "cost_usd": 0.00001,
        })
        recs.append({
            "error_taxonomy": "SemanticConstraint", "tool_mutability": "read_only",
            "error_signature": "authorization_mismatch", "retry_count": 0, "tool_call_count": 1,
            "payload_bytes": 64, "accumulated_recovery_ms": 0.0, "remaining_token_frac": 1.0,
            "remaining_wall_frac": 1.0, "is_cold_start": 0, "prior_fault_count_in_episode": 0,
            "action": RecoveryAction.LOCAL_SLM_PATCH.value, "y": 1 if i < 11 else 0,
            "L_e2e_ms": 50.0, "cost_usd": 0.00001,
        })
    se = ContextualSuccessEstimator(use_v23_features=use_v23_features)
    se.fit(recs)
    le = ContextualTailLatencyEstimator(use_v23_features=use_v23_features)
    le.fit(recs)
    conf = StratifiedConformalCalibrator(alpha=0.10)
    conf.fit([{**r, "p_hat": 0.8} for r in recs], alpha=0.10)
    return PrimalDualGovernor(cm, se, le, conf, mu_rel=2.0, mu_lat=0.0)


def test_direct_gate_boundary_on_generic_out_of_fixture_payloads():
    """ONLY authorization_mismatch and missing_entity_fk trigger budget-bounded direct routing
    in C6_v23_gated; probable_destructive_truncation, recoverable_syntax, and unknown_or_ambiguous
    ALL remain strictly on learned selection.
    """
    assert LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES == frozenset({
        "authorization_mismatch",
        "missing_entity_fk",
    })
    assert "probable_destructive_truncation" not in LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES
    assert "recoverable_syntax" not in LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES
    assert "unknown_or_ambiguous" not in LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES

    # 3-way syntax observable classification remains intact as a ContextFeatures input
    assert extract_error_signature("SyntaxError: invalid single-quoted JSON", "{'email': 'ops@acme.io', 'sku': 'SKU-77'}") == "recoverable_syntax"
    assert extract_error_signature("SyntaxError: trailing comma", '{"sku": "SKU-77", "qty": 3,}') == "recoverable_syntax"
    assert extract_error_signature("SyntaxError: missing closing delimiter", '{"email": "ops@acme.io", "sku": "SKU-77"') == "recoverable_syntax"
    assert extract_error_signature("SyntaxError: unterminated JSON", '{"email": "ops@acm') == "probable_destructive_truncation"
    assert extract_error_signature("SyntaxError: unterminated JSON", '{"sku": "SKU-77", "note":') == "probable_destructive_truncation"
    assert extract_error_signature("SyntaxError: unterminated JSON", '{"sku": "SKU-77", "flag": tru') == "probable_destructive_truncation"
    assert extract_error_signature("SyntaxError: unterminated JSON", '{"sku": "SKU-77", "price": 12.') == "probable_destructive_truncation"
    assert extract_error_signature("SyntaxError: unterminated JSON", '{"sku": "SKU-77", "email"') == "probable_destructive_truncation"
    assert extract_error_signature("SyntaxError: parse failed", '{"items": [1, 2}}') == "unknown_or_ambiguous"
    assert extract_error_signature("SyntaxError: parse failed", '{"outer": {"inner": "ok"') == "unknown_or_ambiguous"
    assert extract_error_signature("SyntaxError: parse failed", '{"sku": "SKU-77",') == "unknown_or_ambiguous"
    assert extract_error_signature("SyntaxError: unterminated JSON", '{"sku": "SKU-77", "qty": 42') == "unknown_or_ambiguous"

    gov = _make_dummy_v23_governor(use_v23_features=True)
    pol_learned = build_comparator_policy("C6_v23_learned", governor=gov, slo_ms=500.0)
    pol_gated = build_comparator_policy("C6_v23_gated", governor=gov, slo_ms=500.0)

    def _mk_state(tax: str, msg: str, raw):
        st = create_initial_state("generic_invoice_task", seed=1, tool_name="submit_invoice", tool_args={})
        st["pending_error"] = {"error_taxonomy": tax, "message": msg}
        st["raw_tool_payload"] = raw
        return st

    # ONLY authorization_mismatch & missing_entity_fk direct-route to FrontierReprompt
    assert pol_gated(_mk_state("SemanticConstraint", "Error: user does not own invoice", '{"invoice_id": "inv_88"}')) == RecoveryAction.FRONTIER_REPROMPT.value
    assert pol_gated(_mk_state("SemanticConstraint", "Error: referenced entity not found", '{"sku": "NOPE-9"}')) == RecoveryAction.FRONTIER_REPROMPT.value

    # probable_destructive_truncation, recoverable_syntax, unknown_or_ambiguous MUST stay on learned selection
    for tax, msg, raw in [
        ("Syntax", "SyntaxError: unterminated", '{"email": "ops@acm'),
        ("Syntax", "SyntaxError: unterminated", '{"sku": "SKU-77", "note":'),
        ("Syntax", "SyntaxError: single-quoted dict", "{'sku': 'SKU-77'}"),
        ("Syntax", "SyntaxError: missing closing delimiter", '{"sku": "SKU-77"'),
        ("Syntax", "SyntaxError: parse failed", '{"items": [1, 2}}'),
        ("Syntax", "SyntaxError: unterminated", '{"sku": "SKU-77", "qty": 42'),
        ("SemanticConstraint", "InvariantError: opaque vendor rule violated", '{"x": 1}'),
    ]:
        s = _mk_state(tax, msg, raw)
        assert pol_gated(s) == pol_learned(s)


def test_zero_leakage_ignores_fault_id_and_schedule_name_and_splits_disjoint():
    """extract_error_signature and ContextFeatures must never depend on fault_id or schedule_name,
    and split_manifest.json must keep 45 D_cal tasks strictly disjoint from 105 D_test tasks.
    """
    st_a = create_initial_state("t1", seed=1, tool_name="get_item", tool_args={}, schedule_name="single_step")
    st_a["pending_error"] = {
        "error_taxonomy": "Syntax",
        "fault_id": "misleading_ownership_label",
        "message": "SyntaxError: missing closing delimiter",
    }
    st_a["raw_tool_payload"] = "{'sku': 'Z-99'}"
    st_a["error_trace"] = [{"step_t": 0}]

    st_b = create_initial_state("t1", seed=1, tool_name="get_item", tool_args={}, schedule_name="cascade_syntax_then_semantic")
    st_b["pending_error"] = {
        "error_taxonomy": "Syntax",
        "fault_id": "completely_different_label",
        "message": "SyntaxError: missing closing delimiter",
    }
    st_b["raw_tool_payload"] = "{'sku': 'Z-99'}"
    st_b["error_trace"] = [{"step_t": 0}]

    assert ContextFeatures.from_runtime_state(st_a) == ContextFeatures.from_runtime_state(st_b)
    assert ContextFeatures.from_runtime_state(st_a).error_signature == "recoverable_syntax"
    assert ContextFeatures.from_runtime_state(st_a).prior_fault_count_in_episode == 0

    manifest = json.loads((REPO_ROOT / "05_Experiments_And_Data/datasets/splits/split_manifest.json").read_text(encoding="utf-8"))
    cal_ids = {t["task_id"] for t in manifest["calibration"]}
    test_ids = {t["task_id"] for t in manifest["held_out_test"]}
    assert len(cal_ids) == 45
    assert len(test_ids) == 105
    assert len(cal_ids & test_ids) == 0


def test_144_previously_misclassified_truncation_payloads_not_direct_routed():
    """Read-only gate regression: assert 0 / 144 locally-recoverable syntax_truncation payloads
    previously classified as probable_destructive_truncation are unconditionally direct-routed
    to FrontierReprompt by C6_v23_gated (zero fitting/tuning on D_test).
    """
    chaos = ChaosHarness.from_yaml(REPO_CODE / "configs/chaos_schedules.yaml")
    manifest = json.loads((REPO_ROOT / "05_Experiments_And_Data/datasets/splits/split_manifest.json").read_text(encoding="utf-8"))
    ast_rep = DeterministicASTRepairer()
    validator = SemanticInvariantRegistry()

    def _make_env(tool_name: str):
        if tool_name.endswith("_registry"):
            return CopyOnWriteRegistryEnv(initial_registry={
                "users": {"alice": {"user_id": "alice", "status": "active", "tier": "standard"}},
                "files": {"/workspace/report.json": {"owner_id": "alice", "data": "v1"}},
            })
        env = SQLiteTransactionalEnv(":memory:")
        env.execute_write("CREATE TABLE users (user_id TEXT PRIMARY KEY, status TEXT, tier TEXT);")
        env.execute_write("INSERT INTO users VALUES ('alice', 'active', 'standard');")
        env.execute_write("CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);")
        env.execute_write("INSERT INTO orders VALUES ('ord_101', 'alice', 'paid', 100.0), ('ord_102', 'alice', 'processing', 80.0);")
        env.execute_write("CREATE TABLE accounts (account_id TEXT PRIMARY KEY, owner_id TEXT, balance REAL);")
        env.execute_write("INSERT INTO accounts VALUES ('acct_1', 'alice', 500.0), ('acct_2', 'bob', 100.0);")
        env.execute_write("CREATE TABLE flights (record_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, kind TEXT);")
        env.execute_write("INSERT INTO flights VALUES ('res_901', 'alice', 'confirmed', 'reservation'), ('fl_303', 'alice', 'open', 'flight');")
        env.execute_write("CREATE TABLE telecom_plans (line_id TEXT PRIMARY KEY, user_id TEXT, plan TEXT);")
        env.execute_write("INSERT INTO telecom_plans VALUES ('line_555', 'alice', 'unlimited');")
        return env

    class _StubAstGovernor:
        def select_action(self, state, slo_ms=None, use_conformal=True):
            class _Dec:
                selected_action = RecoveryAction.DETERMINISTIC_AST_FIX.value
            return _Dec()

    pol_gated = build_comparator_policy("C6_v23_gated", governor=_StubAstGovernor(), slo_ms=500.0)  # type: ignore[arg-type]

    checked_144 = 0
    direct_routed = 0
    for t in manifest["held_out_test"]:
        tool_name = t["tool_name"]
        base_args = copy.deepcopy(_DOMAIN_FIXTURES[tool_name])
        is_mut, is_idem, mut_str = chaos.classify_tool_mutability(tool_name)
        for seed in (101, 202, 303):
            fault = chaos.maybe_inject(
                t["task_id"], seed=seed, step_t=0, tool_name=tool_name,
                tool_args=base_args, schedule_name="cascade_syntax_then_semantic",
            )
            assert fault is not None
            sig = extract_error_signature(fault.message, fault.corrupted_payload, fault.error_taxonomy)
            schema_cls = DEFAULT_TOOL_SCHEMAS[tool_name]
            ast_res = ast_rep.repair(fault.corrupted_payload, schema_model=schema_cls)
            ok_s4 = False
            if ast_res.success and isinstance(ast_res.repaired_payload, dict):
                try:
                    valid_obj = schema_cls.model_validate(ast_res.repaired_payload)
                    valid_dict = valid_obj.model_dump()
                except Exception:
                    valid_dict = None
                if valid_dict is not None:
                    env = _make_env(tool_name)
                    try:
                        viols = validator.validate(tool_name, valid_dict, env)
                        ok_s4 = (len(viols) == 0)
                    finally:
                        if hasattr(env, "close"):
                            env.close()
            if sig == "probable_destructive_truncation" and ok_s4:
                checked_144 += 1
                st_p = create_initial_state(
                    t["task_id"], seed=seed, tool_name=tool_name, tool_args=base_args,
                    tool_mutability=mut_str, is_mutating=is_mut, is_idempotent=is_idem,
                    schedule_name="cascade_syntax_then_semantic",
                )
                st_p["pending_error"] = fault.model_dump()
                st_p["raw_tool_payload"] = fault.corrupted_payload
                if pol_gated(st_p) == RecoveryAction.FRONTIER_REPROMPT.value:
                    direct_routed += 1

    print(f"144-payload truncation regression: checked={checked_144}, unconditionally_direct_routed={direct_routed}")
    assert checked_144 == 144, f"Expected 144 previously misclassified payloads, got {checked_144}"
    assert direct_routed == 0, f"Expected 0/{checked_144} direct-routed, got {direct_routed}"


def test_task_clustered_conformal_unit_and_v22_checksum_compat():
    """10 repeated records from 1 task_id MUST yield n_g == 1 (NOT 10), aggregate via max(),
    fall back to marginal_taxonomy_quantiles when unique_tasks < 9, and store unit_mode.
    """
    records = []
    # 1 task with 10 correlated records in Syntax|mutating_non_idempotent (9 low scores + 1 max=0.80)
    for i in range(10):
        records.append({
            "task_id": "dup_task_only",
            "error_taxonomy": "Syntax",
            "tool_mutability": "mutating_non_idempotent",
            "action": "DeterministicASTFix",
            "p_hat": 0.20 if i == 9 else 0.95,
            "y": 1,
        })
    # 12 distinct tasks in Syntax|read_only so marginal Syntax|DeterministicASTFix has 13 unique tasks >= 9
    for j in range(12):
        records.append({
            "task_id": f"ro_task_{j}",
            "error_taxonomy": "Syntax",
            "tool_mutability": "read_only",
            "action": "DeterministicASTFix",
            "p_hat": 0.90,
            "y": 1,
        })

    cal = StratifiedConformalCalibrator(alpha=0.10)
    art = cal.fit(records, alpha=0.10)
    assert art.unit_mode == "unique_task_id_max_score"

    k_dup = "Syntax|mutating_non_idempotent|DeterministicASTFix"
    k_ro = "Syntax|read_only|DeterministicASTFix"
    assert art.stratum_sizes[k_dup] == 1, f"Expected n_g=1 unique task, got {art.stratum_sizes[k_dup]}"
    assert art.stratum_sizes[k_ro] == 12
    assert art.stratum_fallback_used is not None
    assert art.stratum_fallback_used[k_dup] is True
    assert art.stratum_fallback_used[k_ro] is False
    assert art.quantiles[k_dup] == art.marginal_taxonomy_quantiles["Syntax|DeterministicASTFix"]

    # Conservative max aggregation: dup_task_only contributes score=0.80 (from p_hat=0.20), NOT 0.05
    expected_marginal = StratifiedConformalCalibrator.compute_finite_sample_quantile(
        [0.80] + [0.10] * 12, alpha=0.10
    )
    assert art.marginal_taxonomy_quantiles["Syntax|DeterministicASTFix"] == pytest.approx(expected_marginal)

    # Task-mean descriptive diagnostic populated separately
    assert art.task_mean_quantiles is not None
    assert k_dup in art.task_mean_quantiles
    assert art.q_hat_lt_alpha_count is not None

    # Backward compatibility: frozen v2.2 bundles pass verify_checksum() identically (if private archive present)
    v22_candidates = (
        REPO_ROOT / "Secret/archive/v2_2_snapshot_2026-12-18/05_experiments_and_data/logs/calibration/governor_frozen_300ms.json",
        REPO_ROOT / "archive/v2_2_snapshot_2026-12-18/05_experiments_and_data/logs/calibration/governor_frozen_300ms.json",
    )
    v22_path = next((p for p in v22_candidates if p.exists()), None)
    if v22_path is None:
        pytest.skip("Optional private v2.2 archived snapshot not included in public release")
    v22_b = PrimalDualGovernor.verify_checksum(v22_path)
    assert v22_b.conformal_artifact.unit_mode is None


def test_variant_parity_direct_gate_logs_zero_escalation_and_budget_abort():
    """C6_v23_gated direct routes execute through SafetyInterceptor (Stage 4 ON), log
    escalation_count=0 and direct_frontier_ms > 0, and abort cleanly if budget exceeded.
    """
    gov = _make_dummy_v23_governor(use_v23_features=True)
    pol_gated = build_comparator_policy("C6_v23_gated", governor=gov, slo_ms=500.0)

    env = CopyOnWriteRegistryEnv(initial_registry={
        "users": {"alice": {"user_id": "alice", "status": "active", "tier": "standard"}},
        "files": {"/workspace/report.json": {"owner_id": "alice", "data": "v1"}},
    })
    tlog = TelemetryLogger()
    inter = SafetyInterceptor(telemetry_logger=tlog, enable_stage4=True)

    class _OneFaultChaos:
        def maybe_inject(self, task_id, seed, step_t, tool_name, tool_args, schedule_name="single_step"):
            if step_t == 0:
                return ChaosFault(
                    fault_id="ownership",
                    fault_type="caller_ownership_mismatch",
                    error_taxonomy="SemanticConstraint",
                    message="SemanticInvariantError: caller_id does not own target resource",
                    corrupted_payload={"user_id": "intruder", "path": "/workspace/report.json"},
                )
            return None

    init = create_initial_state(
        task_id="v23_direct_gate",
        seed=7,
        tool_name="read_file_registry",
        tool_args={"user_id": "alice", "path": "/workspace/report.json"},
        tool_mutability=ToolMutability.READ_ONLY.value,
        is_mutating=False,
        is_idempotent=True,
        schedule_name="single_step",
        comparator_id="C6_v23_gated",
    )
    final_st = run_bounded_episode(
        initial_state=init,
        env=env,
        chaos_harness=_OneFaultChaos(),  # type: ignore[arg-type]
        interceptor=inter,
        policy_fn=pol_gated,
        frontier_repair_fn=lambda _s: {"user_id": "alice", "path": "/workspace/report.json"},
        enable_stage4=True,
        enable_escalation=True,
    )
    assert final_st["status"] == EpisodeStatus.COMPLETED.value
    assert final_st["total_escalations"] == 0
    assert len(tlog.events) == 1
    assert tlog.events[0].action == RecoveryAction.FRONTIER_REPROMPT.value
    assert tlog.events[0].stage4_enabled is True
    attr = compute_episode_attribution(tlog.events, "v23_direct_gate", 7, "single_step")
    assert attr["direct_frontier_ms"] > 0.0
    assert attr["escalated_frontier_ms"] == 0.0
    assert attr["failed_local_inf_ms"] == 0.0
    assert attr["frontier_cost_usd"] > 0.0
    assert attr["local_compute_cost_usd"] == 0.0

    # Budget-exhaustion fallback to AbortGracefully
    tight = create_initial_state(
        task_id="v23_budget_tight",
        seed=7,
        tool_name="read_file_registry",
        tool_args={"user_id": "alice", "path": "/workspace/report.json"},
        budget_bounds=BudgetBounds(B_retries=4, B_tools=12, B_tokens=500, B_wall_ms=30000.0),
    )
    tight["pending_error"] = {
        "error_taxonomy": "SemanticConstraint",
        "message": "SemanticInvariantError: caller_id does not own target resource",
    }
    assert pol_gated(tight) == RecoveryAction.ABORT_GRACEFULLY.value


def test_crn_jitter_full_parity_suite_a_through_e_and_five_part_closure():
    """Full CRN parity suite (a)-(e) plus 4-component and 5-part latency attribution closure."""
    # (a) Pinned SHA-256 digest & cross-process determinism under PYTHONHASHSEED=1 vs 42
    raw_key = "task_alpha_001|101|0|single_step"
    assert hashlib.sha256(raw_key.encode("utf-8")).hexdigest() == "2b158bba160bb4696da1541b77ce078392f65a10fd8a4c38ac8dda08fbb28b01"
    expected_j = 1.0843184959527743
    assert compute_crn_jitter("task_alpha_001", 101, 0, "single_step", 0.14) == pytest.approx(expected_j, rel=0, abs=1e-15)

    code_snip = (
        f"import sys; sys.path.insert(0, r'{REPO_CODE}'); "
        "from src.governor.primal_dual import compute_crn_jitter; "
        "print(repr(compute_crn_jitter('task_alpha_001', 101, 0, 'single_step', 0.14)))"
    )
    out_s1 = subprocess.run([sys.executable, "-c", code_snip], env={**os.environ, "PYTHONHASHSEED": "1"}, capture_output=True, text=True, check=True)
    out_s42 = subprocess.run([sys.executable, "-c", code_snip], env={**os.environ, "PYTHONHASHSEED": "42"}, capture_output=True, text=True, check=True)
    assert out_s1.stdout.strip() == out_s42.stdout.strip() == repr(expected_j)

    # (b) Identical jitter across all 10 comparators regardless of execution order
    comps = ["C1", "C2", "C3", "C4", "C5", "C6_v22_crn", "C6_v23_dcal_only", "C6_v23_learned", "C6_v23_gated", "C7"]
    by_comp_fwd = {c: compute_crn_jitter("task_alpha_001", 101, 1, "cascade_syntax_then_semantic") for c in comps}
    by_comp_rev = {c: compute_crn_jitter("task_alpha_001", 101, 1, "cascade_syntax_then_semantic") for c in reversed(comps)}
    assert len(set(by_comp_fwd.values())) == 1
    assert set(by_comp_fwd.values()) == set(by_comp_rev.values())

    # (c) Distinct jitter across different task_id, seed, step_t, and schedule_name
    j_base = compute_crn_jitter("task_alpha_001", 101, 0, "single_step")
    assert compute_crn_jitter("task_beta_002", 101, 0, "single_step") != j_base
    assert compute_crn_jitter("task_alpha_001", 202, 0, "single_step") != j_base
    assert compute_crn_jitter("task_alpha_001", 101, 1, "single_step") != j_base
    assert compute_crn_jitter("task_alpha_001", 101, 0, "cascade_syntax_then_semantic") != j_base

    # (d) C7 oracle replay jitter equals compute_episode_attribution jitter on identical keys
    ev_direct = TelemetryEvent(
        task_id="task_alpha_001", seed=101, step_t=0, comparator_id="C7",
        error_taxonomy="SemanticConstraint", tool_mutability="read_only", action="FrontierReprompt",
        is_cold_start=False,
        L_queue_ms=10.0, L_net_ms=50.0, L_inf_ms=800.0, L_local_exec_ms=2.0, L_e2e_ms=862.0,
        token_cost_usd=0.01, compute_cost_usd=0.0, total_cost_usd=0.01,
    )
    j_c7 = compute_crn_jitter("task_alpha_001", 101, 0, "single_step")
    attr_c7 = compute_episode_attribution([ev_direct], "task_alpha_001", 101, "single_step")
    assert attr_c7["L_inf_ms"] == pytest.approx(800.0 * j_c7, rel=0, abs=1e-12)
    assert attr_c7["frontier_cost_usd"] == pytest.approx(round(0.01 * j_c7, 8), rel=0, abs=1e-12)

    # (e) Direct Frontier call and escalated Frontier retry on same (task_id, seed, step_t, schedule_name)
    # receive identical exogenous jitter in compute_episode_attribution
    ev_failed_local = TelemetryEvent(
        task_id="task_alpha_001", seed=101, step_t=0, comparator_id="C6_v23_learned",
        error_taxonomy="Syntax", tool_mutability="read_only", action="LocalSLMPatch",
        is_cold_start=False,
        L_queue_ms=0.0, L_net_ms=0.0, L_inf_ms=45.0, L_local_exec_ms=2.0, L_e2e_ms=47.0,
        token_cost_usd=0.0, compute_cost_usd=0.00001, total_cost_usd=0.00001,
        metadata={"stage5_committed": False},
    )
    ev_escalated_frontier = ev_direct.model_copy(update={"comparator_id": "C6_v23_learned"})
    attr_esc = compute_episode_attribution([ev_failed_local, ev_escalated_frontier], "task_alpha_001", 101, "single_step")
    assert attr_esc["escalated_frontier_ms"] == pytest.approx(attr_c7["direct_frontier_ms"], rel=0, abs=1e-12)
    assert attr_esc["frontier_cost_usd"] == pytest.approx(attr_c7["frontier_cost_usd"], rel=0, abs=1e-12)

    # Real SafetyInterceptor 4-component & 5-part closure check
    env = CopyOnWriteRegistryEnv(initial_registry={
        "users": {"alice": {"user_id": "alice", "status": "active", "tier": "standard"}},
        "files": {"/workspace/report.json": {"owner_id": "alice", "data": "v1"}},
    })
    tlog = TelemetryLogger()
    inter = SafetyInterceptor(telemetry_logger=tlog, enable_stage4=True)

    class _TruncChaos:
        def maybe_inject(self, task_id, seed, step_t, tool_name, tool_args, schedule_name="single_step"):
            if step_t == 0:
                return ChaosFault(
                    fault_id="syntax_truncation",
                    fault_type="json_truncation",
                    error_taxonomy="Syntax",
                    message="SyntaxError: unterminated JSON",
                    corrupted_payload='{"user_id": "alice", "path": "/workspace/report.jso',
                )
            return None

    init = create_initial_state(
        task_id="attr_closure_task",
        seed=42,
        tool_name="read_file_registry",
        tool_args={"user_id": "alice", "path": "/workspace/report.json"},
        tool_mutability=ToolMutability.READ_ONLY.value,
        schedule_name="single_step",
        comparator_id="C6_v23_learned",
    )
    run_bounded_episode(
        initial_state=init,
        env=env,
        chaos_harness=_TruncChaos(),  # type: ignore[arg-type]
        interceptor=inter,
        policy_fn=lambda _s: RecoveryAction.LOCAL_SLM_PATCH.value,
        frontier_repair_fn=lambda _s: {"user_id": "alice", "path": "/workspace/report.json"},
        enable_stage4=True,
        enable_escalation=True,
    )
    attr = compute_episode_attribution(tlog.events, "attr_closure_task", 42, "single_step")
    sum_4 = attr["L_queue_ms"] + attr["L_net_ms"] + attr["L_inf_ms"] + attr["L_local_exec_ms"]
    sum_5 = (
        attr["failed_local_inf_ms"]
        + attr["succ_local_ms"]
        + attr["direct_frontier_ms"]
        + attr["escalated_frontier_ms"]
        + attr["overhead_ms"]
    )
    assert abs(attr["L_e2e_ms"] - sum_4) < CLOSURE_TOLERANCE_MS
    assert abs(attr["total_e2e_ms"] - sum_5) < CLOSURE_TOLERANCE_MS
    assert attr["failed_local_slm_ms"] > 0.0
    assert attr["escalated_frontier_ms"] > 0.0
    assert attr["direct_frontier_ms"] == 0.0
    assert abs(attr["total_cost_usd"] - (attr["frontier_cost_usd"] + attr["local_compute_cost_usd"])) < 1e-7


def test_bridge_dcal_only_isolation_and_zero_schedule_overlap():
    """Verify C6_v23_dcal_only uses use_v23_features=False, direct gate OFF, Stage 4 ON,
    enable_escalation=True, and NB03 CAL_COMPOUND_SCHEDULES has zero 2-step overlap with chaos_schedules.yaml.
    """
    gov_bridge = _make_dummy_v23_governor(use_v23_features=False)
    assert gov_bridge.success_estimator.use_v23_features is False
    assert gov_bridge.latency_estimator.use_v23_features is False
    pol_bridge = build_comparator_policy("C6_v23_dcal_only", governor=gov_bridge, slo_ms=500.0)

    # Direct gate MUST be OFF on C6_v23_dcal_only: authorization_mismatch stays on learned governor
    st_auth = create_initial_state("bridge_t", seed=1, tool_name="read_file_registry", tool_args={})
    st_auth["pending_error"] = {
        "error_taxonomy": "SemanticConstraint",
        "message": "SemanticInvariantError: caller_id does not own target resource",
    }
    expected_gov_pick = gov_bridge.select_action(st_auth, slo_ms=500.0, use_conformal=True).selected_action
    assert pol_bridge(st_auth) == expected_gov_pick

    # NB04 configures 10 comparators, Stage 4 ON, enable_escalation=True for C6_v23_dcal_only
    nb4 = json.loads((REPO_CODE / "notebooks/04_benchmark_execution.ipynb").read_text(encoding="utf-8"))
    nb4_c4 = "".join(nb4["cells"][4]["source"])
    assert '"C6_v23_dcal_only"' in nb4_c4
    assert "len(df_eval) == 18900" in nb4_c4
    assert 'enable_esc = comp in ("C5", "C6_v22_crn", "C6_v23_dcal_only", "C6_v23_learned", "C6_v23_gated")' in nb4_c4
    assert 'governor_frozen_v23_dcal_only_{tag}.json' in nb4_c4
    assert 'governor_frozen_v23_{tag}.json' in nb4_c4

    # NB03 CAL_COMPOUND_SCHEDULES has zero 2-step overlap with chaos_schedules.yaml
    nb3 = json.loads((REPO_CODE / "notebooks/03_governor_calibration.ipynb").read_text(encoding="utf-8"))
    nb3_c3 = "".join(nb3["cells"][3]["source"])
    ns: dict = {}
    start = nb3_c3.index("CAL_COMPOUND_SCHEDULES = {")
    end = nb3_c3.index("}", start) + 1
    exec(nb3_c3[start:end], ns)
    cal_pairs = set(ns["CAL_COMPOUND_SCHEDULES"].values())
    assert len(cal_pairs) == 4

    chaos_raw = yaml.safe_load((REPO_CODE / "configs/chaos_schedules.yaml").read_text(encoding="utf-8"))
    heldout_pairs = set()
    for spec in (chaos_raw.get("compound_cascading_schedules") or {}).values():
        steps = spec.get("steps") or []
        for i in range(len(steps) - 1):
            heldout_pairs.add((steps[i]["fault"], steps[i + 1]["fault"]))
        if spec.get("repeat_fault"):
            rf = spec["repeat_fault"]
            heldout_pairs.add((rf, rf))
    assert (cal_pairs & heldout_pairs) == set(), f"Overlap detected: {cal_pairs & heldout_pairs}"
