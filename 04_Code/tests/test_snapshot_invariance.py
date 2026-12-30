"""Tests for SHA-256 snapshot invariance and seeded ChaosHarness determinism."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.runtime.chaos_harness import ChaosHarness
from src.runtime.snapshot_env import (
    CopyOnWriteRegistryEnv,
    CounterfactualReplayHarness,
    SQLiteTransactionalEnv,
    SnapshotInvarianceError,
)
from src.runtime.state import CORE_ACTION_SPACE

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"


def test_sqlite_counterfactual_snapshot_invariance() -> None:
    """Every branch in A starts from identical SHA-256 H(s_t^(0)) despite adversarial SQL mutations."""
    env = SQLiteTransactionalEnv(
        ":memory:",
        langgraph_vars={"retry_count": 1, "active_user": "u_100"},
    )
    env.execute_write(
        "CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);"
    )
    env.execute_write("INSERT INTO orders VALUES ('ord_1', 'u_100', 'paid', 120.5);")
    baseline_hash = env.state_hash()

    harness = CounterfactualReplayHarness()

    def _adversarial_branch(branch_env: SQLiteTransactionalEnv, action: str) -> dict:
        # Mutate both SQLite tables and LangGraph vars differently per branch!
        branch_env.execute_write(
            "INSERT INTO orders VALUES (?, 'attacker', 'corrupted', 9999.0);",
            (f"corrupt_{action}",),
        )
        branch_env.execute_write(
            "UPDATE orders SET status = 'mutated' WHERE order_id = 'ord_1';"
        )
        branch_env.langgraph_vars["retry_count"] = 99
        branch_env.langgraph_vars["branch_marker"] = action
        return {"action": action, "mutated_hash": branch_env.state_hash()}

    report = harness.run_counterfactual_branches(
        env=env,
        candidate_actions=list(CORE_ACTION_SPACE),
        branch_executor=_adversarial_branch,
    )

    assert report.invariant_verified is True
    assert report.baseline_hash == baseline_hash
    assert report.final_restored_hash == baseline_hash
    for action in CORE_ACTION_SPACE:
        assert report.pre_branch_hashes[action] == baseline_hash
        assert report.post_branch_hashes[action] != baseline_hash

    rows = env.read_only_fetch_all("SELECT * FROM orders ORDER BY order_id;")
    assert len(rows) == 1
    assert rows[0]["status"] == "paid"
    env.close()


def test_cow_registry_counterfactual_snapshot_invariance() -> None:
    """BFCL v4 CopyOnWriteRegistryEnv guarantees H(s_t^(1)) = ... = H(s_t^(k)) = H(s_t^(0))."""
    env = CopyOnWriteRegistryEnv(
        initial_registry={
            "files": {"/workspace/a.py": {"size": 42, "tags": {"core", "v1"}}},
            "orders": {"ord_1": {"user_id": "u1", "total_paid": 50.0, "status": "paid"}},
        },
        langgraph_vars={"step_t": 2, "budget": [1, 2, 3]},
    )
    h0 = env.state_hash()
    harness = CounterfactualReplayHarness()

    def _mutate_registry(branch_env: CopyOnWriteRegistryEnv, action: str) -> str:
        branch_env.registry["files"][f"/{action}.tmp"] = {"size": 999}
        branch_env.registry["orders"]["ord_1"]["status"] = f"tampered_{action}"
        branch_env.langgraph_vars["budget"].append(999)
        return action

    report = harness.run_counterfactual_branches(
        env=env,
        candidate_actions=list(CORE_ACTION_SPACE),
        branch_executor=_mutate_registry,
    )

    assert report.invariant_verified is True
    assert report.final_restored_hash == h0
    assert all(h == h0 for h in report.pre_branch_hashes.values())
    assert env.state_hash() == h0


def test_tampered_snapshot_raises_invariance_error() -> None:
    """Restoring an unknown or tampered snapshot handle fails loudly with SnapshotInvarianceError."""
    env = CopyOnWriteRegistryEnv(initial_registry={"k": "v"})
    snap = env.create_snapshot("orig")
    # Corrupt stored snapshot digest intentionally to simulate integrity breach
    env._snapshots[snap.snapshot_id]["registry"]["k"] = "tampered"
    with pytest.raises(SnapshotInvarianceError):
        env.restore_snapshot(snap)


def test_chaos_harness_determinism_and_cascades() -> None:
    """ChaosHarness yields bit-identical faults for identical (task_id, seed, step_t)."""
    chaos = ChaosHarness.from_yaml(CONFIG_DIR / "chaos_schedules.yaml")
    args = {"user_id": "u_1", "order_id": "ord_1", "amount": 42.5}

    f1 = chaos.maybe_inject("task_abc", seed=123, step_t=0, tool_name="issue_refund", tool_args=args)
    f2 = chaos.maybe_inject("task_abc", seed=123, step_t=0, tool_name="issue_refund", tool_args=args)
    assert f1 is not None and f2 is not None
    assert f1.model_dump() == f2.model_dump()

    # Compound cascade fires exact step_t sequence
    c0 = chaos.maybe_inject(
        "task_abc", seed=1, step_t=0, tool_name="issue_refund", tool_args=args,
        schedule_name="cascade_timeout_then_syntax_then_state"
    )
    c1 = chaos.maybe_inject(
        "task_abc", seed=1, step_t=1, tool_name="issue_refund", tool_args=args,
        schedule_name="cascade_timeout_then_syntax_then_state"
    )
    c2 = chaos.maybe_inject(
        "task_abc", seed=1, step_t=2, tool_name="issue_refund", tool_args=args,
        schedule_name="cascade_timeout_then_syntax_then_state"
    )
    assert c0 is not None and c0.error_taxonomy == "Timeout"
    assert c1 is not None and c1.error_taxonomy == "Syntax"
    assert c2 is not None and c2.error_taxonomy == "StateException"
