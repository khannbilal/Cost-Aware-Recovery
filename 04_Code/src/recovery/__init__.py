"""Recovery package: deterministic AST repair, local SLM sidecar, rollback, and 5-stage interceptor."""

from src.recovery.ast_repair import ASTRepairResult, DeterministicASTRepairer
from src.recovery.interceptor import (
    DEFAULT_TOOL_SCHEMAS,
    InterceptorOutcome,
    InvariantViolation,
    SafetyInterceptor,
    SemanticInvariantRegistry,
)
from src.recovery.rollback import RollbackCoordinator, RollbackResult
from src.recovery.slm_sidecar import FieldPatchOp, LocalSLMSidecar, SLMDiffPatch, SLMResponse

__all__ = [
    "ASTRepairResult",
    "DEFAULT_TOOL_SCHEMAS",
    "DeterministicASTRepairer",
    "FieldPatchOp",
    "InterceptorOutcome",
    "InvariantViolation",
    "LocalSLMSidecar",
    "RollbackCoordinator",
    "RollbackResult",
    "SLMDiffPatch",
    "SLMResponse",
    "SafetyInterceptor",
    "SemanticInvariantRegistry",
]
