"""Composite recovery cost model C(x_t, a) = c_tok + c_compute + eta * E[L_e2e]."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import BaseModel

from src.runtime.state import RecoveryAction


class CostBreakdown(BaseModel):
    """Exact decomposed recovery cost in USD."""

    action: str
    c_tok_usd: float
    c_compute_usd: float
    expected_latency_ms: float
    eta_usd_per_ms: float
    latency_penalty_usd: float
    total_cost_usd: float


class CompositeCostModel:
    """Evaluates C(x_t, a) = c_tok(x_t, a) + c_compute(x_t, a) + eta * E[L_e2e(x_t, a)]."""

    def __init__(
        self,
        config_dict: dict[str, Any],
        frontier_model: str = "claude-sonnet-4-5",
        slm_model: str = "qwen3-4b-q4",
    ) -> None:
        self.config = config_dict
        cm = config_dict["cost_model"]
        self.eta_usd_per_ms = float(cm["eta_usd_per_ms"])
        self.frontier_cfg = cm["frontier_models"][frontier_model]
        self.slm_cfg = cm["local_slm_models"][slm_model]

    @classmethod
    def from_yaml(
        cls,
        path: Path | str,
        frontier_model: str = "claude-sonnet-4-5",
        slm_model: str = "qwen3-4b-q4",
    ) -> "CompositeCostModel":
        with open(path, "r", encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh)
        return cls(cfg, frontier_model=frontier_model, slm_model=slm_model)

    def _token_cost(self, context: dict[str, Any], action: str) -> float:
        if action in (
            RecoveryAction.DETERMINISTIC_AST_FIX.value,
            RecoveryAction.STATE_ROLLBACK.value,
            RecoveryAction.ABORT_GRACEFULLY.value,
            RecoveryAction.LOCAL_SLM_PATCH.value,
        ):
            return 0.0

        in_tok = float(
            context.get("frontier_input_tokens", self.frontier_cfg["typical_recovery_input_tokens"])
        )
        if action == RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value:
            out_tok = float(
                context.get("reflection_output_tokens", self.frontier_cfg["reflection_output_tokens"])
            )
        else:
            out_tok = float(
                context.get("frontier_output_tokens", self.frontier_cfg["typical_recovery_output_tokens"])
            )
        in_cost = (in_tok / 1_000_000.0) * float(self.frontier_cfg["input_usd_per_1m_tokens"])
        out_cost = (out_tok / 1_000_000.0) * float(self.frontier_cfg["output_usd_per_1m_tokens"])
        return in_cost + out_cost

    def _default_expected_latency_ms(self, context: dict[str, Any], action: str) -> float:
        is_cold = bool(context.get("is_cold_start", False))
        if action == RecoveryAction.DETERMINISTIC_AST_FIX.value:
            return 1.5
        if action == RecoveryAction.STATE_ROLLBACK.value:
            return 3.0
        if action == RecoveryAction.ABORT_GRACEFULLY.value:
            return 0.5
        if action == RecoveryAction.LOCAL_SLM_PATCH.value:
            base = (
                float(self.slm_cfg["typical_queue_ms"])
                + float(self.slm_cfg["typical_net_ms"])
                + float(self.slm_cfg["typical_inf_ms"])
                + 2.0
            )
            return base + (float(self.slm_cfg["cold_start_ms"]) if is_cold else 0.0)
        if action in (
            RecoveryAction.FRONTIER_REPROMPT.value,
            RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value,
        ):
            return self.frontier_net_ms(action) + self.frontier_inf_ms(action)
        return float(self.frontier_cfg["typical_net_ms"]) + float(self.frontier_cfg["typical_inf_ms"])

    def frontier_net_ms(self, action: str) -> float:
        """Return configured network/RPC latency (ms) for frontier actions."""
        if action in (
            RecoveryAction.FRONTIER_REPROMPT.value,
            RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value,
        ):
            return float(self.frontier_cfg["typical_net_ms"])
        return 0.0

    def frontier_inf_ms(self, action: str) -> float:
        """Return configured inference-only latency (ms) for frontier actions (excludes net/queue)."""
        if action == RecoveryAction.FRONTIER_STRUCTURED_REFLECTION.value:
            return float(self.frontier_cfg["typical_inf_ms"]) * 1.45
        if action == RecoveryAction.FRONTIER_REPROMPT.value:
            return float(self.frontier_cfg["typical_inf_ms"])
        return 0.0

    def token_cost(self, context: dict[str, Any], action: str) -> float:
        """Return token cost (USD) derived strictly from YAML pricing configuration."""
        return self._token_cost(context, action)

    def compute_cost(self, action: str, duration_ms: float) -> float:
        """Return GPU compute cost (USD) over end-to-end duration (ms) using YAML hourly rate."""
        return self._compute_cost(action, duration_ms)

    def max_reference_cost_usd(self) -> float:
        """Return maximum single-action token cost (USD) used to normalize the Lagrangian cost."""
        return max(self._token_cost({}, a.value) for a in RecoveryAction)

    def _compute_cost(self, action: str, expected_latency_ms: float) -> float:
        if action == RecoveryAction.LOCAL_SLM_PATCH.value:
            rate_per_hr = float(self.slm_cfg["gpu_hourly_rate_usd"])
            return (expected_latency_ms / 3_600_000.0) * rate_per_hr
        return 0.0

    def evaluate(
        self,
        context: dict[str, Any],
        action: str,
        expected_latency_ms: Optional[float] = None,
    ) -> CostBreakdown:
        exp_lat = (
            float(expected_latency_ms)
            if expected_latency_ms is not None
            else self._default_expected_latency_ms(context, action)
        )
        c_tok = self._token_cost(context, action)
        c_compute = self._compute_cost(action, exp_lat)
        lat_penalty = self.eta_usd_per_ms * exp_lat
        total = c_tok + c_compute + lat_penalty
        return CostBreakdown(
            action=action,
            c_tok_usd=c_tok,
            c_compute_usd=c_compute,
            expected_latency_ms=exp_lat,
            eta_usd_per_ms=self.eta_usd_per_ms,
            latency_penalty_usd=lat_penalty,
            total_cost_usd=total,
        )

    def evaluate_all(
        self,
        context: dict[str, Any],
        actions: list[str],
        expected_latencies: Optional[dict[str, float]] = None,
    ) -> dict[str, CostBreakdown]:
        out: dict[str, CostBreakdown] = {}
        for act in actions:
            lat = expected_latencies.get(act) if expected_latencies else None
            out[act] = self.evaluate(context, act, expected_latency_ms=lat)
        return out
