# SUPPLEMENTARY_OPTION_B_AUDIT.md — Part A LaTeX Fixes & Non-Invasive Option B Analyses

> **Generated:** 2026-12-22
> **Integrity:** Strictly read-only against frozen v2.3 (`04_code/`, `05_experiments_and_data/{datasets,logs,tables}/`, `archive/`, `NUMERICAL_SOURCE_OF_TRUTH.md`, `main.tex`, `sections/01–07*.tex`). Zero notebook reruns, zero parser tuning, zero Appendix B wiring yet.
> **Artifacts Saved Under:** `05_experiments_and_data/supplementary_option_b/`

---

## 1. Part A — Two Real LaTeX Compile-Time Bug Fixes

1. **`01_manuscript/master/sections/00_abstract_keywords.tex`:** Replaced `(0.8949<0.90)` with `($0.8949<0.90$)` so OT1 `times` text encoding does not render `<` as an inverted exclamation mark.
   - Abstract word count verified: **`raw_ws_words = 250`**, **`plain_ws_words = 250`** (Elsevier `230–250` cap: **PASS**), `6` keywords.
   - `verify_latex_sync.py` (`00_abstract_keywords`): **`jaccard = 0.9551`**, `seq = 0.9541` (`>= 0.85` PASS).
2. **`01_manuscript/master/notation.tex`:** Replaced `$\QHat_g, \QEff_g$` with `$\QHat_g, \hat{q}_{\mathrm{eff},g}$` to eliminate fatal double-subscript expansion (`\hat{q}_{\mathrm{eff}}_g`).
3. **Global regex sweep across all `.tex` files under `01_manuscript/master/`:**
   - **Macro double-subscript expansions:** **`0` hits** across all 13 subscript-bearing macros (`Cmax`, `CviCrn`, `CviDcal`, `CviGated`, `CviLearned`, `LPnn`, `Leze`, `Linf`, `Llocal`, `Lnet`, `Lqueue`, `MuLatStar`, `MuRelStar`). (Three raw regex hits in `03_methodology.tex` lines 70/108/117 were inspected manually and confirmed benign standard math: `\tilde{\mathcal{S}}_g(a)[k_g]`, `n_g`, `\alpha`.)
   - **Bare text-mode `<` / `>` outside math/comments/commands:** **`0` hits**.
4. **Full re-audit (`run_p8_full_audit.py`):** `31/31` files present, `68` labels (`0` duplicates), `37` refs (`0` undefined), `0` banned hits, `8/8` `verify_latex_sync.py` pairs `>= 0.9426`, `FULL_MANUSCRIPT_REVIEW.md` rebuilt (`93,454 B`, identical since `00_abstract_keywords.txt` was unchanged).

---

## 2. Option B.1 — Post-Hoc Trace-Driven Physical T4 (*Profile B*) Latency Sensitivity

> **Explicit Scope Disclaimer:** This analysis is a **post-hoc trace-driven counterfactual overlay** on frozen v2.3 action decisions. It is **NOT** live GPU re-execution and **NOT** recalibrated primal–dual policy behavior (multipliers and recovery/safety outcomes remain frozen). Local compute scales linearly at `USD 0.80/hr` (`0.80 / 3,600,000 USD/ms`).

### 2.1 Baseline Event-to-Episode Reconciliation
- `slm_invoked` vs `n_slm_events` mismatch: **`0`** (`6,908` pure `LocalSLMPatch` events: `6,887` warm, `21` cold)
- `max |local_compute_cost_usd - slm_e2e_sum * (0.80/3.6e6)|`: **`9.80e-09` USD** (`4`-comp closure error `0.000000 ms`)
- Profile A `L_inf_ms` means: overall `179.20 ms` (simple `59.25 ms`, complex `349.99 ms`)
- Profile B (`t4_slm_hardware_profile.json`): Tesla T4, PyTorch 2.14, CUDA 13.0, 4-bit NF4 `Qwen/Qwen3-4B`, `warm_mean_ms = 1,979.8`, `warm_p50_ms = 1,870.85`, `warm_p99_ms = 2,410.49`, `cold_start_ms = 138,053.55`, `ms_per_output_token = 94.28`.

### 2.2 Primary Plug-In Overlay (`1,979.8 ms` Uniform) vs Frozen v2.3 Baseline (`n = 630` eps/cell)

| Overlay | SLO | Policy | SLM Eps / Events | Mean E2E (ms) | All P99 (ms) **Primary** | Warm P99 (ms) *Diag* | Breach All | Local / Total USD/1k |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|
| Baseline (`Profile A`) | `300` | `C1` | `0 / 0` | `1402.2` | `2185.6` | `2185.6` | `100.0%` | `0.000 / 12.837` |
| Baseline (`Profile A`) | `300` | `C6_v23_learned` | `278 / 278` | `840.1` | `2223.3` | `2191.6` | `62.5%` | `0.009 / 7.343` |
| Baseline (`Profile A`) | `500` | `C6_v23_learned` | `372 / 381` | `873.7` | `2223.4` | `2191.6` | `57.9%` | `0.022 / 7.109` |
| Baseline (`Profile A`) | `2000` | `C6_v23_learned` | `281 / 281` | `830.0` | `2223.4` | `2191.6` | `6.7%` | `0.012 / 7.099` |
| **`Profile B` (`1,979.8 ms`)** | `300` | `C6_v23_learned` | `278 / 278` | **`1680.2`** | **`4101.4`** | `4073.9` | `78.7%` | `0.195 /` **`7.530`** |
| **`Profile B` (`1,979.8 ms`)** | `300` | `C6_v23_gated` | `275 / 275` | `1673.6` | `4101.3` | `4073.9` | `78.7%` | `0.193 / 7.555` |
| **`Profile B` (`1,979.8 ms`)** | `300` | `C7*` | `78 / 78` | `1023.1` | `2185.5` | `2182.2` | `70.3%` | `0.055 / 7.142` |
| **`Profile B` (`1,979.8 ms`)** | `500` | `C6_v23_learned` | `372 / 381` | **`1977.7`** | **`4803.4`** | `4804.4` | `83.2%` | `0.267 /` **`7.354`** |
| **`Profile B` (`1,979.8 ms`)** | `500` | `C6_v23_gated` | `328 / 328` | **`1816.0`** | **`4101.4`** | `4073.8` | `83.2%` | `0.230 / 7.365` |
| **`Profile B` (`1,979.8 ms`)** | `500` | `C7*` | `78 / 78` | `1023.1` | `2185.5` | `2182.2` | `70.3%` | `0.055 / 7.142` |
| **`Profile B` (`1,979.8 ms`)** | `2000` | `C6_v23_learned` | `281 / 281` | **`1662.5`** | **`4101.4`** | `4073.9` | `30.3%` | `0.197 /` **`7.284`** |
| **`Profile B` (`1,979.8 ms`)** | `2000` | `C6_v23_gated` | `270 / 270` | `1633.2` | `4101.4` | `4073.8` | `29.2%` | `0.190 / 7.325` |
| **`Profile B` (`1,979.8 ms`)** | `2000` | `C7*` | `77 / 77` | `1021.1` | `2185.5` | `2182.2` | `4.8%` | `0.055 / 7.151` |

*(Full 8-policy × 3-SLO baseline + Profile B table saved in `option_b1_profile_b_primary_table.csv`; full 8-point sweep `58–1,979.8 ms` in both uniform and scaled simple-vs-complex modes saved in `option_b1_slm_latency_sweep.csv`.)*

### 2.3 Separate Profile B Cold-Start Diagnostic (`138,053.55 ms` on `is_cold_start == True` SLM Events)
| SLO | Policy | Mean E2E (ms) | All P99 (ms) | Warm P99 (ms) | Total USD/1k |
|---:|:---|---:|---:|---:|---:|
| `300` | `C6_v23_learned` | `1896.6` | `4101.4` | `4073.9` | `7.530` |
| `500` | `C6_v23_learned` | `2194.1` | `4863.3` | `4804.4` | `7.354` |
| `2000` | `C6_v23_learned` | `1879.0` | `4101.4` | `4073.9` | `7.284` |

*(Because `1` cold-start episode sits at rank `630/630`, substituting `138,053.55 ms` shifts mean E2E upward by `~216.5 ms` while leaving `300/2,000 ms` all-episode P99 at `4,101.4 ms`; `500 ms` moves `+59.9 ms` to `4,863.3 ms` due to the cold episode pushing past the previous rank-623/624 bracket.)*

### 2.4 Exact Break-Even SLM Warm Latency (`C6_v23_learned` vs `C1`)
| SLO | Cost BE Uniform (s / call) | Cost BE Scaled Base (s) | Mean E2E BE Uniform (ms) | Mean E2E BE Scaled (ms) | All P99 BE | Warm P99 BE (ms) | Single-Step P99 BE (ms) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| `300` | **`56.1 s`** (`0.94 min`) | `42.9 s` | `1349.8` | `1032.4` | `0.0 ms`* | `1.52` | `238.7` |
| `500` | **`42.8 s`** (`0.71 min`) | `16.1 s` | `1028.2` | `386.5` | `0.0 ms`* | `1.39` | `85.7` |
| `2000` | **`58.0 s`** (`0.97 min`) | `29.7 s` | `1396.1` | `714.0` | `0.0 ms`* | `1.39` | `85.8` |

*\*At baseline `58 ms`, `C6_v23_learned` all-episode P99 (`2,223.3–2,223.4 ms`) already sits `+37.8–37.9 ms` above `C1` (`2,185.5–2,185.6 ms`) due to rank-630 cold-start quantile-index placement.*

**Key Engineering Takeaway:** Under uncompiled eager PyTorch/NF4 serving (`1,979.8 ms`), **cost advantage persists strongly** (`41.3%–43.3%` below `C1`; break-even requires `42.8–58.0 s` per SLM call at `USD 0.80/hr`), **but tail latency degrades severely** (`4,101.4–4,803.4 ms` all-episode P99, `30.3%` breach at `2,000 ms`). Compiled serving (e.g., vLLM / llama.cpp CUDA kernels) is therefore critical to realize System 1's latency promise—and under slow `500 ms` SLM execution, `C6_v23_gated` cuts `702.0 ms` of P99 (`4,803.4 -> 4,101.4 ms`) by removing 53 doomed SLM calls.

---

## 3. Option B.2 — Out-of-Template Paraphrased & Noisy Error-Signature Parser Stress Test

> **Explicit Scope Disclaimer:** This `240`-case deterministic synthetic corpus (`parser_stress_corpus.jsonl`, **`0` exact message overlaps** with all `14` `chaos_schedules.yaml` templates) measures **phrasing-drift robustness outside simulator templates** — it is **NOT** a production incident log benchmark. The parser (`extract_error_signature`) was imported read-only and never tuned.

### 3.1 Aggregate Performance & Gate-Safety Metrics

| Metric | With `error_taxonomy` (Exact Runtime Path) | Without `error_taxonomy` (Pure Text Fallback) |
|:---|---:|---:|
| Corpus size (`n`) | `240` | `240` |
| Micro accuracy | **`0.7875`** | `0.3375` |
| Macro F1 (`12` classes) | **`0.8382`** | `0.4465` |
| Fallback rate to `unknown_or_ambiguous` | `0.2083` (`50/240`) | `0.6458` (`155/240`) |
| **False-Direct-Route (FDR) overall (`180` non-gate)** | **`2 / 180` (`1.11%`)** | `3 / 180` (`1.67%`) |
| **FDR on `172` non-gate cases WITH explicit taxonomy** | **`0 / 172` (`0.00%`)** | — |
| `authorization_mismatch` lexical paraphrases (`n=12`) | **`12/12` (`100.0%`)** | `3/12` (`25.0%`) |
| `authorization_mismatch` unseen non-keyword (`n=18`) | **`0/18` (`0.0%`)** | `0/18` (`0.0%`) |
| `missing_entity_fk` lexical paraphrases (`n=12`) | **`12/12` (`100.0%`)** | `5/12` (`41.7%`) |
| `missing_entity_fk` unseen non-keyword (`n=18`) | **`0/18` (`0.0%`)** | `0/18` (`0.0%`) |

### 3.2 Exact False-Direct-Route Cases
- `STRESS-238` (`error_taxonomy = None`): `"HTTP 500 Internal Server Error in ownership cache lookup"` -> predicted `authorization_mismatch` (both modes)
- `STRESS-240` (`error_taxonomy = None`): `"Read timeout on foreign key validator microservice"` -> predicted `missing_entity_fk` (both modes)
- `STRESS-234` (`error_taxonomy = Timeout`): `"Request timed out checking if order does not exist"` -> correctly `timeout_deadline` WITH taxonomy; mis-routed to `missing_entity_fk` WITHOUT taxonomy.

*Root cause:* In `primal_dual.py`, when `error_taxonomy` is absent (`None`), the `SemanticConstraint` substring branch (`"ownership"`, `"foreign key"`, `"does not exist"`) is evaluated **before** HTTP transient (`500`) and `Timeout` branches.

### 3.3 Per-Signature Performance (With `error_taxonomy`, Exact Runtime Path)
| Signature | Support | Precision | Recall | F1 |
|:---|---:|---:|---:|---:|
| `probable_destructive_truncation` | `25` | `1.0000` | `1.0000` | `1.0000` |
| `state_partial_write` | `10` | `1.0000` | `1.0000` | `1.0000` |
| `type_currency_or_float` | `15` | `0.9375` | `1.0000` | `0.9677` |
| `timeout_deadline` | `10` | `0.9091` | `1.0000` | `0.9524` |
| `state_transition_violation` | `20` | `1.0000` | `0.9000` | `0.9474` |
| `state_http_transient` | `15` | `0.8824` | `1.0000` | `0.9375` |
| `type_string_or_int` | `15` | `0.8824` | `1.0000` | `0.9375` |
| `numeric_bound_violation` | `20` | `0.9048` | `0.9500` | `0.9268` |
| `recoverable_syntax` | `25` | `0.8621` | `1.0000` | `0.9259` |
| `authorization_mismatch` | `30` | `0.9231` | `0.4000` | `0.5581` |
| `missing_entity_fk` | `30` | `0.9231` | `0.4000` | `0.5581` |
| `unknown_or_ambiguous` | `25` | `0.2600` | `0.5200` | `0.3467` |

**Key Engineering Takeaway:** Structural syntax checks (`recoverable_syntax` recall `1.00`, `probable_destructive_truncation` F1 `1.00`) generalize robustly across phrasing drift, and taxonomy-guarded non-gate cases show **`0/172` (`0.00%`) false direct-routes**. Conversely, lexical keyword rules capture `0/36` (`0.0%`) non-keyword paraphrases of unseen auth/FK failures (safely falling back to `unknown_or_ambiguous` / learned policy rather than corrupting state), confirming our manuscript lock: `extract_error_signature` is strictly a **deterministic observable error-signature parser**, NOT a validated NLP classifier.

---

## 4. Immutability Verification (SHA-256)
- `v2_3_manifest_sha256.json` (non-`RUN_STATE` entries): **`46/46` OK, `0` FAIL**
- `phase2_pre_immut.json` (immutable archives, configs, Profile B): **`17/17` OK, `0` FAIL**
