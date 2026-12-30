"""Zero-LLM deterministic syntactic repair, delimiter balancing, and type coercion."""

from __future__ import annotations

import ast
import copy
import json
import re
from typing import Any, Optional, Union, get_args, get_origin

from pydantic import BaseModel, Field


class ASTRepairResult(BaseModel):
    """Output of DeterministicASTRepairer."""

    success: bool
    repaired_payload: Optional[dict[str, Any]] = None
    repairs_applied: list[str] = Field(default_factory=list)
    error: Optional[str] = None


class DeterministicASTRepairer:
    """Zero-LLM deterministic parser, delimiter balancer, and primitive type coercer."""

    _FENCE_RE = re.compile(r"^```(?:json|python)?\s*|\s*```$", re.IGNORECASE | re.MULTILINE)
    _TRAILING_COMMA_RE = re.compile(r",(\s*[}\]])")
    _CURRENCY_RE = re.compile(r"^\s*[$€£]\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*$")

    @staticmethod
    def _strip_fences_and_prose(text: str) -> tuple[str, list[str]]:
        repairs: list[str] = []
        cleaned = text.strip()
        if "```" in cleaned:
            cleaned = DeterministicASTRepairer._FENCE_RE.sub("", cleaned).strip()
            repairs.append("strip_markdown_fences")
        # Extract outermost JSON object if surrounded by prose
        first_brace = cleaned.find("{")
        if first_brace > 0:
            cleaned = cleaned[first_brace:]
            repairs.append("trim_leading_prose")
        return cleaned, repairs

    @staticmethod
    def _balance_delimiters(text: str) -> tuple[str, list[str]]:
        repairs: list[str] = []
        s = text.strip()
        # Close unclosed double/single quotes outside escaped sequences
        in_double = False
        in_single = False
        escaped = False
        stack: list[str] = []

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

        if in_double:
            s += '"'
            repairs.append("close_unterminated_double_quote")
        elif in_single:
            s += "'"
            repairs.append("close_unterminated_single_quote")

        # Drop trailing colon or comma before closing delimiters
        s_stripped = s.rstrip()
        if s_stripped.endswith(":"):
            s = s_stripped + " null"
            repairs.append("fill_trailing_colon_null")
        elif s_stripped.endswith(","):
            s = s_stripped[:-1]
            repairs.append("drop_trailing_comma")

        if stack:
            s = s + "".join(reversed(stack))
            repairs.append(f"balance_{len(stack)}_closing_delimiters")

        # Remove trailing commas before } or ]
        s2 = DeterministicASTRepairer._TRAILING_COMMA_RE.sub(r"\1", s)
        if s2 != s:
            s = s2
            repairs.append("remove_trailing_commas")
        return s, repairs

    @staticmethod
    def _parse_text(text: str) -> tuple[Optional[dict[str, Any]], list[str], Optional[str]]:
        repairs: list[str] = []
        cleaned, fence_repairs = DeterministicASTRepairer._strip_fences_and_prose(text)
        repairs.extend(fence_repairs)

        for candidate, extra_repairs in (
            (cleaned, []),
            DeterministicASTRepairer._balance_delimiters(cleaned),
        ):
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed, repairs + extra_repairs, None
            except Exception:
                pass
            try:
                lit = ast.literal_eval(candidate)
                if isinstance(lit, dict):
                    return lit, repairs + extra_repairs + ["ast_literal_eval"], None
            except Exception:
                pass

        return None, repairs, "Unable to parse payload into JSON object deterministically"

    @staticmethod
    def _unwrap_optional(annotation: Any) -> Any:
        origin = get_origin(annotation)
        if origin is Union:
            args = [a for a in get_args(annotation) if a is not type(None)]
            if len(args) == 1:
                return args[0]
        return annotation

    @staticmethod
    def _coerce_value(val: Any, target_type: Any) -> tuple[Any, bool]:
        target_type = DeterministicASTRepairer._unwrap_optional(target_type)
        if target_type is bool:
            if isinstance(val, bool):
                return val, False
            if isinstance(val, str):
                low = val.strip().lower()
                if low in ("true", "1", "yes"):
                    return True, True
                if low in ("false", "0", "no"):
                    return False, True
            if isinstance(val, int) and val in (0, 1):
                return bool(val), True
        elif target_type is int:
            if isinstance(val, int) and not isinstance(val, bool):
                return val, False
            if isinstance(val, str):
                s = val.strip().replace(",", "")
                if re.fullmatch(r"[+-]?\d+", s):
                    return int(s), True
            if isinstance(val, float) and val.is_integer():
                return int(val), True
        elif target_type is float:
            if isinstance(val, float):
                return val, False
            if isinstance(val, int) and not isinstance(val, bool):
                return float(val), True
            if isinstance(val, str):
                m = DeterministicASTRepairer._CURRENCY_RE.match(val)
                if m:
                    return float(m.group(1).replace(",", "")), True
                s = val.strip().replace(",", "")
                try:
                    return float(s), True
                except ValueError:
                    pass
        elif target_type is str:
            if isinstance(val, str):
                stripped = val.strip()
                if stripped != val:
                    return stripped, True
                return val, False
            if isinstance(val, (int, float)):
                return str(val), True
        return val, False

    def repair(
        self,
        raw_payload: Any,
        schema_model: Optional[type[BaseModel]] = None,
    ) -> ASTRepairResult:
        """Deterministically repair syntax and coerce primitives toward schema_model."""
        repairs: list[str] = []
        if isinstance(raw_payload, dict):
            parsed = copy.deepcopy(raw_payload)
        elif isinstance(raw_payload, str):
            parsed, parse_repairs, err = self._parse_text(raw_payload)
            repairs.extend(parse_repairs)
            if parsed is None:
                return ASTRepairResult(success=False, repairs_applied=repairs, error=err)
        else:
            return ASTRepairResult(
                success=False,
                error=f"Unsupported payload type for AST repair: {type(raw_payload).__name__}",
            )

        if schema_model is not None:
            fields = schema_model.model_fields
            lower_map = {k.lower().replace("-", "_"): k for k in fields}
            normalized_dict: dict[str, Any] = {}
            for k, v in parsed.items():
                target_key = k
                if k not in fields:
                    cand = str(k).strip().lower().replace("-", "_").replace(" ", "_")
                    if cand in lower_map:
                        target_key = lower_map[cand]
                        repairs.append(f"normalize_key:{k}->{target_key}")
                if target_key in fields:
                    coerced, did_coerce = self._coerce_value(v, fields[target_key].annotation)
                    if did_coerce:
                        repairs.append(f"coerce_type:{target_key}")
                    normalized_dict[target_key] = coerced
                else:
                    normalized_dict[target_key] = v
            parsed = normalized_dict

        return ASTRepairResult(success=True, repaired_payload=parsed, repairs_applied=repairs)
