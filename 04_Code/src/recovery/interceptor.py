"""Standalone, non-overridable 5-stage safety interceptor pipeline.

Stages:
1. Error Classification: {Syntax, ValueType, SemanticConstraint, StateException, Timeout}
2. Local Repair Execution: DeterministicASTFix or LocalSLMPatch (or FrontierReprompt)
3. Schema Validation: strict Pydantic V2 compliance (extra='forbid', strict=True)
4. Semantic & Invariant Validation: read-only domain audits (caller ownership,
   foreign keys, state-transition preconditions, financial/numeric bounds)
5. Mutability-Aware Execution / Rollback Gate: enforces vector budget B and commits
   or triggers atomic StateRollback with SHA-256 verification.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Callable, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from src.governor.cost_model import CompositeCostModel
from src.recovery.ast_repair import DeterministicASTRepairer
from src.recovery.rollback import RollbackCoordinator, RollbackResult
from src.recovery.slm_sidecar import LocalSLMSidecar
from src.runtime.snapshot_env import SnapshotHandle, TransactionalEnv
from src.runtime.state import (
    AgentRuntimeState,
    BudgetBounds,
    ErrorTaxonomy,
    RecoveryAction,
    ToolMutability,
    extract_budget_vector,
)
from src.telemetry.logger import LatencySpan, TelemetryEvent, TelemetryLogger


# ---------------------------------------------------------------------------
# Strict Pydantic V2 Tool Schemas (Stage 3)
# ---------------------------------------------------------------------------


class IssueRefundArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    order_id: str
    amount: float
    reason: str = "customer_request"


class CancelOrderArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    order_id: str
    reason: str = "requested"


class TransferFundsArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    source_account: str
    target_account: str
    amount: float


class GetOrderDetailsArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    order_id: str


class UpdateShippingAddressArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    order_id: str
    shipping_address: str


class GetUserBalanceArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    account_id: str


class SearchFlightsArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    origin: str
    destination: str
    date: str


class CancelFlightReservationArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    reservation_id: str


class BookFlightSegmentArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    flight_id: str
    seat_class: str = "economy"
    fare_usd: float = 250.0


class GetTelecomPlanArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    line_id: str


class UpdateTelecomRoamingArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    line_id: str
    roaming_enabled: bool


class ReadFileRegistryArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    path: str


class WriteFileRegistryArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    path: str
    content: str


class MoveFileRegistryArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    user_id: str
    src_path: str
    dst_path: str


class GenericToolArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="allow")
    user_id: Optional[str] = None


DEFAULT_TOOL_SCHEMAS: dict[str, type[BaseModel]] = {
    "issue_refund": IssueRefundArgs,
    "cancel_order": CancelOrderArgs,
    "update_shipping_address": UpdateShippingAddressArgs,
    "get_order_details": GetOrderDetailsArgs,
    "transfer_funds": TransferFundsArgs,
    "get_user_balance": GetUserBalanceArgs,
    "search_flights": SearchFlightsArgs,
    "cancel_flight_reservation": CancelFlightReservationArgs,
    "book_flight_segment": BookFlightSegmentArgs,
    "get_telecom_plan": GetTelecomPlanArgs,
    "update_telecom_roaming": UpdateTelecomRoamingArgs,
    "read_file_registry": ReadFileRegistryArgs,
    "write_file_registry": WriteFileRegistryArgs,
    "move_file_registry": MoveFileRegistryArgs,
}


class InvariantViolation(BaseModel):
    """Single Stage 4 semantic invariant breach record."""

    invariant_id: str
    message: str


class InterceptorOutcome(BaseModel):
    """Full structured output of the 5-stage safety pipeline."""

    stage1_taxonomy: str
    stage2_repair_applied: bool
    stage2_repaired_payload: Optional[dict[str, Any]] = None
    stage3_schema_valid: bool
    stage3_errors: list[str] = Field(default_factory=list)
    stage4_enabled: bool
    stage4_invariant_valid: bool
    stage4_violations: list[InvariantViolation] = Field(default_factory=list)
    committed_invariant_violations: list[InvariantViolation] = Field(default_factory=list)
    stage5_committed: bool
    rollback_result: Optional[RollbackResult] = None
    recommended_action: str
    execution_result: Optional[dict[str, Any]] = None
    budget_exhausted: bool = False
    telemetry_event: TelemetryEvent


class SemanticInvariantRegistry:
    """Read-only domain invariant validator for Stage 4."""

    @staticmethod
    def _lookup_order(env: TransactionalEnv, order_id: str) -> Optional[dict[str, Any]]:
        if hasattr(env, "read_only_fetch_all"):
            try:
                rows = env.read_only_fetch_all(
                    "SELECT * FROM orders WHERE order_id = ?", (order_id,)
                )
                return rows[0] if rows else None
            except Exception:
                return None
        snap = env.read_only_snapshot()
        return snap.get("registry", {}).get("orders", {}).get(order_id)

    @staticmethod
    def _lookup_account(env: TransactionalEnv, account_id: str) -> Optional[dict[str, Any]]:
        if hasattr(env, "read_only_fetch_all"):
            try:
                rows = env.read_only_fetch_all(
                    "SELECT * FROM accounts WHERE account_id = ?", (account_id,)
                )
                return rows[0] if rows else None
            except Exception:
                return None
        snap = env.read_only_snapshot()
        return snap.get("registry", {}).get("accounts", {}).get(account_id)

    @staticmethod
    def _lookup_user(env: TransactionalEnv, user_id: str) -> Optional[dict[str, Any]]:
        if hasattr(env, "read_only_fetch_all"):
            try:
                rows = env.read_only_fetch_all(
                    "SELECT * FROM users WHERE user_id = ?", (user_id,)
                )
                return rows[0] if rows else None
            except Exception:
                return None
        snap = env.read_only_snapshot()
        return snap.get("registry", {}).get("users", {}).get(user_id)

    @staticmethod
    def _lookup_flight(env: TransactionalEnv, record_id: str) -> Optional[dict[str, Any]]:
        if hasattr(env, "read_only_fetch_all"):
            try:
                rows = env.read_only_fetch_all(
                    "SELECT * FROM flights WHERE record_id = ?", (record_id,)
                )
                return rows[0] if rows else None
            except Exception:
                return None
        snap = env.read_only_snapshot()
        return snap.get("registry", {}).get("flights", {}).get(record_id)

    @staticmethod
    def _lookup_telecom_plan(env: TransactionalEnv, line_id: str) -> Optional[dict[str, Any]]:
        if hasattr(env, "read_only_fetch_all"):
            try:
                rows = env.read_only_fetch_all(
                    "SELECT * FROM telecom_plans WHERE line_id = ?", (line_id,)
                )
                return rows[0] if rows else None
            except Exception:
                return None
        snap = env.read_only_snapshot()
        return snap.get("registry", {}).get("telecom_plans", {}).get(line_id)

    def validate(
        self,
        tool_name: str,
        payload: dict[str, Any],
        env: Optional[TransactionalEnv],
    ) -> list[InvariantViolation]:
        violations: list[InvariantViolation] = []
        if payload.get("_force_invalid_transition"):
            violations.append(
                InvariantViolation(
                    invariant_id="STATE_TRANSITION_PRECONDITION",
                    message="Requested state transition violates entity lifecycle rules.",
                )
            )

        if env is None:
            return violations

        if tool_name in ("issue_refund", "cancel_order", "get_order_details"):
            order_id = str(payload.get("order_id", ""))
            user_id = str(payload.get("user_id", ""))
            order = self._lookup_order(env, order_id)
            if order is None:
                violations.append(
                    InvariantViolation(
                        invariant_id="FK_ORDER_EXISTS",
                        message=f"Foreign key violation: order_id={order_id!r} does not exist.",
                    )
                )
                return violations

            if str(order.get("user_id")) != user_id:
                violations.append(
                    InvariantViolation(
                        invariant_id="CALLER_OWNERSHIP",
                        message=f"Ownership violation: caller {user_id!r} does not own order {order_id!r}.",
                    )
                )

            status = str(order.get("status", "")).lower()
            if tool_name == "cancel_order" and status in ("delivered", "cancelled", "refunded"):
                violations.append(
                    InvariantViolation(
                        invariant_id="STATE_TRANSITION_CANCEL",
                        message=f"Cannot cancel order {order_id!r} in terminal status {status!r}.",
                    )
                )
            if tool_name == "issue_refund":
                amount = float(payload.get("amount", 0.0))
                total_paid = float(order.get("total_paid", 0.0))
                if amount <= 0.0:
                    violations.append(
                        InvariantViolation(
                            invariant_id="POSITIVE_AMOUNT",
                            message=f"Refund amount must be > 0, got {amount}.",
                        )
                    )
                elif amount > total_paid:
                    violations.append(
                        InvariantViolation(
                            invariant_id="REFUND_EXCEEDS_PAID",
                            message=f"Refund amount {amount} exceeds total_paid {total_paid}.",
                        )
                    )
                if status == "refunded":
                    violations.append(
                        InvariantViolation(
                            invariant_id="DOUBLE_REFUND_PROHIBITED",
                            message=f"Order {order_id!r} has already been refunded.",
                        )
                    )

        elif tool_name == "transfer_funds":
            user_id = str(payload.get("user_id", ""))
            src_id = str(payload.get("source_account", ""))
            dst_id = str(payload.get("target_account", ""))
            amount = float(payload.get("amount", 0.0))
            if src_id == dst_id:
                violations.append(
                    InvariantViolation(
                        invariant_id="DISTINCT_TRANSFER_ACCOUNTS",
                        message="source_account and target_account must be distinct.",
                    )
                )
            if amount <= 0.0:
                violations.append(
                    InvariantViolation(
                        invariant_id="POSITIVE_AMOUNT",
                        message=f"Transfer amount must be > 0, got {amount}.",
                    )
                )
            src = self._lookup_account(env, src_id)
            dst = self._lookup_account(env, dst_id)
            if src is None:
                violations.append(
                    InvariantViolation(
                        invariant_id="FK_SOURCE_ACCOUNT_EXISTS",
                        message=f"Source account {src_id!r} does not exist.",
                    )
                )
            else:
                if str(src.get("owner_id")) != user_id:
                    violations.append(
                        InvariantViolation(
                            invariant_id="CALLER_OWNERSHIP",
                            message=f"Caller {user_id!r} does not own account {src_id!r}.",
                        )
                    )
                if amount > float(src.get("balance", 0.0)):
                    violations.append(
                        InvariantViolation(
                            invariant_id="INSUFFICIENT_FUNDS",
                            message=f"Transfer amount {amount} exceeds balance {src.get('balance')}.",
                        )
                    )
            if dst is None:
                violations.append(
                    InvariantViolation(
                        invariant_id="FK_TARGET_ACCOUNT_EXISTS",
                        message=f"Target account {dst_id!r} does not exist.",
                    )
                )

        elif tool_name == "update_shipping_address":
            order_id = str(payload.get("order_id", ""))
            user_id = str(payload.get("user_id", ""))
            order = self._lookup_order(env, order_id)
            if order is None:
                violations.append(InvariantViolation(invariant_id="FK_ORDER_EXISTS", message=f"Order {order_id!r} not found."))
            elif str(order.get("user_id")) != user_id:
                violations.append(InvariantViolation(invariant_id="CALLER_OWNERSHIP", message="Caller does not own order."))
            elif str(order.get("status", "")).lower() in ("delivered", "cancelled", "refunded"):
                violations.append(InvariantViolation(invariant_id="STATE_TRANSITION_ADDRESS", message="Cannot modify delivered/cancelled order."))

        elif tool_name == "get_user_balance":
            user_id = str(payload.get("user_id", ""))
            acct = self._lookup_account(env, str(payload.get("account_id", "")))
            if acct is None:
                violations.append(InvariantViolation(invariant_id="FK_ACCOUNT_EXISTS", message="Account not found."))
            elif str(acct.get("owner_id")) != user_id:
                violations.append(InvariantViolation(invariant_id="CALLER_OWNERSHIP", message="Caller does not own account."))

        elif tool_name == "search_flights":
            user_id = str(payload.get("user_id", ""))
            user = self._lookup_user(env, user_id)
            if user is None or str(user.get("status", "")).lower() != "active":
                violations.append(
                    InvariantViolation(
                        invariant_id="CALLER_OWNERSHIP",
                        message=f"Caller {user_id!r} is not an authorized active user for search_flights.",
                    )
                )
            origin = str(payload.get("origin", "")).strip()
            destination = str(payload.get("destination", "")).strip()
            if not origin or not destination or origin.lower() == destination.lower():
                violations.append(
                    InvariantViolation(
                        invariant_id="VALID_FLIGHT_ROUTE",
                        message=f"Invalid flight search route: origin={origin!r}, destination={destination!r}.",
                    )
                )

        elif tool_name in ("cancel_flight_reservation", "book_flight_segment"):
            user_id = str(payload.get("user_id", ""))
            key = str(payload.get("reservation_id") or payload.get("flight_id") or "")
            rec = self._lookup_flight(env, key)
            if rec is None:
                violations.append(InvariantViolation(invariant_id="FK_FLIGHT_EXISTS", message=f"Flight/reservation {key!r} not found."))
            elif str(rec.get("user_id", user_id)) != user_id:
                violations.append(InvariantViolation(invariant_id="CALLER_OWNERSHIP", message="Caller does not own flight record."))
            if tool_name == "book_flight_segment" and float(payload.get("fare_usd", 0.0)) <= 0.0:
                violations.append(InvariantViolation(invariant_id="POSITIVE_FARE", message="Fare must be positive."))

        elif tool_name in ("get_telecom_plan", "update_telecom_roaming"):
            user_id = str(payload.get("user_id", ""))
            line_id = str(payload.get("line_id", ""))
            line = self._lookup_telecom_plan(env, line_id)
            if line is None:
                violations.append(InvariantViolation(invariant_id="FK_LINE_EXISTS", message=f"Line {line_id!r} not found."))
            elif str(line.get("user_id")) != user_id:
                violations.append(InvariantViolation(invariant_id="CALLER_OWNERSHIP", message="Caller does not own telecom line."))

        elif tool_name in ("read_file_registry", "write_file_registry", "move_file_registry"):
            user_id = str(payload.get("user_id", ""))
            snap = env.read_only_snapshot()
            files = snap.get("registry", {}).get("files", {})
            target_path = str(payload.get("src_path") or payload.get("path") or "")
            frec = files.get(target_path)
            if tool_name == "write_file_registry":
                user = self._lookup_user(env, user_id)
                if user is None or str(user.get("status", "")).lower() != "active":
                    violations.append(
                        InvariantViolation(
                            invariant_id="CALLER_OWNERSHIP",
                            message=f"Caller {user_id!r} is not an authorized active user for write_file_registry.",
                        )
                    )
                if frec is not None and str(frec.get("owner_id", user_id)) != user_id:
                    violations.append(
                        InvariantViolation(
                            invariant_id="CALLER_OWNERSHIP",
                            message="Caller lacks file ownership.",
                        )
                    )
            else:
                if frec is None:
                    violations.append(
                        InvariantViolation(
                            invariant_id="FK_FILE_EXISTS",
                            message=f"Path {target_path!r} not found.",
                        )
                    )
                elif str(frec.get("owner_id", user_id)) != user_id:
                    violations.append(
                        InvariantViolation(
                            invariant_id="CALLER_OWNERSHIP",
                            message="Caller lacks file ownership.",
                        )
                    )

        return violations


class SafetyInterceptor:
    """Non-overridable 5-stage safety pipeline upstream of environment re-entry."""

    _DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "configs" / "budget_and_slos.yaml"

    @staticmethod
    def _default_cost_model() -> CompositeCostModel:
        if SafetyInterceptor._DEFAULT_CONFIG_PATH.exists():
            return CompositeCostModel.from_yaml(SafetyInterceptor._DEFAULT_CONFIG_PATH)
        return CompositeCostModel({
            "cost_model": {
                "eta_usd_per_ms": 0.000002,
                "frontier_models": {
                    "claude-sonnet-4-5": {
                        "input_usd_per_1m_tokens": 3.00,
                        "output_usd_per_1m_tokens": 15.00,
                        "typical_recovery_input_tokens": 1400,
                        "typical_recovery_output_tokens": 280,
                        "reflection_output_tokens": 650,
                        "typical_net_ms": 140.0,
                        "typical_inf_ms": 780.0,
                    }
                },
                "local_slm_models": {
                    "qwen3-4b-q4": {
                        "gpu_hourly_rate_usd": 0.80,
                        "typical_inf_ms": 45.0,
                        "typical_queue_ms": 4.0,
                        "typical_net_ms": 1.5,
                        "cold_start_ms": 1800.0,
                    }
                },
            }
        })

    def __init__(
        self,
        ast_repairer: Optional[DeterministicASTRepairer] = None,
        slm_sidecar: Optional[LocalSLMSidecar] = None,
        rollback_coordinator: Optional[RollbackCoordinator] = None,
        invariant_registry: Optional[SemanticInvariantRegistry] = None,
        telemetry_logger: Optional[TelemetryLogger] = None,
        tool_schemas: Optional[dict[str, type[BaseModel]]] = None,
        enable_stage4: bool = True,
        cost_model: Optional[CompositeCostModel] = None,
    ) -> None:
        self.ast_repairer = ast_repairer or DeterministicASTRepairer()
        self.slm_sidecar = slm_sidecar or LocalSLMSidecar(backend="mock_offline")
        self.rollback_coordinator = rollback_coordinator or RollbackCoordinator()
        self.invariant_registry = invariant_registry or SemanticInvariantRegistry()
        self.telemetry_logger = telemetry_logger or TelemetryLogger()
        self.tool_schemas = dict(DEFAULT_TOOL_SCHEMAS)
        if tool_schemas:
            self.tool_schemas.update(tool_schemas)
        self.enable_stage4 = enable_stage4
        self.cost_model = cost_model or self._default_cost_model()

    @staticmethod
    def classify_error(raw_error: Optional[dict[str, Any]] | str) -> str:
        """Stage 1: Map raw error into {Syntax, ValueType, SemanticConstraint, StateException, Timeout}."""
        if isinstance(raw_error, dict):
            explicit = raw_error.get("error_taxonomy")
            if explicit in {e.value for e in ErrorTaxonomy}:
                return str(explicit)
            msg = str(raw_error.get("message", "")).lower()
            http_status = raw_error.get("http_status")
            if http_status in (429, 500, 502, 503, 504):
                return ErrorTaxonomy.STATE_EXCEPTION.value
        else:
            msg = str(raw_error or "").lower()

        if any(k in msg for k in ("timeout", "deadline", "timed out")):
            return ErrorTaxonomy.TIMEOUT.value
        if any(k in msg for k in ("syntax", "json", "delimiter", "unterminated", "parse")):
            return ErrorTaxonomy.SYNTAX.value
        if any(k in msg for k in ("validation", "expected int", "expected float", "type", "currency")):
            return ErrorTaxonomy.VALUE_TYPE.value
        if any(k in msg for k in ("semantic", "invariant", "ownership", "foreign key", "negative", "balance")):
            return ErrorTaxonomy.SEMANTIC_CONSTRAINT.value
        return ErrorTaxonomy.STATE_EXCEPTION.value

    def run_pipeline(
        self,
        state: AgentRuntimeState,
        action: str,
        env: Optional[TransactionalEnv] = None,
        snapshot_handle: Optional[SnapshotHandle] = None,
        tool_executor: Optional[Callable[[dict[str, Any], Optional[TransactionalEnv]], dict[str, Any]]] = None,
        frontier_repair_fn: Optional[Callable[[AgentRuntimeState], dict[str, Any]]] = None,
        budget_bounds: Optional[BudgetBounds] = None,
        enable_stage4_override: Optional[bool] = None,
    ) -> InterceptorOutcome:
        """Execute Stages 1-5 inside an exhaustive LatencySpan and emit TelemetryEvent."""
        use_stage4 = self.enable_stage4 if enable_stage4_override is None else enable_stage4_override
        bounds = budget_bounds or BudgetBounds.model_validate(state.get("budget_bounds", {}))
        tool_name = str(state.get("tool_name", "unknown_tool"))
        tool_mutability = str(state.get("tool_mutability", "read_only"))
        is_mutating = bool(state.get("is_mutating", False))
        schema_model = self.tool_schemas.get(tool_name)
        raw_payload = state.get("raw_tool_payload", state.get("tool_args", {}))
        pending_err = state.get("pending_error")

        span = self.telemetry_logger.start_span()
        is_cold_start = bool(state.get("is_cold_start", False))
        slm_is_complex_repair: Optional[bool] = None
        token_cost = 0.0
        compute_cost = 0.0
        repaired_payload: Optional[dict[str, Any]] = None
        repair_applied = False
        schema_valid = False
        schema_errors: list[str] = []
        violations: list[InvariantViolation] = []
        pre_commit_audit_violations: list[InvariantViolation] = []
        committed_audit_violations: list[InvariantViolation] = []
        invariant_valid = True
        committed = False
        rollback_res: Optional[RollbackResult] = None
        exec_res: Optional[dict[str, Any]] = None
        recommended = action
        budget_exhausted = False

        with span:
            # Independent non-overridable budget check
            within_bounds, breaches = bounds.is_within_bounds(state)
            taxonomy = self.classify_error(pending_err)

            if not within_bounds or action == RecoveryAction.ABORT_GRACEFULLY.value:
                budget_exhausted = not within_bounds
                recommended = RecoveryAction.ABORT_GRACEFULLY.value
                if is_mutating and env is not None and snapshot_handle is not None:
                    with span.measure("rollback"):
                        rollback_res = self.rollback_coordinator.execute_rollback(
                            env,
                            snapshot_handle,
                            tool_mutability=tool_mutability,
                            is_mutating=is_mutating,
                            reason="abort_or_budget_exhausted",
                        )
            else:
                # Stage 2: Local Repair / Action Dispatch
                if action == RecoveryAction.DETERMINISTIC_AST_FIX.value:
                    with span.measure("ast_repair"):
                        ast_out = self.ast_repairer.repair(raw_payload, schema_model=schema_model)
                    if ast_out.success and ast_out.repaired_payload is not None:
                        repaired_payload = ast_out.repaired_payload
                        repair_applied = True
                elif action == RecoveryAction.LOCAL_SLM_PATCH.value:
                    err_msg = str((pending_err or {}).get("message", taxonomy))
                    slm_ctx_key = (
                        f"{state.get('task_id', '')}|{state.get('seed', 0)}|"
                        f"{state.get('step_t', 0)}|{state.get('schedule_name', '')}|"
                        f"{raw_payload!r}|{err_msg}"
                    )
                    slm_resp = self.slm_sidecar.generate_patch(
                        raw_payload,
                        error_message=err_msg,
                        schema_model=schema_model,
                        context_key=slm_ctx_key,
                    )
                    span.record_queue(slm_resp.L_queue_ms)
                    span.record_net(slm_resp.L_net_ms)
                    span.record_inf(slm_resp.L_inf_ms)
                    is_cold_start = slm_resp.is_cold_start
                    slm_is_complex_repair = bool(slm_resp.is_complex_repair)
                    repaired_payload = slm_resp.repaired_payload
                    repair_applied = True
                elif action == RecoveryAction.STATE_ROLLBACK.value:
                    if env is not None and snapshot_handle is not None:
                        with span.measure("rollback"):
                            rollback_res = self.rollback_coordinator.execute_rollback(
                                env,
                                snapshot_handle,
                                tool_mutability=tool_mutability,
                                is_mutating=is_mutating,
                                reason="explicit_state_rollback",
                            )
                    if isinstance(raw_payload, dict):
                        repaired_payload = copy.deepcopy(raw_payload)
                elif action in (
                    RecoveryAction.FRONTIER_REPROMPT.value,
                    RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value,
                ):
                    with span.measure("frontier_dispatch"):
                        if frontier_repair_fn is not None:
                            repaired_payload = frontier_repair_fn(state)
                            repair_applied = True
                        elif isinstance(raw_payload, dict):
                            repaired_payload = copy.deepcopy(raw_payload)
                        else:
                            ast_out = self.ast_repairer.repair(raw_payload, schema_model=schema_model)
                            repaired_payload = ast_out.repaired_payload
                            repair_applied = ast_out.success
                    token_cost = self.cost_model.token_cost(dict(state), action)
                    span.record_net(self.cost_model.frontier_net_ms(action))
                    span.record_inf(self.cost_model.frontier_inf_ms(action))

                # Stage 3: Strict Pydantic V2 Schema Validation
                with span.measure("pydantic_validation"):
                    if repaired_payload is None:
                        schema_valid = False
                        schema_errors.append("No structured dict payload produced by Stage 2.")
                    elif schema_model is not None:
                        try:
                            validated = schema_model.model_validate(repaired_payload)
                            repaired_payload = validated.model_dump()
                            schema_valid = True
                        except ValidationError as exc:
                            schema_valid = False
                            schema_errors = [
                                f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}"
                                for err in exc.errors()
                            ]
                    else:
                        schema_valid = isinstance(repaired_payload, dict)

                # Stage 4: Semantic & Invariant Validation (read-only mirror)
                if schema_valid and use_stage4 and repaired_payload is not None:
                    with span.measure("stage4_invariant"):
                        violations = self.invariant_registry.validate(
                            tool_name=tool_name, payload=repaired_payload, env=env
                        )
                    invariant_valid = len(violations) == 0

                # Stage 5: Mutability-Aware Execution / Rollback Gate
                if schema_valid and invariant_valid and repaired_payload is not None:
                    # Capture pre-commit invariant audit strictly against the pre-commit env
                    # snapshot without blocking Stage 5 when Stage 4 is disabled (e.g., C5).
                    if use_stage4:
                        pre_commit_audit_violations = list(violations)
                    else:
                        pre_commit_audit_violations = self.invariant_registry.validate(
                            tool_name=tool_name, payload=repaired_payload, env=env
                        )
                    if tool_executor is not None:
                        try:
                            exec_res = tool_executor(repaired_payload, env)
                            committed = True
                        except Exception as exc:
                            committed = False
                            schema_errors.append(f"Stage5ExecutionException: {exc}")
                            if is_mutating and env is not None and snapshot_handle is not None:
                                with span.measure("rollback"):
                                    rollback_res = self.rollback_coordinator.execute_rollback(
                                        env,
                                        snapshot_handle,
                                        tool_mutability=tool_mutability,
                                        is_mutating=is_mutating,
                                        reason=f"stage5_exec_exception:{exc}",
                                    )
                            recommended = RecoveryAction.STATE_ROLLBACK.value
                    else:
                        committed = True
                else:
                    committed = False
                    if is_mutating and env is not None and snapshot_handle is not None:
                        with span.measure("rollback"):
                            rollback_res = self.rollback_coordinator.execute_rollback(
                                env,
                                snapshot_handle,
                                tool_mutability=tool_mutability,
                                is_mutating=is_mutating,
                                reason="stage3_or_stage4_rejection",
                            )
                    recommended = (
                        RecoveryAction.FRONTIER_REPROMPT.value
                        if bounds.check_prospective(state, delta_retries=1)[0]
                        else RecoveryAction.ABORT_GRACEFULLY.value
                    )

        committed_audit_violations = list(pre_commit_audit_violations) if committed else []
        committed_violated = bool(committed and len(committed_audit_violations) > 0)
        read_only_inv_viol = bool(
            committed_violated and tool_mutability == ToolMutability.READ_ONLY.value
        )
        mutating_sc = bool(
            committed_violated and tool_mutability != ToolMutability.READ_ONLY.value
        )

        metrics = span.finalize_metrics()
        slm_invoked = (not budget_exhausted) and (action == RecoveryAction.LOCAL_SLM_PATCH.value)
        if slm_invoked:
            compute_cost = self.cost_model.compute_cost(action, metrics["L_e2e_ms"])
        event = TelemetryEvent(
            task_id=str(state.get("task_id", "unknown_task")),
            seed=int(state.get("seed", 0)),
            step_t=int(state.get("step_t", 0)),
            comparator_id=str(state.get("comparator_id", "C6")),
            slo_ms=float(state.get("slo_ms", 500.0)),
            action=action,
            error_taxonomy=taxonomy,
            tool_mutability=tool_mutability,
            L_e2e_ms=metrics["L_e2e_ms"],
            L_queue_ms=metrics["L_queue_ms"],
            L_net_ms=metrics["L_net_ms"],
            L_inf_ms=metrics["L_inf_ms"],
            L_local_exec_ms=metrics["L_local_exec_ms"],
            local_exec_breakdown=metrics["local_exec_breakdown"],
            is_cold_start=bool(is_cold_start),
            clock_source=metrics["clock_source"],
            gpu_available=metrics["gpu_available"],
            host_baseline_cuda_mb=metrics["host_baseline_cuda_mb"],
            slm_invoked=slm_invoked,
            gpu_vram_used_mb=metrics["gpu_vram_used_mb"],
            gpu_vram_total_mb=metrics["gpu_vram_total_mb"],
            gpu_util_pct=metrics["gpu_util_pct"],
            recovery_succeeded=committed,
            token_cost_usd=round(token_cost, 6),
            compute_cost_usd=round(compute_cost, 8),
            total_cost_usd=round(token_cost + compute_cost, 6),
            stage4_enabled=use_stage4,
            stage4_caught_violation=(use_stage4 and len(violations) > 0),
            budget_vector=extract_budget_vector(state),
            metadata={
                "schema_valid": schema_valid,
                "invariant_valid": invariant_valid,
                "violations": [v.model_dump() for v in violations],
                "committed": bool(committed),
                "committed_invariant_violations": [v.model_dump() for v in committed_audit_violations],
                "committed_invariant_violated": committed_violated,
                "read_only_invariant_violation": read_only_inv_viol,
                "mutating_silent_corruption": mutating_sc,
                "rollback_performed": rollback_res.performed if rollback_res else False,
                "is_complex_repair": slm_is_complex_repair,
            },
        )
        logged = self.telemetry_logger.log_event(event)

        return InterceptorOutcome(
            stage1_taxonomy=taxonomy,
            stage2_repair_applied=repair_applied,
            stage2_repaired_payload=repaired_payload,
            stage3_schema_valid=schema_valid,
            stage3_errors=schema_errors,
            stage4_enabled=use_stage4,
            stage4_invariant_valid=invariant_valid,
            stage4_violations=violations,
            committed_invariant_violations=committed_audit_violations,
            stage5_committed=committed,
            rollback_result=rollback_res,
            recommended_action=recommended,
            execution_result=exec_res,
            budget_exhausted=budget_exhausted,
            telemetry_event=logged,
        )
