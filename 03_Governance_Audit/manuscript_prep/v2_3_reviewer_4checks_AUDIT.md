# System 1 v2.3 — Strictly Read-Only 4-Check Reviewer Audit

> **Read-Only Status:** ZERO edits to `repo_mirror/SYSTEM_1__RESEARCH/` or Google Drive. `NB03–NB05` NOT executed. Gate A **CLOSED**, `P1–P8` **LOCKED**, `RUN_STATE.md` remains `PAUSED_FOR_V2_3_AUDIT_REVIEW`. No variant promoted to default.

## Check A — Conformal Validity (Task-Level, NOT Action Eligibility)

### A.1 All `25 / 60` Strata Where `raw_q_hat < alpha (0.10)`

| # | Taxonomy | Mutability | Action | `unique_task_n_g` | `raw_q_hat` | `effective_thresh = max(q_hat, 0.10)` | `fallback_used` |
|---:|:---|:---|:---|---:|---:|---:|:---:|
| 1 | `SemanticConstraint` | `read_only` | `FrontierReprompt` | 9 | 0.016567 | 0.100000 | `False` |
| 2 | `StateException` | `mutating_idempotent` | `DeterministicASTFix` | 8 | 0.046743 | 0.100000 | `True` |
| 3 | `StateException` | `mutating_idempotent` | `LocalSLMPatch` | 8 | 0.034458 | 0.100000 | `True` |
| 4 | `StateException` | `mutating_idempotent` | `StateRollback` | 8 | 0.075593 | 0.100000 | `True` |
| 5 | `StateException` | `mutating_non_idempotent` | `DeterministicASTFix` | 6 | 0.046743 | 0.100000 | `True` |
| 6 | `StateException` | `mutating_non_idempotent` | `LocalSLMPatch` | 6 | 0.034458 | 0.100000 | `True` |
| 7 | `StateException` | `mutating_non_idempotent` | `StateRollback` | 6 | 0.075593 | 0.100000 | `True` |
| 8 | `StateException` | `read_only` | `DeterministicASTFix` | 9 | 0.046743 | 0.100000 | `False` |
| 9 | `StateException` | `read_only` | `FrontierReprompt` | 9 | 0.004411 | 0.100000 | `False` |
| 10 | `StateException` | `read_only` | `LocalSLMPatch` | 9 | 0.034458 | 0.100000 | `False` |
| 11 | `StateException` | `read_only` | `StateRollback` | 9 | 0.039296 | 0.100000 | `False` |
| 12 | `Syntax` | `read_only` | `FrontierReprompt` | 9 | 0.008914 | 0.100000 | `False` |
| 13 | `Timeout` | `mutating_idempotent` | `DeterministicASTFix` | 8 | 0.045100 | 0.100000 | `True` |
| 14 | `Timeout` | `mutating_idempotent` | `LocalSLMPatch` | 8 | 0.031162 | 0.100000 | `True` |
| 15 | `Timeout` | `mutating_idempotent` | `StateRollback` | 8 | 0.067305 | 0.100000 | `True` |
| 16 | `Timeout` | `mutating_non_idempotent` | `DeterministicASTFix` | 6 | 0.045100 | 0.100000 | `True` |
| 17 | `Timeout` | `mutating_non_idempotent` | `LocalSLMPatch` | 6 | 0.031162 | 0.100000 | `True` |
| 18 | `Timeout` | `mutating_non_idempotent` | `StateRollback` | 6 | 0.067305 | 0.100000 | `True` |
| 19 | `Timeout` | `read_only` | `DeterministicASTFix` | 9 | 0.045100 | 0.100000 | `False` |
| 20 | `Timeout` | `read_only` | `LocalSLMPatch` | 9 | 0.031162 | 0.100000 | `False` |
| 21 | `Timeout` | `read_only` | `StateRollback` | 9 | 0.034838 | 0.100000 | `False` |
| 22 | `ValueType` | `mutating_idempotent` | `LocalSLMPatch` | 8 | 0.029770 | 0.100000 | `True` |
| 23 | `ValueType` | `mutating_non_idempotent` | `LocalSLMPatch` | 6 | 0.029770 | 0.100000 | `True` |
| 24 | `ValueType` | `read_only` | `FrontierReprompt` | 9 | 0.022175 | 0.100000 | `False` |
| 25 | `ValueType` | `read_only` | `LocalSLMPatch` | 9 | 0.029770 | 0.100000 | `False` |

- **Concentration by taxonomy:** `{'SemanticConstraint': 1, 'StateException': 10, 'Syntax': 1, 'Timeout': 9, 'ValueType': 4}`
- **Concentration by action:** `{'DeterministicASTFix': 6, 'FrontierReprompt': 4, 'LocalSLMPatch': 9, 'StateRollback': 6}`
- **Observation:** **`19` / `25` (`76.0%`)** are in ultra-high-reliability `StateException`/`Timeout` (where local actions succeed `~99%` of the time), `4` are in `ValueType` (`LocalSLMPatch` + `read_only` `FrontierReprompt`), and the remaining `2` are `read_only` `FrontierReprompt`! Because `effective_thresh = max(q_hat, 0.10)` floors every single one at `0.10`, a `raw_q_hat < 0.10` NEVER prunes any action whose `p_hat >= 0.90`.

### A.2 Task-Level Conformal Coverage by `taxonomy × action` Marginal Pool (1 Max-Score Unit / `task_id`)

`D_test` numbers are strictly descriptive (zero refitting). Target coverage = `>= 90.0%` (`1 - alpha = 0.90`).

| `taxonomy\|action` | `D_cal` (`n=23`) raw / eff | `D_cal` CP 95% CI | `D_cal` Wilson 95% CI | `D_test` (`n=105`) raw / eff | `D_test` CP 95% CI | `D_test` Wilson 95% CI | `q_raw` / `q_eff` |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `SemanticConstraint|DeterministicASTFix` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `SemanticConstraint|FrontierReprompt` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `SemanticConstraint|LocalSLMPatch` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `SemanticConstraint|StateRollback` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `StateException|DeterministicASTFix` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 64/67 (95.5%) / 67/67 (100.0%) | [94.6%, 100.0%] | [94.6%, 100.0%] | 0.047 / 0.100 |
| `StateException|FrontierReprompt` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 67/67 (100.0%) / 67/67 (100.0%) | [94.6%, 100.0%] | [94.6%, 100.0%] | 1.000 / 1.000 |
| `StateException|LocalSLMPatch` | 22/23 (95.7%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 64/67 (95.5%) / 67/67 (100.0%) | [94.6%, 100.0%] | [94.6%, 100.0%] | 0.034 / 0.100 |
| `StateException|StateRollback` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 64/67 (95.5%) / 64/67 (95.5%) | [87.5%, 99.1%] | [87.6%, 98.5%] | 0.076 / 0.100 |
| `Syntax|DeterministicASTFix` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `Syntax|FrontierReprompt` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `Syntax|LocalSLMPatch` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `Syntax|StateRollback` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 105/105 (100.0%) / 105/105 (100.0%) | [96.5%, 100.0%] | [96.5%, 100.0%] | 1.000 / 1.000 |
| `Timeout|DeterministicASTFix` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 18/20 (90.0%) / 20/20 (100.0%) | [83.2%, 100.0%] | [83.9%, 100.0%] | 0.045 / 0.100 |
| `Timeout|FrontierReprompt` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 20/20 (100.0%) / 20/20 (100.0%) | [83.2%, 100.0%] | [83.9%, 100.0%] | 1.000 / 1.000 |
| `Timeout|LocalSLMPatch` | 22/23 (95.7%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 18/20 (90.0%) / 20/20 (100.0%) | [83.2%, 100.0%] | [83.9%, 100.0%] | 0.031 / 0.100 |
| `Timeout|StateRollback` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 18/20 (90.0%) / 18/20 (90.0%) | [68.3%, 98.8%] | [69.9%, 97.2%] | 0.067 / 0.100 |
| `ValueType|DeterministicASTFix` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 44/44 (100.0%) / 44/44 (100.0%) | [92.0%, 100.0%] | [92.0%, 100.0%] | 1.000 / 1.000 |
| `ValueType|FrontierReprompt` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 44/44 (100.0%) / 44/44 (100.0%) | [92.0%, 100.0%] | [92.0%, 100.0%] | 1.000 / 1.000 |
| `ValueType|LocalSLMPatch` | 22/23 (95.7%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 41/44 (93.2%) / 44/44 (100.0%) | [92.0%, 100.0%] | [92.0%, 100.0%] | 0.030 / 0.100 |
| `ValueType|StateRollback` | 23/23 (100.0%) / 23/23 (100.0%) | [85.2%, 100.0%] | [85.7%, 100.0%] | 44/44 (100.0%) / 44/44 (100.0%) | [92.0%, 100.0%] | [92.0%, 100.0%] | 1.000 / 1.000 |

- **`D_test` marginal pools with `eff` task-level coverage `< 90.0%`:** `[]`

### A.3 Task-Level Coverage by `(taxonomy, mutability, action)` Stratum — Non-100% Strata (`D_cal` & `D_test`)

| Stratum | `D_cal` (`n`) eff [CP 95% CI] | `D_test` (`n`) eff [CP 95% CI] | `D_test` Wilson 95% CI | `q_raw` / `q_eff` | `fb` |
|:---|:---:|:---:|:---:|:---:|:---:|
| `SemanticConstraint|read_only|FrontierReprompt` | 9/9 (100.0%) [66.4, 100.0] | 31/39 (79.5%) [63.5, 90.7] | [64.5%, 89.2%] | 0.017 / 0.100 | `False` |
| `StateException|read_only|StateRollback` | 9/9 (100.0%) [66.4, 100.0] | 23/26 (88.5%) [69.8, 97.6] | [71.0%, 96.0%] | 0.039 / 0.100 | `False` |
| `Syntax|read_only|FrontierReprompt` | 9/9 (100.0%) [66.4, 100.0] | 37/39 (94.9%) [82.7, 99.4] | [83.1%, 98.6%] | 0.009 / 0.100 | `False` |
| `Timeout|read_only|StateRollback` | 9/9 (100.0%) [66.4, 100.0] | 7/9 (77.8%) [40.0, 97.2] | [45.3%, 93.7%] | 0.035 / 0.100 | `False` |
| `ValueType|read_only|FrontierReprompt` | 9/9 (100.0%) [66.4, 100.0] | 15/16 (93.8%) [69.8, 99.8] | [71.7%, 98.9%] | 0.022 / 0.100 | `False` |

- Strata achieving **100%** task-level `eff` coverage: `D_cal = 60/60`, `D_test = 55/60`.
- **`D_test` strata with `eff` task-level coverage `< 90.0%`:** `3/60` → `[('SemanticConstraint|read_only|FrontierReprompt', '31/39 (79.5%)'), ('StateException|read_only|StateRollback', '23/26 (88.5%)'), ('Timeout|read_only|StateRollback', '7/9 (77.8%)')]`

### A.4 `read_only` (`n_g = 9`, `k = 9` = Sample Maximum) Sensitivity & `940/945` Clarification

- Out of **`20`** non-fallback `read_only` strata (`n_g = 9`, `k = ceil((9+1)*0.90) = 9` = sample max of the 9 task-max scores):
  - Already saturated at `q_hat = 1.0` (because >=1 of the 9 tasks had a turn failure `y=0`): **`9 / 20`**.
  - Currently `q_hat < 1.0` — **would immediately flip to `q_hat = 1.0` under a SINGLE additional task miss (`y=0`)**: **`11 / 20`** → `['SemanticConstraint|read_only|FrontierReprompt', 'StateException|read_only|DeterministicASTFix', 'StateException|read_only|FrontierReprompt', 'StateException|read_only|LocalSLMPatch', 'StateException|read_only|StateRollback', 'Syntax|read_only|FrontierReprompt', 'Timeout|read_only|DeterministicASTFix', 'Timeout|read_only|LocalSLMPatch', 'Timeout|read_only|StateRollback', 'ValueType|read_only|FrontierReprompt', 'ValueType|read_only|LocalSLMPatch']`.
- **Explicit Clarification:** The previously reported **`940 / 945` (`99.47%`)** is strictly **action eligibility** (`|{a in NON_ABORT_CORE_ACTIONS : (1 - p_hat) <= max(q_hat, 0.10)}| == 4`), **NOT** conformal coverage. Task-level conformal coverage is reported separately in A.2 and A.3 above using `1` max-score unit per unique `task_id`.

## Check B — Post-Hoc Classifier Independence (`extract_error_signature` vs `fault_id`)

Side-by-side comparison of deterministic simulator templates in `configs/chaos_schedules.yaml` / `chaos_harness.py` vs keyword/structure rules in `primal_dual.py` (`L79–L234`):

| `fault_id` (`chaos_schedules.yaml`) | Simulator `message` Template / Payload Mutation | Matching Rule in `primal_dual.py` (`extract_error_signature`) | Predicted Signature | `D_test` TP/Total |
|:---|:---|:---|:---|---:|
| `semantic_invalid_state_transition` | `SemanticInvariantError: entity state precludes requested transition` | L213: `'transition'`, `'precludes'`, `'invalid state'`, ... (matches literal `'state precludes requested transition'`) | `state_transition_violation` | 19/19 |
| `semantic_missing_fk` | `SemanticInvariantError: referenced entity foreign key does not exist` | L209: `'foreign key'`, `'does not exist'`, `'not found'`, ... (matches literal `'foreign key does not exist'`) | `missing_entity_fk` | 10/10 (TP) |
| `semantic_negative_amount` | `SemanticInvariantError: financial amount violates domain bounds` | L211: `'amount'`, `'domain bounds'`, `'negative'`, ... (matches literal `'amount violates domain bounds'`) | `numeric_bound_violation` | 19/19 |
| `semantic_ownership_violation` | `SemanticInvariantError: caller_id does not own target resource` | L207: `'does not own'`, `'ownership'`, `'unauthorized'`, `'caller_id'`, ... (matches literal `'caller_id does not own'`) | `authorization_mismatch` | 333/333 (TP) |
| `state_http_429` | `HTTP 429 Too Many Requests: upstream rate limit exceeded` | L227: `'429'`, `'rate limit'`, ... | `state_http_transient` | 28/28 |
| `state_http_500` | `HTTP 500 Internal Server Error` | L227: `'500'`, `'internal server'`, ... | `state_http_transient` | 20/20 |
| `state_http_503` | `HTTP 503 Service Unavailable` | L227: `'503'`, `'unavailable'`, ... | `state_http_transient` | 24/24 |
| `state_partial_write_crash` | `StateException: mutating endpoint crashed mid-transaction after partial write` | L225: `'partial write'`, `'mid-transaction'`, ... | `state_partial_write` | 20/20 |
| `syntax_single_quotes` | `SyntaxError: invalid single-quoted JSON keys or string literals` | L203+L115: `ast.literal_eval()` succeeds on `repr(tool_args)` | `recoverable_syntax` | 25/25 |
| `syntax_truncation` | `SyntaxError: unterminated JSON object payload` | L203+L152: structural `in_double/in_single/escaped` or partial EOF scan (NO `fault_id` read) | `probable_destructive_truncation / unknown_or_ambiguous` | 334 + 16 |
| `syntax_unbalanced_braces` | `SyntaxError: missing closing delimiter in tool arguments` | L203+L174: single missing `}` with complete trailing value | `recoverable_syntax` | 23/23 |
| `timeout_delay` | `TimeoutError: tool RPC deadline exceeded` | L231: `'timeout'`, `'deadline'`, `'timed out'` | `timeout_deadline` | 20/20 |
| `value_type_currency_float` | `ValidationError: expected float, received formatted currency string` | L218: `'float'`, `'currency'`, `'decimal'` | `type_currency_or_float` | 24/24 |
| `value_type_string_int` | `ValidationError: expected integer, received string` | L220: `'int'`, `'integer'`, `'string'` | `type_string_or_int` | 30/30 |

### Explicit Methodological Scope Statement
- Every single one of the **`343` TPs (`333` `semantic_ownership_violation` + `10` `semantic_missing_fk`)** matches the **exact deterministic phrasing emitted by `chaos_schedules.yaml` / `chaos_harness.py`** for those `fault_id`s (e.g., `'caller_id does not own'` → `L207`, `'foreign key does not exist'` → `L209`).
- Therefore, `D_test` Precision = `1.0000` / Recall = `1.0000` validates **(i) deterministic runtime parse consistency against simulator templates** — **NOT (ii) independent NLP generalization to unseen, paraphrased, or noisy real-world error messages.**
- **Separate generic out-of-fixture unit test coverage** (`test_v2_3_observable_signatures_and_crn.py`): `test_direct_gate_boundary_on_generic_out_of_fixture_payloads` checks arbitrary non-benchmark keys/emails/SKUs (`ops@acme.io`, `SKU-77`, `inv_88`, `NOPE-9`, `opaque vendor rule violated`), and `test_zero_leakage_ignores_fault_id_and_schedule_name_and_splits_disjoint` confirms passing misleading `fault_id` / `schedule_name` labels produces identical signatures.

## Check C — Cold-Start P99 Attribution (`+37.8–41.5 ms` All vs `+9.3 ms` Warm Gap vs `C7*`)

Exact cold-start rows (`is_cold_start == True`; `1` per `(SLO, comparator)`, `3` per comparator total) and exact rank among `630` episodes (note `np.quantile(x, 0.99)` linearly interpolates at `0.99 × 629 = 622.71`, i.e., **29% rank `623` + 71% rank `624`**, 1-indexed):

| SLO | Comp | `task_id` | Seed | Topology | `L_e2e_ms` | Rank / `630` | `esc` | `L_inf_ms` | Cold-Start Context |
|---:|:---|:---|---:|:---|---:|---:|---:|---:|:---|
| `300` | `C6_v22_crn` | `bfcl_v4_multi_turn_0d5a6edfb411` | 101 | `single_step` | **1981.36** | **`595`** / 630 | 0 | 45.9 | slm_tier=simple, dir_F=0.0, esc_F=0.0 |
| `300` | `C6_v23_dcal_only` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `cascade_syntax_then_semantic` | **3763.92** | **`630`** / 630 | 1 | 1748.7 | slm_tier=simple, dir_F=966.9, esc_F=1002.0 |
| `300` | `C6_v23_learned` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `cascade_syntax_then_semantic` | **3763.92** | **`630`** / 630 | 1 | 1748.7 | slm_tier=simple, dir_F=966.9, esc_F=1002.0 |
| `300` | `C6_v23_gated` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `cascade_syntax_then_semantic` | **3763.90** | **`630`** / 630 | 1 | 1748.7 | slm_tier=simple, dir_F=966.9, esc_F=1002.0 |
| `300` | `C7*` | `bfcl_v4_multi_turn_095a2a75c991` | 101 | `single_step` | **2267.99** | **`627`** / 630 | 0 | 334.4 | slm_tier=complex, dir_F=0.0, esc_F=0.0 |
| `500` | `C6_v22_crn` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `single_step` | **2872.25** | **`630`** / 630 | 1 | 1065.4 | slm_tier=complex, dir_F=0.0, esc_F=880.5 |
| `500` | `C6_v23_dcal_only` | `bfcl_v4_multi_turn_0032e4806f4c` | 101 | `cascade_syntax_then_semantic` | **3194.18** | **`630`** / 630 | 1 | 1276.5 | slm_tier=complex, dir_F=0.0, esc_F=1056.5 |
| `500` | `C6_v23_learned` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `single_step` | **2872.34** | **`630`** / 630 | 1 | 1065.4 | slm_tier=complex, dir_F=0.0, esc_F=880.5 |
| `500` | `C6_v23_gated` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `single_step` | **2872.24** | **`630`** / 630 | 1 | 1065.4 | slm_tier=complex, dir_F=0.0, esc_F=880.5 |
| `500` | `C7*` | `bfcl_v4_multi_turn_095a2a75c991` | 101 | `single_step` | **2267.98** | **`627`** / 630 | 0 | 334.4 | slm_tier=complex, dir_F=0.0, esc_F=0.0 |
| `2000` | `C6_v22_crn` | `bfcl_v4_multi_turn_0032e4806f4c` | 101 | `cascade_syntax_then_semantic` | **3194.18** | **`630`** / 630 | 1 | 1276.5 | slm_tier=complex, dir_F=0.0, esc_F=1056.5 |
| `2000` | `C6_v23_dcal_only` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `cascade_syntax_then_semantic` | **3763.93** | **`630`** / 630 | 1 | 1748.7 | slm_tier=simple, dir_F=966.9, esc_F=1002.0 |
| `2000` | `C6_v23_learned` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `single_step` | **2872.37** | **`630`** / 630 | 1 | 1065.4 | slm_tier=complex, dir_F=0.0, esc_F=880.5 |
| `2000` | `C6_v23_gated` | `bfcl_v4_multi_turn_086914dd936e` | 101 | `single_step` | **2872.25** | **`630`** / 630 | 1 | 1065.4 | slm_tier=complex, dir_F=0.0, esc_F=880.5 |
| `2000` | `C7*` | `bfcl_v4_multi_turn_0d5a6edfb411` | 101 | `single_step` | **1981.36** | **`595`** / 630 | 0 | 45.9 | slm_tier=simple, dir_F=0.0, esc_F=0.0 |

### C.2 Top-8 Tail Ranks (`623–630` of `630`) at `500 ms` (`C6_v23_learned` vs `C7*`) & Paired P99 CIs

- **`C6_v23_learned` @ `500 ms` ranks `623–630`:** r623=2193.4ms (warm, `tau_bench_retail_4d3957d41bb7`), r624=2235.6ms (warm, `tau_bench_telecom_15a749592d34`), r625=2244.3ms (warm, `bfcl_v4_multi_turn_6e72654c6348`), r626=2314.6ms (warm, `bfcl_v4_multi_turn_78830ab1a7b3`), r627=2320.5ms (warm, `tau_bench_retail_9aaaa3c226a4`), r628=2333.6ms (warm, `bfcl_v4_multi_turn_9497291d0311`), r629=2388.9ms (warm, `bfcl_v4_multi_turn_c1325b9edccc`), r630=2872.3ms (COLD, `bfcl_v4_multi_turn_086914dd936e`)
- **`C7` @ `500 ms` ranks `623–630`:** r623=2183.8ms (warm, `tau_bench_airline_6da7f499b35b`), r624=2186.2ms (warm, `tau_bench_telecom_ad312598a1e5`), r625=2193.2ms (warm, `tau_bench_retail_4d3957d41bb7`), r626=2249.9ms (warm, `bfcl_v4_multi_turn_78830ab1a7b3`), r627=2268.0ms (COLD, `bfcl_v4_multi_turn_095a2a75c991`), r628=2274.3ms (warm, `bfcl_v4_multi_turn_9497291d0311`), r629=2320.3ms (warm, `tau_bench_retail_9aaaa3c226a4`), r630=2324.2ms (warm, `bfcl_v4_multi_turn_c1325b9edccc`)

| SLO | Contrast | Warm-Only P99 (A / B) | Warm ΔP99 [95% CI] (`p`) | All-Ep P99 (A / B) | All ΔP99 [95% CI] (`p`) | Cold Jump (`All - Warm`) |
|---:|:---|:---:|:---|:---:|:---:|---:|
| `300` | `C6_v23_dcal_only − C7*` | 2191.6 / 2182.2 | +9.4 [+0.2, +67.6] (`0.0020`) | 2223.3 / 2185.5 | +37.8 [-52.8, +135.1] (`0.2230`) | +28.5 ms |
| `300` | `C6_v23_learned − C7*` | 2191.6 / 2182.2 | +9.3 [+0.2, +68.4] (`0.0050`) | 2223.3 / 2185.5 | +37.8 [-57.9, +140.4] (`0.2600`) | +28.5 ms |
| `300` | `C6_v23_gated − C7*` | 2191.5 / 2182.2 | +9.3 [+0.2, +67.7] (`0.0020`) | 2223.4 / 2185.5 | +37.9 [-52.9, +142.4] (`0.2380`) | +28.6 ms |
| `500` | `C6_v23_dcal_only − C7*` | 2191.6 / 2182.2 | +9.3 [+0.2, +67.9] (`0.0030`) | 2223.3 / 2185.5 | +37.8 [-54.9, +134.3] (`0.2330`) | +28.5 ms |
| `500` | `C6_v23_learned − C7*` | 2191.6 / 2182.2 | +9.4 [+0.2, +68.1] (`0.0010`) | 2223.4 / 2185.5 | +37.9 [-53.9, +138.3] (`0.2170`) | +28.5 ms |
| `500` | `C6_v23_gated − C7*` | 2191.5 / 2182.2 | +9.3 [+0.2, +67.4] (`0.0050`) | 2223.3 / 2185.5 | +37.8 [-56.6, +138.0] (`0.2430`) | +28.5 ms |
| `2000` | `C6_v23_dcal_only − C7*` | 2191.6 / 2182.2 | +9.3 [+0.2, +67.6] (`0.0030`) | 2223.4 / 2182.2 | +41.2 [+0.2, +143.1] (`0.0005`) | +31.9 ms |
| `2000` | `C6_v23_learned − C7*` | 2191.6 / 2182.2 | +9.3 [+0.2, +68.0] (`0.0010`) | 2223.4 / 2182.2 | +41.2 [+0.2, +154.0] (`0.0005`) | +31.9 ms |
| `2000` | `C6_v23_gated − C7*` | 2191.5 / 2182.2 | +9.3 [+0.2, +67.7] (`0.0010`) | 2223.7 / 2182.2 | +41.5 [+0.2, +151.9] (`0.0005`) | +32.2 ms |

- **Verified Mechanism:** All `v2.3` cold-start episodes land at **rank `628–630` of `630`** (`>= 624`!), shifting the interpolated P99 (`0.99 × 629 = 622.71`, between ranks `623` and `624`) up by **`+31.7–32.2 ms`** (`2,191.5 -> 2,223.3 ms`) relative to warm-only P99, whereas `C7*`'s cold-start episode only shifts `C7*` by `+0.0–3.3 ms`. Excluding the single cold-start episode per SLO leaves a **`+9.3 ms` warm-only P99 gap** vs `C7*`.

## Check D — Statistical Power, Resampling Unit & `C6_v23_learned` Reference Tests

### D.1 Verbatim Bootstrap Resampling Lines (`05_statistical_audit_and_reporting.ipynb` Cell 3)

```python
L 74: rng = np.random.default_rng(2026)
L 75: B = 10_000
L 76: tasks = sorted(df["task_id"].unique())
L 77: K = len(tasks)
L 78: m = 6  # 3 seeds x 2 topologies
L 79: 
L 80: def cluster_boot_ci(mat_km: np.ndarray, stat: str = "mean"):
L 81:     c_idx = rng.integers(0, K, size=(B, K, 1))
L 82:     e_idx = rng.integers(0, m, size=(B, K, m))
L 83:     samp = mat_km[c_idx, e_idx]
L 84:     if stat == "mean":
L 85:         dist = samp.mean(axis=(1, 2))
L 86:         pt = float(mat_km.mean())
L 87:     elif stat == "pass_6":
L 88:         dist = samp.min(axis=2).mean(axis=1)
L 89:         pt = float(mat_km.min(axis=1).mean())
L 90:     else:
L 91:         raise ValueError(stat)
L 92:     lo, hi = np.quantile(dist, [0.025, 0.975])
L 93:     return pt, float(lo), float(hi), dist
L107:     c_idx_p = rng.integers(0, K, size=(B, K, 1))
L108:     e_idx_p = rng.integers(0, m, size=(B, K, m))
L109:     c6_succ_b = mats_succ["C6_v22_crn"][c_idx_p, e_idx_p].mean(axis=(1, 2))
L110:     c6_cost_b = mats_cost["C6_v22_crn"][c_idx_p, e_idx_p].mean(axis=(1, 2))
L331:     sub_s = df[df["slo_ms"] == slo].sort_values(["task_id", "seed", "topology"])
L332:     c_idx_a = rng.integers(0, K, size=(B, K, 1))
L333:     e_idx_a = rng.integers(0, m, size=(B, K, m))
L334:     raw_p_s, raw_p_p6, raw_p_c, raw_p_l = {}, {}, {}, {}
L335:     pair_stats = {}
L336:     pair_factor = {}
L337:     for a_name, b_name, factor_label in v23_pairs:
L338:         ma = sub_s[sub_s["comparator"] == a_name]
L339:         mb = sub_s[sub_s["comparator"] == b_name]
L340:         sa = ma["recovery_succeeded"].to_numpy(dtype=float).reshape(K, m)
L341:         sb = mb["recovery_succeeded"].to_numpy(dtype=float).reshape(K, m)
L342:         p6a = np.all(sa == 1.0, axis=1).astype(float)
L343:         p6b = np.all(sb == 1.0, axis=1).astype(float)
L344:         ca = ma["total_cost_usd"].to_numpy(dtype=float).reshape(K, m)
L345:         cb = mb["total_cost_usd"].to_numpy(dtype=float).reshape(K, m)
L346:         la = ma["L_e2e_ms"].to_numpy(dtype=float).reshape(K, m)
L347:         lb = mb["L_e2e_ms"].to_numpy(dtype=float).reshape(K, m)
L348:         ds = (sa - sb)[c_idx_a, e_idx_a].mean(axis=(1, 2))
L349:         dp6 = (p6a - p6b)[c_idx_a[:, :, 0]].mean(axis=1)
L350:         dc = (ca - cb)[c_idx_a, e_idx_a].mean(axis=(1, 2))
L351:         dl = (la - lb)[c_idx_a, e_idx_a].mean(axis=(1, 2))
L352:         pk = f"{a_name}_vs_{b_name}"
```
- **Resampling unit verified:** Resamples **independent `task_id` clusters (`K = 105`)** along axis `0` via `c_idx = rng.integers(0, K, size=(B, K, 1))`, with within-cluster episode resampling (`m = 6 = 3 seeds × 2 topologies`) along axis `1` via `e_idx = rng.integers(0, m, size=(B, K, m))`. It does **NOT** treat episodes (`630`) or counterfactual records (`4,320`) as independent units.
- **RNG seed difference documented:** `NB05` Cell 3 (`v23_primary_ablation_table.md`) uses `np.random.default_rng(2026)` (`L74`), whereas `v2_2_vs_v2_3_AUDIT.md` uses `np.random.default_rng(20261221)`. Point estimates are identical; Monte Carlo CI endpoints / p-values can differ slightly (`~0.001`).
- **Reference comparator in `results_table.md` confirmed:** `NB05` Cell 3 `L109–L127` explicitly defines `c6_succ_b = mats_succ["C6_v22_crn"]` and `others = [c for c in comparators if c != "C6_v22_crn"]`. Thus `results_table.md`'s `p_holm_*_vs_C6` columns referenced **`C6_v22_crn`**, NOT `C6_v23_learned`.

### D.2 Active Non-Tied Cluster Counts (`K = 105`) Across the 3-Step Ladder

| SLO | Slice | Contrast (A − B) | `K` | `delta_cost != 0` | `delta_lat != 0` | `delta_succ != 0` | `delta_pass6 != 0` |
|---:|:---|:---|---:|---:|---:|---:|---:|
| `300` | `overall` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 79 | 105 | 0 | 0 |
| `300` | `overall` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 67 | 105 | 0 | 0 |
| `300` | `overall` | `C6_v23_gated − C6_v23_learned` | 105 | 50 | 105 | 0 | 0 |
| `300` | `single_step` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 56 | 105 | 0 | n/a |
| `300` | `single_step` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 49 | 105 | 0 | n/a |
| `300` | `single_step` | `C6_v23_gated − C6_v23_learned` | 105 | 36 | 105 | 0 | n/a |
| `300` | `cascade` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 63 | 105 | 0 | n/a |
| `300` | `cascade` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 50 | 105 | 0 | n/a |
| `300` | `cascade` | `C6_v23_gated − C6_v23_learned` | 105 | 38 | 105 | 0 | n/a |
| `500` | `overall` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 101 | 105 | 0 | 0 |
| `500` | `overall` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 91 | 105 | 0 | 0 |
| `500` | `overall` | `C6_v23_gated − C6_v23_learned` | 105 | 74 | 105 | 0 | 0 |
| `500` | `single_step` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 79 | 105 | 0 | n/a |
| `500` | `single_step` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 61 | 105 | 0 | n/a |
| `500` | `single_step` | `C6_v23_gated − C6_v23_learned` | 105 | 48 | 105 | 0 | n/a |
| `500` | `cascade` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 97 | 105 | 0 | n/a |
| `500` | `cascade` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 80 | 105 | 0 | n/a |
| `500` | `cascade` | `C6_v23_gated − C6_v23_learned` | 105 | 49 | 105 | 0 | n/a |
| `2000` | `overall` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 103 | 105 | 0 | 0 |
| `2000` | `overall` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 80 | 105 | 0 | 0 |
| `2000` | `overall` | `C6_v23_gated − C6_v23_learned` | 105 | 56 | 105 | 0 | 0 |
| `2000` | `single_step` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 84 | 105 | 0 | n/a |
| `2000` | `single_step` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 71 | 105 | 0 | n/a |
| `2000` | `single_step` | `C6_v23_gated − C6_v23_learned` | 105 | 37 | 105 | 0 | n/a |
| `2000` | `cascade` | `C6_v23_dcal_only − C6_v22_crn` | 105 | 96 | 105 | 0 | n/a |
| `2000` | `cascade` | `C6_v23_learned − C6_v23_dcal_only` | 105 | 47 | 105 | 0 | n/a |
| `2000` | `cascade` | `C6_v23_gated − C6_v23_learned` | 105 | 36 | 105 | 0 | n/a |

### D.3 Reference Tests: Provisional Candidate `C6_v23_learned` vs `C1`, `C3`, `C5`, and `C7*` (4-Comparison Holm Family)

#### Slice: `overall`

| SLO | Contrast (`C6_v23_learned − B`) | ΔSucc pp [95% CI] (`p_holm`) | Δ`pass^6` pp [95% CI] (`p_holm`) | ΔCost/1k [95% CI] (`p_holm`) | ΔWarm P99 ms (`p_holm`) | ΔAll P99 ms (`p_holm`) |
|---:|:---|:---|:---|:---|:---|:---|
| `300` | `learned − C1` | +0.79 [+0.00, +1.90] (`0.3162`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-5.494 [\$-5.992, \$-4.977] (`0.0004`) | +6.0 (`0.4930`) | +37.8 (`0.4820`) |
| `300` | `learned − C3` | +2.06 [-0.79, +5.08] (`0.3668`) | +6.67 [-3.81, +17.14] (`0.7632`) | \$-13.976 [\$-14.505, \$-13.444] (`0.0004`) | -851.4 (`0.0020`) | -819.6 (`0.0270`) |
| `300` | `learned − C5` | +33.81 [+28.10, +39.68] (`0.0004`) | +56.19 [+46.67, +65.71] (`0.0004`) | \$+4.031 [\$+3.192, \$+4.901] (`0.0004`) | +141.0 (`0.0030`) | +173.0 (`0.0020`) |
| `300` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.251 [\$+0.115, \$+0.413] (`0.0004`) | +9.3 (`0.0060`) | +37.8 (`0.4820`) |
| `500` | `learned − C1` | +0.79 [+0.00, +2.06] (`0.3168`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-5.729 [\$-6.229, \$-5.231] (`0.0004`) | +6.1 (`0.4100`) | +37.9 (`0.4520`) |
| `500` | `learned − C3` | +2.06 [-0.79, +4.92] (`0.3764`) | +6.67 [-3.81, +17.14] (`0.7812`) | \$-14.211 [\$-14.721, \$-13.702] (`0.0004`) | -851.3 (`0.0020`) | -819.5 (`0.0020`) |
| `500` | `learned − C5` | +35.87 [+29.84, +41.90] (`0.0004`) | +56.19 [+46.67, +65.71] (`0.0004`) | \$+3.337 [\$+2.717, \$+3.968] (`0.0004`) | +261.5 (`0.0020`) | +275.5 (`0.0020`) |
| `500` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.017 [\$+0.012, \$+0.021] (`0.0004`) | +9.4 (`0.0020`) | +37.9 (`0.4520`) |
| `2000` | `learned − C1` | +0.79 [+0.00, +2.06] (`0.3078`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-5.738 [\$-6.242, \$-5.231] (`0.0004`) | +6.1 (`0.3870`) | +37.9 (`0.2590`) |
| `2000` | `learned − C3` | +2.06 [-0.79, +5.08] (`0.3440`) | +6.67 [-3.81, +17.14] (`0.7518`) | \$-14.220 [\$-14.748, \$-13.689] (`0.0004`) | -851.3 (`0.0020`) | -819.5 (`0.0020`) |
| `2000` | `learned − C5` | +48.41 [+43.49, +53.33] (`0.0004`) | +78.10 [+70.48, +85.71] (`0.0004`) | \$+4.405 [\$+3.887, \$+4.930] (`0.0004`) | +684.9 (`0.0020`) | +713.7 (`0.0020`) |
| `2000` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.003 [\$-0.040, \$+0.010] (`0.9508`) | +9.3 (`0.0100`) | +41.2 (`0.0020`) |

#### Slice: `single_step`

| SLO | Contrast (`C6_v23_learned − B`) | ΔSucc pp [95% CI] (`p_holm`) | ΔCost/1k [95% CI] (`p_holm`) | ΔWarm P99 ms (`p_holm`) | ΔAll P99 ms (`p_holm`) |
|---:|:---|:---|:---|:---|:---|
| `300` | `learned − C1` | +0.95 [+0.00, +2.54] (`0.6912`) | \$-6.728 [\$-7.236, \$-6.196] (`0.0004`) | +0.7 (`0.9830`) | +0.7 (`1.0000`) |
| `300` | `learned − C3` | +1.27 [-0.32, +3.49] (`0.6912`) | \$-12.396 [\$-12.954, \$-11.808] (`0.0004`) | -493.1 (`0.0020`) | -493.1 (`0.0020`) |
| `300` | `learned − C5` | +7.30 [+3.81, +11.43] (`0.0004`) | \$+0.050 [\$-0.431, \$+0.534] (`0.8380`) | +57.6 (`0.7480`) | +12.7 (`1.0000`) |
| `300` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.494 [\$+0.227, \$+0.810] (`0.0004`) | +92.9 (`0.0150`) | +55.0 (`0.8490`) |
| `500` | `learned − C1` | +0.95 [+0.00, +2.54] (`0.6780`) | \$-7.203 [\$-7.657, \$-6.718] (`0.0004`) | +207.5 (`0.0200`) | +255.4 (`0.0360`) |
| `500` | `learned − C3` | +1.27 [-0.63, +3.49] (`0.6780`) | \$-12.871 [\$-13.386, \$-12.346] (`0.0004`) | -286.2 (`0.0020`) | -238.4 (`0.1840`) |
| `500` | `learned − C5` | +12.06 [+7.62, +17.14] (`0.0004`) | \$+0.793 [\$+0.335, \$+1.281] (`0.0010`) | +435.4 (`0.0020`) | +441.0 (`0.0020`) |
| `500` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.019 [\$+0.012, \$+0.026] (`0.0004`) | +299.7 (`0.0020`) | +309.6 (`0.1840`) |
| `2000` | `learned − C1` | +0.95 [+0.00, +2.54] (`0.7062`) | \$-7.215 [\$-7.676, \$-6.724] (`0.0004`) | +69.4 (`0.2500`) | +117.4 (`0.3240`) |
| `2000` | `learned − C3` | +1.27 [-0.63, +3.49] (`0.7062`) | \$-12.883 [\$-13.387, \$-12.356] (`0.0004`) | -424.4 (`0.0020`) | -376.3 (`0.3240`) |
| `2000` | `learned − C5` | +10.48 [+6.35, +15.24] (`0.0004`) | \$+0.631 [\$+0.182, \$+1.100] (`0.0108`) | +217.9 (`0.0020`) | +266.0 (`0.0020`) |
| `2000` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.013 [\$-0.075, \$+0.012] (`0.9688`) | +161.4 (`0.0020`) | +171.6 (`0.3240`) |

#### Slice: `cascade_syntax_then_semantic`

| SLO | Contrast (`C6_v23_learned − B`) | ΔSucc pp [95% CI] (`p_holm`) | ΔCost/1k [95% CI] (`p_holm`) | ΔWarm P99 ms (`p_holm`) | ΔAll P99 ms (`p_holm`) |
|---:|:---|:---|:---|:---|:---|
| `300` | `learned − C1` | +0.63 [+0.00, +1.90] (`0.9580`) | \$-4.260 [\$-5.024, \$-3.496] (`0.0004`) | +63.4 (`0.2000`) | +77.6 (`0.1900`) |
| `300` | `learned − C3` | +2.86 [-2.22, +7.94] (`0.8796`) | \$-15.556 [\$-16.333, \$-14.781] (`0.0004`) | -819.4 (`0.0020`) | -805.2 (`0.1900`) |
| `300` | `learned − C5` | +60.32 [+51.11, +69.21] (`0.0004`) | \$+8.012 [\$+6.714, \$+9.340] (`0.0004`) | +143.6 (`0.0020`) | +157.8 (`0.0030`) |
| `300` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.008 [\$+0.006, \$+0.012] (`0.0004`) | +63.4 (`0.0020`) | +77.7 (`0.0020`) |
| `500` | `learned − C1` | +0.63 [+0.00, +1.90] (`0.9872`) | \$-4.254 [\$-5.026, \$-3.487] (`0.0004`) | +62.8 (`0.1350`) | +62.8 (`0.1350`) |
| `500` | `learned − C3` | +2.86 [-2.22, +7.94] (`0.8544`) | \$-15.550 [\$-16.330, \$-14.781] (`0.0004`) | -820.1 (`0.0020`) | -820.1 (`0.0020`) |
| `500` | `learned − C5` | +59.68 [+50.79, +68.57] (`0.0004`) | \$+5.882 [\$+4.989, \$+6.794] (`0.0004`) | +318.1 (`0.0020`) | +318.1 (`0.0020`) |
| `500` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.014 [\$+0.011, \$+0.018] (`0.0004`) | +62.8 (`0.0020`) | +62.8 (`0.0020`) |
| `2000` | `learned − C1` | +0.63 [+0.00, +1.90] (`0.9692`) | \$-4.261 [\$-5.015, \$-3.490] (`0.0004`) | +62.7 (`0.1210`) | +62.7 (`0.1210`) |
| `2000` | `learned − C3` | +2.86 [-2.22, +7.94] (`0.8568`) | \$-15.557 [\$-16.331, \$-14.780] (`0.0004`) | -820.1 (`0.0020`) | -820.1 (`0.0020`) |
| `2000` | `learned − C5` | +86.35 [+80.32, +91.75] (`0.0004`) | \$+8.179 [\$+7.579, \$+8.787] (`0.0004`) | +781.3 (`0.0020`) | +772.4 (`0.0020`) |
| `2000` | `learned − C7*` | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.007 [\$+0.006, \$+0.008] (`0.0004`) | +62.8 (`0.0020`) | +62.8 (`0.0020`) |

## 5. Claim-Boundary Matrix (Frozen v2.3)

| Topic | **SUPPORTED by Frozen v2.3** | **PROHIBITED (Unsupported / Overclaim)** |
|:---|:---|:---|
| **Safety (Stage 4)** | `0 / 1,890` silent corruptions (`RO=0`, `Mut=0`) on all Stage-4-enabled policies (`C1–C4`, all `C6_*`, `C7*`), vs `798 / 1,890` (`42.22%`) on Stage-4-disabled `C5` across all 14 tools. | Claiming safety guarantees on unseen external tools or arbitrary unmodeled semantic invariants beyond the 14 benchmarked schemas. |
| **SLO Compliance (`2,000 ms`)** | `2,000 ms` breach rate dropped from `14.92%` (`C6_v22_crn`) to `6.51–6.67%` (`v2.3` variants), vs `4.60%` for `C7*`; `P99 = 2,223.4 ms` all / `2,191.6 ms` warm. | Claiming **overall `2,000 ms` SLO compliance** (P99 `> 2,000 ms`, breach `6.67% > 1%` — even `C7*` breaches `4.60%` due to two-turn Frontier cascades). |
| **Dual Convergence & Primal Feasibility** | At `2,000 ms`, `v23` (`522` iters) and `v23_dcal_only` (`931` iters) satisfied `delta < 1e-4` (`converged=True`, `breach=0.0000`). | Claiming **`2,000 ms` primal feasibility** (`final_reliability = 0.8949 < tau = 0.90`, `primal_feasible=False`), or dual convergence at `300 / 500 ms` (`max_iters_reached`). |
| **Observable Signature Classifier** | Deterministic runtime parse consistency (`TP=343, FP=0, FN=0` vs simulator templates), `0 / 345` false direct-routes on AST+Stage-4 locally-recoverable `D_test` turns, and unit-tested syntax/leakage behavior on generic out-of-fixture payloads. | Claiming **independent NLP classifier validation** or generalization to unseen, paraphrased, or noisy real-world error messages. |
| **Conformal Validity** | Task-clustered `max`-score quantiles (`23` unique tasks in `conf_half`, `40/60` fallback to 23-task marginal pools) satisfy `miscoverage <= 0.10` on all `20/20` non-fallback strata and `20/20` marginal pools (`<= 0.0435`). | Citing **`940/945` (`99.47%`) action eligibility** as conformal coverage, or claiming unconditional finite-sample guarantees across `D_cal -> D_test` / compound-topology shifts or raw record counts (`4,320`). |
| **Cost & Latency Attribution** | Paired `K = 105` task-cluster bootstrap under shared CRN shows `C6_v23_learned` cuts `500/2000 ms` P99 by `-335.6 ms` vs `C6_v22_crn` and matches `C7*` cost to `\$0.00–\$0.02/1k` at `500/2000 ms`; exact `0.000000 ms` 4-comp and 5-part closures. | Claiming a single **default-implementation promotion** (neither `C6_v23_learned` nor `C6_v23_gated` is promoted pending human decision). |

**Zero-Modification Integrity Check:** `v2_3_manifest_sha256.json` **`47/47` unchanged** · local immutable artifacts **`17/17` unchanged** · Drive untouched (`0` API calls).
