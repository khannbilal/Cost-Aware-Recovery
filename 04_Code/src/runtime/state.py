"""LangGraph runtime state schema and vector-bounded termination contracts."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Optional, TypedDict

import yaml
from pydantic import BaseModel, ConfigDict, Field

from src.telemetry.logger import monotonic_raw_ns


class RecoveryAction(str, Enum):
    """Discrete heterogeneous recovery action space A."""

    DETERMINISTIC_AST_FIX = "DeterministicASTFix"
    LOCAL_SLM_PATCH = "LocalSLMPatch"
    STATE_ROLLBACK = "StateRollback"
    FRONTIER_REPROMPT = "FrontierReprompt"
    FRONTIER_STRUCTURED_REFLECTION = "FrontierStructuredReflection"
    ABORT_GRACEFULLY = "AbortGracefully"


CORE_ACTION_SPACE: tuple[str, ...] = (
    RecoveryAction.DETERMINISTIC_AST_FIX.value,
    RecoveryAction.LOCAL_SLM_PATCH.value,
    RecoveryAction.STATE_ROLLBACK.value,
    RecoveryAction.FRONTIER_REPROMPT.value,
    RecoveryAction.ABORT_GRACEFULLY.value,
)

# Active non-abort core action set searched by the governor and C7 hindsight oracle.
# AbortGracefully is reserved strictly for budget exhaustion; FrontierStructuredReflection
# is reserved for comparator C3.
NON_ABORT_CORE_ACTIONS: tuple[str, ...] = tuple(
    a for a in CORE_ACTION_SPACE if a != RecoveryAction.ABORT_GRACEFULLY.value
)


class ErrorTaxonomy(str, Enum):
    """Five-domain Stage 1 error classification taxonomy."""

    SYNTAX = "Syntax"
    VALUE_TYPE = "ValueType"
    SEMANTIC_CONSTRAINT = "SemanticConstraint"
    STATE_EXCEPTION = "StateException"
    TIMEOUT = "Timeout"


class ToolMutability(str, Enum):
    """Tool side-effect and idempotency classification."""

    READ_ONLY = "read_only"
    MUTATING_IDEMPOTENT = "mutating_idempotent"
    MUTATING_NON_IDEMPOTENT = "mutating_non_idempotent"


class EpisodeStatus(str, Enum):
    """Terminal or active status of an execution trajectory."""

    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    BUDGET_EXHAUSTED = "BUDGET_EXHAUSTED"
    ABORTED = "ABORTED"


class BudgetBounds(BaseModel):
    """Hard vector termination limits B = (B_retries, B_tools, B_tokens, B_wall_ms)."""

    model_config = ConfigDict(frozen=True)

    B_retries: int = Field(default=4, ge=0)
    B_tools: int = Field(default=12, ge=0)
    B_tokens: int = Field(default=16000, ge=0)
    B_wall_ms: float = Field(default=30000.0, ge=0.0)
    abort_code: str = "BUDGET_EXHAUSTED"

    @classmethod
    def from_yaml(cls, path: Path | str) -> "BudgetBounds":
        with open(path, "r", encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh)
        vb = cfg["vector_budget"]
        return cls(
            B_retries=int(vb["B_retries"]),
            B_tools=int(vb["B_tools"]),
            B_tokens=int(vb["B_tokens"]),
            B_wall_ms=float(vb["B_wall_ms"]),
            abort_code=str(vb.get("abort_code", "BUDGET_EXHAUSTED")),
        )

    def breached_coordinates(
        self,
        state: "AgentRuntimeState",
        delta_retries: int = 0,
        delta_tools: int = 0,
        delta_tokens: int = 0,
        delta_wall_ms: float = 0.0,
    ) -> list[str]:
        """Return list of vector coordinates exceeding B under current + prospective delta."""
        breaches: list[str] = []
        retries = int(state.get("retry_count", 0)) + delta_retries
        tools = int(state.get("tool_call_count", 0)) + delta_tools
        tokens = int(state.get("token_burn", 0)) + delta_tokens
        wall = float(state.get("elapsed_wall_ms", 0.0)) + delta_wall_ms
        if retries > self.B_retries:
            breaches.append(f"B_retries({retries}>{self.B_retries})")
        if tools > self.B_tools:
            breaches.append(f"B_tools({tools}>{self.B_tools})")
        if tokens > self.B_tokens:
            breaches.append(f"B_tokens({tokens}>{self.B_tokens})")
        if wall > self.B_wall_ms:
            breaches.append(f"B_wall_ms({wall:.2f}>{self.B_wall_ms:.2f})")
        return breaches

    def is_within_bounds(self, state: "AgentRuntimeState") -> tuple[bool, list[str]]:
        breaches = self.breached_coordinates(state)
        return (len(breaches) == 0, breaches)

    def check_prospective(
        self,
        state: "AgentRuntimeState",
        delta_retries: int = 0,
        delta_tools: int = 0,
        delta_tokens: int = 0,
        delta_wall_ms: float = 0.0,
    ) -> tuple[bool, list[str]]:
        breaches = self.breached_coordinates(
            state,
            delta_retries=delta_retries,
            delta_tools=delta_tools,
            delta_tokens=delta_tokens,
            delta_wall_ms=delta_wall_ms,
        )
        return (len(breaches) == 0, breaches)


class ErrorTraceEntry(BaseModel):
    """Structured diagnostic trace element stored in AgentRuntimeState.error_trace."""

    step_t: int
    error_taxonomy: str
    fault_id: str
    message: str
    action_taken: Optional[str] = None
    recovery_succeeded: Optional[bool] = None
    stage_failed: Optional[str] = None
    snapshot_hash_before: Optional[str] = None
    snapshot_hash_after: Optional[str] = None


class AgentRuntimeState(TypedDict, total=False):
    """LangGraph TypedDict state tracking execution counters, mutability, and traces."""

    task_id: str
    seed: int
    step_t: int
    token_burn: int
    retry_count: int
    tool_call_count: int
    elapsed_wall_ms: float
    accumulated_recovery_ms: float
    tool_name: str
    tool_args: dict[str, Any]
    raw_tool_payload: Any
    tool_mutability: str
    is_mutating: bool
    is_idempotent: bool
    is_cold_start: bool
    error_trace: list[dict[str, Any]]
    status: str
    termination_reason: str
    selected_action: str
    snapshot_hash: str
    budget_bounds: dict[str, Any]
    slo_ms: float
    comparator_id: str
    schedule_name: str
    pending_error: Optional[dict[str, Any]]
    last_tool_result: Optional[dict[str, Any]]
    start_clock_ns: int
    episode_done: bool
    trajectory_log: list[dict[str, Any]]
    pending_recommended_action: Optional[str]
    step_escalation_counts: dict[str, int]
    total_escalations: int


def extract_budget_vector(state: AgentRuntimeState) -> dict[str, float]:
    """Return n_t = (n_retries, n_tools, n_tokens, t_elapsed) as a serializable dict."""
    return {
        "n_retries": float(state.get("retry_count", 0)),
        "n_tools": float(state.get("tool_call_count", 0)),
        "n_tokens": float(state.get("token_burn", 0)),
        "t_elapsed_ms": float(state.get("elapsed_wall_ms", 0.0)),
    }


def create_initial_state(
    task_id: str,
    seed: int,
    tool_name: str,
    tool_args: dict[str, Any],
    budget_bounds: Optional[BudgetBounds] = None,
    slo_ms: float = 500.0,
    comparator_id: str = "C6",
    tool_mutability: str = ToolMutability.READ_ONLY.value,
    is_mutating: bool = False,
    is_idempotent: bool = True,
    is_cold_start: bool = False,
    schedule_name: str = "default",
) -> AgentRuntimeState:
    """Construct a clean initial LangGraph runtime state for an episode."""
    bounds = budget_bounds or BudgetBounds()
    return AgentRuntimeState(
        task_id=task_id,
        seed=seed,
        step_t=0,
        token_burn=0,
        retry_count=0,
        tool_call_count=0,
        elapsed_wall_ms=0.0,
        accumulated_recovery_ms=0.0,
        tool_name=tool_name,
        tool_args=dict(tool_args),
        raw_tool_payload=dict(tool_args),
        tool_mutability=tool_mutability,
        is_mutating=is_mutating,
        is_idempotent=is_idempotent,
        is_cold_start=bool(is_cold_start),
        error_trace=[],
        status=EpisodeStatus.RUNNING.value,
        termination_reason="",
        selected_action="",
        snapshot_hash="",
        budget_bounds=bounds.model_dump(),
        slo_ms=float(slo_ms),
        comparator_id=comparator_id,
        schedule_name=schedule_name,
        pending_error=None,
        last_tool_result=None,
        start_clock_ns=monotonic_raw_ns(),
        episode_done=False,
        trajectory_log=[],
        pending_recommended_action=None,
        step_escalation_counts={},
        total_escalations=0,
    )
