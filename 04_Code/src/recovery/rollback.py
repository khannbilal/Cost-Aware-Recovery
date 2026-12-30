"""Mutability-aware transactional state reversion handler."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from src.runtime.snapshot_env import SnapshotHandle, SnapshotInvarianceError, TransactionalEnv
from src.runtime.state import ToolMutability
from src.telemetry.logger import monotonic_raw_ns


class RollbackResult(BaseModel):
    """Audit record returned by RollbackCoordinator."""

    performed: bool
    tool_mutability: str
    pre_error_hash: str
    post_rollback_hash: str
    hash_verified: bool
    rollback_ms: float
    reason: str


class RollbackCoordinator:
    """Reverts transactional environment state when mutating actions fail mid-turn."""

    def execute_rollback(
        self,
        env: TransactionalEnv,
        snapshot_handle: Optional[SnapshotHandle],
        tool_mutability: str,
        is_mutating: bool,
        reason: str = "mutating_failure_reversion",
    ) -> RollbackResult:
        t0 = monotonic_raw_ns()
        if not is_mutating or tool_mutability == ToolMutability.READ_ONLY.value:
            current_hash = env.state_hash()
            dt_ms = max(0.0, (monotonic_raw_ns() - t0) / 1_000_000.0)
            pre_hash = snapshot_handle.sha256_hash if snapshot_handle else current_hash
            return RollbackResult(
                performed=False,
                tool_mutability=tool_mutability,
                pre_error_hash=pre_hash,
                post_rollback_hash=current_hash,
                hash_verified=(current_hash == pre_hash),
                rollback_ms=round(dt_ms, 6),
                reason="read_only_tool_no_mutation_to_revert",
            )

        if snapshot_handle is None:
            raise SnapshotInvarianceError(
                "Cannot rollback mutating tool without a valid pre-error snapshot handle."
            )

        restored_hash = env.restore_snapshot(snapshot_handle)
        verified = restored_hash == snapshot_handle.sha256_hash
        dt_ms = max(0.0, (monotonic_raw_ns() - t0) / 1_000_000.0)
        if not verified:
            raise SnapshotInvarianceError(
                f"Rollback SHA-256 verification failed: expected {snapshot_handle.sha256_hash}, "
                f"got {restored_hash}"
            )
        return RollbackResult(
            performed=True,
            tool_mutability=tool_mutability,
            pre_error_hash=snapshot_handle.sha256_hash,
            post_rollback_hash=restored_hash,
            hash_verified=True,
            rollback_ms=round(dt_ms, 6),
            reason=reason,
        )
