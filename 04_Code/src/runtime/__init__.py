"""Runtime package: LangGraph state, bounded cyclic graph, snapshot isolation, and chaos harness."""

from src.runtime.chaos_harness import ChaosFault, ChaosHarness
from src.runtime.graph import build_execution_graph, default_rule_policy, run_bounded_episode
from src.runtime.snapshot_env import (
    CopyOnWriteRegistryEnv,
    CounterfactualReplayHarness,
    CounterfactualReplayReport,
    ReadOnlyQueryViolation,
    SQLiteTransactionalEnv,
    SnapshotHandle,
    SnapshotInvarianceError,
    TransactionalEnv,
    canonical_serialize,
    compute_state_hash,
)
from src.runtime.state import (
    CORE_ACTION_SPACE,
    NON_ABORT_CORE_ACTIONS,
    AgentRuntimeState,
    BudgetBounds,
    EpisodeStatus,
    ErrorTaxonomy,
    ErrorTraceEntry,
    RecoveryAction,
    ToolMutability,
    create_initial_state,
    extract_budget_vector,
)

__all__ = [
    "CORE_ACTION_SPACE",
    "NON_ABORT_CORE_ACTIONS",
    "AgentRuntimeState",
    "BudgetBounds",
    "ChaosFault",
    "ChaosHarness",
    "CopyOnWriteRegistryEnv",
    "CounterfactualReplayHarness",
    "CounterfactualReplayReport",
    "EpisodeStatus",
    "ErrorTaxonomy",
    "ErrorTraceEntry",
    "ReadOnlyQueryViolation",
    "RecoveryAction",
    "SQLiteTransactionalEnv",
    "SnapshotHandle",
    "SnapshotInvarianceError",
    "ToolMutability",
    "TransactionalEnv",
    "build_execution_graph",
    "canonical_serialize",
    "compute_state_hash",
    "create_initial_state",
    "default_rule_policy",
    "extract_budget_vector",
    "run_bounded_episode",
]
