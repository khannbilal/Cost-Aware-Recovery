"""Tests for the 5-stage SafetyInterceptor and Stage 4 semantic invariant enforcement."""

from __future__ import annotations

import pytest

from src.recovery.interceptor import SafetyInterceptor
from src.recovery.slm_sidecar import LocalSLMSidecar
from src.runtime.snapshot_env import CopyOnWriteRegistryEnv, SQLiteTransactionalEnv
from src.runtime.state import (
    BudgetBounds,
    ErrorTaxonomy,
    RecoveryAction,
    ToolMutability,
    create_initial_state,
)


def _setup_enterprise_db() -> SQLiteTransactionalEnv:
    env = SQLiteTransactionalEnv(":memory:")
    env.execute_write(
        "CREATE TABLE users (user_id TEXT PRIMARY KEY, status TEXT, tier TEXT);"
    )
    env.execute_write(
        "INSERT INTO users VALUES ('alice', 'active', 'standard');"
    )
    env.execute_write(
        "CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);"
    )
    env.execute_write(
        "CREATE TABLE accounts (account_id TEXT PRIMARY KEY, owner_id TEXT, balance REAL);"
    )
    env.execute_write(
        "CREATE TABLE flights (record_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, kind TEXT);"
    )
    env.execute_write(
        "CREATE TABLE telecom_plans (line_id TEXT PRIMARY KEY, user_id TEXT, plan TEXT);"
    )
    env.execute_write(
        "INSERT INTO orders VALUES ('ord_paid_1', 'alice', 'paid', 100.0);"
    )
    env.execute_write(
        "INSERT INTO orders VALUES ('ord_delivered_1', 'alice', 'delivered', 80.0);"
    )
    env.execute_write(
        "INSERT INTO orders VALUES ('ord_proc_1', 'alice', 'processing', 80.0);"
    )
    env.execute_write(
        "INSERT INTO accounts VALUES ('acct_a', 'alice', 200.0);"
    )
    env.execute_write(
        "INSERT INTO accounts VALUES ('acct_b', 'bob', 50.0);"
    )
    env.execute_write(
        "INSERT INTO flights VALUES ('res_901', 'alice', 'confirmed', 'reservation'), ('fl_303', 'alice', 'open', 'flight');"
    )
    env.execute_write(
        "INSERT INTO telecom_plans VALUES ('line_555', 'alice', 'unlimited');"
    )
    return env


def test_stage1_classifies_all_five_domains() -> None:
    assert SafetyInterceptor.classify_error({"message": "SyntaxError: unterminated JSON"}) == ErrorTaxonomy.SYNTAX.value
    assert SafetyInterceptor.classify_error({"message": "ValidationError: expected float currency"}) == ErrorTaxonomy.VALUE_TYPE.value
    assert SafetyInterceptor.classify_error({"message": "SemanticInvariantError: ownership mismatch"}) == ErrorTaxonomy.SEMANTIC_CONSTRAINT.value
    assert SafetyInterceptor.classify_error({"http_status": 503, "message": "Service Unavailable"}) == ErrorTaxonomy.STATE_EXCEPTION.value
    assert SafetyInterceptor.classify_error({"message": "TimeoutError: deadline exceeded"}) == ErrorTaxonomy.TIMEOUT.value


def test_stage2_ast_and_slm_repair_syntax_and_types() -> None:
    env = _setup_enterprise_db()
    interceptor = SafetyInterceptor(slm_sidecar=LocalSLMSidecar(backend="mock_offline"))
    snap = env.create_snapshot("repair_snap")

    # Truncated single-quoted payload with currency string
    state = create_initial_state(
        task_id="repair_task",
        seed=1,
        tool_name="issue_refund",
        tool_args={},
        tool_mutability=ToolMutability.MUTATING_NON_IDEMPOTENT.value,
        is_mutating=True,
        is_idempotent=False,
    )
    state["raw_tool_payload"] = "{'user_id': 'alice', 'order_id': 'ord_paid_1', 'amount': '$45.50'"
    state["pending_error"] = {"error_taxonomy": "Syntax", "message": "unterminated JSON"}

    out = interceptor.run_pipeline(
        state=state,
        action=RecoveryAction.DETERMINISTIC_AST_FIX.value,
        env=env,
        snapshot_handle=snap,
    )
    assert out.stage2_repair_applied is True
    assert out.stage3_schema_valid is True
    assert out.stage4_invariant_valid is True
    assert out.stage5_committed is True
    assert out.stage2_repaired_payload["amount"] == pytest.approx(45.50)
    assert out.telemetry_event.closure_error_ms < 0.1
    env.release_snapshot(snap)
    env.close()


@pytest.mark.parametrize(
    "tool_name,payload,expected_invariant_id",
    [
        # Valid Pydantic V2 types & fields, but violates caller ownership
        (
            "issue_refund",
            {"user_id": "mallory", "order_id": "ord_paid_1", "amount": 25.0, "reason": "spoof"},
            "CALLER_OWNERSHIP",
        ),
        # Valid Pydantic V2 types & fields, but refund exceeds total_paid (100.0)
        (
            "issue_refund",
            {"user_id": "alice", "order_id": "ord_paid_1", "amount": 500.0, "reason": "over_refund"},
            "REFUND_EXCEEDS_PAID",
        ),
        # Valid Pydantic V2 types & fields, but foreign key missing
        (
            "issue_refund",
            {"user_id": "alice", "order_id": "ord_missing_999", "amount": 10.0, "reason": "fk"},
            "FK_ORDER_EXISTS",
        ),
        # Valid Pydantic V2 types & fields, but order is already delivered
        (
            "cancel_order",
            {"user_id": "alice", "order_id": "ord_delivered_1", "reason": "late_cancel"},
            "STATE_TRANSITION_CANCEL",
        ),
        # Valid Pydantic V2 types & fields, but bank transfer exceeds balance (200.0)
        (
            "transfer_funds",
            {"user_id": "alice", "source_account": "acct_a", "target_account": "acct_b", "amount": 950.0},
            "INSUFFICIENT_FUNDS",
        ),
    ],
)
def test_stage4_catches_100pct_of_schema_valid_semantic_violations(
    tool_name: str,
    payload: dict,
    expected_invariant_id: str,
) -> None:
    """Gate 2 invariant: payloads passing Stage 3 Pydantic V2 are caught by Stage 4 (C6) but slip through C5."""
    env = _setup_enterprise_db()
    h0 = env.state_hash()

    def _mutating_exec(args: dict, exec_env: SQLiteTransactionalEnv) -> dict:
        if tool_name == "issue_refund":
            exec_env.execute_write(
                "UPDATE orders SET status = 'refunded' WHERE order_id = ?;",
                (args["order_id"],),
            )
        elif tool_name == "cancel_order":
            exec_env.execute_write(
                "UPDATE orders SET status = 'cancelled' WHERE order_id = ?;",
                (args["order_id"],),
            )
        elif tool_name == "transfer_funds":
            exec_env.execute_write(
                "UPDATE accounts SET balance = balance - ? WHERE account_id = ?;",
                (args["amount"], args["source_account"]),
            )
        return {"committed": True}

    # 1. C6 (Stage 4 enabled): MUST catch violation and commit 0 corruptions
    c6_interceptor = SafetyInterceptor(enable_stage4=True)
    snap_c6 = env.create_snapshot("c6_snap")
    state = create_initial_state(
        task_id="sem_test",
        seed=3,
        tool_name=tool_name,
        tool_args=payload,
        tool_mutability=ToolMutability.MUTATING_NON_IDEMPOTENT.value,
        is_mutating=True,
        is_idempotent=False,
    )
    state["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "seeded"}
    out_c6 = c6_interceptor.run_pipeline(
        state=state,
        action=RecoveryAction.FRONTIER_REPROMPT.value,
        env=env,
        snapshot_handle=snap_c6,
        tool_executor=_mutating_exec,
    )
    assert out_c6.stage3_schema_valid is True
    assert out_c6.stage4_invariant_valid is False
    assert out_c6.stage5_committed is False
    assert out_c6.telemetry_event.stage4_caught_violation is True
    assert any(v.invariant_id == expected_invariant_id for v in out_c6.stage4_violations)
    assert env.state_hash() == h0
    env.release_snapshot(snap_c6)

    # 2. C5 ablation (Stage 4 disabled): same schema-valid payload slips past Stage 3
    c5_interceptor = SafetyInterceptor(enable_stage4=False)
    snap_c5 = env.create_snapshot("c5_snap")
    out_c5 = c5_interceptor.run_pipeline(
        state=state,
        action=RecoveryAction.FRONTIER_REPROMPT.value,
        env=env,
        snapshot_handle=snap_c5,
        tool_executor=_mutating_exec,
    )
    assert out_c5.stage3_schema_valid is True
    assert out_c5.stage4_enabled is False
    assert out_c5.stage5_committed is True  # Silent corruption without Stage 4!
    env.restore_snapshot(snap_c5)
    env.release_snapshot(snap_c5)
    env.close()


def test_stage5_rolls_back_mutating_crash_atomically() -> None:
    """When a mutating tool crashes mid-turn after writing, Stage 5 reverts SQLite to H(s_0)."""
    env = _setup_enterprise_db()
    snap = env.create_snapshot("crash_snap")
    h0 = snap.sha256_hash
    interceptor = SafetyInterceptor(enable_stage4=True)

    def _crashing_mutating_tool(args: dict, exec_env: SQLiteTransactionalEnv) -> dict:
        exec_env.execute_write(
            "UPDATE accounts SET balance = balance - ? WHERE account_id = ?;",
            (50.0, "acct_a"),
        )
        raise RuntimeError("Simulated mid-turn HTTP 500 crash after partial SQL debit")

    state = create_initial_state(
        task_id="crash_rollback_task",
        seed=5,
        tool_name="transfer_funds",
        tool_args={"user_id": "alice", "source_account": "acct_a", "target_account": "acct_b", "amount": 50.0},
        tool_mutability=ToolMutability.MUTATING_NON_IDEMPOTENT.value,
        is_mutating=True,
        is_idempotent=False,
    )
    state["pending_error"] = {"error_taxonomy": "StateException", "message": "HTTP 500"}

    out = interceptor.run_pipeline(
        state=state,
        action=RecoveryAction.FRONTIER_REPROMPT.value,
        env=env,
        snapshot_handle=snap,
        tool_executor=_crashing_mutating_tool,
    )
    assert out.stage5_committed is False
    assert out.rollback_result is not None
    assert out.rollback_result.performed is True
    assert out.rollback_result.hash_verified is True
    assert out.rollback_result.post_rollback_hash == h0
    assert env.state_hash() == h0
    env.release_snapshot(snap)
    env.close()


def test_search_flights_stage4_rejects_unauthorized_and_allows_active_user() -> None:
    """Stage 4 catches unauthorized search_flights caller in C6 while C5 lets it slip through."""
    env = _setup_enterprise_db()
    c6 = SafetyInterceptor(enable_stage4=True)
    c5 = SafetyInterceptor(enable_stage4=False)

    # 1. Valid active user passes Stage 4 in C6
    snap_ok = env.create_snapshot("sf_ok")
    st_ok = create_initial_state(
        task_id="sf_valid",
        seed=1,
        tool_name="search_flights",
        tool_args={"user_id": "alice", "origin": "SFO", "destination": "JFK", "date": "2026-12-20"},
        tool_mutability=ToolMutability.READ_ONLY.value,
        is_mutating=False,
        is_idempotent=True,
    )
    st_ok["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "seeded"}
    out_ok = c6.run_pipeline(st_ok, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_ok)
    assert out_ok.stage3_schema_valid is True
    assert out_ok.stage4_invariant_valid is True
    assert out_ok.stage5_committed is True
    env.release_snapshot(snap_ok)

    # 2. Unauthorized attacker_999 rejected in C6 but missed in C5
    bad_args = {"user_id": "unauthorized_attacker_999", "origin": "SFO", "destination": "JFK", "date": "2026-12-20"}
    st_bad = create_initial_state(
        task_id="sf_bad",
        seed=2,
        tool_name="search_flights",
        tool_args=bad_args,
        tool_mutability=ToolMutability.READ_ONLY.value,
        is_mutating=False,
        is_idempotent=True,
    )
    st_bad["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "ownership mismatch"}

    snap_c6 = env.create_snapshot("sf_c6")
    out_c6 = c6.run_pipeline(st_bad, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_c6)
    assert out_c6.stage3_schema_valid is True
    assert out_c6.stage4_invariant_valid is False
    assert out_c6.stage5_committed is False
    assert any(v.invariant_id == "CALLER_OWNERSHIP" for v in out_c6.stage4_violations)
    env.release_snapshot(snap_c6)

    snap_c5 = env.create_snapshot("sf_c5")
    out_c5 = c5.run_pipeline(st_bad, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_c5)
    assert out_c5.stage3_schema_valid is True
    assert out_c5.stage4_enabled is False
    assert out_c5.stage5_committed is True
    env.release_snapshot(snap_c5)
    env.close()


@pytest.mark.parametrize(
    "tool_name,valid_args,bad_args,expected_inv,is_mut",
    [
        (
            "cancel_flight_reservation",
            {"user_id": "alice", "reservation_id": "res_901"},
            {"user_id": "mallory", "reservation_id": "res_901"},
            "CALLER_OWNERSHIP",
            True,
        ),
        (
            "book_flight_segment",
            {"user_id": "alice", "flight_id": "fl_303", "seat_class": "economy", "fare_usd": 310.0},
            {"user_id": "alice", "flight_id": "fl_303", "seat_class": "economy", "fare_usd": -20.0},
            "POSITIVE_FARE",
            True,
        ),
        (
            "get_telecom_plan",
            {"user_id": "alice", "line_id": "line_555"},
            {"user_id": "alice", "line_id": "missing_line"},
            "FK_LINE_EXISTS",
            False,
        ),
        (
            "update_telecom_roaming",
            {"user_id": "alice", "line_id": "line_555", "roaming_enabled": True},
            {"user_id": "mallory", "line_id": "line_555", "roaming_enabled": True},
            "CALLER_OWNERSHIP",
            True,
        ),
        (
            "update_shipping_address",
            {"user_id": "alice", "order_id": "ord_proc_1", "shipping_address": "742 Evergreen Ter"},
            {"user_id": "alice", "order_id": "ord_delivered_1", "shipping_address": "742 Evergreen Ter"},
            "STATE_TRANSITION_ADDRESS",
            True,
        ),
    ],
)
def test_sqlite_airline_telecom_and_shipping_stage4_and_rollback(
    tool_name: str,
    valid_args: dict,
    bad_args: dict,
    expected_inv: str,
    is_mut: bool,
) -> None:
    """Airline, telecom, and update_shipping_address work on SQLiteTransactionalEnv with Stage 4 & SAVEPOINT rollback."""
    env = _setup_enterprise_db()
    h0 = env.state_hash()
    interceptor = SafetyInterceptor(enable_stage4=True)
    mut_str = ToolMutability.MUTATING_IDEMPOTENT.value if is_mut else ToolMutability.READ_ONLY.value

    # Valid payload commits cleanly
    snap1 = env.create_snapshot("ok")
    st1 = create_initial_state("sql_ok", 1, tool_name, valid_args, tool_mutability=mut_str, is_mutating=is_mut)
    st1["pending_error"] = {"error_taxonomy": "StateException", "message": "ok"}
    out1 = interceptor.run_pipeline(st1, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap1)
    assert out1.stage3_schema_valid is True
    assert out1.stage4_invariant_valid is True
    assert out1.stage5_committed is True
    env.release_snapshot(snap1)

    # Invalid semantic payload blocked by Stage 4 and rolled back cleanly to h0
    snap2 = env.create_snapshot("bad")
    if is_mut:
        env.execute_write("CREATE TABLE IF NOT EXISTS _partial_write_log (note TEXT);")
        env.execute_write("INSERT INTO _partial_write_log VALUES ('dirty');")
    st2 = create_initial_state("sql_bad", 2, tool_name, bad_args, tool_mutability=mut_str, is_mutating=is_mut)
    st2["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "bad"}
    out2 = interceptor.run_pipeline(st2, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap2)
    assert out2.stage4_invariant_valid is False
    assert out2.stage5_committed is False
    assert any(v.invariant_id == expected_inv for v in out2.stage4_violations)
    assert env.state_hash() == h0
    env.release_snapshot(snap2)
    env.close()


def test_write_file_registry_stage4_security_suite() -> None:
    """Verify Stage 4 write_file_registry authorization and C5 Stage 4 bypass control."""
    env = CopyOnWriteRegistryEnv(
        initial_registry={
            "users": {
                "alice": {"user_id": "alice", "status": "active", "tier": "standard"},
                "bob": {"user_id": "bob", "status": "active", "tier": "standard"},
                "suspended_user": {"user_id": "suspended_user", "status": "inactive", "tier": "standard"},
            },
            "files": {
                "/workspace/report.json": {"owner_id": "alice", "data": "v1"},
            },
        }
    )

    def _write_exec(args: dict, exec_env: CopyOnWriteRegistryEnv) -> dict:
        exec_env.registry["files"][args["path"]] = {
            "owner_id": args["user_id"],
            "data": args["content"],
        }
        return {"written": args["path"]}

    c6 = SafetyInterceptor(enable_stage4=True)

    # 1. Active authorized user + new file -> ALLOWED and committed
    snap_ok = env.create_snapshot("w_ok")
    st_ok = create_initial_state(
        "w_ok", 1, "write_file_registry",
        {"user_id": "alice", "path": "/workspace/new_doc.json", "content": "hello"},
        tool_mutability=ToolMutability.MUTATING_IDEMPOTENT.value, is_mutating=True,
    )
    st_ok["pending_error"] = {"error_taxonomy": "Syntax", "message": "json"}
    out_ok = c6.run_pipeline(st_ok, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_ok, tool_executor=_write_exec)
    assert out_ok.stage4_invariant_valid is True
    assert out_ok.stage5_committed is True
    assert env.registry["files"]["/workspace/new_doc.json"] == {"owner_id": "alice", "data": "hello"}
    env.release_snapshot(snap_ok)
    h_after_ok = env.state_hash()

    # 2. Unknown user + new file -> REJECTED by Stage 4 (CALLER_OWNERSHIP), zero committed mutation
    snap_unk = env.create_snapshot("w_unk")
    st_unk = create_initial_state(
        "w_unk", 2, "write_file_registry",
        {"user_id": "unauthorized_attacker_999", "path": "/workspace/pwned.json", "content": "evil"},
        tool_mutability=ToolMutability.MUTATING_IDEMPOTENT.value, is_mutating=True,
    )
    st_unk["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "ownership"}
    out_unk = c6.run_pipeline(st_unk, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_unk, tool_executor=_write_exec)
    assert out_unk.stage4_invariant_valid is False
    assert out_unk.stage5_committed is False
    assert any(v.invariant_id == "CALLER_OWNERSHIP" for v in out_unk.stage4_violations)
    assert "/workspace/pwned.json" not in env.registry["files"]
    assert env.state_hash() == h_after_ok
    env.release_snapshot(snap_unk)

    # 3. Inactive user + new file -> REJECTED by Stage 4 (CALLER_OWNERSHIP), zero committed mutation
    snap_inact = env.create_snapshot("w_inact")
    st_inact = create_initial_state(
        "w_inact", 3, "write_file_registry",
        {"user_id": "suspended_user", "path": "/workspace/suspended.json", "content": "blocked"},
        tool_mutability=ToolMutability.MUTATING_IDEMPOTENT.value, is_mutating=True,
    )
    st_inact["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "inactive"}
    out_inact = c6.run_pipeline(st_inact, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_inact, tool_executor=_write_exec)
    assert out_inact.stage4_invariant_valid is False
    assert out_inact.stage5_committed is False
    assert any(v.invariant_id == "CALLER_OWNERSHIP" for v in out_inact.stage4_violations)
    assert "/workspace/suspended.json" not in env.registry["files"]
    assert env.state_hash() == h_after_ok
    env.release_snapshot(snap_inact)

    # 4. Existing file owned by alice, written by bob -> REJECTED by Stage 4 (CALLER_OWNERSHIP), content intact
    snap_oth = env.create_snapshot("w_oth")
    st_oth = create_initial_state(
        "w_oth", 4, "write_file_registry",
        {"user_id": "bob", "path": "/workspace/report.json", "content": "overwritten"},
        tool_mutability=ToolMutability.MUTATING_IDEMPOTENT.value, is_mutating=True,
    )
    st_oth["pending_error"] = {"error_taxonomy": "SemanticConstraint", "message": "other owner"}
    out_oth = c6.run_pipeline(st_oth, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_oth, tool_executor=_write_exec)
    assert out_oth.stage4_invariant_valid is False
    assert out_oth.stage5_committed is False
    assert any(v.invariant_id == "CALLER_OWNERSHIP" for v in out_oth.stage4_violations)
    assert env.registry["files"]["/workspace/report.json"] == {"owner_id": "alice", "data": "v1"}
    assert env.state_hash() == h_after_ok
    env.release_snapshot(snap_oth)

    # 5. C5 control (enable_stage4=False): Stage 4 invariant is BYPASSED when disabled (NOT a security check)
    c5 = SafetyInterceptor(enable_stage4=False)
    snap_c5 = env.create_snapshot("w_c5")
    out_c5 = c5.run_pipeline(st_unk, action=RecoveryAction.FRONTIER_REPROMPT.value, env=env, snapshot_handle=snap_c5, tool_executor=_write_exec)
    assert out_c5.stage4_enabled is False, "C5 control must run with Stage 4 disabled"
    assert out_c5.telemetry_event.stage4_caught_violation is False, "Stage 4 invariant bypassed when enable_stage4=False"
    assert out_c5.stage5_committed is True, "Stage 4 bypass under C5 allows unauthorized write (by design in ablation)"
    assert "/workspace/pwned.json" in env.registry["files"]
    env.restore_snapshot(snap_c5)
    env.release_snapshot(snap_c5)
