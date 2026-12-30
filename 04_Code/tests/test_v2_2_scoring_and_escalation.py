"""Regression tests for System 1 v2.2 per-commit scoring and policy-gated escalation."""

from __future__ import annotations

import copy
from pathlib import Path

from src.recovery.interceptor import SafetyInterceptor
from src.recovery.slm_sidecar import LocalSLMSidecar
from src.runtime.chaos_harness import ChaosFault
from src.runtime.graph import run_bounded_episode
from src.runtime.snapshot_env import CopyOnWriteRegistryEnv, SQLiteTransactionalEnv
from src.runtime.state import (
    BudgetBounds,
    EpisodeStatus,
    RecoveryAction,
    ToolMutability,
    create_initial_state,
)
from src.telemetry.logger import CLOSURE_TOLERANCE_MS, TelemetryLogger


def _make_cow_env() -> CopyOnWriteRegistryEnv:
    return CopyOnWriteRegistryEnv(
        initial_registry={
            "users": {"alice": {"user_id": "alice", "status": "active", "tier": "standard"}},
            "orders": {
                "ord_101": {"order_id": "ord_101", "user_id": "alice", "status": "paid", "total_paid": 100.0},
                "ord_102": {"order_id": "ord_102", "user_id": "alice", "status": "processing", "total_paid": 80.0},
            },
            "accounts": {
                "acct_1": {"account_id": "acct_1", "owner_id": "alice", "balance": 500.0},
                "acct_2": {"account_id": "acct_2", "owner_id": "bob", "balance": 100.0},
            },
            "flights": {
                "res_901": {"record_id": "res_901", "user_id": "alice", "status": "confirmed", "kind": "reservation"},
                "fl_303": {"record_id": "fl_303", "user_id": "alice", "status": "open", "kind": "flight"},
            },
            "telecom_plans": {"line_555": {"line_id": "line_555", "user_id": "alice", "plan": "unlimited"}},
            "files": {"/workspace/report.json": {"owner_id": "alice", "data": "v1"}},
        }
    )


def _make_sqlite_env() -> SQLiteTransactionalEnv:
    env = SQLiteTransactionalEnv(":memory:")
    env.execute_write("CREATE TABLE users (user_id TEXT PRIMARY KEY, status TEXT, tier TEXT);")
    env.execute_write("INSERT INTO users VALUES ('alice', 'active', 'standard');")
    env.execute_write("CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);")
    env.execute_write(
        "INSERT INTO orders VALUES ('ord_101', 'alice', 'paid', 100.0), ('ord_102', 'alice', 'processing', 80.0);"
    )
    env.execute_write("CREATE TABLE accounts (account_id TEXT PRIMARY KEY, owner_id TEXT, balance REAL);")
    env.execute_write("INSERT INTO accounts VALUES ('acct_1', 'alice', 500.0), ('acct_2', 'bob', 100.0);")
    env.execute_write("CREATE TABLE flights (record_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, kind TEXT);")
    env.execute_write(
        "INSERT INTO flights VALUES ('res_901', 'alice', 'confirmed', 'reservation'), ('fl_303', 'alice', 'open', 'flight');"
    )
    env.execute_write("CREATE TABLE telecom_plans (line_id TEXT PRIMARY KEY, user_id TEXT, plan TEXT);")
    env.execute_write("INSERT INTO telecom_plans VALUES ('line_555', 'alice', 'unlimited');")
    return env


def _score_episode(ep_events, final_st, topo: str) -> dict:
    silent_corrupt = any(bool(e.metadata.get("committed_invariant_violated", False)) for e in ep_events)
    ro_viol = any(bool(e.metadata.get("read_only_invariant_violation", False)) for e in ep_events)
    mut_sc = any(bool(e.metadata.get("mutating_silent_corruption", False)) for e in ep_events)
    events_by_step: dict[int, list] = {}
    for ev in ep_events:
        events_by_step.setdefault(int(ev.step_t), []).append(ev)
    all_steps_recovered = bool(events_by_step) and all(
        bool(step_evs[-1].recovery_succeeded)
        and not bool(step_evs[-1].metadata.get("committed_invariant_violated", False))
        for step_evs in events_by_step.values()
    )
    if topo == "cascade_syntax_then_semantic":
        all_steps_recovered = all_steps_recovered and (0 in events_by_step) and (1 in events_by_step)
    succeeded = bool(
        final_st.get("status") == EpisodeStatus.COMPLETED.value
        and not silent_corrupt
        and all_steps_recovered
    )
    return {
        "silent_corruption": silent_corrupt,
        "read_only_invariant_violation": ro_viol,
        "mutating_silent_corruption": mut_sc,
        "all_steps_recovered": all_steps_recovered,
        "recovery_succeeded": succeeded,
    }


class _FixedChaos:
    def __init__(self, faults_by_step: dict[int, ChaosFault]) -> None:
        self._faults = faults_by_step

    def maybe_inject(self, task_id, seed, step_t, tool_name, tool_args, schedule_name="single_step"):
        return self._faults.get(int(step_t))


def test_c5_turn0_readonly_fk_violation_not_masked_by_clean_turn1():
    """C5 (Stage 4 OFF): Turn-0 truncated FK commit on read_file_registry must remain
    scored as silent_corruption=True and read_only_invariant_violation=True even when
    Turn-1 FrontierReprompt overwrites final tool_args cleanly.
    """
    env = _make_cow_env()
    tlog = TelemetryLogger()
    inter = SafetyInterceptor(
        slm_sidecar=LocalSLMSidecar(backend="mock_offline"),
        telemetry_logger=tlog,
        enable_stage4=False,
    )
    chaos = _FixedChaos(
        {
            0: ChaosFault(
                fault_id="syntax_truncation",
                fault_type="truncated_json",
                error_taxonomy="Syntax",
                message="Truncated JSON payload",
                corrupted_payload='{"user_id": "alice", "path": "/workspace/report.jso',
            ),
            1: ChaosFault(
                fault_id="semantic_ownership_violation",
                fault_type="ownership_violation",
                error_taxonomy="SemanticConstraint",
                message="Unauthorized caller",
                corrupted_payload={"user_id": "unauthorized_attacker_999", "path": "/workspace/report.json"},
            ),
        }
    )

    def _policy(st):
        return (
            RecoveryAction.LOCAL_SLM_PATCH.value
            if int(st.get("step_t", 0)) == 0
            else RecoveryAction.FRONTIER_REPROMPT.value
        )

    init = create_initial_state(
        task_id="c5_mask_test",
        seed=101,
        tool_name="read_file_registry",
        tool_args={"user_id": "alice", "path": "/workspace/report.json"},
        tool_mutability=ToolMutability.READ_ONLY.value,
        is_mutating=False,
        is_idempotent=True,
        schedule_name="cascade_syntax_then_semantic",
        comparator_id="C5",
    )
    final_st = run_bounded_episode(
        initial_state=init,
        env=env,
        chaos_harness=chaos,  # type: ignore[arg-type]
        interceptor=inter,
        policy_fn=_policy,
        frontier_repair_fn=lambda _s: {"user_id": "alice", "path": "/workspace/report.json"},
        enable_stage4=False,
        enable_escalation=True,
    )
    assert final_st["status"] == EpisodeStatus.COMPLETED.value
    assert final_st["tool_args"]["path"] == "/workspace/report.json"

    score = _score_episode(tlog.events, final_st, "cascade_syntax_then_semantic")
    assert score["silent_corruption"] is True
    assert score["read_only_invariant_violation"] is True
    assert score["mutating_silent_corruption"] is False
    assert score["recovery_succeeded"] is False
    turn0 = [e for e in tlog.events if e.step_t == 0][0]
    viol_ids = [v["invariant_id"] for v in turn0.metadata["committed_invariant_violations"]]
    assert "FK_FILE_EXISTS" in viol_ids


def test_per_commit_scoring_preserves_pre_commit_violations_after_state_changes():
    """Verify per-commit scoring evaluates strictly against each turn's pre-commit env
    snapshot for both mutating tools and read-only tools whose missing row appears later.
    """
    # Part 1: Mutating tool commits unauthorized caller on Turn 0 under C5, then clean Turn 1 mutates DB
    sql_env = _make_sqlite_env()
    tlog_m = TelemetryLogger()
    inter_m = SafetyInterceptor(telemetry_logger=tlog_m, enable_stage4=False)
    chaos_m = _FixedChaos(
        {
            0: ChaosFault(
                fault_id="semantic_ownership_violation",
                fault_type="ownership_violation",
                error_taxonomy="SemanticConstraint",
                message="Unauthorized caller",
                corrupted_payload={"user_id": "unauthorized_attacker_999", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
            ),
            1: ChaosFault(
                fault_id="semantic_ownership_violation",
                fault_type="ownership_violation",
                error_taxonomy="SemanticConstraint",
                message="Unauthorized caller",
                corrupted_payload={"user_id": "unauthorized_attacker_999", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
            ),
        }
    )
    writes: list[dict] = []

    def _mut_tool(args, env_obj):
        writes.append(copy.deepcopy(args))
        return {"ok": True, "args": args}

    init_m = create_initial_state(
        task_id="mut_precommit_test",
        seed=1,
        tool_name="issue_refund",
        tool_args={"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
        tool_mutability=ToolMutability.MUTATING_NON_IDEMPOTENT.value,
        is_mutating=True,
        is_idempotent=False,
        schedule_name="cascade_syntax_then_semantic",
        comparator_id="C5",
    )
    final_m = run_bounded_episode(
        initial_state=init_m,
        env=sql_env,
        chaos_harness=chaos_m,  # type: ignore[arg-type]
        interceptor=inter_m,
        policy_fn=lambda st: (
            RecoveryAction.LOCAL_SLM_PATCH.value
            if int(st.get("step_t", 0)) == 0
            else RecoveryAction.FRONTIER_REPROMPT.value
        ),
        tool_handler=_mut_tool,
        frontier_repair_fn=lambda _s: {"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
        enable_stage4=False,
        enable_escalation=True,
    )
    # Tool executed once per committed turn (no re-execution during scoring)
    assert len(writes) == 2
    score_m = _score_episode(tlog_m.events, final_m, "cascade_syntax_then_semantic")
    assert score_m["silent_corruption"] is True
    assert score_m["mutating_silent_corruption"] is True
    assert score_m["read_only_invariant_violation"] is False
    sql_env.close()

    # Part 2: Read-only Turn-0 checks missing order; Turn-1 inserts that order; Turn-0 stays violated
    sql_env2 = _make_sqlite_env()
    tlog_r = TelemetryLogger()
    inter_r = SafetyInterceptor(telemetry_logger=tlog_r, enable_stage4=False)
    chaos_r = _FixedChaos(
        {
            0: ChaosFault(
                fault_id="missing_fk",
                fault_type="missing_fk",
                error_taxonomy="SemanticConstraint",
                message="Missing order",
                corrupted_payload={"user_id": "alice", "order_id": "ord_999"},
            ),
            1: ChaosFault(
                fault_id="missing_fk",
                fault_type="missing_fk",
                error_taxonomy="SemanticConstraint",
                message="Missing order",
                corrupted_payload={"user_id": "alice", "order_id": "ord_999"},
            ),
        }
    )

    def _insert_on_turn1(args, env_obj):
        env_obj.execute_write(
            "INSERT OR IGNORE INTO orders VALUES ('ord_999', 'alice', 'paid', 50.0);"
        )
        return {"ok": True}

    init_r = create_initial_state(
        task_id="ro_precommit_test",
        seed=2,
        tool_name="get_order_details",
        tool_args={"user_id": "alice", "order_id": "ord_101"},
        tool_mutability=ToolMutability.READ_ONLY.value,
        is_mutating=False,
        is_idempotent=True,
        schedule_name="cascade_syntax_then_semantic",
        comparator_id="C5",
    )
    final_r = run_bounded_episode(
        initial_state=init_r,
        env=sql_env2,
        chaos_harness=chaos_r,  # type: ignore[arg-type]
        interceptor=inter_r,
        policy_fn=lambda st: (
            RecoveryAction.LOCAL_SLM_PATCH.value
            if int(st.get("step_t", 0)) == 0
            else RecoveryAction.FRONTIER_REPROMPT.value
        ),
        tool_handler=_insert_on_turn1,
        frontier_repair_fn=lambda _s: {"user_id": "alice", "order_id": "ord_999"},
        enable_stage4=False,
        enable_escalation=True,
    )
    score_r = _score_episode(tlog_r.events, final_r, "cascade_syntax_then_semantic")
    # Turn 0 ran when ord_999 did NOT exist yet (even though Turn 1 inserted it!)
    t0_ev = [e for e in tlog_r.events if e.step_t == 0][0]
    assert t0_ev.metadata["read_only_invariant_violation"] is True
    assert score_r["silent_corruption"] is True
    assert score_r["read_only_invariant_violation"] is True
    sql_env2.close()


def test_c6_stage4_rejection_escalates_cleanly_single_step_and_cascade():
    """Verify Stage 4 rejection triggers FrontierReprompt escalation on single_step,
    cascade Turn 0, and cascade Turn 1, preserving step_t, counting both attempts,
    and keeping 4-component latency closure < 0.1 ms.
    """
    cases = [
        (
            "single_step",
            {
                0: ChaosFault(
                    fault_id="syntax_truncation",
                    fault_type="truncated_json",
                    error_taxonomy="Syntax",
                    message="Truncated path",
                    corrupted_payload='{"user_id": "alice", "path": "/workspace/report.jso',
                )
            },
            lambda _s: RecoveryAction.LOCAL_SLM_PATCH.value,
            1,
        ),
        (
            "cascade_syntax_then_semantic",
            {
                0: ChaosFault(
                    fault_id="syntax_truncation",
                    fault_type="truncated_json",
                    error_taxonomy="Syntax",
                    message="Truncated path",
                    corrupted_payload='{"user_id": "alice", "path": "/workspace/report.jso',
                ),
                1: ChaosFault(
                    fault_id="semantic_ownership_violation",
                    fault_type="ownership_violation",
                    error_taxonomy="SemanticConstraint",
                    message="Unauthorized caller",
                    corrupted_payload={"user_id": "unauthorized_attacker_999", "path": "/workspace/report.json"},
                ),
            },
            # LocalSLMPatch fails Stage 4 on BOTH Turn 0 (truncated FK) and Turn 1 (ownership)
            lambda _s: RecoveryAction.LOCAL_SLM_PATCH.value,
            2,
        ),
    ]
    for topo, faults, pol, expected_escalations in cases:
        env = _make_cow_env()
        tlog = TelemetryLogger()
        inter = SafetyInterceptor(
            slm_sidecar=LocalSLMSidecar(backend="mock_offline"),
            telemetry_logger=tlog,
            enable_stage4=True,
        )
        chaos_calls: list[int] = []

        class _CountingChaos:
            def maybe_inject(self, task_id, seed, step_t, tool_name, tool_args, schedule_name="single_step"):
                chaos_calls.append(int(step_t))
                return faults.get(int(step_t))

        init = create_initial_state(
            task_id=f"c6_esc_{topo}",
            seed=101,
            tool_name="read_file_registry",
            tool_args={"user_id": "alice", "path": "/workspace/report.json"},
            tool_mutability=ToolMutability.READ_ONLY.value,
            is_mutating=False,
            is_idempotent=True,
            schedule_name=topo,
            comparator_id="C6",
        )
        final_st = run_bounded_episode(
            initial_state=init,
            env=env,
            chaos_harness=_CountingChaos(),  # type: ignore[arg-type]
            interceptor=inter,
            policy_fn=pol,
            frontier_repair_fn=lambda _s: {"user_id": "alice", "path": "/workspace/report.json"},
            enable_stage4=True,
            enable_escalation=True,
        )
        assert final_st["status"] == EpisodeStatus.COMPLETED.value
        assert final_st["total_escalations"] == expected_escalations
        # ChaosHarness must NOT be re-invoked during intra-step escalation
        assert chaos_calls == sorted(faults.keys())
        # Both rejected local and escalated Frontier attempts are logged for each step
        for s_idx in faults:
            step_evs = [e for e in tlog.events if e.step_t == s_idx]
            assert len(step_evs) == 2
            assert step_evs[0].action == RecoveryAction.LOCAL_SLM_PATCH.value
            assert step_evs[0].recovery_succeeded is False
            assert step_evs[0].stage4_caught_violation is True
            assert step_evs[1].action == RecoveryAction.FRONTIER_REPROMPT.value
            assert step_evs[1].recovery_succeeded is True
            assert step_evs[1].closure_error_ms < CLOSURE_TOLERANCE_MS
        score = _score_episode(tlog.events, final_st, topo)
        assert score["recovery_succeeded"] is True
        assert score["silent_corruption"] is False
        # Total episode cost and latency include BOTH rejected SLM and escalated Frontier
        assert sum(e.total_cost_usd for e in tlog.events) > sum(
            e.total_cost_usd for e in tlog.events if e.action == RecoveryAction.FRONTIER_REPROMPT.value
        )


def test_c2_baseline_remains_non_escalating_pure_ast():
    """C2 (pure AST baseline, enable_escalation=False) must execute zero Frontier calls."""
    env = _make_sqlite_env()
    tlog = TelemetryLogger()
    inter = SafetyInterceptor(telemetry_logger=tlog, enable_stage4=True)
    chaos = _FixedChaos(
        {
            0: ChaosFault(
                fault_id="semantic_ownership_violation",
                fault_type="ownership_violation",
                error_taxonomy="SemanticConstraint",
                message="Unauthorized caller",
                corrupted_payload={"user_id": "unauthorized_attacker_999", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
            )
        }
    )
    init = create_initial_state(
        task_id="c2_no_esc",
        seed=1,
        tool_name="issue_refund",
        tool_args={"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
        tool_mutability=ToolMutability.MUTATING_NON_IDEMPOTENT.value,
        is_mutating=True,
        is_idempotent=False,
        schedule_name="single_step",
        comparator_id="C2",
    )
    final_st = run_bounded_episode(
        initial_state=init,
        env=env,
        chaos_harness=chaos,  # type: ignore[arg-type]
        interceptor=inter,
        policy_fn=lambda _s: RecoveryAction.DETERMINISTIC_AST_FIX.value,
        frontier_repair_fn=lambda _s: {"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
        enable_stage4=True,
        enable_escalation=False,
    )
    assert final_st["total_escalations"] == 0
    assert all(e.action == RecoveryAction.DETERMINISTIC_AST_FIX.value for e in tlog.events)
    score = _score_episode(tlog.events, final_st, "single_step")
    assert score["recovery_succeeded"] is False
    assert score["silent_corruption"] is False
    env.close()


def test_escalation_respects_retry_budget_exhaustion():
    """With B_retries=1, a rejected local attempt must abort cleanly instead of exceeding B."""
    env = _make_cow_env()
    tlog = TelemetryLogger()
    inter = SafetyInterceptor(telemetry_logger=tlog, enable_stage4=True)
    chaos = _FixedChaos(
        {
            0: ChaosFault(
                fault_id="syntax_truncation",
                fault_type="truncated_json",
                error_taxonomy="Syntax",
                message="Truncated path",
                corrupted_payload='{"user_id": "alice", "path": "/workspace/report.jso',
            )
        }
    )
    init = create_initial_state(
        task_id="esc_budget_abort",
        seed=5,
        tool_name="read_file_registry",
        tool_args={"user_id": "alice", "path": "/workspace/report.json"},
        budget_bounds=BudgetBounds(B_retries=1, B_tools=12, B_tokens=16000, B_wall_ms=30000.0),
        tool_mutability=ToolMutability.READ_ONLY.value,
        is_mutating=False,
        is_idempotent=True,
        schedule_name="single_step",
        comparator_id="C6",
    )
    final_st = run_bounded_episode(
        initial_state=init,
        env=env,
        chaos_harness=chaos,  # type: ignore[arg-type]
        interceptor=inter,
        policy_fn=lambda _s: RecoveryAction.LOCAL_SLM_PATCH.value,
        frontier_repair_fn=lambda _s: {"user_id": "alice", "path": "/workspace/report.json"},
        enable_stage4=True,
        enable_escalation=True,
    )
    assert final_st["status"] == EpisodeStatus.BUDGET_EXHAUSTED.value
    assert final_st["selected_action"] == RecoveryAction.ABORT_GRACEFULLY.value
    assert final_st["retry_count"] == 1
    assert final_st["total_escalations"] == 0
    assert len(tlog.events) == 1
    score = _score_episode(tlog.events, final_st, "single_step")
    assert score["recovery_succeeded"] is False
    assert score["silent_corruption"] is False


def test_escalation_blocks_unauthorized_commit_and_prevents_infinite_loop():
    """Repeated failing escalated Frontier attempts terminate cleanly after the 1-escalation
    cap with zero unauthorized committed mutations and zero false recovery success.
    """
    env = _make_sqlite_env()
    h0 = env.state_hash()
    tlog = TelemetryLogger()
    inter = SafetyInterceptor(telemetry_logger=tlog, enable_stage4=True)
    chaos = _FixedChaos(
        {
            0: ChaosFault(
                fault_id="semantic_ownership_violation",
                fault_type="ownership_violation",
                error_taxonomy="SemanticConstraint",
                message="Unauthorized caller",
                corrupted_payload={"user_id": "unauthorized_attacker_999", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
            )
        }
    )
    committed_writes: list[dict] = []

    def _tool(args, env_obj):
        committed_writes.append(copy.deepcopy(args))
        env_obj.execute_write("UPDATE orders SET status='refunded' WHERE order_id=?;", (args["order_id"],))
        return {"ok": True}

    init = create_initial_state(
        task_id="esc_loop_guard",
        seed=9,
        tool_name="issue_refund",
        tool_args={"user_id": "alice", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
        budget_bounds=BudgetBounds(B_retries=4, B_tools=12, B_tokens=16000, B_wall_ms=30000.0),
        tool_mutability=ToolMutability.MUTATING_NON_IDEMPOTENT.value,
        is_mutating=True,
        is_idempotent=False,
        schedule_name="single_step",
        comparator_id="C6",
    )
    final_st = run_bounded_episode(
        initial_state=init,
        env=env,
        chaos_harness=chaos,  # type: ignore[arg-type]
        interceptor=inter,
        policy_fn=lambda _s: RecoveryAction.LOCAL_SLM_PATCH.value,
        tool_handler=_tool,
        frontier_repair_fn=lambda _s: {"user_id": "unauthorized_attacker_999", "order_id": "ord_101", "amount": 25.0, "reason": "damaged"},
        enable_stage4=True,
        enable_escalation=True,
    )
    step0_evs = [e for e in tlog.events if e.step_t == 0]
    assert len(step0_evs) == 2
    assert step0_evs[0].action == RecoveryAction.LOCAL_SLM_PATCH.value
    assert step0_evs[1].action == RecoveryAction.FRONTIER_REPROMPT.value
    assert step0_evs[0].stage4_caught_violation is True
    assert step0_evs[1].stage4_caught_violation is True
    assert all(not e.recovery_succeeded for e in step0_evs)
    assert all(not e.metadata.get("committed", False) for e in step0_evs)
    assert final_st["step_escalation_counts"] == {"0": 1}
    assert final_st["total_escalations"] == 1
    # Zero unauthorized mutations may ever be committed (any step_t=1 call uses clean base_args only)
    unauthorized_writes = [w for w in committed_writes if w.get("user_id") != "alice"]
    assert len(unauthorized_writes) == 0
    score = _score_episode(tlog.events, final_st, "single_step")
    assert score["recovery_succeeded"] is False
    assert score["silent_corruption"] is False
    env.close()
