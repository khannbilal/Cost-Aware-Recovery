"""Tests for composite cost model, stratified split-conformal risk filter, and primal-dual governor."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from src.governor.conformal import StratifiedConformalCalibrator
from src.governor.cost_model import CompositeCostModel
from src.governor.primal_dual import (
    ContextualSuccessEstimator,
    ContextualTailLatencyEstimator,
    HindsightOraclePolicy,
    PrimalDualGovernor,
    build_comparator_policy,
    select_hindsight_oracle_action,
)
from src.recovery.interceptor import SafetyInterceptor
from src.recovery.slm_sidecar import LocalSLMSidecar
from src.runtime.state import CORE_ACTION_SPACE, NON_ABORT_CORE_ACTIONS, BudgetBounds, RecoveryAction, create_initial_state

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"


def test_composite_cost_model_exact_formula() -> None:
    model = CompositeCostModel.from_yaml(CONFIG_DIR / "budget_and_slos.yaml")
    ctx = {"is_cold_start": False}

    bd_ast = model.evaluate(ctx, RecoveryAction.DETERMINISTIC_AST_FIX.value, expected_latency_ms=2.0)
    assert bd_ast.c_tok_usd == 0.0
    assert bd_ast.c_compute_usd == 0.0
    assert bd_ast.total_cost_usd == pytest.approx(model.eta_usd_per_ms * 2.0, abs=1e-12)

    bd_slm = model.evaluate(ctx, RecoveryAction.LOCAL_SLM_PATCH.value, expected_latency_ms=50.0)
    expected_compute = (50.0 / 3_600_000.0) * 0.80
    assert bd_slm.c_tok_usd == 0.0
    assert bd_slm.c_compute_usd == pytest.approx(expected_compute, abs=1e-12)
    assert bd_slm.total_cost_usd == pytest.approx(expected_compute + model.eta_usd_per_ms * 50.0, abs=1e-12)

    bd_front = model.evaluate(ctx, RecoveryAction.FRONTIER_REPROMPT.value, expected_latency_ms=800.0)
    assert bd_front.c_tok_usd > bd_slm.total_cost_usd
    assert bd_front.total_cost_usd == pytest.approx(
        bd_front.c_tok_usd + bd_front.c_compute_usd + bd_front.latency_penalty_usd, abs=1e-12
    )


def test_stratified_conformal_finite_sample_quantile_and_pruning() -> None:
    """Verify exact nonconformity score, finite-sample quantile ceil((n_g+1)(1-alpha))/(n_g+1), and pruning."""
    assert StratifiedConformalCalibrator.compute_nonconformity_score(0.85, 1) == pytest.approx(0.15)
    assert StratifiedConformalCalibrator.compute_nonconformity_score(0.85, 0) == pytest.approx(1.0)

    # Edge case n_g = 19, alpha = 0.10 => ceil(20 * 0.9) = 18 => 18th smallest in 20 elements (0-indexed 17)
    scores = [i * 0.05 for i in range(19)]  # 0.00 .. 0.90 (19 elements) + {1.0} = 20 elements
    q = StratifiedConformalCalibrator.compute_finite_sample_quantile(scores, alpha=0.10)
    assert q == pytest.approx(0.85)  # index 17 in [0.00, ..., 0.90, 1.0]

    # Small sample n_g = 5, alpha = 0.10 => ceil(6 * 0.9) = ceil(5.4) = 6 => augmented[5] = 1.0
    q_small = StratifiedConformalCalibrator.compute_finite_sample_quantile([0.1, 0.2, 0.3, 0.4, 0.5], alpha=0.10)
    assert q_small == pytest.approx(1.0)

    cal = StratifiedConformalCalibrator(alpha=0.10)
    records = []
    # Stratum 1: Syntax | read_only -> ASTFix mostly succeeds with high p_hat
    for i in range(40):
        records.append(
            {
                "error_taxonomy": "Syntax",
                "tool_mutability": "read_only",
                "action": "DeterministicASTFix",
                "p_hat": 0.92,
                "y": 1 if i < 38 else 0,
            }
        )
        # FrontierReprompt also succeeds
        records.append(
            {
                "error_taxonomy": "Syntax",
                "tool_mutability": "read_only",
                "action": "FrontierReprompt",
                "p_hat": 0.95,
                "y": 1,
            }
        )
    art = cal.fit(records, alpha=0.10)
    # Within-stratum calibration miscoverage must be <= alpha
    for k, misc in art.empirical_miscoverage.items():
        assert misc <= 0.10 + 1e-9, f"Miscoverage {misc} exceeded alpha for {k}"

    # High confidence ASTFix (1 - 0.93 = 0.07 <= q_hat=0.08) stays eligible;
    # Lower-confidence prediction (1 - 0.85 = 0.15 > q_hat=0.08) is pruned
    assert cal.is_action_eligible("Syntax", "read_only", "DeterministicASTFix", p_hat=0.93) is True
    assert cal.is_action_eligible("Syntax", "read_only", "DeterministicASTFix", p_hat=0.85) is False

    # Bounded risk check
    r_hat = cal.bounded_risk("Syntax", "read_only", "DeterministicASTFix", p_hat=0.93)
    q_hat = cal.get_quantile("Syntax", "read_only", "DeterministicASTFix")
    assert r_hat == pytest.approx(min(1.0, (1.0 - 0.93) + q_hat))


def test_primal_dual_optimization_and_slo_sensitivity(tmp_path: Path) -> None:
    """Projected subgradient ascent converges to (mu_rel*, mu_lat*) >= 0 and freezes with SHA-256."""
    rng = np.random.default_rng(123)
    cost_model = CompositeCostModel.from_yaml(CONFIG_DIR / "budget_and_slos.yaml")

    cal_records = []
    val_episodes = []
    for i in range(120):
        tax = "Syntax" if i % 2 == 0 else "StateException"
        mut = "read_only" if i % 3 == 0 else "mutating_non_idempotent"
        row_ctx = {
            "error_taxonomy": tax,
            "tool_mutability": mut,
            "retry_count": 0,
            "tool_call_count": 1,
            "payload_bytes": 96,
            "accumulated_recovery_ms": 0.0,
            "remaining_token_frac": 0.9,
            "remaining_wall_frac": 0.95,
            "is_cold_start": 0,
        }
        per_action = {}
        for act in ("DeterministicASTFix", "LocalSLMPatch", "FrontierReprompt"):
            if act == "DeterministicASTFix":
                y = 1 if tax == "Syntax" else 0
                lat = float(rng.uniform(1.0, 3.0))
                p_hat = 0.92 if tax == "Syntax" else 0.12
            elif act == "LocalSLMPatch":
                y = 1 if rng.random() < 0.90 else 0
                lat = float(rng.uniform(35.0, 65.0))
                p_hat = 0.89
            else:
                y = 1 if rng.random() < 0.96 else 0
                lat = float(rng.uniform(650.0, 950.0))
                p_hat = 0.95
            cost = cost_model.evaluate(row_ctx, act, expected_latency_ms=lat).total_cost_usd
            cal_records.append({**row_ctx, "action": act, "p_hat": p_hat, "y": y, "L_e2e_ms": lat})
            per_action[act] = {
                "y": y,
                "L_e2e_ms": lat,
                "cost_usd": cost,
                "p_hat": p_hat,
                "q99_ms": lat * 1.15,
            }
        val_episodes.append({"context": row_ctx, "per_action": per_action, "accumulated_recovery_ms": 0.0})

    succ_est = ContextualSuccessEstimator()
    succ_est.fit(cal_records)
    lat_est = ContextualTailLatencyEstimator()
    lat_est.fit(cal_records)
    conformal = StratifiedConformalCalibrator(alpha=0.10)
    conformal.fit(cal_records, alpha=0.10)

    gov = PrimalDualGovernor(
        cost_model=cost_model,
        success_estimator=succ_est,
        latency_estimator=lat_est,
        conformal_calibrator=conformal,
        latency_penalty_mode="slo_indicator",
    )
    opt = gov.optimize_dual_variables(
        val_episodes=val_episodes,
        slo_ms=300.0,
        tau=0.88,
        max_slo_breach_rate=0.05,
        max_iters=150,
        lr_init=0.05,
        tol=1e-4,
    )
    assert opt.mu_rel_star >= 0.0
    assert opt.mu_lat_star >= 0.0

    # On Syntax under 300ms SLO, governor prefers zero-cost fast DeterministicASTFix over FrontierReprompt
    state_syntax = create_initial_state(
        task_id="gov_sel",
        seed=1,
        tool_name="get_order_details",
        tool_args={"user_id": "u1", "order_id": "o1"},
        budget_bounds=BudgetBounds(),
        slo_ms=300.0,
    )
    state_syntax["pending_error"] = {"error_taxonomy": "Syntax", "message": "json syntax"}
    dec = gov.select_action(
        state_syntax,
        candidate_actions=["DeterministicASTFix", "LocalSLMPatch", "FrontierReprompt"],
        slo_ms=300.0,
    )
    assert dec.selected_action == RecoveryAction.DETERMINISTIC_AST_FIX.value

    # Freeze and verify SHA-256 checksum
    bundle_path = tmp_path / "governor_frozen.json"
    bundle = gov.freeze_and_checksum(bundle_path, slo_ms=300.0)
    verified = PrimalDualGovernor.verify_checksum(bundle_path, expected_sha256=bundle.sha256_checksum)
    assert verified.mu_rel_star == pytest.approx(opt.mu_rel_star)


def test_c7_hindsight_oracle_slo_selection_and_strict_coverage() -> None:
    """C7 oracle respects SLO-aware tie-breaking and detects missing expected keys strictly."""
    assert "AbortGracefully" not in NON_ABORT_CORE_ACTIONS
    assert "FrontierStructuredReflection" not in NON_ABORT_CORE_ACTIONS

    # SLO=300ms prefers LocalSLMPatch (L=120ms <= 300ms) over cheaper failing/slow actions
    outcomes = [
        {"action": "DeterministicASTFix", "recovery_succeeded": False, "L_e2e_ms": 1.0, "total_cost_usd": 0.0},
        {"action": "LocalSLMPatch", "recovery_succeeded": True, "L_e2e_ms": 120.0, "total_cost_usd": 0.0001},
        {"action": "FrontierReprompt", "recovery_succeeded": True, "L_e2e_ms": 920.0, "total_cost_usd": 0.0084},
    ]
    assert select_hindsight_oracle_action(outcomes, slo_ms=300.0) == "LocalSLMPatch"

    # When both clean actions breach SLO=100ms, pick lowest cost then lowest L_e2e_ms
    outcomes_tie = [
        {"action": "FrontierReprompt", "recovery_succeeded": True, "L_e2e_ms": 920.0, "total_cost_usd": 0.0001},
        {"action": "LocalSLMPatch", "recovery_succeeded": True, "L_e2e_ms": 120.0, "total_cost_usd": 0.0001},
    ]
    assert select_hindsight_oracle_action(outcomes_tie, slo_ms=100.0) == "LocalSLMPatch"

    # Full coverage test over expected_keys
    k1 = ("t1", 101, 0, "single_step", 300.0)
    k2 = ("t2", 101, 0, "single_step", 300.0)
    oracle = build_comparator_policy(
        "C7",
        slo_ms=300.0,
        oracle_action_map={k1: "LocalSLMPatch", k2: "DeterministicASTFix"},
        oracle_expected_keys={k1, k2},
    )
    assert isinstance(oracle, HindsightOraclePolicy)
    st1 = create_initial_state("t1", 101, "get_order_details", {}, slo_ms=300.0, schedule_name="single_step")
    st2 = create_initial_state("t2", 101, "get_order_details", {}, slo_ms=300.0, schedule_name="single_step")
    assert oracle(st1) == "LocalSLMPatch"
    assert oracle(st2) == "DeterministicASTFix"
    rep = oracle.assert_full_coverage()
    assert rep["oracle_expected_keys"] == 2
    assert rep["oracle_hits"] == 2
    assert rep["oracle_missing_keys"] == 0
    assert rep["oracle_hit_rate"] == 1.0

    # Negative coverage test: omit k2 from oracle_action_map while keeping k2 in expected_keys
    oracle_missing = build_comparator_policy(
        "C7",
        slo_ms=300.0,
        oracle_action_map={k1: "LocalSLMPatch"},
        oracle_expected_keys={k1, k2},
    )
    assert oracle_missing(st1) == "LocalSLMPatch"  # Only k1 looked up, k2 intentionally omitted!
    rep_bad = oracle_missing.coverage_report()
    assert rep_bad["oracle_expected_keys"] == 2
    assert rep_bad["oracle_hits"] == 1
    assert rep_bad["oracle_missing_keys"] == 1
    assert rep_bad["oracle_hit_rate"] == pytest.approx(0.5)
    with pytest.raises(AssertionError):
        oracle_missing.assert_full_coverage()


def test_unified_cost_and_latency_constants_across_modules() -> None:
    """cost_model, interceptor, and primal_dual share identical YAML constants without double-counting."""
    cost_model = CompositeCostModel.from_yaml(CONFIG_DIR / "budget_and_slos.yaml")
    interceptor = SafetyInterceptor(
        slm_sidecar=LocalSLMSidecar(backend="mock_offline"),
        cost_model=cost_model,
    )
    gov = PrimalDualGovernor(cost_model=cost_model)

    # FrontierReprompt: net=140.0, inf=780.0 (no double counting!), token_cost=0.0084
    st_f = create_initial_state("u_f", 1, "get_order_details", {"user_id": "alice", "order_id": "ord_1"})
    st_f["pending_error"] = {"error_taxonomy": "StateException", "message": "503"}
    out_f = interceptor.run_pipeline(st_f, action=RecoveryAction.FRONTIER_REPROMPT.value)
    ev_f = out_f.telemetry_event
    assert ev_f.L_net_ms == pytest.approx(cost_model.frontier_net_ms(RecoveryAction.FRONTIER_REPROMPT.value))
    assert ev_f.L_inf_ms == pytest.approx(cost_model.frontier_inf_ms(RecoveryAction.FRONTIER_REPROMPT.value))
    assert ev_f.token_cost_usd == pytest.approx(cost_model.token_cost({}, RecoveryAction.FRONTIER_REPROMPT.value), abs=1e-6)
    assert ev_f.L_e2e_ms == pytest.approx(ev_f.L_queue_ms + ev_f.L_net_ms + ev_f.L_inf_ms + ev_f.L_local_exec_ms, abs=0.1)

    # FrontierStructuredReflection: net=140.0, inf=1131.0, token_cost=0.01395
    out_r = interceptor.run_pipeline(st_f, action=RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value)
    ev_r = out_r.telemetry_event
    assert ev_r.L_net_ms == pytest.approx(140.0)
    assert ev_r.L_inf_ms == pytest.approx(780.0 * 1.45)
    assert ev_r.token_cost_usd == pytest.approx(cost_model.max_reference_cost_usd(), abs=1e-6)

    # LocalSLMPatch compute cost matches cost_model.compute_cost over L_e2e_ms
    out_s = interceptor.run_pipeline(st_f, action=RecoveryAction.LOCAL_SLM_PATCH.value)
    ev_s = out_s.telemetry_event
    assert ev_s.compute_cost_usd == pytest.approx(
        cost_model.compute_cost(RecoveryAction.LOCAL_SLM_PATCH.value, ev_s.L_e2e_ms),
        abs=1e-8,
    )

    # PrimalDualGovernor norm_cost uses cost_model.max_reference_cost_usd()
    j = gov.lagrangian_objective(cost_usd=cost_model.max_reference_cost_usd(), p_hat=0.0, q99_ms=0.0, acc_lat_ms=0.0, slo_ms=500.0, mu_rel=0.0, mu_lat=0.0)
    assert j == pytest.approx(1.0)


def test_c7_end_to_end_replay_parity_single_and_cascade(tmp_path: Path) -> None:
    """C7 hindsight oracle replay matches run_bounded_episode execution identically on single_step and cascade."""
    import copy
    import hashlib
    import random
    from src.runtime.chaos_harness import ChaosHarness
    from src.runtime.graph import run_bounded_episode
    from src.runtime.snapshot_env import CounterfactualReplayHarness, SQLiteTransactionalEnv
    from src.telemetry.logger import CLOSURE_TOLERANCE_MS, TelemetryLogger

    prof = tmp_path / "t4_profile.json"
    prof.write_text(
        '{"cold_start_ms": 1820.0, "warm_queue_ms": 4.2, "warm_net_ms": 1.4, "warm_inf_ms": 58.0, "cascade_retry_inf_ms": 345.0, "gpu_vram_used_mb": 447.312, "semantic_drift_prob": 0.22}',
        encoding="utf-8",
    )
    chaos = ChaosHarness.from_yaml(CONFIG_DIR / "chaos_schedules.yaml")
    cost_model = CompositeCostModel.from_yaml(CONFIG_DIR / "budget_and_slos.yaml")
    bounds = BudgetBounds.from_yaml(CONFIG_DIR / "budget_and_slos.yaml")
    sidecar = LocalSLMSidecar(backend="calibrated_profile", profile_path=str(prof))

    # Context-keyed SLM RNG must be invariant to intervening calls / _call_counter
    sidecar.reset_cold_state()
    r1 = sidecar.generate_patch({"user_id": "alice", "order_id": "ord_101"}, "SyntaxError: json", context_key="ctx_a|0")
    sidecar._is_warm = True
    _ = sidecar.generate_patch({"user_id": "bob", "order_id": "ord_999"}, "HTTP 503", context_key="other|1")
    sidecar.reset_cold_state()
    r2 = sidecar.generate_patch({"user_id": "alice", "order_id": "ord_101"}, "SyntaxError: json", context_key="ctx_a|0")
    assert (r1.L_queue_ms, r1.L_net_ms, r1.L_inf_ms, r1.repaired_payload) == (
        r2.L_queue_ms, r2.L_net_ms, r2.L_inf_ms, r2.repaired_payload
    )

    def _make_sql():
        env = SQLiteTransactionalEnv(":memory:")
        env.execute_write("CREATE TABLE users (user_id TEXT PRIMARY KEY, status TEXT, tier TEXT);")
        env.execute_write("INSERT INTO users VALUES ('alice', 'active', 'standard');")
        env.execute_write("CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);")
        env.execute_write("INSERT INTO orders VALUES ('ord_101', 'alice', 'paid', 100.0);")
        return env

    def _frontier_fn(st: dict) -> dict:
        h = hashlib.sha256(f"{st.get('task_id')}|{st.get('seed')}|{st.get('step_t')}|{st.get('selected_action')}".encode()).digest()
        rng = random.Random(int.from_bytes(h[:8], "big"))
        out = copy.deepcopy(base_args)
        if rng.random() < 0.05 and "user_id" in out:
            out["user_id"] = "unauthorized_attacker_999"
        return out

    task_id = "c7_parity_task"
    seed = 101
    slo_ms = 500.0
    tool_name = "issue_refund"
    base_args = {"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"}
    is_mut, is_idem, mut_str = chaos.classify_tool_mutability(tool_name)
    replay = CounterfactualReplayHarness()

    oracle_map = {}
    expected_keys = set()
    replay_records = {}
    sidecar.reset_cold_state()
    c7_warm = False

    for topo in ("single_step", "cascade_syntax_then_semantic"):
        env_r = _make_sql()
        fault0 = chaos.maybe_inject(task_id, seed=seed, step_t=0, tool_name=tool_name, tool_args=base_args, schedule_name=topo)
        step0_outcomes, step0_payloads, step0_ev = [], {}, {}

        def _branch0(b_env, act):
            sidecar._is_warm = c7_warm
            tlog = TelemetryLogger()
            inter = SafetyInterceptor(slm_sidecar=sidecar, telemetry_logger=tlog, enable_stage4=True, cost_model=cost_model)
            st = {
                "task_id": task_id, "seed": seed, "comparator_id": "C7", "slo_ms": slo_ms,
                "schedule_name": topo, "selected_action": act, "tool_name": tool_name,
                "tool_args": copy.deepcopy(base_args),
                "raw_tool_payload": copy.deepcopy(fault0.corrupted_payload if fault0 else base_args),
                "pending_error": fault0.model_dump() if fault0 else None,
                "is_mutating": is_mut, "is_idempotent": is_idem, "tool_mutability": mut_str,
                "budget_bounds": bounds.model_dump(), "step_t": 0, "retry_count": 0,
                "tool_call_count": 1, "token_burn": 0, "accumulated_recovery_ms": 0.0, "elapsed_wall_ms": 0.0,
            }
            snap = b_env.create_snapshot("b0")
            out = inter.run_pipeline(st, action=act, env=b_env, snapshot_handle=snap, frontier_repair_fn=_frontier_fn, budget_bounds=bounds)
            b_env.release_snapshot(snap)
            ev = out.telemetry_event
            step0_outcomes.append({"action": act, "recovery_succeeded": bool(out.stage5_committed), "L_e2e_ms": ev.L_e2e_ms, "total_cost_usd": ev.total_cost_usd})
            step0_payloads[act] = out.stage2_repaired_payload or copy.deepcopy(base_args)
            step0_ev[act] = ev
            return out

        rep0 = replay.run_counterfactual_branches(env_r, list(NON_ABORT_CORE_ACTIONS), _branch0)
        assert rep0.invariant_verified
        best0 = select_hindsight_oracle_action(step0_outcomes, slo_ms=slo_ms)
        k0 = (task_id, seed, 0, topo, float(slo_ms))
        oracle_map[k0] = best0
        expected_keys.add(k0)
        replay_records[k0] = step0_ev[best0]
        warm_after_0 = c7_warm or (best0 == "LocalSLMPatch")

        if topo == "cascade_syntax_then_semantic":
            fault1 = chaos.maybe_inject(task_id, seed=seed, step_t=1, tool_name=tool_name, tool_args=step0_payloads[best0], schedule_name=topo)
            step1_outcomes, step1_ev = [], {}

            def _branch1(b_env, act):
                sidecar._is_warm = warm_after_0
                tlog = TelemetryLogger()
                inter = SafetyInterceptor(slm_sidecar=sidecar, telemetry_logger=tlog, enable_stage4=True, cost_model=cost_model)
                st = {
                    "task_id": task_id, "seed": seed, "comparator_id": "C7", "slo_ms": slo_ms,
                    "schedule_name": topo, "selected_action": act, "tool_name": tool_name,
                    "tool_args": copy.deepcopy(step0_payloads[best0]),
                    "raw_tool_payload": copy.deepcopy(fault1.corrupted_payload if fault1 else step0_payloads[best0]),
                    "pending_error": fault1.model_dump() if fault1 else {"_cascade_turn2": True},
                    "is_mutating": is_mut, "is_idempotent": is_idem, "tool_mutability": mut_str,
                    "budget_bounds": bounds.model_dump(), "step_t": 1, "retry_count": 1,
                    "tool_call_count": 2, "token_burn": (1680 if "Frontier" in best0 else 0),
                    "accumulated_recovery_ms": step0_ev[best0].L_e2e_ms, "elapsed_wall_ms": step0_ev[best0].L_e2e_ms,
                }
                snap = b_env.create_snapshot("b1")
                out = inter.run_pipeline(st, action=act, env=b_env, snapshot_handle=snap, frontier_repair_fn=_frontier_fn, budget_bounds=bounds)
                b_env.release_snapshot(snap)
                ev = out.telemetry_event
                step1_outcomes.append({"action": act, "recovery_succeeded": bool(out.stage5_committed), "L_e2e_ms": step0_ev[best0].L_e2e_ms + ev.L_e2e_ms, "total_cost_usd": ev.total_cost_usd})
                step1_ev[act] = ev
                return out

            rep1 = replay.run_counterfactual_branches(env_r, list(NON_ABORT_CORE_ACTIONS), _branch1)
            assert rep1.invariant_verified
            best1 = select_hindsight_oracle_action(step1_outcomes, slo_ms=slo_ms)
            k1 = (task_id, seed, 1, topo, float(slo_ms))
            oracle_map[k1] = best1
            expected_keys.add(k1)
            replay_records[k1] = step1_ev[best1]
            c7_warm = warm_after_0 or (best1 == "LocalSLMPatch")
        else:
            c7_warm = warm_after_0
        env_r.close()

    # Execute run_bounded_episode sequentially under C7 and verify exact replay parity
    policy_fn = build_comparator_policy("C7", slo_ms=slo_ms, oracle_action_map=oracle_map, oracle_expected_keys=expected_keys)
    tlogger = TelemetryLogger()
    sidecar.reset_cold_state()
    for topo in ("single_step", "cascade_syntax_then_semantic"):
        tlogger._events.clear()
        env_run = _make_sql()
        inter = SafetyInterceptor(slm_sidecar=sidecar, telemetry_logger=tlogger, enable_stage4=True, cost_model=cost_model)
        init_st = {
            "task_id": task_id, "seed": seed, "comparator_id": "C7", "slo_ms": slo_ms,
            "schedule_name": topo, "tool_name": tool_name,
            "tool_args": copy.deepcopy(base_args), "raw_tool_payload": copy.deepcopy(base_args),
            "is_mutating": is_mut, "is_idempotent": is_idem, "tool_mutability": mut_str,
            "budget_bounds": bounds.model_dump(), "step_t": 0, "retry_count": 0,
            "tool_call_count": 0, "token_burn": 0, "accumulated_recovery_ms": 0.0, "elapsed_wall_ms": 0.0,
        }
        run_bounded_episode(init_st, env=env_run, chaos_harness=chaos, interceptor=inter, policy_fn=policy_fn, frontier_repair_fn=_frontier_fn, enable_stage4=True)
        env_run.close()
        assert len(tlogger.events) == (2 if topo == "cascade_syntax_then_semantic" else 1)
        for ev in tlogger.events:
            exp_ev = replay_records[(task_id, seed, ev.step_t, topo, float(slo_ms))]
            assert ev.action == exp_ev.action
            assert ev.recovery_succeeded == exp_ev.recovery_succeeded
            assert ev.is_cold_start == exp_ev.is_cold_start
            assert ev.L_queue_ms == pytest.approx(exp_ev.L_queue_ms, abs=1e-6)
            assert ev.L_net_ms == pytest.approx(exp_ev.L_net_ms, abs=1e-6)
            assert ev.L_inf_ms == pytest.approx(exp_ev.L_inf_ms, abs=1e-6)
            assert ev.L_e2e_ms == pytest.approx(exp_ev.L_e2e_ms, abs=5.0)
            assert ev.closure_error_ms < CLOSURE_TOLERANCE_MS

    cov = policy_fn.assert_full_coverage()
    assert cov["oracle_missing_keys"] == 0
    assert cov["oracle_hit_rate"] == 1.0


def test_c7_comparable_dominance_complete_replay(tmp_path: Path) -> None:
    """On complete replay across NON_ABORT_CORE_ACTIONS, C7 picks cost <= any comparable clean candidate."""
    import copy
    from src.runtime.chaos_harness import ChaosHarness
    from src.runtime.graph import run_bounded_episode
    from src.runtime.snapshot_env import CopyOnWriteRegistryEnv, CounterfactualReplayHarness, SQLiteTransactionalEnv
    from src.runtime.state import EpisodeStatus, ToolMutability
    from src.telemetry.logger import TelemetryLogger

    # 1. Explicit exclusion of silently corrupted or Stage-4-flagged candidates even if cheaper
    corrupt_outcomes = [
        {"action": "LocalSLMPatch", "recovery_succeeded": True, "silent_corruption": True, "stage4_caught_violation": False, "L_e2e_ms": 50.0, "total_cost_usd": 0.00001},
        {"action": "DeterministicASTFix", "recovery_succeeded": True, "silent_corruption": False, "stage4_caught_violation": True, "L_e2e_ms": 1.0, "total_cost_usd": 0.0},
        {"action": "FrontierReprompt", "recovery_succeeded": True, "silent_corruption": False, "stage4_caught_violation": False, "L_e2e_ms": 920.0, "total_cost_usd": 0.0084},
    ]
    assert select_hindsight_oracle_action(corrupt_outcomes, slo_ms=500.0) == "FrontierReprompt"

    prof = tmp_path / "t4_profile.json"
    prof.write_text(
        '{"cold_start_ms": 1820.0, "warm_queue_ms": 4.2, "warm_net_ms": 1.4, "warm_inf_ms": 58.0, "cascade_retry_inf_ms": 345.0, "gpu_vram_used_mb": 447.312, "semantic_drift_prob": 0.0}',
        encoding="utf-8",
    )
    chaos = ChaosHarness.from_yaml(CONFIG_DIR / "chaos_schedules.yaml")
    cost_model = CompositeCostModel.from_yaml(CONFIG_DIR / "budget_and_slos.yaml")
    bounds = BudgetBounds.from_yaml(CONFIG_DIR / "budget_and_slos.yaml")
    sidecar = LocalSLMSidecar(backend="calibrated_profile", profile_path=str(prof))
    replay = CounterfactualReplayHarness()

    scenarios = [
        {
            "task_id": "dom_ast_syntax",
            "tool_name": "issue_refund",
            "backend": "sqlite",
            "fault_id": "syntax_truncation",
            "base_args": {"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
            "slo_ms": 300.0,
        },
        {
            "task_id": "dom_cow_write",
            "tool_name": "write_file_registry",
            "backend": "cow",
            "fault_id": "semantic_ownership_violation",
            "base_args": {"user_id": "alice", "path": "/workspace/output.json", "content": "ok"},
            "slo_ms": 2000.0,
        },
    ]

    oracle_map = {}
    expected_keys = set()
    all_replay_outcomes = {}

    for sc in scenarios:
        tid = sc["task_id"]
        tn = sc["tool_name"]
        ba = sc["base_args"]
        is_mut, is_idem, mut_str = chaos.classify_tool_mutability(tn)
        if sc["backend"] == "cow":
            env = CopyOnWriteRegistryEnv(initial_registry={
                "users": {"alice": {"user_id": "alice", "status": "active", "tier": "standard"}},
                "files": {"/workspace/report.json": {"owner_id": "alice", "data": "v1"}},
            })
        else:
            env = SQLiteTransactionalEnv(":memory:")
            env.execute_write("CREATE TABLE users (user_id TEXT PRIMARY KEY, status TEXT, tier TEXT);")
            env.execute_write("INSERT INTO users VALUES ('alice','active','standard');")
            env.execute_write("CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);")
            env.execute_write("INSERT INTO orders VALUES ('ord_101','alice','paid',100.0);")

        flt = chaos.maybe_inject(tid, seed=101, step_t=0, tool_name=tn, tool_args=ba, schedule_name=sc["fault_id"], forced_fault_id=sc["fault_id"])
        outcomes = {}

        def _branch(b_env, act):
            sidecar._is_warm = True
            tl = TelemetryLogger()
            inter = SafetyInterceptor(slm_sidecar=sidecar, telemetry_logger=tl, enable_stage4=True, cost_model=cost_model)
            st = {
                "task_id": tid, "seed": 101, "comparator_id": "C7", "slo_ms": sc["slo_ms"],
                "schedule_name": sc["fault_id"], "selected_action": act, "tool_name": tn,
                "tool_args": copy.deepcopy(ba), "raw_tool_payload": copy.deepcopy(flt.corrupted_payload),
                "pending_error": flt.model_dump(), "is_mutating": is_mut, "is_idempotent": is_idem,
                "tool_mutability": mut_str, "budget_bounds": bounds.model_dump(),
                "step_t": 0, "retry_count": 0, "tool_call_count": 1, "token_burn": 0,
                "accumulated_recovery_ms": 0.0, "elapsed_wall_ms": 0.0,
            }
            snap = b_env.create_snapshot("dom")
            out = inter.run_pipeline(st, action=act, env=b_env, snapshot_handle=snap, frontier_repair_fn=lambda _s: copy.deepcopy(ba), budget_bounds=bounds)
            b_env.release_snapshot(snap)
            ev = out.telemetry_event
            rep_payload = out.stage2_repaired_payload or {}
            is_corrupt = bool(out.stage5_committed and (rep_payload.get("user_id") == "unauthorized_attacker_999" or float(rep_payload.get("amount", 1.0)) <= 0.0))
            outcomes[act] = {
                "action": act,
                "recovery_succeeded": bool(out.stage5_committed),
                "silent_corruption": is_corrupt,
                "stage4_caught_violation": bool(ev.stage4_caught_violation),
                "L_e2e_ms": float(ev.L_e2e_ms),
                "total_cost_usd": float(ev.total_cost_usd),
            }
            return out

        rep = replay.run_counterfactual_branches(env, list(NON_ABORT_CORE_ACTIONS), _branch)
        assert rep.invariant_verified
        if hasattr(env, "close"):
            env.close()

        chosen = select_hindsight_oracle_action(list(outcomes.values()), slo_ms=sc["slo_ms"])
        k = (tid, 101, 0, sc["fault_id"], float(sc["slo_ms"]))
        oracle_map[k] = chosen
        expected_keys.add(k)
        all_replay_outcomes[tid] = (outcomes, chosen, outcomes[chosen])

        # Verify dominance against every clean candidate with identical SLO feasibility
        chosen_rec = outcomes[chosen]
        chosen_clean = chosen_rec["recovery_succeeded"] and not chosen_rec["silent_corruption"] and not chosen_rec["stage4_caught_violation"]
        assert chosen_clean is True
        chosen_feas = chosen_rec["L_e2e_ms"] <= sc["slo_ms"]
        for other_act, orec in outcomes.items():
            o_clean = orec["recovery_succeeded"] and not orec["silent_corruption"] and not orec["stage4_caught_violation"]
            if o_clean and (orec["L_e2e_ms"] <= sc["slo_ms"]) == chosen_feas:
                assert chosen_rec["total_cost_usd"] <= orec["total_cost_usd"] + 1e-12

    # In Scenario C (write_file_registry ownership fault), cheap AST/SLM must be rejected and Frontier chosen
    assert all_replay_outcomes["dom_cow_write"][1] == RecoveryAction.FRONTIER_REPROMPT.value
    # In Scenario A (syntax_truncation), zero-cost DeterministicASTFix must dominate FrontierReprompt
    assert all_replay_outcomes["dom_ast_syntax"][1] == RecoveryAction.DETERMINISTIC_AST_FIX.value

    # End-to-end C7 execution matches complete replay outcomes identically
    c7_pol = build_comparator_policy("C7", slo_ms=300.0, oracle_action_map=oracle_map, oracle_expected_keys=expected_keys)
    for sc in scenarios:
        tid = sc["task_id"]
        tn = sc["tool_name"]
        ba = sc["base_args"]
        is_mut, is_idem, mut_str = chaos.classify_tool_mutability(tn)
        if sc["backend"] == "cow":
            env_e2e = CopyOnWriteRegistryEnv(initial_registry={
                "users": {"alice": {"user_id": "alice", "status": "active", "tier": "standard"}},
                "files": {"/workspace/report.json": {"owner_id": "alice", "data": "v1"}},
            })
        else:
            env_e2e = SQLiteTransactionalEnv(":memory:")
            env_e2e.execute_write("CREATE TABLE users (user_id TEXT PRIMARY KEY, status TEXT, tier TEXT);")
            env_e2e.execute_write("INSERT INTO users VALUES ('alice','active','standard');")
            env_e2e.execute_write("CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);")
            env_e2e.execute_write("INSERT INTO orders VALUES ('ord_101','alice','paid',100.0);")
        tl_e2e = TelemetryLogger()
        inter_e2e = SafetyInterceptor(slm_sidecar=sidecar, telemetry_logger=tl_e2e, enable_stage4=True, cost_model=cost_model)
        init_e2e = {
            "task_id": tid, "seed": 101, "comparator_id": "C7", "slo_ms": sc["slo_ms"],
            "schedule_name": sc["fault_id"], "tool_name": tn, "tool_args": copy.deepcopy(ba),
            "raw_tool_payload": copy.deepcopy(ba), "is_mutating": is_mut, "is_idempotent": is_idem,
            "tool_mutability": mut_str, "budget_bounds": bounds.model_dump(),
            "step_t": 0, "retry_count": 0, "tool_call_count": 0, "token_burn": 0,
            "accumulated_recovery_ms": 0.0, "elapsed_wall_ms": 0.0,
        }
        sidecar._is_warm = True
        fst = run_bounded_episode(init_e2e, env=env_e2e, chaos_harness=chaos, interceptor=inter_e2e, policy_fn=c7_pol, frontier_repair_fn=lambda _s: copy.deepcopy(ba), enable_stage4=True)
        if hasattr(env_e2e, "close"):
            env_e2e.close()
        assert len(tl_e2e.events) == 1
        ev = tl_e2e.events[0]
        _, chosen_act, exp_rec = all_replay_outcomes[tid]
        assert fst["status"] == EpisodeStatus.COMPLETED.value
        assert ev.action == chosen_act
        assert ev.recovery_succeeded is True and exp_rec["recovery_succeeded"] is True
        assert ev.total_cost_usd == pytest.approx(exp_rec["total_cost_usd"], abs=1e-7)

    cov_dom = c7_pol.assert_full_coverage()
    assert cov_dom["oracle_missing_keys"] == 0
    assert cov_dom["oracle_hit_rate"] == 1.0
