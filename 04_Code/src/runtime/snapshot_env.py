"""Transactional environment isolation and SHA-256 snapshot invariance.

Provides:
- SQLiteTransactionalEnv (SAVEPOINT / ROLLBACK TO / RELEASE wrappers for tau2/tau3-bench)
- CopyOnWriteRegistryEnv (copy-on-write registry cloning for BFCL v4)
- Canonical serialization sigma(s) and SHA-256 state digest H(s) = SHA-256(sigma(s))
- CounterfactualReplayHarness guaranteeing H(s_t^(1)) = ... = H(s_t^(k)) = H(s_t^(0))
"""

from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from pydantic import BaseModel, ConfigDict


class SnapshotInvarianceError(RuntimeError):
    """Raised when SHA-256 pre-branch or post-rollback state invariance is violated."""


class ReadOnlyQueryViolation(PermissionError):
    """Raised if Stage 4 semantic validation attempts a mutating SQL statement."""


def _normalize_for_canonical(obj: Any) -> Any:
    """Recursively normalize Python/Pydantic/SQLite objects into deterministic JSON primitives."""
    if obj is None or isinstance(obj, (bool, int, str)):
        return obj
    if isinstance(obj, float):
        if obj == 0.0:
            return 0.0
        return round(obj, 12)
    if isinstance(obj, BaseModel):
        return _normalize_for_canonical(obj.model_dump())
    if isinstance(obj, dict):
        return {str(k): _normalize_for_canonical(v) for k, v in sorted(obj.items(), key=lambda kv: str(kv[0]))}
    if isinstance(obj, (list, tuple)):
        return [_normalize_for_canonical(item) for item in obj]
    if isinstance(obj, (set, frozenset)):
        normalized_items = [_normalize_for_canonical(item) for item in obj]
        return sorted(normalized_items, key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(obj, bytes):
        return {"__bytes_hex__": obj.hex()}
    return str(obj)


def canonical_serialize(obj: Any) -> str:
    """Compute canonical deterministic JSON string sigma(s)."""
    normalized = _normalize_for_canonical(obj)
    return json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_state_hash(state_or_serialized: Any) -> str:
    """Compute H(s) = SHA-256(sigma(s)) hex digest."""
    if isinstance(state_or_serialized, str):
        payload = state_or_serialized
    else:
        payload = canonical_serialize(state_or_serialized)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SnapshotHandle:
    """Immutable reference to an environment snapshot and its verified SHA-256 digest."""

    snapshot_id: str
    name: str
    sha256_hash: str


@dataclass
class CounterfactualReplayReport:
    """Audit report returned by CounterfactualReplayHarness."""

    baseline_hash: str
    pre_branch_hashes: dict[str, str]
    post_branch_hashes: dict[str, str]
    final_restored_hash: str
    branch_results: dict[str, Any]
    invariant_verified: bool


class TransactionalEnv(ABC):
    """Abstract transactional environment supporting savepoints and read-only inspection."""

    @abstractmethod
    def create_snapshot(self, name: str = "sp") -> SnapshotHandle:
        """Capture an isolated snapshot s_t^(0) and return its SnapshotHandle."""

    @abstractmethod
    def restore_snapshot(self, handle: SnapshotHandle) -> str:
        """Restore state to handle and assert SHA-256 hash equality."""

    @abstractmethod
    def release_snapshot(self, handle: SnapshotHandle) -> None:
        """Commit/release the snapshot handle once branch/step completes."""

    @abstractmethod
    def state_hash(self, extra_vars: Optional[dict[str, Any]] = None) -> str:
        """Return H(s) across environment backend + LangGraph state variables."""

    @abstractmethod
    def read_only_snapshot(self) -> dict[str, Any]:
        """Return a read-only deep copy / queryable view for Stage 4 invariant checks."""


class SQLiteTransactionalEnv(TransactionalEnv):
    """SQLite-backed transactional environment using SAVEPOINT / ROLLBACK TO.

    Opens SQLite with ``isolation_level=None`` so Python's ``sqlite3`` module does
    not implicitly start or commit transactions behind ``SAVEPOINT`` boundaries.
    """

    def __init__(
        self,
        db_path: str = ":memory:",
        langgraph_vars: Optional[dict[str, Any]] = None,
    ) -> None:
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.langgraph_vars: dict[str, Any] = copy.deepcopy(langgraph_vars or {})
        self._snapshots: dict[str, dict[str, Any]] = {}
        self._tx_active: bool = False

    def close(self) -> None:
        self.conn.close()

    def execute_write(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        """Execute a mutating SQL statement inside an active transaction if present."""
        return self.conn.execute(sql, params)

    def read_only_fetch_all(
        self, sql: str, params: tuple[Any, ...] = ()
    ) -> list[dict[str, Any]]:
        """Execute a strictly read-only SELECT query for Stage 4 invariant validation."""
        stripped = sql.strip().lstrip("(").upper()
        if not (stripped.startswith("SELECT") or stripped.startswith("WITH") or stripped.startswith("PRAGMA TABLE_INFO")):
            raise ReadOnlyQueryViolation(f"Only read-only SELECT queries are permitted in Stage 4: {sql}")
        cur = self.conn.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]

    def _dump_db_state(self) -> dict[str, Any]:
        tables: dict[str, Any] = {}
        cur = self.conn.execute(
            "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
        )
        for row in cur.fetchall():
            tname = row["name"]
            col_cur = self.conn.execute(f'PRAGMA table_info("{tname}");')
            cols = [c["name"] for c in col_cur.fetchall()]
            data_cur = self.conn.execute(f'SELECT * FROM "{tname}";')
            raw_rows = [tuple(r[c] for c in cols) for r in data_cur.fetchall()]
            sorted_rows = sorted(raw_rows, key=lambda r: canonical_serialize(r))
            tables[tname] = {
                "schema": row["sql"],
                "columns": cols,
                "rows": sorted_rows,
            }
        return tables

    def _canonical_state_dict(self, extra_vars: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        merged_vars = copy.deepcopy(self.langgraph_vars)
        if extra_vars:
            merged_vars.update(copy.deepcopy(extra_vars))
        return {
            "backend": "sqlite",
            "tables": self._dump_db_state(),
            "langgraph_vars": merged_vars,
        }

    def state_hash(self, extra_vars: Optional[dict[str, Any]] = None) -> str:
        return compute_state_hash(self._canonical_state_dict(extra_vars=extra_vars))

    def create_snapshot(self, name: str = "sp") -> SnapshotHandle:
        if not self._tx_active:
            self.conn.execute("BEGIN;")
            self._tx_active = True
        sp_id = f"sp_{uuid.uuid4().hex[:12]}"
        self.conn.execute(f"SAVEPOINT {sp_id};")
        digest = self.state_hash()
        self._snapshots[sp_id] = {
            "name": name,
            "sha256_hash": digest,
            "langgraph_vars": copy.deepcopy(self.langgraph_vars),
        }
        return SnapshotHandle(snapshot_id=sp_id, name=name, sha256_hash=digest)

    def restore_snapshot(self, handle: SnapshotHandle) -> str:
        if handle.snapshot_id not in self._snapshots:
            raise SnapshotInvarianceError(f"Unknown snapshot_id: {handle.snapshot_id}")
        snap = self._snapshots[handle.snapshot_id]
        self.conn.execute(f"ROLLBACK TO SAVEPOINT {handle.snapshot_id};")
        self.langgraph_vars = copy.deepcopy(snap["langgraph_vars"])
        restored_hash = self.state_hash()
        if restored_hash != handle.sha256_hash:
            raise SnapshotInvarianceError(
                f"Snapshot restoration hash mismatch for {handle.snapshot_id}: "
                f"expected {handle.sha256_hash}, got {restored_hash}"
            )
        return restored_hash

    def release_snapshot(self, handle: SnapshotHandle) -> None:
        if handle.snapshot_id in self._snapshots:
            self.conn.execute(f"RELEASE SAVEPOINT {handle.snapshot_id};")
            del self._snapshots[handle.snapshot_id]
            if not self._snapshots and self._tx_active:
                self.conn.execute("COMMIT;")
                self._tx_active = False

    def read_only_snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(self._canonical_state_dict())


class CopyOnWriteRegistryEnv(TransactionalEnv):
    """Copy-on-write state cloning environment for BFCL v4 system registries."""

    def __init__(
        self,
        initial_registry: Optional[dict[str, Any]] = None,
        langgraph_vars: Optional[dict[str, Any]] = None,
    ) -> None:
        self.registry: dict[str, Any] = copy.deepcopy(initial_registry or {})
        self.langgraph_vars: dict[str, Any] = copy.deepcopy(langgraph_vars or {})
        self._snapshots: dict[str, dict[str, Any]] = {}

    def _canonical_state_dict(self, extra_vars: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        merged_vars = copy.deepcopy(self.langgraph_vars)
        if extra_vars:
            merged_vars.update(copy.deepcopy(extra_vars))
        return {
            "backend": "cow_registry",
            "registry": self.registry,
            "langgraph_vars": merged_vars,
        }

    def state_hash(self, extra_vars: Optional[dict[str, Any]] = None) -> str:
        return compute_state_hash(self._canonical_state_dict(extra_vars=extra_vars))

    def create_snapshot(self, name: str = "cow") -> SnapshotHandle:
        sp_id = f"cow_{uuid.uuid4().hex[:12]}"
        digest = self.state_hash()
        self._snapshots[sp_id] = {
            "name": name,
            "sha256_hash": digest,
            "registry": copy.deepcopy(self.registry),
            "langgraph_vars": copy.deepcopy(self.langgraph_vars),
        }
        return SnapshotHandle(snapshot_id=sp_id, name=name, sha256_hash=digest)

    def restore_snapshot(self, handle: SnapshotHandle) -> str:
        if handle.snapshot_id not in self._snapshots:
            raise SnapshotInvarianceError(f"Unknown CoW snapshot_id: {handle.snapshot_id}")
        snap = self._snapshots[handle.snapshot_id]
        # Fresh deepcopy ensures mutations in subsequent branches never corrupt stored snapshot
        self.registry = copy.deepcopy(snap["registry"])
        self.langgraph_vars = copy.deepcopy(snap["langgraph_vars"])
        restored_hash = self.state_hash()
        if restored_hash != handle.sha256_hash:
            raise SnapshotInvarianceError(
                f"CoW snapshot restoration hash mismatch: expected {handle.sha256_hash}, got {restored_hash}"
            )
        return restored_hash

    def release_snapshot(self, handle: SnapshotHandle) -> None:
        self._snapshots.pop(handle.snapshot_id, None)

    def read_only_snapshot(self) -> dict[str, Any]:
        return copy.deepcopy(self._canonical_state_dict())


class CounterfactualReplayHarness:
    """Executes candidate recovery actions a^(j) in A against independent snapshots s_t^(0).

    Verifies SHA-256 equality:
        H(s_t^(1)) = H(s_t^(2)) = ... = H(s_t^(k)) = H(s_t^(0))
    prior to executing every single counterfactual branch.
    """

    def run_counterfactual_branches(
        self,
        env: TransactionalEnv,
        candidate_actions: list[str],
        branch_executor: Callable[[TransactionalEnv, str], Any],
        extra_vars: Optional[dict[str, Any]] = None,
    ) -> CounterfactualReplayReport:
        baseline_handle = env.create_snapshot(name="counterfactual_s0")
        h0 = env.state_hash(extra_vars=extra_vars)
        if h0 != baseline_handle.sha256_hash and extra_vars is None:
            raise SnapshotInvarianceError("Baseline snapshot hash mismatch upon creation.")

        pre_hashes: dict[str, str] = {}
        post_hashes: dict[str, str] = {}
        results: dict[str, Any] = {}

        try:
            for action in candidate_actions:
                restored_h = env.restore_snapshot(baseline_handle)
                pre_h = env.state_hash(extra_vars=extra_vars)
                if restored_h != baseline_handle.sha256_hash or pre_h != h0:
                    raise SnapshotInvarianceError(
                        f"Pre-branch invariance failed for {action}: expected {h0}, got {pre_h}"
                    )
                pre_hashes[action] = pre_h
                results[action] = branch_executor(env, action)
                post_hashes[action] = env.state_hash(extra_vars=extra_vars)

            # Final restore back to s_t^(0)
            env.restore_snapshot(baseline_handle)
            final_h = env.state_hash(extra_vars=extra_vars)
            if final_h != h0:
                raise SnapshotInvarianceError(
                    f"Final post-replay restoration hash mismatch: expected {h0}, got {final_h}"
                )
        finally:
            env.release_snapshot(baseline_handle)

        all_equal = all(h == h0 for h in pre_hashes.values()) and (final_h == h0)
        if not all_equal:
            raise SnapshotInvarianceError("Counterfactual branch hash equality assertion failed.")

        return CounterfactualReplayReport(
            baseline_hash=h0,
            pre_branch_hashes=pre_hashes,
            post_branch_hashes=post_hashes,
            final_restored_hash=final_h,
            branch_results=results,
            invariant_verified=True,
        )
