"""Governor package: composite cost model, stratified split-conformal calibration, and primal-dual selector."""

from src.governor.conformal import ConformalCalibrationArtifact, StratifiedConformalCalibrator
from src.governor.cost_model import CompositeCostModel, CostBreakdown
from src.governor.primal_dual import (
    LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES,
    ContextFeatures,
    ContextualSuccessEstimator,
    ContextualTailLatencyEstimator,
    DualOptimizationResult,
    FrozenGovernorBundle,
    GovernorDecision,
    HindsightOraclePolicy,
    PrimalDualGovernor,
    build_comparator_policy,
    compute_crn_jitter,
    compute_episode_attribution,
    extract_error_signature,
    select_hindsight_oracle_action,
)

__all__ = [
    "CompositeCostModel",
    "ConformalCalibrationArtifact",
    "ContextFeatures",
    "ContextualSuccessEstimator",
    "ContextualTailLatencyEstimator",
    "CostBreakdown",
    "LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES",
    "DualOptimizationResult",
    "FrozenGovernorBundle",
    "GovernorDecision",
    "HindsightOraclePolicy",
    "PrimalDualGovernor",
    "StratifiedConformalCalibrator",
    "build_comparator_policy",
    "compute_crn_jitter",
    "compute_episode_attribution",
    "extract_error_signature",
    "select_hindsight_oracle_action",
]
