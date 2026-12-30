"""Tests for hard pre-step vector-budget termination n_t <= B."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.recovery.interceptor import SafetyInterceptor
from src.runtime.chaos_harness import ChaosHarness
from src.runtime.graph import run_bounded_episode
from src.runtime.snapshot_env import SQLiteTransactionalEnv
from src.runtime.state import (
    BudgetBounds,
    EpisodeStatus,
    RecoveryAction,
    ToolMutability,
    create_initial_state,
)
from src.telemetry.logger import TelemetryLogger

CONFIG_DIR = Path(__file__).resolve().parents[1] / "configs"


def _seed_orders_db() -> SQLiteTransactionalEnv:
    env = SQLiteTransactionalEnv(":memory:")
    env.execute_write(
        "CREATE TABLE orders (order_id TEXT PRIMARY KEY, user_id TEXT, status TEXT, total_paid REAL);"
    )
    env.execute_write(
        "INSERT INTO orders VALUES ('ord_1', 'user_1', 'paid', 100.0);"
    )
    return env


def test_infinite_loop_injection_aborts_on_budget_retries() -> None:
    """Gate 1 invariant: synthetic infinite loop strictly halts at B_retries with BUDGET_EXHAUSTED."""
    env = _seed_orders_db()
    chaos = ChaosHarness.from_yaml(CONFIG_DIR / "chaos_schedules.yaml")
    bounds = BudgetBounds(B_retries=3, B_tools=12, B_tokens=16000, B_wall_ms=30000.0)
    logger = TelemetryLogger()
    interceptor = SafetyInterceptor(telemetry_logger=logger)

    def _always_fail_handler(args, _env):
        raise RuntimeError("Upstream 503 persistent outage")

    state = create_initial_state(
        task_id="gate1_inf_loop_task",
        seed=42,
        tool_name="issue_refund",
        tool_args={"user_id": "user_1", "order_id": "ord_1", "amount": 25.0, "reason": "test"},
        budget_bounds=bounds,
        tool_mutability=ToolMutability.MUTATING_NON_IDEMPOTENT.value,
        is_mutating=True,
        is_idempotent=False,
        schedule_name="synthetic_infinite_loop_gate1",
    )

    final_state = run_bounded_episode(
        state,
        env=env,
        chaos_harness=chaos,
        interceptor=interceptor,
        tool_handler=_always_fail_handler,
    )

    assert final_state["episode_done"] is True
    assert final_state["status"] == EpisodeStatus.BUDGET_EXHAUSTED.value
    assert final_state["selected_action"] == RecoveryAction.ABORT_GRACEFULLY.value
    assert "BUDGET_EXHAUSTED" in final_state["termination_reason"]
    assert final_state["retry_count"] <= bounds.B_retries
    assert final_state["tool_call_count"] <= bounds.B_tools
    assert final_state["token_burn"] <= bounds.B_tokens
    assert final_state["elapsed_wall_ms"] <= bounds.B_wall_ms

    # Every recorded step in trajectory_log obeys n_t <= B
    for entry in final_state["trajectory_log"]:
        bv = entry["budget_vector"]
        assert bv["n_retries"] <= bounds.B_retries
        assert bv["n_tools"] <= bounds.B_tools
        assert bv["n_tokens"] <= bounds.B_tokens
        assert bv["t_elapsed_ms"] <= bounds.B_wall_ms
    env.close()


@pytest.mark.parametrize(
    "bounds_kwargs,initial_overrides,expected_coord",
    [
        ({"B_retries": 0}, {"retry_count": 1}, "B_retries"),
        ({"B_tools": 0}, {"tool_call_count": 1}, "B_tools"),
        ({"B_tokens": 100}, {"token_burn": 101}, "B_tokens"),
        ({"B_wall_ms": 5.0}, {"elapsed_wall_ms": 10.0}, "B_wall_ms"),
    ],
)
def test_individual_coordinate_breach_triggers_immediate_abort(
    bounds_kwargs: dict,
    initial_overrides: dict,
    expected_coord: str,
) -> None:
    """Breaching any single coordinate of B skips tool/model execution and aborts immediately."""
    env = _seed_orders_db()
    bounds = BudgetBounds(**bounds_kwargs)
    tool_invoked = False

    def _never_called(args, _env):
        nonlocal tool_invoked
        tool_invoked = True
        return {"ok": True}

    state = create_initial_state(
        task_id="coord_breach_task",
        seed=7,
        tool_name="get_order_details",
        tool_args={"user_id": "user_1", "order_id": "ord_1"},
        budget_bounds=bounds,
    )
    state.update(initial_overrides)

    final_state = run_bounded_episode(state, env=env, tool_handler=_never_called)
    assert tool_invoked is False
    assert final_state["status"] == EpisodeStatus.BUDGET_EXHAUSTED.value
    assert final_state["selected_action"] == RecoveryAction.ABORT_GRACEFULLY.value
    assert expected_coord in final_state["termination_reason"]
    env.close()


def test_prospective_token_budget_blocks_expensive_frontier_call() -> None:
    """When remaining token budget cannot afford FrontierReprompt (1680 tok), graph aborts gracefully."""
    env = _seed_orders_db()
    chaos = ChaosHarness.from_yaml(CONFIG_DIR / "chaos_schedules.yaml")
    bounds = BudgetBounds(B_retries=4, B_tools=12, B_tokens=500, B_wall_ms=30000.0)

    state = create_initial_state(
        task_id="token_guard_task",
        seed=9,
        tool_name="get_order_details",
        tool_args={"user_id": "user_1", "order_id": "ord_1"},
        budget_bounds=bounds,
        schedule_name="state_http_503",
    )

    final_state = run_bounded_episode(
        state,
        env=env,
        chaos_harness=chaos,
        policy_fn=lambda _s: RecoveryAction.FRONTIER_REPROMPT.value,
    )
    assert final_state["status"] == EpisodeStatus.BUDGET_EXHAUSTED.value
    assert "B_tokens" in final_state["termination_reason"]
    assert final_state["token_burn"] == 0
    env.close()
