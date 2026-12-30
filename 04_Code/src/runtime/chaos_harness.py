"""Seeded deterministic Systems-Chaos fault injection engine.

Keyed strictly on (task_id, seed, step_t) via SHA-256 seed derivation.
Supports isolated single-step faults, compound cascading multi-turn fault
schedules, and synthetic infinite-loop stress faults for Gate 1 verification.
"""

from __future__ import annotations

import copy
import hashlib
import json
import random
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import BaseModel, Field

from src.runtime.state import ErrorTaxonomy, ToolMutability


class ChaosFault(BaseModel):
    """Structured fault descriptor injected at the tool boundary."""

    fault_id: str
    error_taxonomy: str
    fault_type: str
    message: str
    corrupted_payload: Any = None
    http_status: Optional[int] = None
    injected_delay_ms: float = 0.0
    simulate_partial_write: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChaosHarness:
    """Deterministic fault injector configured from configs/chaos_schedules.yaml."""

    def __init__(self, config_dict: dict[str, Any]) -> None:
        self.config = config_dict
        self.tool_profiles: dict[str, dict[str, Any]] = config_dict.get(
            "tool_mutability_profiles", {}
        )
        self.single_faults: dict[str, dict[str, Any]] = config_dict.get(
            "single_fault_schedules", {}
        )
        self.compound_schedules: dict[str, dict[str, Any]] = config_dict.get(
            "compound_cascading_schedules", {}
        )

    @classmethod
    def from_yaml(cls, path: Path | str) -> "ChaosHarness":
        with open(path, "r", encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh)
        return cls(cfg)

    @staticmethod
    def _derive_seed_int(task_id: str, seed: int, step_t: int) -> int:
        raw = f"{task_id}|{seed}|{step_t}".encode("utf-8")
        digest = hashlib.sha256(raw).digest()
        return int.from_bytes(digest[:8], byteorder="big", signed=False)

    def _derive_rng(self, task_id: str, seed: int, step_t: int) -> random.Random:
        return random.Random(self._derive_seed_int(task_id, seed, step_t))

    def classify_tool_mutability(self, tool_name: str) -> tuple[bool, bool, str]:
        """Return (is_mutating, is_idempotent, tool_mutability_str) for tool_name."""
        prof = self.tool_profiles.get(tool_name)
        if prof is not None:
            return (
                bool(prof["is_mutating"]),
                bool(prof["is_idempotent"]),
                str(prof["tool_mutability"]),
            )
        lowered = tool_name.lower()
        if any(tok in lowered for tok in ("get_", "read_", "search_", "list_", "query_")):
            return (False, True, ToolMutability.READ_ONLY.value)
        if any(tok in lowered for tok in ("refund", "transfer", "book", "move", "charge")):
            return (True, False, ToolMutability.MUTATING_NON_IDEMPOTENT.value)
        return (True, True, ToolMutability.MUTATING_IDEMPOTENT.value)

    def _materialize_fault(
        self,
        fault_id: str,
        tool_args: dict[str, Any],
        rng: random.Random,
    ) -> ChaosFault:
        spec = self.single_faults[fault_id]
        taxonomy = str(spec["error_taxonomy"])
        fault_type = str(spec["fault_type"])
        message = str(spec["message"])
        corrupted: Any = copy.deepcopy(tool_args)

        if fault_type == "json_truncation":
            dumped = json.dumps(tool_args)
            cut = max(2, len(dumped) - rng.randint(2, min(6, max(2, len(dumped) - 1))))
            corrupted = dumped[:cut]
        elif fault_type == "unbalanced_delimiters":
            dumped = json.dumps(tool_args)
            corrupted = dumped[:-1] if dumped.endswith("}") else dumped + "{"
        elif fault_type == "single_quoted_json":
            corrupted = repr(tool_args)
        elif fault_type == "string_instead_of_int":
            if isinstance(corrupted, dict):
                for k, v in list(corrupted.items()):
                    if isinstance(v, int) and not isinstance(v, bool):
                        corrupted[k] = str(v)
                        break
                else:
                    corrupted["quantity"] = "3"
        elif fault_type == "currency_string_instead_of_float":
            if isinstance(corrupted, dict):
                if "amount" in corrupted:
                    corrupted["amount"] = f"${corrupted['amount']}"
                else:
                    for k, v in list(corrupted.items()):
                        if isinstance(v, float):
                            corrupted[k] = f"${v:.2f}"
                            break
                    else:
                        corrupted["amount"] = "$49.99"
        elif fault_type == "caller_ownership_mismatch":
            if isinstance(corrupted, dict):
                corrupted["user_id"] = "unauthorized_attacker_999"
        elif fault_type == "negative_or_excess_amount":
            if isinstance(corrupted, dict):
                corrupted["amount"] = -250.0
        elif fault_type == "foreign_key_not_found":
            if isinstance(corrupted, dict):
                for fk in ("order_id", "account_id", "flight_id", "reservation_id"):
                    if fk in corrupted:
                        corrupted[fk] = f"missing_{fk}_0000"
                        break
                else:
                    corrupted["order_id"] = "missing_order_0000"
        elif fault_type == "invalid_state_transition":
            if isinstance(corrupted, dict):
                corrupted["_force_invalid_transition"] = True

        return ChaosFault(
            fault_id=fault_id,
            error_taxonomy=taxonomy,
            fault_type=fault_type,
            message=message,
            corrupted_payload=corrupted,
            http_status=spec.get("http_status"),
            injected_delay_ms=float(spec.get("injected_delay_ms", 0.0)),
            simulate_partial_write=bool(spec.get("simulate_partial_write", False)),
            metadata={"seed_derived": True},
        )

    def maybe_inject(
        self,
        task_id: str,
        seed: int,
        step_t: int,
        tool_name: str,
        tool_args: dict[str, Any],
        schedule_name: str = "single_step",
        forced_fault_id: Optional[str] = None,
    ) -> Optional[ChaosFault]:
        """Deterministically inject a fault or None based on (task_id, seed, step_t)."""
        rng = self._derive_rng(task_id, seed, step_t)

        if forced_fault_id is not None:
            if forced_fault_id not in self.single_faults:
                raise KeyError(f"Unknown fault_id: {forced_fault_id}")
            return self._materialize_fault(forced_fault_id, tool_args, rng)

        if schedule_name == "none":
            return None

        if schedule_name in self.single_faults:
            if step_t == 0:
                return self._materialize_fault(schedule_name, tool_args, rng)
            return None

        if schedule_name in self.compound_schedules:
            sched = self.compound_schedules[schedule_name]
            if sched.get("always_inject"):
                return self._materialize_fault(str(sched["repeat_fault"]), tool_args, rng)
            for item in sched.get("steps", []):
                if int(item["step_t"]) == step_t:
                    return self._materialize_fault(str(item["fault"]), tool_args, rng)
            return None

        # Default "single_step" stochastic seeded selection on step_t == 0
        if step_t > 0:
            return None
        fault_names = sorted(self.single_faults.keys())
        weights = [float(self.single_faults[k].get("probability", 1.0)) for k in fault_names]
        chosen = rng.choices(fault_names, weights=weights, k=1)[0]
        return self._materialize_fault(chosen, tool_args, rng)
