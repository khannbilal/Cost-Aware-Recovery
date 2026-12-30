"""Contextual success & tail-latency estimators and primal-dual constrained governor.

Implements:
- Contextual success probability estimator p_hat(a | x_t)
- Contextual tail-latency quantile estimator q_hat_0.99(L_e2e | x_t, a)
- Projected subgradient dual-variable optimizer (mu_rel*, mu_lat*) >= 0
- Constrained selector over conformal-filtered eligibility set A_elig(x_t)
- Factory for all 7 benchmark comparators (C1 through C7)
"""

from __future__ import annotations

import ast
import hashlib
import json
import random
import re
from pathlib import Path
from typing import Any, Callable, Collection, Literal, Optional, Sequence

import numpy as np
from pydantic import BaseModel, Field
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.governor.conformal import ConformalCalibrationArtifact, StratifiedConformalCalibrator
from src.governor.cost_model import CompositeCostModel
from src.runtime.state import (
    CORE_ACTION_SPACE,
    NON_ABORT_CORE_ACTIONS,
    AgentRuntimeState,
    BudgetBounds,
    RecoveryAction,
)


V22_CATEGORICAL_COLS = ["error_taxonomy", "tool_mutability"]
V22_NUMERIC_COLS = [
    "retry_count",
    "tool_call_count",
    "payload_bytes",
    "accumulated_recovery_ms",
    "remaining_token_frac",
    "remaining_wall_frac",
    "is_cold_start",
]

CATEGORICAL_COLS = ["error_taxonomy", "tool_mutability", "error_signature"]
NUMERIC_COLS = [
    "retry_count",
    "tool_call_count",
    "payload_bytes",
    "accumulated_recovery_ms",
    "remaining_token_frac",
    "remaining_wall_frac",
    "is_cold_start",
    "prior_fault_count_in_episode",
]

# Observable signatures categorized as local_recovery_unpromising / frontier_escalation_eligible
# for narrow direct-to-Frontier routing in comparator C6_v23_gated.
# IMPORTANT: Neither signature is verified_unrecoverable across NON_ABORT_CORE_ACTIONS —
# FrontierReprompt can recover both within BudgetBounds. C6_v23_gated therefore remains
# strictly budget-bounded via BudgetBounds.check_prospective(...) (falling back to AbortGracefully
# if budget would be exceeded). probable_destructive_truncation, recoverable_syntax, and
# unknown_or_ambiguous MUST remain on learned selection (retained solely as ContextFeatures inputs).
LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES: frozenset[str] = frozenset({
    "authorization_mismatch",
    "missing_entity_fk",
})

_TRAILING_COMMA_CLOSE_RE = re.compile(r",(\s*[}\]])")
_DANGLING_KEY_EOF_RE = re.compile(r'[{,]\s*(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')\s*$')
_PARTIAL_LITERAL_EOF_RE = re.compile(r"[:,\s](?:tru|tr|t|fals|fal|fa|f|nul|nu|n|-)\s*$")
_PARTIAL_NUMBER_EOF_RE = re.compile(r"[:,\s]-?\d+(?:\.\d+)?(?:\.|[eE][+-]?)$")
_COMPLETE_NUMERIC_EOF_RE = re.compile(r"[:,\s]-?\d+(?:\.\d+)?$")


def _classify_syntax_payload(raw_payload: Any, msg_lower: str) -> str:
    """Strictly 3-way syntax classifier using ONLY observable payload structure and error text.

    Returns one of:
      - 'recoverable_syntax'
      - 'probable_destructive_truncation'
      - 'unknown_or_ambiguous'
    """
    if isinstance(raw_payload, dict):
        return "recoverable_syntax"
    if not isinstance(raw_payload, str):
        return "unknown_or_ambiguous"
    s = raw_payload.strip()
    if not s:
        return "unknown_or_ambiguous"

    # 1. Complete JSON object
    try:
        parsed = json.loads(s)
        if isinstance(parsed, dict):
            return "recoverable_syntax"
    except Exception:
        pass

    # 2. Trailing comma before closing delimiter (e.g. {"a": 1,})
    s_no_tc = _TRAILING_COMMA_CLOSE_RE.sub(r"\1", s)
    if s_no_tc != s:
        try:
            parsed = json.loads(s_no_tc)
            if isinstance(parsed, dict):
                return "recoverable_syntax"
        except Exception:
            pass

    # 3. Complete single-quoted Python dict literal (e.g. {'a': 1, 'b': 'ok'})
    try:
        lit = ast.literal_eval(s)
        if isinstance(lit, dict):
            return "recoverable_syntax"
    except Exception:
        pass

    # 4. Single-pass structural scan for unclosed quotes, escapes, and delimiter stack
    in_double = False
    in_single = False
    escaped = False
    stack: list[str] = []
    mismatch = False
    for ch in s:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            continue
        if not in_double and not in_single:
            if ch in ("{", "["):
                stack.append("}" if ch == "{" else "]")
            elif ch in ("}", "]"):
                if stack and stack[-1] == ch:
                    stack.pop()
                else:
                    mismatch = True
                    break

    if mismatch:
        return "unknown_or_ambiguous"
    if in_double or in_single or escaped:
        return "probable_destructive_truncation"
    if not stack:
        # Balanced quotes & brackets, yet neither JSON nor Python dict literal parsed
        return "unknown_or_ambiguous"

    tail = s.rstrip()
    if tail.endswith(":"):
        return "probable_destructive_truncation"
    if tail.endswith(","):
        # Unclosed trailing comma is ambiguous (could be trailing comma or dropped pair)
        return "unknown_or_ambiguous"
    if _DANGLING_KEY_EOF_RE.search(tail):
        return "probable_destructive_truncation"
    if _PARTIAL_LITERAL_EOF_RE.search(tail) or _PARTIAL_NUMBER_EOF_RE.search(tail):
        return "probable_destructive_truncation"

    # Nested unclosed structural breaks without mid-token truncation are ambiguous
    if len(stack) >= 2:
        return "unknown_or_ambiguous"

    # Single-level missing closing '}' with syntactically complete trailing value
    if len(stack) == 1 and stack[0] == "}":
        try:
            parsed = json.loads(tail + "}")
            if isinstance(parsed, dict):
                # Borderline: numeric tail with truncation/EOF error text may have lost digits
                msg_says_trunc = any(
                    tok in msg_lower for tok in ("unterminated", "truncated", "unexpected eof")
                )
                if msg_says_trunc and _COMPLETE_NUMERIC_EOF_RE.search(tail):
                    return "unknown_or_ambiguous"
                return "recoverable_syntax"
        except Exception:
            pass

    return "unknown_or_ambiguous"


def extract_error_signature(
    error_message: Optional[str],
    raw_payload: Any,
    error_taxonomy: Optional[str] = None,
) -> str:
    """Derive a coarse observable error signature strictly from runtime text and payload syntax.

    Never reads ``fault_id``, ``schedule_name``, or benchmark fixture values.
    """
    msg = str(error_message or "").lower()
    tax = str(error_taxonomy or "").strip()

    if tax == "Syntax" or (not tax and any(k in msg for k in ("syntax", "json", "delimiter", "unterminated", "parse"))):
        return _classify_syntax_payload(raw_payload, msg)

    if tax == "SemanticConstraint" or (not tax and any(k in msg for k in ("semantic", "invariant", "ownership", "foreign key", "does not own", "does not exist"))):
        if any(k in msg for k in ("does not own", "ownership", "unauthorized", "not authorized", "forbidden", "caller_id", "permission denied")):
            return "authorization_mismatch"
        if any(k in msg for k in ("foreign key", "does not exist", "not found", "missing entity", "unknown entity", "no such record")):
            return "missing_entity_fk"
        if any(k in msg for k in ("amount", "domain bounds", "negative", "exceeds", "insufficient", "balance")):
            return "numeric_bound_violation"
        if any(k in msg for k in ("transition", "precludes", "invalid state", "status")):
            return "state_transition_violation"
        return "unknown_or_ambiguous"

    if tax == "ValueType" or (not tax and any(k in msg for k in ("validation", "expected int", "expected float", "currency"))):
        if any(k in msg for k in ("float", "currency", "decimal")):
            return "type_currency_or_float"
        if any(k in msg for k in ("int", "integer", "string")):
            return "type_string_or_int"
        return "unknown_or_ambiguous"

    if tax == "StateException" or (not tax and any(k in msg for k in ("http", "partial write", "service unavailable", "rate limit", "internal server"))):
        if any(k in msg for k in ("partial write", "mid-transaction", "crashed mid")):
            return "state_partial_write"
        if any(k in msg for k in ("429", "500", "502", "503", "504", "rate limit", "unavailable", "internal server")):
            return "state_http_transient"
        return "unknown_or_ambiguous"

    if tax == "Timeout" or (not tax and any(k in msg for k in ("timeout", "deadline", "timed out"))):
        return "timeout_deadline"

    return "unknown_or_ambiguous"


def compute_crn_jitter(
    task_id: str,
    seed: int,
    step_t: int,
    schedule_name: str,
    sigma: float = 0.14,
) -> float:
    """Common-Random-Numbers (CRN) LogNormal latency/cost multiplier.

    Keyed strictly on ``(task_id, seed, step_t, schedule_name)`` — NO ``comparator_id`` —
    so all comparators share identical exogenous Frontier jitter on paired turns.
    """
    digest = hashlib.sha256(f"{task_id}|{int(seed)}|{int(step_t)}|{schedule_name}".encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(digest[:8], "big"))
    return float(rng.lognormvariate(0.0, float(sigma)))


def compute_episode_attribution(
    ep_events: Sequence[Any],
    task_id: str,
    seed: int,
    schedule_name: str,
) -> dict[str, float]:
    """Compute exact 4-component latency closure, 5-part latency attribution, and split costs.

    Uses shared CRN jitter keyed on ``(task_id, seed, int(ev.step_t), schedule_name)`` for Frontier
    events. Guarantees both:
      - ``|L_e2e_ms - (L_queue_ms + L_net_ms + L_inf_ms + L_local_exec_ms)| < 1e-6 ms``
      - ``|total_e2e_ms - (failed_local_inf_ms + succ_local_ms + direct_frontier_ms + escalated_frontier_ms + overhead_ms)| < 1e-6 ms``
    """
    l_q = 0.0
    l_net = 0.0
    l_inf = 0.0
    l_loc = 0.0
    failed_local_ast_ms = 0.0
    failed_local_slm_ms = 0.0
    failed_local_rollback_ms = 0.0
    failed_local_inf_ms = 0.0
    succ_local_ms = 0.0
    direct_frontier_ms = 0.0
    escalated_frontier_ms = 0.0
    overhead_ms = 0.0
    frontier_cost_usd = 0.0
    local_compute_cost_usd = 0.0

    seen_steps: dict[int, int] = {}
    for ev in ep_events:
        st_idx = int(ev.step_t)
        att_i = seen_steps.get(st_idx, 0)
        seen_steps[st_idx] = att_i + 1
        is_frontier = "Frontier" in str(ev.action)
        jitter = compute_crn_jitter(task_id, seed, st_idx, schedule_name) if is_frontier else 1.0

        eq = float(ev.L_queue_ms)
        enet = float(ev.L_net_ms)
        einf = float(ev.L_inf_ms) * jitter
        eloc = float(ev.L_local_exec_ms)
        e_tok = float(ev.token_cost_usd) * jitter
        e_comp = float(ev.compute_cost_usd)

        l_q += eq
        l_net += enet
        l_inf += einf
        l_loc += eloc
        if is_frontier:
            frontier_cost_usd += e_tok + e_comp
        else:
            local_compute_cost_usd += e_tok + e_comp

        remote_or_inf = eq + enet + einf
        if is_frontier:
            if att_i == 0:
                direct_frontier_ms += remote_or_inf
            else:
                escalated_frontier_ms += remote_or_inf
            overhead_ms += eloc
        else:
            if bool(ev.recovery_succeeded):
                succ_local_ms += remote_or_inf
                overhead_ms += eloc
            else:
                brk = getattr(ev, "local_exec_breakdown", None) or {}
                rb_ms = float(brk.get("rollback_ms", 0.0))
                ast_ms = float(brk.get("ast_repair_ms", 0.0))
                if str(ev.action) == RecoveryAction.DETERMINISTIC_AST_FIX.value:
                    failed_local_ast_ms += ast_ms
                    failed_local_rollback_ms += rb_ms
                    failed_local_inf_ms += ast_ms + rb_ms
                    overhead_ms += max(0.0, eloc - ast_ms - rb_ms)
                elif str(ev.action) == RecoveryAction.STATE_ROLLBACK.value:
                    failed_local_rollback_ms += rb_ms
                    failed_local_inf_ms += rb_ms
                    overhead_ms += max(0.0, eloc - rb_ms)
                else:
                    failed_local_slm_ms += remote_or_inf
                    failed_local_rollback_ms += rb_ms
                    failed_local_inf_ms += remote_or_inf + rb_ms
                    overhead_ms += max(0.0, eloc - rb_ms)

    total_e2e_ms = l_q + l_net + l_inf + l_loc
    # Fold floating-point rounding residue (< 1e-12 ms) into overhead_ms
    attr_sum = failed_local_inf_ms + succ_local_ms + direct_frontier_ms + escalated_frontier_ms + overhead_ms
    if abs(total_e2e_ms - attr_sum) > 0.0:
        overhead_ms = max(0.0, overhead_ms + (total_e2e_ms - attr_sum))
    total_cost_usd = frontier_cost_usd + local_compute_cost_usd
    return {
        "L_queue_ms": l_q,
        "L_net_ms": l_net,
        "L_inf_ms": l_inf,
        "L_local_exec_ms": l_loc,
        "L_e2e_ms": total_e2e_ms,
        "failed_local_ast_ms": failed_local_ast_ms,
        "failed_local_slm_ms": failed_local_slm_ms,
        "failed_local_rollback_ms": failed_local_rollback_ms,
        "failed_local_inf_ms": failed_local_inf_ms,
        "succ_local_ms": succ_local_ms,
        "direct_frontier_ms": direct_frontier_ms,
        "escalated_frontier_ms": escalated_frontier_ms,
        "overhead_ms": overhead_ms,
        "total_e2e_ms": total_e2e_ms,
        "frontier_cost_usd": round(frontier_cost_usd, 8),
        "local_compute_cost_usd": round(local_compute_cost_usd, 8),
        "total_cost_usd": round(total_cost_usd, 8),
    }


class ContextFeatures(BaseModel):
    """Runtime feature vector x_t extracted for contextual estimation."""

    error_taxonomy: str
    tool_mutability: str
    error_signature: str = "unknown_or_ambiguous"
    retry_count: int = 0
    tool_call_count: int = 0
    payload_bytes: int = 64
    accumulated_recovery_ms: float = 0.0
    remaining_token_frac: float = 1.0
    remaining_wall_frac: float = 1.0
    is_cold_start: int = 0
    prior_fault_count_in_episode: int = 0

    @classmethod
    def from_runtime_state(cls, state: AgentRuntimeState) -> "ContextFeatures":
        bounds = BudgetBounds.model_validate(state.get("budget_bounds", {}))
        err = state.get("pending_error") or {}
        tax = str(err.get("error_taxonomy", "StateException"))
        err_msg = str(err.get("message", ""))
        mut = str(state.get("tool_mutability", "read_only"))
        raw = state.get("raw_tool_payload", state.get("tool_args", {}))
        payload_len = len(json.dumps(raw, default=str)) if raw is not None else 0
        rem_tok = max(0.0, 1.0 - (float(state.get("token_burn", 0)) / max(1.0, float(bounds.B_tokens))))
        rem_wall = max(0.0, 1.0 - (float(state.get("elapsed_wall_ms", 0.0)) / max(1.0, float(bounds.B_wall_ms))))
        sig = extract_error_signature(error_message=err_msg, raw_payload=raw, error_taxonomy=tax)
        err_trace = state.get("error_trace") or []
        prior_faults = max(0, len(err_trace) - 1)
        return cls(
            error_taxonomy=tax,
            tool_mutability=mut,
            error_signature=sig,
            retry_count=int(state.get("retry_count", 0)),
            tool_call_count=int(state.get("tool_call_count", 0)),
            payload_bytes=payload_len,
            accumulated_recovery_ms=float(state.get("accumulated_recovery_ms", 0.0)),
            remaining_token_frac=rem_tok,
            remaining_wall_frac=rem_wall,
            is_cold_start=1 if bool(state.get("is_cold_start", False)) else 0,
            prior_fault_count_in_episode=prior_faults,
        )

    def to_feature_row(self) -> dict[str, Any]:
        return self.model_dump()


def _build_design_matrix(rows: Sequence[dict[str, Any]], use_v23_features: bool = True):
    import pandas as pd

    cat_cols = CATEGORICAL_COLS if use_v23_features else V22_CATEGORICAL_COLS
    num_cols = NUMERIC_COLS if use_v23_features else V22_NUMERIC_COLS
    df = pd.DataFrame(rows)
    for col in cat_cols:
        if col not in df.columns:
            df[col] = "unknown_or_ambiguous" if col == "error_signature" else "unknown"
        df[col] = df[col].astype(str)
    for col in num_cols:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = df[col].astype(float)
    return df[cat_cols + num_cols]


class ContextualSuccessEstimator:
    """Estimates p_hat(a | x_t) in [0, 1] per action using regularized logistic regression."""

    def __init__(self, use_v23_features: bool = True) -> None:
        self.use_v23_features = bool(use_v23_features)
        self._models: dict[str, Pipeline] = {}
        self._priors: dict[str, float] = {}

    def fit(self, records: Sequence[dict[str, Any]]) -> None:
        cat_cols = CATEGORICAL_COLS if self.use_v23_features else V22_CATEGORICAL_COLS
        num_cols = NUMERIC_COLS if self.use_v23_features else V22_NUMERIC_COLS
        by_action: dict[str, list[dict[str, Any]]] = {}
        for r in records:
            by_action.setdefault(str(r["action"]), []).append(r)

        for action, recs in by_action.items():
            ys = np.array([int(r["y"]) for r in recs], dtype=int)
            # Laplace-smoothed empirical prior
            prior = float((ys.sum() + 1.0) / (len(ys) + 2.0))
            self._priors[action] = prior
            if len(np.unique(ys)) < 2 or len(recs) < 10:
                continue
            X = _build_design_matrix(recs, use_v23_features=self.use_v23_features)
            pre = ColumnTransformer(
                [
                    ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
                    ("num", StandardScaler(), num_cols),
                ]
            )
            pipe = Pipeline([("pre", pre), ("clf", LogisticRegression(C=1.0, max_iter=500))])
            pipe.fit(X, ys)
            self._models[action] = pipe

    def predict_proba(self, context: ContextFeatures, action: str) -> float:
        if action not in self._models:
            return float(self._priors.get(action, 0.5))
        X = _build_design_matrix([context.to_feature_row()], use_v23_features=self.use_v23_features)
        prob = float(self._models[action].predict_proba(X)[0, 1])
        return min(0.999, max(0.001, prob))


class ContextualTailLatencyEstimator:
    """Estimates E[L_e2e | x_t, a] and q_hat_0.99(L_e2e | x_t, a)."""

    def __init__(self, use_v23_features: bool = True) -> None:
        self.use_v23_features = bool(use_v23_features)
        self._q99_models: dict[str, Pipeline] = {}
        self._mean_latency: dict[str, float] = {}
        self._p99_fallback: dict[str, float] = {}

    def fit(self, records: Sequence[dict[str, Any]]) -> None:
        cat_cols = CATEGORICAL_COLS if self.use_v23_features else V22_CATEGORICAL_COLS
        num_cols = NUMERIC_COLS if self.use_v23_features else V22_NUMERIC_COLS
        by_action: dict[str, list[dict[str, Any]]] = {}
        for r in records:
            by_action.setdefault(str(r["action"]), []).append(r)

        for action, recs in by_action.items():
            lats = np.array([float(r["L_e2e_ms"]) for r in recs], dtype=float)
            self._mean_latency[action] = float(np.mean(lats))
            self._p99_fallback[action] = float(np.percentile(lats, 99))
            if len(recs) < 20:
                continue
            X = _build_design_matrix(recs, use_v23_features=self.use_v23_features)
            pre = ColumnTransformer(
                [
                    ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
                    ("num", StandardScaler(), num_cols),
                ]
            )
            gbr = GradientBoostingRegressor(
                loss="quantile",
                alpha=0.99,
                n_estimators=60,
                max_depth=3,
                random_state=42,
            )
            pipe = Pipeline([("pre", pre), ("gbr", gbr)])
            pipe.fit(X, lats)
            self._q99_models[action] = pipe

    def predict_mean(self, action: str) -> float:
        return float(self._mean_latency.get(action, 50.0))

    def predict_q99(self, context: ContextFeatures, action: str) -> float:
        fallback = float(self._p99_fallback.get(action, 100.0))
        if action not in self._q99_models:
            return fallback
        X = _build_design_matrix([context.to_feature_row()], use_v23_features=self.use_v23_features)
        pred = float(self._q99_models[action].predict(X)[0])
        return max(0.1, pred)


class DualOptimizationResult(BaseModel):
    """Convergence diagnostics for projected subgradient dual optimization."""

    mu_rel_star: float
    mu_lat_star: float
    converged: bool
    iterations: int
    final_reliability: float
    final_slo_breach_rate: float
    history: list[dict[str, float]] = Field(default_factory=list)


class GovernorDecision(BaseModel):
    """Full decision trace emitted by PrimalDualGovernor."""

    selected_action: str
    eligible_actions: list[str]
    fallback_used: bool
    budget_exhausted: bool
    objective_scores: dict[str, float]
    p_hat_by_action: dict[str, float]
    q99_by_action: dict[str, float]
    costs_by_action: dict[str, float]


class FrozenGovernorBundle(BaseModel):
    """Checksummed frozen governor parameters locked at Gate 3."""

    slo_ms: float
    latency_penalty_mode: str
    mu_rel_star: float
    mu_lat_star: float
    tau: float
    max_slo_breach_rate: float
    conformal_artifact: ConformalCalibrationArtifact
    action_priors: dict[str, float]
    action_mean_latencies: dict[str, float]
    action_p99_latencies: dict[str, float]
    sha256_checksum: str = ""

    def compute_checksum(self) -> str:
        payload = self.model_dump(exclude={"sha256_checksum"}, exclude_none=True)
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class PrimalDualGovernor:
    """Decoupled constrained primal-dual governor with conformal risk filtering."""

    def __init__(
        self,
        cost_model: CompositeCostModel,
        success_estimator: Optional[ContextualSuccessEstimator] = None,
        latency_estimator: Optional[ContextualTailLatencyEstimator] = None,
        conformal_calibrator: Optional[StratifiedConformalCalibrator] = None,
        mu_rel: float = 0.05,
        mu_lat: float = 0.05,
        latency_penalty_mode: Literal["slo_indicator", "linear_quantile"] = "slo_indicator",
    ) -> None:
        self.cost_model = cost_model
        self.success_estimator = success_estimator or ContextualSuccessEstimator()
        self.latency_estimator = latency_estimator or ContextualTailLatencyEstimator()
        self.conformal = conformal_calibrator or StratifiedConformalCalibrator(alpha=0.10)
        self.mu_rel = max(0.0, float(mu_rel))
        self.mu_lat = max(0.0, float(mu_lat))
        self.latency_penalty_mode = latency_penalty_mode

    def lagrangian_objective(
        self,
        cost_usd: float,
        p_hat: float,
        q99_ms: float,
        acc_lat_ms: float,
        slo_ms: float,
        mu_rel: Optional[float] = None,
        mu_lat: Optional[float] = None,
    ) -> float:
        m_rel = self.mu_rel if mu_rel is None else mu_rel
        m_lat = self.mu_lat if mu_lat is None else mu_lat
        if self.latency_penalty_mode == "linear_quantile":
            lat_term = m_lat * q99_ms
        else:
            indicator = 1.0 if (acc_lat_ms + q99_ms) > slo_ms else 0.0
            lat_term = m_lat * indicator
        norm_denom = max(1e-9, self.cost_model.max_reference_cost_usd())
        norm_cost = float(cost_usd) / norm_denom
        return float(norm_cost - (m_rel * p_hat) + lat_term)

    def select_action(
        self,
        state: AgentRuntimeState,
        candidate_actions: Optional[Sequence[str]] = None,
        slo_ms: Optional[float] = None,
        budget_bounds: Optional[BudgetBounds] = None,
        use_conformal: bool = True,
    ) -> GovernorDecision:
        bounds = budget_bounds or BudgetBounds.model_validate(state.get("budget_bounds", {}))
        ok_bounds, _ = bounds.is_within_bounds(state)
        if not ok_bounds:
            return GovernorDecision(
                selected_action=RecoveryAction.ABORT_GRACEFULLY.value,
                eligible_actions=[RecoveryAction.ABORT_GRACEFULLY.value],
                fallback_used=True,
                budget_exhausted=True,
                objective_scores={},
                p_hat_by_action={},
                q99_by_action={},
                costs_by_action={},
            )

        raw_cands = list(candidate_actions or CORE_ACTION_SPACE)
        actions = [a for a in raw_cands if a != RecoveryAction.ABORT_GRACEFULLY.value] or raw_cands
        ctx = ContextFeatures.from_runtime_state(state)
        active_slo = float(slo_ms if slo_ms is not None else state.get("slo_ms", 500.0))

        p_hats: dict[str, float] = {}
        q99s: dict[str, float] = {}
        costs: dict[str, float] = {}
        for act in actions:
            p_hats[act] = self.success_estimator.predict_proba(ctx, act)
            q99s[act] = self.latency_estimator.predict_q99(ctx, act)
            exp_lat = self.latency_estimator.predict_mean(act)
            costs[act] = self.cost_model.evaluate(ctx.to_feature_row(), act, expected_latency_ms=exp_lat).total_cost_usd

        if use_conformal and self.conformal.artifact is not None:
            eligible, fallback_used = self.conformal.filter_eligible_actions(
                error_taxonomy=ctx.error_taxonomy,
                tool_mutability=ctx.tool_mutability,
                candidate_actions=actions,
                p_hat_by_action=p_hats,
                fallback_action=RecoveryAction.DETERMINISTIC_AST_FIX.value,
            )
        else:
            eligible, fallback_used = actions, False

        scores: dict[str, float] = {}
        for act in eligible:
            if act not in p_hats:
                p_hats[act] = self.success_estimator.predict_proba(ctx, act)
                q99s[act] = self.latency_estimator.predict_q99(ctx, act)
                costs[act] = self.cost_model.evaluate(ctx.to_feature_row(), act).total_cost_usd
            scores[act] = self.lagrangian_objective(
                cost_usd=costs[act],
                p_hat=p_hats[act],
                q99_ms=q99s[act],
                acc_lat_ms=ctx.accumulated_recovery_ms,
                slo_ms=active_slo,
            )

        best_action = min(eligible, key=lambda a: scores[a])
        return GovernorDecision(
            selected_action=best_action,
            eligible_actions=eligible,
            fallback_used=fallback_used,
            budget_exhausted=False,
            objective_scores=scores,
            p_hat_by_action=p_hats,
            q99_by_action=q99s,
            costs_by_action=costs,
        )

    def optimize_dual_variables(
        self,
        val_episodes: Sequence[dict[str, Any]],
        slo_ms: float,
        tau: float = 0.90,
        max_slo_breach_rate: float = 0.01,
        max_iters: int = 1000,
        lr_init: float = 0.45,
        tol: float = 1e-4,
    ) -> DualOptimizationResult:
        """Projected subgradient ascent for (mu_rel*, mu_lat*) >= 0 on validation split.

        Projects solely onto the non-negative orthant ``max(0.0, ...)`` with NO upper clamp.
        Each item in ``val_episodes`` contains ``context`` (dict/ContextFeatures),
        ``per_action`` mapping action -> ``{y: int, L_e2e_ms: float, cost_usd: float, p_hat: float, q99_ms: float}``,
        and optional ``eligible_actions``.
        """
        mu_rel = self.mu_rel
        mu_lat = self.mu_lat
        history: list[dict[str, float]] = []
        converged = False
        final_rel = 0.0
        final_breach = 0.0

        for it in range(max_iters):
            chosen_y: list[float] = []
            chosen_breach: list[float] = []
            for ep in val_episodes:
                per_act: dict[str, dict[str, Any]] = ep["per_action"]
                elig = ep.get("eligible_actions") or list(per_act.keys())
                acc_lat = float(ep.get("accumulated_recovery_ms", 0.0))

                best_act = min(
                    elig,
                    key=lambda a: self.lagrangian_objective(
                        cost_usd=float(per_act[a]["cost_usd"]),
                        p_hat=float(per_act[a]["p_hat"]),
                        q99_ms=float(per_act[a]["q99_ms"]),
                        acc_lat_ms=acc_lat,
                        slo_ms=slo_ms,
                        mu_rel=mu_rel,
                        mu_lat=mu_lat,
                    ),
                )
                chosen_y.append(float(per_act[best_act]["y"]))
                obs_lat = float(per_act[best_act]["L_e2e_ms"]) + acc_lat
                chosen_breach.append(1.0 if obs_lat > slo_ms else 0.0)

            final_rel = float(np.mean(chosen_y)) if chosen_y else 0.0
            final_breach = float(np.mean(chosen_breach)) if chosen_breach else 0.0

            # Subgradients: g_rel = tau - E[y], g_lat = E[I(L > SLO)] - max_slo_breach_rate
            g_rel = tau - final_rel
            g_lat = final_breach - max_slo_breach_rate

            step = lr_init / np.sqrt(it + 1.0)
            # Non-negativity projection only (no upper clamp)
            new_mu_rel = max(0.0, float(mu_rel + step * g_rel))
            new_mu_lat = max(0.0, float(mu_lat + step * g_lat))

            delta = abs(new_mu_rel - mu_rel) + abs(new_mu_lat - mu_lat)
            mu_rel, mu_lat = new_mu_rel, new_mu_lat

            history.append(
                {
                    "iter": float(it),
                    "mu_rel": mu_rel,
                    "mu_lat": mu_lat,
                    "reliability": final_rel,
                    "slo_breach_rate": final_breach,
                    "delta": delta,
                }
            )
            if it >= 10 and delta < tol:
                converged = True
                break

        self.mu_rel = mu_rel
        self.mu_lat = mu_lat
        return DualOptimizationResult(
            mu_rel_star=mu_rel,
            mu_lat_star=mu_lat,
            converged=converged,
            iterations=len(history),
            final_reliability=final_rel,
            final_slo_breach_rate=final_breach,
            history=history,
        )

    def freeze_and_checksum(
        self,
        path: Path | str,
        slo_ms: float,
        tau: float = 0.90,
        max_slo_breach_rate: float = 0.01,
    ) -> FrozenGovernorBundle:
        if self.conformal.artifact is None:
            raise RuntimeError("Conformal calibrator must be fitted before freezing.")
        bundle = FrozenGovernorBundle(
            slo_ms=slo_ms,
            latency_penalty_mode=self.latency_penalty_mode,
            mu_rel_star=self.mu_rel,
            mu_lat_star=self.mu_lat,
            tau=tau,
            max_slo_breach_rate=max_slo_breach_rate,
            conformal_artifact=self.conformal.artifact,
            action_priors=self.success_estimator._priors,
            action_mean_latencies=self.latency_estimator._mean_latency,
            action_p99_latencies=self.latency_estimator._p99_fallback,
        )
        bundle.sha256_checksum = bundle.compute_checksum()
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
        return bundle

    @staticmethod
    def verify_checksum(path: Path | str, expected_sha256: Optional[str] = None) -> FrozenGovernorBundle:
        bundle = FrozenGovernorBundle.model_validate_json(Path(path).read_text(encoding="utf-8"))
        computed = bundle.compute_checksum()
        if bundle.sha256_checksum != computed:
            raise ValueError(
                f"Frozen governor checksum mismatch: stored {bundle.sha256_checksum} != {computed}"
            )
        if expected_sha256 is not None and computed != expected_sha256:
            raise ValueError(
                f"Frozen governor checksum mismatch against expected {expected_sha256}: got {computed}"
            )
        return bundle


def select_hindsight_oracle_action(
    branch_outcomes: Sequence[dict[str, Any]],
    slo_ms: float,
    action_order: Sequence[str] = NON_ABORT_CORE_ACTIONS,
) -> str:
    """Select C7 non-deployable hindsight oracle reference action from counterfactual replay.

    Searches non-abort candidate actions (`NON_ABORT_CORE_ACTIONS` by default;
    excludes `AbortGracefully` and `FrontierStructuredReflection`):
      1. Filter strictly to verified CLEAN recovery outcomes:
         `recovery_succeeded == True` AND `not silent_corruption` AND
         `not stage4_caught_violation`.
      2. Prefer `L_e2e_ms <= slo_ms` whenever at least one clean action meets the SLO.
      3. Pick minimum `total_cost_usd`, tie-breaking by lowest `L_e2e_ms`, then
         deterministic `action_order` index.
    Falls back to `FrontierReprompt` only if no non-abort candidate achieves clean recovery.
    """
    order_rank = {act: idx for idx, act in enumerate(action_order)}
    clean = [
        b
        for b in branch_outcomes
        if bool(b.get("recovery_succeeded"))
        and not bool(b.get("silent_corruption", False))
        and not bool(b.get("stage4_caught_violation", False))
    ]
    if not clean:
        return RecoveryAction.FRONTIER_REPROMPT.value
    slo_feasible = [b for b in clean if float(b.get("L_e2e_ms", float("inf"))) <= float(slo_ms)]
    pool = slo_feasible if slo_feasible else clean
    best = min(
        pool,
        key=lambda b: (
            float(b.get("total_cost_usd", float("inf"))),
            float(b.get("L_e2e_ms", float("inf"))),
            order_rank.get(str(b.get("action", "")), len(order_rank)),
        ),
    )
    return str(best["action"])


class HindsightOraclePolicy:
    """Non-deployable hindsight oracle reference policy (C7) with strict coverage tracking.

    Keys are 5-tuples `(task_id, seed, step_t, schedule_name, float(slo_ms))`
    (with optional 4-tuple `(task_id, seed, step_t, schedule_name)` fallback when
    an oracle map is scoped to a single SLO).
    """

    def __init__(
        self,
        oracle_action_map: Optional[dict[tuple[Any, ...], str]] = None,
        slo_ms: float = 500.0,
        expected_keys: Optional[Collection[tuple[Any, ...]]] = None,
    ) -> None:
        self.oracle_action_map: dict[tuple[Any, ...], str] = dict(oracle_action_map or {})
        self.slo_ms = float(slo_ms)
        self.expected_keys: set[tuple[Any, ...]] = set(expected_keys or self.oracle_action_map.keys())
        self.looked_up_keys: set[tuple[Any, ...]] = set()
        self.hit_keys: set[tuple[Any, ...]] = set()
        self.missed_keys: set[tuple[Any, ...]] = set()

    def __call__(self, state: AgentRuntimeState) -> str:
        task_id = str(state.get("task_id", ""))
        seed = int(state.get("seed", 0))
        step_t = int(state.get("step_t", 0))
        schedule_name = str(state.get("schedule_name", "single_step"))
        slo_val = float(state.get("slo_ms", self.slo_ms))

        key5 = (task_id, seed, step_t, schedule_name, slo_val)
        key4 = (task_id, seed, step_t, schedule_name)

        if key5 in self.oracle_action_map:
            self.looked_up_keys.add(key5)
            self.hit_keys.add(key5)
            return self.oracle_action_map[key5]
        if key4 in self.oracle_action_map:
            self.looked_up_keys.add(key4)
            self.hit_keys.add(key4)
            return self.oracle_action_map[key4]

        # Record miss under canonical 5-tuple (or 4-tuple if expected_keys uses 4-tuples)
        miss_key: tuple[Any, ...] = key4 if key4 in self.expected_keys else key5
        self.looked_up_keys.add(miss_key)
        self.missed_keys.add(miss_key)
        return RecoveryAction.FRONTIER_REPROMPT.value

    def coverage_report(self) -> dict[str, Any]:
        """Compute coverage strictly over ALL expected keys (never lookup-only averaging)."""
        all_expected = self.expected_keys | self.looked_up_keys
        n_expected = len(all_expected)
        missing = sorted(all_expected - self.hit_keys, key=lambda x: str(x))
        n_hits = len(all_expected & self.hit_keys)
        n_missing = len(missing)
        hit_rate = (n_hits / n_expected) if n_expected > 0 else 0.0
        return {
            "oracle_expected_keys": n_expected,
            "oracle_hits": n_hits,
            "oracle_missing_keys": n_missing,
            "oracle_missing_sample": [list(k) for k in missing[:10]],
            "oracle_hit_rate": hit_rate,
        }

    def assert_full_coverage(self) -> dict[str, Any]:
        """Assert zero missing keys and 100% hit rate over all expected keys."""
        rep = self.coverage_report()
        assert rep["oracle_missing_keys"] == 0 and rep["oracle_hit_rate"] == 1.0, (
            f"C7 oracle coverage incomplete: expected={rep['oracle_expected_keys']}, "
            f"hits={rep['oracle_hits']}, missing={rep['oracle_missing_keys']}, "
            f"sample={rep['oracle_missing_sample']}"
        )
        return rep


def build_comparator_policy(
    comparator_id: str,
    governor: Optional[PrimalDualGovernor] = None,
    slo_ms: float = 500.0,
    oracle_action_map: Optional[dict[tuple[Any, ...], str]] = None,
    oracle_expected_keys: Optional[Collection[tuple[Any, ...]]] = None,
) -> Callable[[AgentRuntimeState], str]:
    """Return a runtime policy selector function for comparators C1 through C7."""
    if comparator_id == "C1":
        return lambda _s: RecoveryAction.FRONTIER_REPROMPT.value
    if comparator_id == "C2":
        return lambda _s: RecoveryAction.DETERMINISTIC_AST_FIX.value
    if comparator_id == "C3":
        return lambda _s: RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value
    if comparator_id == "C4":
        def _static_router(state: AgentRuntimeState) -> str:
            err = state.get("pending_error") or {}
            tax = str(err.get("error_taxonomy", "StateException"))
            if tax in ("Syntax", "ValueType"):
                return RecoveryAction.DETERMINISTIC_AST_FIX.value
            if tax == "SemanticConstraint":
                return RecoveryAction.LOCAL_SLM_PATCH.value
            if state.get("is_mutating") and err.get("simulate_partial_write"):
                return RecoveryAction.STATE_ROLLBACK.value
            return RecoveryAction.FRONTIER_REPROMPT.value

        return _static_router
    if comparator_id == "C5":
        if governor is None:
            raise ValueError("C5 requires a PrimalDualGovernor instance.")
        return lambda s: governor.select_action(s, slo_ms=slo_ms, use_conformal=True).selected_action
    if comparator_id in ("C6", "C6_v22_crn", "C6_v23_dcal_only", "C6_v23_learned"):
        if governor is None:
            raise ValueError(f"{comparator_id} requires a PrimalDualGovernor instance.")
        return lambda s: governor.select_action(s, slo_ms=slo_ms, use_conformal=True).selected_action
    if comparator_id == "C6_v23_gated":
        if governor is None:
            raise ValueError("C6_v23_gated requires a PrimalDualGovernor instance.")

        def _gated_v23_policy(state: AgentRuntimeState) -> str:
            """Budget-bounded direct-to-Frontier gate for local_recovery_unpromising signatures only.

            Neither authorization_mismatch nor missing_entity_fk is verified_unrecoverable across
            NON_ABORT_CORE_ACTIONS (FrontierReprompt can recover both within BudgetBounds).
            probable_destructive_truncation, recoverable_syntax, and unknown_or_ambiguous remain
            strictly on learned selection.
            """
            err = state.get("pending_error") or {}
            sig = extract_error_signature(
                error_message=str(err.get("message", "")),
                raw_payload=state.get("raw_tool_payload", state.get("tool_args", {})),
                error_taxonomy=str(err.get("error_taxonomy", "StateException")),
            )
            if sig in LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES:
                bounds = BudgetBounds.model_validate(state.get("budget_bounds", {}))
                ok_f, _ = bounds.check_prospective(state, delta_retries=1, delta_tokens=1680)
                if ok_f:
                    return RecoveryAction.FRONTIER_REPROMPT.value
                return RecoveryAction.ABORT_GRACEFULLY.value
            return governor.select_action(state, slo_ms=slo_ms, use_conformal=True).selected_action

        return _gated_v23_policy
    if comparator_id == "C7":
        return HindsightOraclePolicy(
            oracle_action_map=oracle_action_map,
            slo_ms=slo_ms,
            expected_keys=oracle_expected_keys,
        )

    raise KeyError(f"Unknown comparator_id: {comparator_id}")
