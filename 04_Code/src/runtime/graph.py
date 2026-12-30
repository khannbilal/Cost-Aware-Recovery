"""Cyclic LangGraph execution state machine with hard pre-step vector-budget guards.

Enforces:
    n_t = (n_retries, n_tools, n_tokens, t_elapsed) <= B
on every pre-step transition. Any coordinate breach immediately routes to
AbortGracefully (status='BUDGET_EXHAUSTED') without invoking downstream models or tools.
"""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Any, Callable, Optional

from langgraph.graph import END, START, StateGraph

from src.runtime.chaos_harness import ChaosHarness

if TYPE_CHECKING:
    from src.recovery.interceptor import SafetyInterceptor
from src.runtime.snapshot_env import SnapshotHandle, TransactionalEnv
from src.runtime.state import (
    AgentRuntimeState,
    BudgetBounds,
    EpisodeStatus,
    RecoveryAction,
    extract_budget_vector,
)
from src.telemetry.logger import monotonic_raw_ns


PolicySelectorFn = Callable[[AgentRuntimeState], str]
ToolHandlerFn = Callable[[dict[str, Any], Optional[TransactionalEnv]], dict[str, Any]]


def default_rule_policy(state: AgentRuntimeState) -> str:
    """Deterministic fallback selector if no governor policy function is supplied."""
    err = state.get("pending_error") or {}
    tax = str(err.get("error_taxonomy", "StateException"))
    if tax in ("Syntax", "ValueType"):
        return RecoveryAction.DETERMINISTIC_AST_FIX.value
    if tax == "SemanticConstraint":
        return RecoveryAction.LOCAL_SLM_PATCH.value
    if state.get("is_mutating") and err.get("simulate_partial_write"):
        return RecoveryAction.STATE_ROLLBACK.value
    return RecoveryAction.FRONTIER_REPROMPT.value


FRONTIER_ACTIONS: tuple[str, ...] = (
    RecoveryAction.FRONTIER_REPROMPT.value,
    RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value,
)


def build_execution_graph(
    env: Optional[TransactionalEnv] = None,
    chaos_harness: Optional[ChaosHarness] = None,
    interceptor: Optional["SafetyInterceptor"] = None,
    policy_fn: Optional[PolicySelectorFn] = None,
    tool_handler: Optional[ToolHandlerFn] = None,
    frontier_repair_fn: Optional[Callable[[AgentRuntimeState], dict[str, Any]]] = None,
    enable_stage4: bool = True,
    enable_escalation: bool = False,
):
    """Compile a LangGraph cyclic execution graph enforcing vector budget termination."""
    if interceptor is None:
        from src.recovery.interceptor import SafetyInterceptor

        active_interceptor = SafetyInterceptor(enable_stage4=enable_stage4)
    else:
        active_interceptor = interceptor
    active_policy = policy_fn or default_rule_policy
    snapshot_holder: dict[str, Optional[SnapshotHandle]] = {"handle": None}

    def _elapsed_ms(state: AgentRuntimeState) -> float:
        start_ns = int(state.get("start_clock_ns") or monotonic_raw_ns())
        wall_dt = max(0.0, (monotonic_raw_ns() - start_ns) / 1_000_000.0)
        return max(float(state.get("elapsed_wall_ms", 0.0)), wall_dt)

    def _bounds(state: AgentRuntimeState) -> BudgetBounds:
        return BudgetBounds.model_validate(state.get("budget_bounds", {}))

    def pre_step_budget_guard(state: AgentRuntimeState) -> dict[str, Any]:
        elapsed = _elapsed_ms(state)
        updated = dict(state)
        updated["elapsed_wall_ms"] = elapsed
        bounds = _bounds(updated)

        # Check current vector and prospective +1 tool invocation against B
        ok_now, breaches_now = bounds.is_within_bounds(updated)
        if not ok_now:
            return {
                "elapsed_wall_ms": elapsed,
                "status": EpisodeStatus.BUDGET_EXHAUSTED.value,
                "termination_reason": f"{bounds.abort_code}:{','.join(breaches_now)}",
                "selected_action": RecoveryAction.ABORT_GRACEFULLY.value,
            }

        ok_next, breaches_next = bounds.check_prospective(updated, delta_tools=1)
        if not ok_next:
            return {
                "elapsed_wall_ms": elapsed,
                "status": EpisodeStatus.BUDGET_EXHAUSTED.value,
                "termination_reason": f"{bounds.abort_code}:{','.join(breaches_next)}",
                "selected_action": RecoveryAction.ABORT_GRACEFULLY.value,
            }

        return {"elapsed_wall_ms": elapsed}

    def _route_after_guard(state: AgentRuntimeState) -> str:
        if state.get("status") == EpisodeStatus.BUDGET_EXHAUSTED.value:
            return "abort_gracefully"
        return "execute_tool"

    def execute_tool(state: AgentRuntimeState) -> dict[str, Any]:
        # Take transactional pre-step snapshot s_t^(0)
        if env is not None:
            if snapshot_holder["handle"] is not None:
                env.release_snapshot(snapshot_holder["handle"])
            snap = env.create_snapshot(name=f"step_{state.get('step_t', 0)}")
            snapshot_holder["handle"] = snap
            snap_hash = snap.sha256_hash
        else:
            snap_hash = ""

        step_t = int(state.get("step_t", 0))
        tool_calls = int(state.get("tool_call_count", 0)) + 1
        tool_name = str(state.get("tool_name", "unknown_tool"))
        tool_args = copy.deepcopy(state.get("tool_args", {}))

        fault = None
        if chaos_harness is not None:
            fault = chaos_harness.maybe_inject(
                task_id=str(state.get("task_id", "task")),
                seed=int(state.get("seed", 0)),
                step_t=step_t,
                tool_name=tool_name,
                tool_args=tool_args,
                schedule_name=str(state.get("schedule_name", "single_step")),
            )

        if fault is not None:
            # Simulate partial DB mutation when a mutating endpoint crashes mid-turn
            if fault.simulate_partial_write and env is not None and bool(state.get("is_mutating")):
                if hasattr(env, "execute_write"):
                    try:
                        env.execute_write(
                            "CREATE TABLE IF NOT EXISTS _partial_write_log (note TEXT);"
                        )
                        env.execute_write(
                            "INSERT INTO _partial_write_log (note) VALUES (?);",
                            (f"partial_step_{step_t}",),
                        )
                    except Exception:
                        pass
                elif hasattr(env, "registry"):
                    env.registry["_partial_write_dirty"] = True

            trace = list(state.get("error_trace", []))
            trace.append(
                {
                    "step_t": step_t,
                    "error_taxonomy": fault.error_taxonomy,
                    "fault_id": fault.fault_id,
                    "message": fault.message,
                    "snapshot_hash_before": snap_hash,
                }
            )
            return {
                "tool_call_count": tool_calls,
                "snapshot_hash": snap_hash,
                "raw_tool_payload": fault.corrupted_payload,
                "pending_error": fault.model_dump(),
                "error_trace": trace,
                "elapsed_wall_ms": _elapsed_ms(state),
            }

        # Clean execution path
        try:
            res = (
                tool_handler(tool_args, env)
                if tool_handler is not None
                else {"ok": True, "tool": tool_name, "args": tool_args}
            )
            return {
                "tool_call_count": tool_calls,
                "snapshot_hash": snap_hash,
                "pending_error": None,
                "last_tool_result": res,
                "elapsed_wall_ms": _elapsed_ms(state),
            }
        except Exception as exc:
            trace = list(state.get("error_trace", []))
            trace.append(
                {
                    "step_t": step_t,
                    "error_taxonomy": "StateException",
                    "fault_id": "runtime_exception",
                    "message": str(exc),
                    "snapshot_hash_before": snap_hash,
                }
            )
            return {
                "tool_call_count": tool_calls,
                "snapshot_hash": snap_hash,
                "pending_error": {"error_taxonomy": "StateException", "message": str(exc)},
                "error_trace": trace,
                "elapsed_wall_ms": _elapsed_ms(state),
            }

    def _route_after_tool(state: AgentRuntimeState) -> str:
        if state.get("pending_error") is None:
            return "complete"
        return "select_recovery"

    def select_recovery(state: AgentRuntimeState) -> dict[str, Any]:
        elapsed = _elapsed_ms(state)
        updated = dict(state)
        updated["elapsed_wall_ms"] = elapsed
        bounds = _bounds(updated)

        # Pre-recovery hard budget check (prospective +1 retry)
        ok_retry, breaches = bounds.check_prospective(updated, delta_retries=1)
        if not ok_retry:
            return {
                "elapsed_wall_ms": elapsed,
                "status": EpisodeStatus.BUDGET_EXHAUSTED.value,
                "termination_reason": f"{bounds.abort_code}:{','.join(breaches)}",
                "selected_action": RecoveryAction.ABORT_GRACEFULLY.value,
                "pending_recommended_action": None,
            }

        pending_rec = state.get("pending_recommended_action")
        if enable_escalation and pending_rec:
            chosen = str(pending_rec)
        else:
            chosen = active_policy(updated)
        if chosen == RecoveryAction.ABORT_GRACEFULLY.value:
            return {
                "elapsed_wall_ms": elapsed,
                "status": (
                    EpisodeStatus.BUDGET_EXHAUSTED.value
                    if (enable_escalation and pending_rec)
                    else EpisodeStatus.ABORTED.value
                ),
                "termination_reason": (
                    f"{bounds.abort_code}:escalation_abort"
                    if (enable_escalation and pending_rec)
                    else "POLICY_SELECTED_ABORT"
                ),
                "selected_action": chosen,
                "pending_recommended_action": None,
            }

        # Check prospective token burn for Frontier actions
        prospective_tokens = (
            1680 if chosen == RecoveryAction.FRONTIER_REPROMPT.value
            else (2050 if chosen == RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value else 0)
        )
        ok_tok, tok_breaches = bounds.check_prospective(
            updated, delta_retries=1, delta_tokens=prospective_tokens
        )
        if not ok_tok:
            return {
                "elapsed_wall_ms": elapsed,
                "status": EpisodeStatus.BUDGET_EXHAUSTED.value,
                "termination_reason": f"{bounds.abort_code}:{','.join(tok_breaches)}",
                "selected_action": RecoveryAction.ABORT_GRACEFULLY.value,
                "pending_recommended_action": None,
            }

        return {
            "elapsed_wall_ms": elapsed,
            "selected_action": chosen,
            "pending_recommended_action": None,
        }

    def _route_after_select(state: AgentRuntimeState) -> str:
        if state.get("selected_action") == RecoveryAction.ABORT_GRACEFULLY.value:
            return "abort_gracefully"
        if state.get("status") == EpisodeStatus.BUDGET_EXHAUSTED.value:
            return "abort_gracefully"
        return "apply_recovery"

    def apply_recovery(state: AgentRuntimeState) -> dict[str, Any]:
        action = str(state.get("selected_action", RecoveryAction.ABORT_GRACEFULLY.value))
        bounds = _bounds(state)
        outcome = active_interceptor.run_pipeline(
            state=state,
            action=action,
            env=env,
            snapshot_handle=snapshot_holder["handle"],
            tool_executor=tool_handler,
            frontier_repair_fn=frontier_repair_fn,
            budget_bounds=bounds,
            enable_stage4_override=enable_stage4,
        )

        # Update counters and trajectory log
        added_tokens = 0
        if action == RecoveryAction.FRONTIER_REPROMPT.value:
            added_tokens = 1680
        elif action == RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value:
            added_tokens = 2050
        elif action == RecoveryAction.LOCAL_SLM_PATCH.value:
            added_tokens = 0  # Local SLM does not burn frontier API tokens

        new_retries = int(state.get("retry_count", 0)) + 1
        new_tokens = int(state.get("token_burn", 0)) + added_tokens
        new_rec_ms = float(state.get("accumulated_recovery_ms", 0.0)) + outcome.telemetry_event.L_e2e_ms
        cur_step = int(state.get("step_t", 0))
        new_step = cur_step + 1
        elapsed = _elapsed_ms(state)

        traj = list(state.get("trajectory_log", []))
        traj.append(
            {
                "step_t": state.get("step_t", 0),
                "action": action,
                "committed": outcome.stage5_committed,
                "budget_vector": {
                    "n_retries": new_retries,
                    "n_tools": int(state.get("tool_call_count", 0)),
                    "n_tokens": new_tokens,
                    "t_elapsed_ms": elapsed,
                },
                "event_id": outcome.telemetry_event.event_id,
            }
        )

        trace = list(state.get("error_trace", []))
        if trace:
            trace[-1] = {
                **trace[-1],
                "action_taken": action,
                "recovery_succeeded": outcome.stage5_committed,
            }

        if outcome.budget_exhausted:
            return {
                "retry_count": new_retries,
                "token_burn": new_tokens,
                "accumulated_recovery_ms": new_rec_ms,
                "elapsed_wall_ms": elapsed,
                "step_t": new_step,
                "trajectory_log": traj,
                "error_trace": trace,
                "status": EpisodeStatus.BUDGET_EXHAUSTED.value,
                "termination_reason": f"{bounds.abort_code}:interceptor_gate",
                "selected_action": RecoveryAction.ABORT_GRACEFULLY.value,
                "pending_recommended_action": None,
            }

        if outcome.stage5_committed:
            needs_cascade_turn2 = (
                str(state.get("schedule_name", "")) == "cascade_syntax_then_semantic"
                and cur_step == 0
            )
            return {
                "retry_count": new_retries,
                "token_burn": new_tokens,
                "accumulated_recovery_ms": new_rec_ms,
                "elapsed_wall_ms": elapsed,
                "step_t": new_step,
                "tool_args": outcome.stage2_repaired_payload or state.get("tool_args", {}),
                "raw_tool_payload": outcome.stage2_repaired_payload or state.get("raw_tool_payload"),
                "last_tool_result": outcome.execution_result,
                "pending_error": {"_cascade_turn2": True} if needs_cascade_turn2 else None,
                "pending_recommended_action": None,
                "trajectory_log": traj,
                "error_trace": trace,
            }

        # Policy-gated intra-step escalation: preserve step_t, original fault context,
        # and rolled-back savepoint state; route directly to select_recovery.
        esc_counts = dict(state.get("step_escalation_counts") or {})
        step_key = str(cur_step)
        cur_step_esc = int(esc_counts.get(step_key, 0))
        tot_esc = int(state.get("total_escalations", 0))
        can_escalate = (
            enable_escalation
            and outcome.recommended_action is not None
            and action not in FRONTIER_ACTIONS
            and cur_step_esc < 1
        )
        if can_escalate:
            rec_act = str(outcome.recommended_action)
            rec_tokens = (
                1680 if rec_act == RecoveryAction.FRONTIER_REPROMPT.value
                else (2050 if rec_act == RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value else 0)
            )
            post_state = {
                **state,
                "retry_count": new_retries,
                "token_burn": new_tokens,
                "elapsed_wall_ms": elapsed,
            }
            ok_esc, esc_breaches = bounds.check_prospective(
                post_state, delta_retries=1, delta_tokens=rec_tokens
            )
            if rec_act == RecoveryAction.ABORT_GRACEFULLY.value or not ok_esc:
                return {
                    "retry_count": new_retries,
                    "token_burn": new_tokens,
                    "accumulated_recovery_ms": new_rec_ms,
                    "elapsed_wall_ms": elapsed,
                    "step_t": new_step,
                    "trajectory_log": traj,
                    "error_trace": trace,
                    "status": EpisodeStatus.BUDGET_EXHAUSTED.value,
                    "termination_reason": f"{bounds.abort_code}:escalation_{','.join(esc_breaches) or 'abort'}",
                    "selected_action": RecoveryAction.ABORT_GRACEFULLY.value,
                    "pending_recommended_action": None,
                }
            esc_counts[step_key] = cur_step_esc + 1
            tot_esc += 1
            return {
                "retry_count": new_retries,
                "token_burn": new_tokens,
                "accumulated_recovery_ms": new_rec_ms,
                "elapsed_wall_ms": elapsed,
                "step_t": cur_step,
                "raw_tool_payload": state.get("raw_tool_payload"),
                "pending_error": state.get("pending_error"),
                "pending_recommended_action": rec_act,
                "step_escalation_counts": esc_counts,
                "total_escalations": tot_esc,
                "trajectory_log": traj,
                "error_trace": trace,
            }

        # Recovery attempt did not yet commit (escalation disabled, already Frontier, or cap reached)
        next_payload = (
            outcome.stage2_repaired_payload
            if outcome.stage2_repaired_payload is not None
            else state.get("raw_tool_payload")
        )
        return {
            "retry_count": new_retries,
            "token_burn": new_tokens,
            "accumulated_recovery_ms": new_rec_ms,
            "elapsed_wall_ms": elapsed,
            "step_t": new_step,
            "raw_tool_payload": next_payload,
            "pending_recommended_action": None,
            "trajectory_log": traj,
            "error_trace": trace,
        }

    def _route_after_recovery(state: AgentRuntimeState) -> str:
        if state.get("status") == EpisodeStatus.BUDGET_EXHAUSTED.value:
            return "abort_gracefully"
        if enable_escalation and state.get("pending_recommended_action"):
            return "select_recovery"
        if state.get("pending_error") is None:
            return "complete"
        return "pre_step_budget_guard"

    def abort_gracefully(state: AgentRuntimeState) -> dict[str, Any]:
        if env is not None and snapshot_holder["handle"] is not None:
            try:
                env.restore_snapshot(snapshot_holder["handle"])
            finally:
                env.release_snapshot(snapshot_holder["handle"])
                snapshot_holder["handle"] = None

        status = state.get("status") or EpisodeStatus.BUDGET_EXHAUSTED.value
        if status == EpisodeStatus.RUNNING.value:
            status = EpisodeStatus.BUDGET_EXHAUSTED.value
        return {
            "status": status,
            "selected_action": RecoveryAction.ABORT_GRACEFULLY.value,
            "episode_done": True,
            "elapsed_wall_ms": _elapsed_ms(state),
        }

    def complete(state: AgentRuntimeState) -> dict[str, Any]:
        if env is not None and snapshot_holder["handle"] is not None:
            env.release_snapshot(snapshot_holder["handle"])
            snapshot_holder["handle"] = None
        return {
            "status": EpisodeStatus.COMPLETED.value,
            "episode_done": True,
            "elapsed_wall_ms": _elapsed_ms(state),
        }

    graph = StateGraph(AgentRuntimeState)
    graph.add_node("pre_step_budget_guard", pre_step_budget_guard)
    graph.add_node("execute_tool", execute_tool)
    graph.add_node("select_recovery", select_recovery)
    graph.add_node("apply_recovery", apply_recovery)
    graph.add_node("abort_gracefully", abort_gracefully)
    graph.add_node("complete", complete)

    graph.add_edge(START, "pre_step_budget_guard")
    graph.add_conditional_edges(
        "pre_step_budget_guard",
        _route_after_guard,
        {"abort_gracefully": "abort_gracefully", "execute_tool": "execute_tool"},
    )
    graph.add_conditional_edges(
        "execute_tool",
        _route_after_tool,
        {"complete": "complete", "select_recovery": "select_recovery"},
    )
    graph.add_conditional_edges(
        "select_recovery",
        _route_after_select,
        {"abort_gracefully": "abort_gracefully", "apply_recovery": "apply_recovery"},
    )
    graph.add_conditional_edges(
        "apply_recovery",
        _route_after_recovery,
        {
            "abort_gracefully": "abort_gracefully",
            "select_recovery": "select_recovery",
            "complete": "complete",
            "pre_step_budget_guard": "pre_step_budget_guard",
        },
    )
    graph.add_edge("abort_gracefully", END)
    graph.add_edge("complete", END)

    return graph.compile()


def run_bounded_episode(
    initial_state: AgentRuntimeState,
    env: Optional[TransactionalEnv] = None,
    chaos_harness: Optional[ChaosHarness] = None,
    interceptor: Optional[SafetyInterceptor] = None,
    policy_fn: Optional[PolicySelectorFn] = None,
    tool_handler: Optional[ToolHandlerFn] = None,
    frontier_repair_fn: Optional[Callable[[AgentRuntimeState], dict[str, Any]]] = None,
    enable_stage4: bool = True,
    enable_escalation: bool = False,
) -> AgentRuntimeState:
    """Invoke compiled cyclic LangGraph with safe recursion limit derived from B."""
    compiled = build_execution_graph(
        env=env,
        chaos_harness=chaos_harness,
        interceptor=interceptor,
        policy_fn=policy_fn,
        tool_handler=tool_handler,
        frontier_repair_fn=frontier_repair_fn,
        enable_stage4=enable_stage4,
        enable_escalation=enable_escalation,
    )
    bounds = BudgetBounds.model_validate(initial_state.get("budget_bounds", {}))
    rec_limit = max(30, (bounds.B_retries + bounds.B_tools) * 4 + 20)
    final_state = compiled.invoke(
        copy.deepcopy(initial_state),
        config={"recursion_limit": rec_limit},
    )
    return final_state
