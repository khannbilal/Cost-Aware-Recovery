# CODE_DEPENDENCY_MAP.md — System 1 v2.3 Source Architecture Reference

> **Source-Audited Basis:** Frozen v2.3 (`v2_3_manifest_sha256.json`). Zero code edits permitted during manuscript drafting (`P1–P8`).

## 1. Package Dependency Graph
- `04_code/src/runtime/` (`state.py` → `chaos_harness.py` → `snapshot_env.py` → `graph.py`)
- `04_code/src/telemetry/` (`logger.py`: `TelemetryEvent`, `LatencySpan`, `GPUProfiler`, `CLOSURE_TOLERANCE_MS = 0.1 ms`)
- `04_code/src/recovery/` (`ast_repair.py`, `slm_sidecar.py`, `rollback.py` → `interceptor.py`)
- `04_code/src/governor/` (`cost_model.py`, `conformal.py` → `primal_dual.py`)
- Tests (`04_code/tests/`): `48 passed, 1 warning` across 7 pytest modules.

## 2. Exact Enums & Action Spaces (`04_code/src/runtime/state.py`)
- **`RecoveryAction` (6 members):** `DeterministicASTFix`, `LocalSLMPatch`, `StateRollback`, `FrontierReprompt`, `FrontierStructuredReflection`, **`AbortGracefully`** *(never `AbortAndEscalate`)*.
- **`CORE_ACTION_SPACE` (5 members):** excludes `FrontierStructuredReflection`.
- **`NON_ABORT_CORE_ACTIONS` (4 members):** `DeterministicASTFix`, `LocalSLMPatch`, `StateRollback`, `FrontierReprompt`.
- **`ErrorTaxonomy` (5 domains):** `Syntax`, `ValueType`, `SemanticConstraint`, `StateException`, `Timeout`.
- **`ToolMutability` (3 classes):** `read_only`, `mutating_idempotent`, `mutating_non_idempotent`.
- **Default `BudgetBounds`:** `B_retries = 4`, `B_tools = 12`, `B_tokens = 16000`, `B_wall_ms = 30000.0`.

## 3. Standalone 5-Stage `SafetyInterceptor` & Tool Routing (`04_code/src/recovery/interceptor.py`)
- **Stage 1:** Error classification (`Syntax`, `ValueType`, `SemanticConstraint`, `StateException`, `Timeout`).
- **Stage 2:** Action dispatch / repair (`DeterministicASTFix`, `LocalSLMPatch`, `StateRollback`, `FrontierReprompt`, `FrontierStructuredReflection`).
- **Stage 3:** Strict Pydantic V2 validation (`strict=True, extra="forbid"`).
- **Stage 4:** Read-only semantic & invariant audits (caller ownership, FK existence, state-transition preconditions, financial bounds; `search_flights` checks active user; `write_file_registry` enforces caller ownership on new and existing files).
- **Stage 5:** Mutability-aware commit / SHA-256-verified rollback gate + policy-gated escalation (`enable_escalation=True` on `C5` & all `C6_*`; `False` on `C1–C4` & `C7*`; max 1 escalation per step; respects `BudgetBounds.check_prospective`).
- **14 `DEFAULT_TOOL_SCHEMAS`:**
  - **11 transactional SQLite tools** across 4 application domains: `retail` (4: `issue_refund`, `cancel_order`, `update_shipping_address`, `get_order_details`), `banking` (2: `transfer_funds`, `get_user_balance`), `airline` (3: `search_flights`, `cancel_flight_reservation`, `book_flight_segment`), `telecom` (2: `get_telecom_plan`, `update_telecom_roaming`).
  - **3 `copy_on_write_registry` tools** for the `bfcl_v4` multi-turn benchmark workload: `read_file_registry`, `write_file_registry`, `move_file_registry`.

## 4. Unified Cost, Latency & Conformal Modules
- **Shared configuration (`budget_and_slos.yaml` → `cost_model.py` → `interceptor.py` & `primal_dual.py`):** SLO regimes = `{'strict_300ms': 300.0, 'standard_500ms': 500.0, 'relaxed_2000ms': 2000.0}` ms; `norm_cost` denominator derived dynamically from `cost_model.max_reference_cost_usd()`.
- **Separated memory accounting (`logger.py`, `slm_sidecar.py`):** live `host_baseline_cuda_mb` from `GPUProfiler` (`0.0 MB` on CPU) + `slm_invoked: bool` + `metadata["is_complex_repair"]: bool`. Profile A historical `447.312 MB` and Profile B `2,810.0 MB` delta are never blended into per-event CPU rows.
- **`conformal.py` (`StratifiedConformalCalibrator`):**
  - When `task_id` is present (`unit_mode = "unique_task_id_max_score"`), collapses `(task_id, error_taxonomy, tool_mutability, action)` to **1 exchangeable calibration unit** using conservative `max(nonconformity_score)`.
  - `min_nonvacuous_n = ceil((1 - alpha) / alpha) = 9` at `alpha = 0.10`.
  - Exact augmented order-statistic quantile: `k = ceil((n_g + 1)(1 - alpha))` on `sorted(scores + [1.0])`, returning `augmented[k - 1]`. At `n_g = 9`, `k = 9` = sample maximum.
  - Fallback chain: stratum (`n_g >= 9`) → `marginal_taxonomy_quantiles` (`23` unique tasks) → `global_fallback_quantiles` → `1.0`.
  - Eligibility filter: prune iff `(1 - p_hat) > max(q_hat, alpha)`.
  - Checksums use `exclude_none=True` so frozen v2.2 artifacts deserialize and pass `verify_checksum()`.

## 5. `primal_dual.py` — Parser, CRN, Dual Optimizer & 10-Comparator Factory
- **`extract_error_signature(error_message, raw_payload, error_taxonomy)`:** Strictly a **deterministic observable error-signature parser** (keyword + structural syntax classifier; NEVER reads `fault_id`, `schedule_name`, or fixture strings; 3-way syntax output: `recoverable_syntax`, `probable_destructive_truncation`, `unknown_or_ambiguous`).
- **`LOCAL_UNPROMISING_FRONTIER_ELIGIBLE_SIGNATURES`:** `frozenset({"authorization_mismatch", "missing_entity_fk"})` — neither is `verified_unrecoverable` across `NON_ABORT_CORE_ACTIONS` (`FrontierReprompt` recovers both within `BudgetBounds`). `probable_destructive_truncation`, `recoverable_syntax`, and `unknown_or_ambiguous` remain strictly on learned selection.
- **`compute_crn_jitter(task_id, seed, step_t, schedule_name, sigma=0.14)`:** `SHA-256` LogNormal multiplier keyed strictly on `(task_id, seed, step_t, schedule_name)` (zero `comparator_id`/action/attempt/order dependence).
- **Projected subgradient dual optimizer:** `g_rel = tau - final_rel`, `g_lat = final_breach - max_slo_breach_rate`, `step = lr_init / sqrt(it + 1)` (`lr_init = 0.45`, `max_iters = 1000`, `tol = 1e-4`), non-negativity projection `max(0.0, ...)` with **NO upper clamp** (do not claim bounded multipliers).
- **10-Comparator Factory (`build_comparator_policy`):**
  - `C1` (Always-Frontier), `C2` (Pure AST, non-escalating), `C3` (Structured Reflection), `C4` (Static Router, non-escalating), `C5` (`enable_stage4=False`, `enable_escalation=True`, v2.2 bundle),
  - `C6_v22_crn` (frozen v2.2 bundle + CRN jitter),
  - `C6_v23_dcal_only` (bridge: `use_v23_features=False` on expanded non-mirroring `D_cal` + stratified 22/23 split + task-clustered max conformal),
  - **`C6_v23_learned`** (**primary evaluated provisional research candidate** in manuscript; NOT default code implementation: `use_v23_features=True`, direct gate OFF),
  - `C6_v23_gated` (explicit budget-bounded direct-routing gate ablation: same `gov_v23` bundle + direct gate for `authorization_mismatch`, `missing_entity_fk` only),
  - `C7*` (non-deployable hindsight oracle reference, single-action-per-turn over `NON_ABORT_CORE_ACTIONS`, `oracle_missing_keys == 0`, `2,835/2,835` replay parity).
