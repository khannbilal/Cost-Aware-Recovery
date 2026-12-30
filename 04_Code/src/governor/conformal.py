"""Stratified Split-Conformal Risk Calibration.

Partitions calibration units into disjoint strata g in G indexed by
(error_taxonomy, tool_mutability) with sample size n_g.

Nonconformity score:
    s_i(a) = 1 - p_hat(a | x_i) if y_i == 1 else 1

Finite-sample adjusted quantile:
    q_hat_{1-alpha}^(g)(a) = Quantile({s_i(a)}_{i in I_g} U {1},
                                      ceil((n_g + 1)(1 - alpha)) / (n_g + 1))

Eligibility rule:
    Prune action a from A_elig(x_t) whenever 1 - p_hat(a | x_t) > q_hat_{1-alpha}^(g)(a).

Bounded risk estimate:
    R_hat_{1-alpha}(x_t, a) = min(1, 1 - p_hat(a | x_t) + q_hat_{1-alpha}^(g)(a)).

Validity Scope:
    Under within-stratum exchangeability of calibration and runtime failure events,
    this construction provides finite-sample stratum-marginal risk control within
    each stratum g, rather than unconstrained point-wise conditional coverage or
    trajectory-wide multi-step coverage.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Optional, Sequence

from pydantic import BaseModel, Field


class ConformalCalibrationArtifact(BaseModel):
    """Serializable, checksummed stratified conformal quantile artifact."""

    alpha: float
    quantiles: dict[str, float]  # key: f"{error_taxonomy}|{tool_mutability}|{action}"
    stratum_sizes: dict[str, int]
    empirical_miscoverage: dict[str, float]
    marginal_taxonomy_quantiles: dict[str, float] = Field(default_factory=dict)
    global_fallback_quantiles: dict[str, float] = Field(default_factory=dict)
    unit_mode: Optional[str] = None  # "unique_task_id_max_score" or "legacy_record_level"
    task_mean_quantiles: Optional[dict[str, float]] = None  # non-gating descriptive diagnostic
    stratum_fallback_used: Optional[dict[str, bool]] = None
    q_hat_lt_alpha_count: Optional[int] = None
    q_hat_lt_alpha_strata: Optional[list[str]] = None
    sha256_checksum: str = ""

    def compute_checksum(self) -> str:
        payload = self.model_dump(exclude={"sha256_checksum"}, exclude_none=True)
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class StratifiedConformalCalibrator:
    """Stratified finite-sample split-conformal risk filter over (error_taxonomy, tool_mutability)."""

    def __init__(self, alpha: float = 0.10) -> None:
        if not (0.0 < alpha < 1.0):
            raise ValueError(f"alpha must lie in (0, 1), got {alpha}")
        self.alpha = float(alpha)
        self.artifact: Optional[ConformalCalibrationArtifact] = None

    @staticmethod
    def _key(error_taxonomy: str, tool_mutability: str, action: str) -> str:
        return f"{error_taxonomy}|{tool_mutability}|{action}"

    @staticmethod
    def compute_nonconformity_score(p_hat: float, y: int) -> float:
        """Compute s_i(a) = 1 - p_hat(a | x_i) if y_i == 1 else 1."""
        if not (0.0 <= p_hat <= 1.0):
            raise ValueError(f"p_hat must be in [0, 1], got {p_hat}")
        if y not in (0, 1):
            raise ValueError(f"Outcome y must be binary {{0, 1}}, got {y}")
        return (1.0 - float(p_hat)) if y == 1 else 1.0

    @staticmethod
    def compute_finite_sample_quantile(scores: Sequence[float], alpha: float) -> float:
        """Exact order-statistic quantile at level ceil((n_g + 1)(1 - alpha)) / (n_g + 1).

        Computes on {s_i}_{i in I_g} union {1.0} using exact 1-based index
        k = ceil((n_g + 1)(1 - alpha)) clamped to [1, n_g + 1].
        """
        if not (0.0 < alpha < 1.0):
            raise ValueError(f"alpha must lie in (0, 1), got {alpha}")
        n_g = len(scores)
        augmented = sorted([float(s) for s in scores] + [1.0])
        k = math.ceil((n_g + 1) * (1.0 - alpha))
        k = max(1, min(n_g + 1, k))
        return float(augmented[k - 1])

    def fit(
        self,
        calibration_records: Sequence[dict[str, Any]],
        alpha: Optional[float] = None,
    ) -> ConformalCalibrationArtifact:
        """Fit finite-sample quantiles across (error_taxonomy, tool_mutability, action) strata.

        Each record requires keys: ``error_taxonomy``, ``tool_mutability``, ``action``,
        ``p_hat`` (float in [0, 1]), and ``y`` (0 or 1).

        When records include non-null ``task_id``, each ``(task_id, error_taxonomy,
        tool_mutability, action)`` cluster is collapsed to 1 exchangeable calibration unit
        using conservative ``max(nonconformity_score)`` (likewise for marginal taxonomy
        and global action fallbacks), so ``n_g`` counts unique ``task_id``s rather than
        correlated counterfactual turns. Task-mean quantiles are stored separately as
        non-gating descriptive diagnostics. When ``task_id`` is absent, legacy record-level
        mode is preserved for backward compatibility with unit tests.
        """
        use_alpha = self.alpha if alpha is None else float(alpha)
        self.alpha = use_alpha
        min_nonvacuous_n = math.ceil((1.0 - use_alpha) / use_alpha)

        has_task_ids = bool(calibration_records) and all(
            rec.get("task_id") is not None and str(rec.get("task_id")) != ""
            for rec in calibration_records
        )
        unit_mode = "unique_task_id_max_score" if has_task_ids else "legacy_record_level"

        quantiles: dict[str, float] = {}
        stratum_sizes: dict[str, int] = {}
        empirical_miscoverage: dict[str, float] = {}
        stratum_fallback_used: dict[str, bool] = {}
        task_mean_quantiles: Optional[dict[str, float]] = None

        if has_task_ids:
            stratum_task_scores: dict[str, dict[str, list[float]]] = {}
            tax_act_task_scores: dict[str, dict[str, list[float]]] = {}
            act_task_scores: dict[str, dict[str, list[float]]] = {}

            for rec in calibration_records:
                tid = str(rec["task_id"])
                tax = str(rec["error_taxonomy"])
                mut = str(rec["tool_mutability"])
                act = str(rec["action"])
                p_hat = float(rec["p_hat"])
                y = int(rec["y"])
                score = self.compute_nonconformity_score(p_hat=p_hat, y=y)
                k = self._key(tax, mut, act)
                stratum_task_scores.setdefault(k, {}).setdefault(tid, []).append(score)
                tax_act_task_scores.setdefault(f"{tax}|{act}", {}).setdefault(tid, []).append(score)
                act_task_scores.setdefault(act, {}).setdefault(tid, []).append(score)

            grouped_scores = {
                k: [max(v) for v in task_map.values()]
                for k, task_map in stratum_task_scores.items()
            }
            taxonomy_action_scores = {
                ta_k: [max(v) for v in task_map.values()]
                for ta_k, task_map in tax_act_task_scores.items()
            }
            action_scores = {
                a_k: [max(v) for v in task_map.values()]
                for a_k, task_map in act_task_scores.items()
            }

            # Descriptive non-gating task-mean quantiles
            grouped_mean_scores = {
                k: [sum(v) / len(v) for v in task_map.values()]
                for k, task_map in stratum_task_scores.items()
            }
            tax_act_mean_scores = {
                ta_k: [sum(v) / len(v) for v in task_map.values()]
                for ta_k, task_map in tax_act_task_scores.items()
            }
            marginal_mean_tax_q = {
                ta_key: self.compute_finite_sample_quantile(scores, use_alpha)
                for ta_key, scores in tax_act_mean_scores.items()
                if len(scores) >= min_nonvacuous_n
            }
            task_mean_quantiles = {}
            for k, m_scores in grouped_mean_scores.items():
                tax, _, act = k.split("|", 2)
                if len(m_scores) >= min_nonvacuous_n:
                    task_mean_quantiles[k] = self.compute_finite_sample_quantile(m_scores, use_alpha)
                elif f"{tax}|{act}" in marginal_mean_tax_q:
                    task_mean_quantiles[k] = marginal_mean_tax_q[f"{tax}|{act}"]
                else:
                    task_mean_quantiles[k] = self.compute_finite_sample_quantile(m_scores, use_alpha)
        else:
            grouped_scores = {}
            taxonomy_action_scores = {}
            action_scores = {}
            for rec in calibration_records:
                tax = str(rec["error_taxonomy"])
                mut = str(rec["tool_mutability"])
                act = str(rec["action"])
                p_hat = float(rec["p_hat"])
                y = int(rec["y"])
                score = self.compute_nonconformity_score(p_hat=p_hat, y=y)
                k = self._key(tax, mut, act)
                grouped_scores.setdefault(k, []).append(score)
                taxonomy_action_scores.setdefault(f"{tax}|{act}", []).append(score)
                action_scores.setdefault(act, []).append(score)

        marginal_tax_quantiles = {
            ta_key: self.compute_finite_sample_quantile(scores, use_alpha)
            for ta_key, scores in taxonomy_action_scores.items()
            if len(scores) >= min_nonvacuous_n
        }

        for k, scores in grouped_scores.items():
            tax, _, act = k.split("|", 2)
            if len(scores) >= min_nonvacuous_n:
                q_hat = self.compute_finite_sample_quantile(scores, use_alpha)
                used_fallback = False
            elif f"{tax}|{act}" in marginal_tax_quantiles:
                q_hat = marginal_tax_quantiles[f"{tax}|{act}"]
                used_fallback = True
            else:
                q_hat = self.compute_finite_sample_quantile(scores, use_alpha)
                used_fallback = True
            quantiles[k] = q_hat
            stratum_sizes[k] = len(scores)
            stratum_fallback_used[k] = used_fallback
            miscovered = sum(1 for s in scores if s > q_hat)
            empirical_miscoverage[k] = miscovered / len(scores) if scores else 0.0

        global_fallbacks = {
            act: self.compute_finite_sample_quantile(scores, use_alpha)
            for act, scores in action_scores.items()
        }
        q_hat_lt_alpha_strata = sorted(k for k, q in quantiles.items() if q < use_alpha)

        artifact = ConformalCalibrationArtifact(
            alpha=use_alpha,
            quantiles=quantiles,
            stratum_sizes=stratum_sizes,
            empirical_miscoverage=empirical_miscoverage,
            marginal_taxonomy_quantiles=marginal_tax_quantiles,
            global_fallback_quantiles=global_fallbacks,
            unit_mode=unit_mode,
            task_mean_quantiles=task_mean_quantiles,
            stratum_fallback_used=stratum_fallback_used,
            q_hat_lt_alpha_count=len(q_hat_lt_alpha_strata),
            q_hat_lt_alpha_strata=q_hat_lt_alpha_strata,
        )
        artifact.sha256_checksum = artifact.compute_checksum()
        self.artifact = artifact
        return artifact

    def get_quantile(self, error_taxonomy: str, tool_mutability: str, action: str) -> float:
        if self.artifact is None:
            return 1.0
        k = self._key(error_taxonomy, tool_mutability, action)
        if k in self.artifact.quantiles:
            return self.artifact.quantiles[k]
        ta_key = f"{error_taxonomy}|{action}"
        if ta_key in self.artifact.marginal_taxonomy_quantiles:
            return self.artifact.marginal_taxonomy_quantiles[ta_key]
        return self.artifact.global_fallback_quantiles.get(action, 1.0)

    def is_action_eligible(
        self,
        error_taxonomy: str,
        tool_mutability: str,
        action: str,
        p_hat: float,
    ) -> bool:
        """Return False (prune) iff nonconformity exceeds max(q_hat, alpha) and p_hat < 1 - alpha."""
        q_hat = self.get_quantile(error_taxonomy, tool_mutability, action)
        effective_thresh = max(q_hat, self.alpha)
        return (1.0 - float(p_hat)) <= effective_thresh

    def bounded_risk(
        self,
        error_taxonomy: str,
        tool_mutability: str,
        action: str,
        p_hat: float,
    ) -> float:
        """Return R_hat_{1-alpha}(x_t, a) = min(1, 1 - p_hat(a | x_t) + q_hat_{1-alpha}^(g)(a))."""
        q_hat = self.get_quantile(error_taxonomy, tool_mutability, action)
        return min(1.0, max(0.0, (1.0 - float(p_hat)) + q_hat))

    def filter_eligible_actions(
        self,
        error_taxonomy: str,
        tool_mutability: str,
        candidate_actions: Sequence[str],
        p_hat_by_action: dict[str, float],
        fallback_action: str = "AbortGracefully",
    ) -> tuple[list[str], bool]:
        """Return (A_elig(x_t), fallback_used)."""
        eligible = [
            act
            for act in candidate_actions
            if self.is_action_eligible(
                error_taxonomy=error_taxonomy,
                tool_mutability=tool_mutability,
                action=act,
                p_hat=float(p_hat_by_action.get(act, 0.0)),
            )
        ]
        if not eligible:
            return [fallback_action], True
        return eligible, False

    def save_artifact(self, path: Path | str) -> str:
        if self.artifact is None:
            raise RuntimeError("Cannot save conformal artifact before fit().")
        self.artifact.sha256_checksum = self.artifact.compute_checksum()
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self.artifact.model_dump_json(indent=2), encoding="utf-8")
        return self.artifact.sha256_checksum

    @classmethod
    def load_artifact(cls, path: Path | str, verify_checksum: bool = True) -> "StratifiedConformalCalibrator":
        art = ConformalCalibrationArtifact.model_validate_json(
            Path(path).read_text(encoding="utf-8")
        )
        if verify_checksum:
            expected = art.compute_checksum()
            if art.sha256_checksum != expected:
                raise ValueError(
                    f"Conformal artifact checksum mismatch: stored {art.sha256_checksum} != {expected}"
                )
        cal = cls(alpha=art.alpha)
        cal.artifact = art
        return cal
