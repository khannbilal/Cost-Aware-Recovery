# NUMERICAL_SOURCE_OF_TRUTH.md — Frozen System 1 v2.3 Ledger

> **Single Authoritative Numerical Source for `P1–P8`.** Every value below was extracted programmatically from frozen disk artifacts under `SYSTEM_1__RESEARCH/`. Zero local Windows paths and zero Drive IDs appear in this document.

## 0. Mandatory Terminology & Variant Hierarchy Locks
1. **Primary evaluated provisional research candidate:** **`C6_v23_learned`** (for manuscript framing ONLY — NOT promoted as a default production implementation in code). **`C6_v23_gated`** = explicit budget-bounded gating ablation (`565` vs `777` escalations; non-significant `+$0.027` to `+$0.047/1k` cost delta). **`C6_v22_crn`** & **`C6_v23_dcal_only`** = 3-step causal ladder baselines. **`C7*`** = non-deployable hindsight oracle reference.
2. **`extract_error_signature` wording lock:** Describe strictly as a **"deterministic observable error-signature parser"** (NOT a validated NLP classifier).
3. **`C6_*` success / `pass^6` wording lock:** Present identical `97.14%` clean success and `82.86%` `pass^6` across `C6_v22_crn`, `C6_v23_dcal_only`, `C6_v23_learned`, and `C6_v23_gated` strictly as **"unchanged outcomes (0 discordant task clusters)"**, distinguishing them from statistically significant gains vs `C5` (`p_holm = 0.0004`).
4. **Latency metric lock:** **All-episode P99** is the **primary operational latency metric**; **warm P99** is strictly a **diagnostic** (never substitute warm for operational).
5. **Conformal validity lock:** Present the **`20/20` marginal `tax × action` pools** (`>= 90.0%` on `D_test`) as the primary supported conformal result, and individual-stratum coverage as **heterogeneous** (explicitly reporting the 3 `read_only` strata below `90%`: `79.5%`, `88.5%`, `77.8%` under calibration-to-test shift; no universal 60-stratum coverage claims). **`940/945` (`99.47%`)** is strictly **action eligibility**, NOT conformal coverage.
6. **Canonical 3-step ladder source lock:** Use `05_experiments_and_data/tables/v23_primary_ablation_table.md` / `01_manuscript/master/tables/table4_v23_primary_ablation.tex` (`default_rng(2026)`) as canonical for 3-step ladder Holm p-values and 95% CIs. Note that `results_table.md`'s `p_holm_*_vs_C6` columns reference **`C6_v22_crn`**.

## 1. Core Benchmark Dimensions & Closure Checks

| Metric_ID | Exact_Value | Unit | Source_File | Key_Row_Col | Provenance_Type | Manuscript_Sections | Notes |
|:---|:---|:---|:---|:---|:---|:---|:---|
| `N_SPLIT_PILOT` | `50` | tasks | `05_experiments_and_data/datasets/splits/split_manifest.json` | `pilot` | `BENCHMARK_CONFIG` | S4 | Disjoint from `D_cal` & `D_test` |
| `N_SPLIT_CAL` | `45` | unique tasks | `05_experiments_and_data/datasets/splits/split_manifest.json` | `calibration` | `GATE3_CALIBRATION` | S3, S4, S6 | `22` fit / `23` conf stratified by mutability |
| `N_SPLIT_TEST` | `105` | unique tasks | `05_experiments_and_data/datasets/splits/split_manifest.json` | `held_out_test` | `SIMULATION_BENCHMARK` | S4, S5 | Independent cluster count `K = 105` |
| `N_EVAL_ROWS` | `18900` | paired episodes | `05_experiments_and_data/datasets/benchmark_results/held_out_eval.parquet` | `len(df)` | `SIMULATION_BENCHMARK` | S4, S5 | `105 × 3 seeds × 10 comps × 3 SLOs × 2 topos` (NOT independent!) |
| `N_TOOLS_TOTAL` | `14` | tools | `03_governance_audit/stage_reports/gate4_gate4_status.json` | `n_tools` | `AUDIT_CHECK` | S3, S4 | `11` SQLite (`4` app domains) + `3` `bfcl_v4` CoW |
| `N_APP_DOMAINS` | `4` | app domains | `03_governance_audit/stage_reports/gate4_gate4_status.json` | `n_app_domains` | `AUDIT_CHECK` | S4 | `retail`, `banking`, `airline`, `telecom` |
| `N_WORKLOADS` | `5` | workloads | `03_governance_audit/stage_reports/gate4_gate4_status.json` | `n_workloads` | `AUDIT_CHECK` | S4 | `4` `tau_bench:*` + `1` `bfcl_v4:multi_turn` |
| `MAX_CLOSURE_4COMP` | `0.000000` | ms | `05_experiments_and_data/datasets/benchmark_results/held_out_eval.parquet` | `abs(L_e2e_ms - sum4)` | `AUDIT_CHECK` | S3, S4, S5 | Guard `< 0.1 ms` |
| `MAX_CLOSURE_5PART` | `0.000000` | ms | `05_experiments_and_data/datasets/benchmark_results/held_out_eval.parquet` | `abs(total_e2e_ms - sum5)` | `AUDIT_CHECK` | S4, S5 | Guard `< 0.1 ms` |
| `C7_PARITY_EVENTS` | `2835` | events | `03_governance_audit/stage_reports/gate4_gate4_status.json` | `c7_parity_events_checked` | `AUDIT_CHECK` | S4, S5 | `oracle_missing_keys=0`, `oracle_hit_rate=1.0` per SLO |
| `N_SLM_PURE_EVENTS` | `6908` | events | `05_experiments_and_data/datasets/benchmark_results/slm_event_latencies.parquet` | `len(df_slm)` | `SIMULATION_BENCHMARK` | S4, S5 | Pure `LocalSLMPatch` events (no Frontier mixing) |
| `SLM_SIMPLE_MEAN_MS` | `59.25` (P99 `83.17`) | ms | `05_experiments_and_data/datasets/benchmark_results/slm_event_latencies.parquet` | `is_complex_repair==False` (`n=4058`) | `SIMULATION_BENCHMARK` | S4, S5 | Profile A simulation timing |
| `SLM_COMPLEX_MEAN_MS` | `349.99` (P99 `486.52`) | ms | `05_experiments_and_data/datasets/benchmark_results/slm_event_latencies.parquet` | `is_complex_repair==True` (`n=2850`) | `SIMULATION_BENCHMARK` | S4, S5 | Profile A simulation timing |

## 2. Full `300 / 500 / 2,000 ms` × `10`-Comparator Results (`held_out_eval.parquet`, `n = 630` eps / cell)

| SLO | Comp | Clean Succ | `pass^6` | SC (`RO/Mut`) | `Cost/1k` (`Front`/`Loc`) | All P99 ms (**Primary**) | Warm P99 ms (*Diag*) | Breach | Total Esc |
|---:|:---|---:|---:|:---:|:---:|---:|---:|---:|---:|
| `300` | `C1` | 96.35% | 82.86% | `0/0` | \$12.84 (\$12.84/\$0.00) | **2185.6** | 2185.6 | 100.00% | 0 |
| `300` | `C2` | 29.68% | 0.00% | `0/0` | \$0.00 (\$0.00/\$0.00) | **1.2** | 1.2 | 0.00% | 0 |
| `300` | `C3` | 95.08% | 76.19% | `0/0` | \$21.32 (\$21.32/\$0.00) | **3042.9** | 3042.9 | 100.00% | 0 |
| `300` | `C4` | 34.44% | 0.00% | `0/0` | \$1.40 (\$1.35/\$0.05) | **1130.4** | 1113.2 | 68.89% | 0 |
| `300` | `C5` | 63.33% | 26.67% | `132/99` | \$3.31 (\$3.31/\$0.00) | **2050.4** | 2050.5 | 30.79% | 89 |
| `300` | `C6_v22_crn` | 97.14% | 82.86% | `0/0` | \$7.63 (\$7.63/\$0.00) | **2182.6** | 2182.7 | 64.29% | 316 |
| `300` | `C6_v23_dcal_only` | 97.14% | 82.86% | `0/0` | \$7.49 (\$7.48/\$0.01) | **2223.3** | 2191.6 | 62.54% | 298 |
| `300` | `C6_v23_learned` | 97.14% | 82.86% | `0/0` | \$7.34 (\$7.33/\$0.01) | **2223.3** | 2191.6 | 62.54% | 301 |
| `300` | `C6_v23_gated` | 97.14% | 82.86% | `0/0` | \$7.37 (\$7.36/\$0.01) | **2223.4** | 2191.5 | 62.54% | 199 |
| `300` | `C7*` | 97.14% | 82.86% | `0/0` | \$7.09 (\$7.09/\$0.01) | **2185.5** | 2182.2 | 61.90% | 0 |
| `500` | `C1` | 96.35% | 82.86% | `0/0` | \$12.84 (\$12.84/\$0.00) | **2185.5** | 2185.5 | 100.00% | 0 |
| `500` | `C2` | 29.68% | 0.00% | `0/0` | \$0.00 (\$0.00/\$0.00) | **0.6** | 0.6 | 0.00% | 0 |
| `500` | `C3` | 95.08% | 76.19% | `0/0` | \$21.32 (\$21.32/\$0.00) | **3042.9** | 3042.9 | 100.00% | 0 |
| `500` | `C4` | 34.44% | 0.00% | `0/0` | \$1.40 (\$1.35/\$0.05) | **1130.3** | 1113.1 | 16.51% | 0 |
| `500` | `C5` | 61.27% | 26.67% | `111/133` | \$3.77 (\$3.74/\$0.04) | **1947.9** | 1930.1 | 42.06% | 55 |
| `500` | `C6_v22_crn` | 97.14% | 82.86% | `0/0` | \$7.24 (\$7.20/\$0.04) | **2559.0** | 2523.6 | 59.37% | 310 |
| `500` | `C6_v23_dcal_only` | 97.14% | 82.86% | `0/0` | \$7.17 (\$7.14/\$0.03) | **2223.3** | 2191.6 | 58.57% | 305 |
| `500` | `C6_v23_learned` | 97.14% | 82.86% | `0/0` | \$7.11 (\$7.09/\$0.02) | **2223.4** | 2191.6 | 57.94% | 286 |
| `500` | `C6_v23_gated` | 97.14% | 82.86% | `0/0` | \$7.15 (\$7.13/\$0.02) | **2223.3** | 2191.5 | 58.57% | 183 |
| `500` | `C7*` | 97.14% | 82.86% | `0/0` | \$7.09 (\$7.09/\$0.01) | **2185.5** | 2182.2 | 58.10% | 0 |
| `2000` | `C1` | 96.35% | 82.86% | `0/0` | \$12.84 (\$12.84/\$0.00) | **2185.5** | 2185.5 | 8.41% | 0 |
| `2000` | `C2` | 29.68% | 0.00% | `0/0` | \$0.00 (\$0.00/\$0.00) | **0.6** | 0.6 | 0.00% | 0 |
| `2000` | `C3` | 95.08% | 76.19% | `0/0` | \$21.32 (\$21.32/\$0.00) | **3042.9** | 3042.9 | 49.84% | 0 |
| `2000` | `C4` | 34.44% | 0.00% | `0/0` | \$1.40 (\$1.35/\$0.05) | **1130.3** | 1113.1 | 0.16% | 0 |
| `2000` | `C5` | 48.73% | 4.76% | `99/224` | \$2.69 (\$2.65/\$0.05) | **1509.7** | 1506.6 | 0.16% | 55 |
| `2000` | `C6_v22_crn` | 97.14% | 82.86% | `0/0` | \$7.28 (\$7.23/\$0.05) | **2559.0** | 2523.8 | 14.92% | 393 |
| `2000` | `C6_v23_dcal_only` | 97.14% | 82.86% | `0/0` | \$7.27 (\$7.26/\$0.02) | **2223.4** | 2191.6 | 6.51% | 221 |
| `2000` | `C6_v23_learned` | 97.14% | 82.86% | `0/0` | \$7.10 (\$7.09/\$0.01) | **2223.4** | 2191.6 | 6.67% | 190 |
| `2000` | `C6_v23_gated` | 97.14% | 82.86% | `0/0` | \$7.15 (\$7.13/\$0.01) | **2223.7** | 2191.5 | 6.67% | 183 |
| `2000` | `C7*` | 97.14% | 82.86% | `0/0` | \$7.10 (\$7.10/\$0.01) | **2182.2** | 2182.2 | 4.60% | 0 |

## 3. Exact Cold-Start Quantile-Index Explanation (`C6_v23_learned` vs `C7*`)

- `np.quantile(x, 0.99)` uses linear interpolation on 0-based index `(n - 1) × 0.99`:
  - **Warm-only (`n = 629`):** index = `628 × 0.99 = 621.72` (between 1-based ranks `622` and `623`).
  - **All-episode (`n = 630`):** index = `629 × 0.99 = 622.71` (between 1-based ranks `623` and `624`).
- All `9/9` v2.3 `(SLO, variant)` cold-start episodes land at **rank `630 / 630`** (`2,872.2–3,763.9 ms`), shifting the all-episode P99 bracket right by 1 position relative to `C7*`'s cold-start ranks (`627 / 630` at `300/500 ms`, `595 / 630` at `2,000 ms`).

| SLO | `C6_v23_learned` Warm / All P99 | `C7*` Warm / All P99 | Warm Gap (*Diag*) | All Gap (**Primary**) | Cold-Start Jump (`All−Warm` diff) | Cold Ranks (`learned` / `C7*`) |
|---:|:---:|:---:|---:|---:|---:|:---:|
| `300` | 2191.55 / **2223.35** | 2182.22 / **2185.51** | `+9.33 ms` | `+37.84 ms` | **`+28.51 ms`** | `630` / `627` |
| `500` | 2191.58 / **2223.37** | 2182.23 / **2185.51** | `+9.35 ms` | `+37.86 ms` | **`+28.50 ms`** | `630` / `627` |
| `2000` | 2191.56 / **2223.36** | 2182.24 / **2182.18** | `+9.32 ms` | `+41.18 ms` | **`+31.85 ms`** | `630` / `595` |

## 4. Canonical 3-Step Causal Ablation Ladder (`v23_primary_ablation_table.md`, `default_rng(2026)`)

> **Canonical Source Lock:** All 3-step ladder Holm p-values and 95% CIs for the manuscript MUST come from `05_experiments_and_data/tables/v23_primary_ablation_table.md` / `01_manuscript/master/tables/table4_v23_primary_ablation.tex` (`np.random.default_rng(2026)`, `B = 10,000`, `K = 105` independent `task_id` clusters). *Note: `v2_2_vs_v2_3_AUDIT.md` used `default_rng(20261221)`, producing identical point estimates and minor Monte Carlo CI/p differences (~0.001).*

| slo_ms | contrast | factor_isolated | delta_succ | succ_ci_lo | succ_ci_hi | p_holm_succ | delta_pass6 | pass6_ci_lo | pass6_ci_hi | p_holm_pass6 | delta_cost_usd | cost_ci_lo | cost_ci_hi | p_holm_cost | delta_mean_e2e_ms | lat_ci_lo | lat_ci_hi | p_holm_lat |
| ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | C6_v23_dcal_only_vs_C6_v22_crn | updated calibration pipeline (expanded non-mirroring D_cal + stratified 22/23 split + task-clustered max conformal) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | -0.000147237 | -0.000296185 | -3.39431e-05 | 0.0048 | 9.15268 | -10.1261 | 26.5905 | 0.6596 |
| 300 | C6_v23_learned_vs_C6_v23_dcal_only | observable contextual features (error_signature + prior_fault_count_in_episode) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | -0.000144091 | -0.000281725 | -4.06447e-05 | 0.003 | -9.9272 | -19.6219 | -2.25624 | 0.0174 |
| 300 | C6_v23_gated_vs_C6_v23_learned | explicit budget-bounded direct-routing gate (authorization_mismatch, missing_entity_fk only) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 2.65322e-05 | -3.16635e-07 | 9.22662e-05 | 0.329 | 1.24238 | -1.49796 | 5.5403 | 0.6834 |
| 500 | C6_v23_dcal_only_vs_C6_v22_crn | updated calibration pipeline (expanded non-mirroring D_cal + stratified 22/23 split + task-clustered max conformal) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | -6.64132e-05 | -0.000184715 | 4.32837e-05 | 0.357 | -25.537 | -57.4969 | 6.87025 | 0.1228 |
| 500 | C6_v23_learned_vs_C6_v23_dcal_only | observable contextual features (error_signature + prior_fault_count_in_episode) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | -6.18588e-05 | -0.000159183 | 1.4771e-05 | 0.357 | -49.0041 | -70.8142 | -27.4687 | 0.0003 |
| 500 | C6_v23_gated_vs_C6_v23_learned | explicit budget-bounded direct-routing gate (authorization_mismatch, missing_entity_fk only) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 4.17835e-05 | -6.64942e-06 | 0.000117661 | 0.357 | -24.4052 | -37.1859 | -12.7319 | 0.0003 |
| 2000 | C6_v23_dcal_only_vs_C6_v22_crn | updated calibration pipeline (expanded non-mirroring D_cal + stratified 22/23 split + task-clustered max conformal) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | -3.18179e-06 | -0.000108861 | 0.000113276 | 0.926 | -126.641 | -154.21 | -97.8967 | 0.0003 |
| 2000 | C6_v23_learned_vs_C6_v23_dcal_only | observable contextual features (error_signature + prior_fault_count_in_episode) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | -0.000174612 | -0.000322133 | -5.92621e-05 | 0.0003 | -41.4045 | -60.7883 | -22.8709 | 0.0003 |
| 2000 | C6_v23_gated_vs_C6_v23_learned | explicit budget-bounded direct-routing gate (authorization_mismatch, missing_entity_fk only) | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 4.70479e-05 | -9.95018e-07 | 0.000122264 | 0.2768 | -0.699921 | -6.69203 | 5.47785 | 0.7924 |

## 5. Paired Reference Tests: `C6_v23_learned` vs `C1`, `C3`, `C5`, and `C7*` (`K = 105` Task Clusters, `v2_3_reviewer_4checks_AUDIT.md` Section D.3)

> *Explicit Flag:* `05_experiments_and_data/tables/results_table.md`'s `p_holm_*_vs_C6` columns reference **`C6_v22_crn`** (`NB05` Cell 3 `L109–L127`), NOT `C6_v23_learned`. Use the verified table below whenever comparing **`C6_v23_learned`** against `C1`, `C3`, `C5`, or `C7*`.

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

## 6. Conformal Calibration, `D_cal` & Dual Optimizer Diagnostics (`gate3_gate3_status.json`)

- **Independent tasks vs records:** `45` unique `D_cal` tasks (`22` fit: `{'mutating_idempotent': 7, 'mutating_non_idempotent': 5, 'read_only': 10}` → `528` turns / `2,112` recs; `23` conf: `{'mutating_idempotent': 8, 'mutating_non_idempotent': 6, 'read_only': 9}` → `552` turns / `2,208` recs; total `1,080` turns / `4,320` records). Zero overlap with `105` `D_test` tasks; `0` 2-step overlap with `chaos_schedules.yaml`.
- **Conformal unit & fallback:** `unit_mode = unique_task_id_max_score`, `stratum_fallback_count = 40 / 60` (`20` `mutating_idempotent` [`n=8`] + `20` `mutating_non_idempotent` [`n=6`] fall back to `23`-task marginal pools; `20` `read_only` [`n=9`] non-vacuous at sample max `k=9`, of which `11/20` flip to `q_hat=1.0` on a single task miss). `raw_q_hat < 0.10` in **`25/60`** strata (all floored at `effective_thresh = 0.10`); empty-set fallback = `0/552`.
- **Primary supported conformal result (`20/20` marginal `tax × action` pools):** `D_cal` (`n=23`) = `20/20` `>= 95.7%` raw / `100.0%` eff; `D_test` (`n=105`, descriptive) = **`20/20` `>= 90.0%` eff** (lowest: `Timeout|StateRollback` `18/20 = 90.0%`, CP `[68.3%, 98.8%]`).
- **Heterogeneous individual-stratum coverage on `D_test` (`60` strata):** `55/60` at `100.0%`; **`3/60` `read_only` strata below `90.0%`** under `D_cal -> D_test` shift (`cascade` Frontier failure rate `6.5%` vs `D_cal` `2.5%`): `SemanticConstraint|read_only|FrontierReprompt` = **`31/39 (79.5%)`**, `StateException|read_only|StateRollback` = **`23/26 (88.5%)`**, `Timeout|read_only|StateRollback` = **`7/9 (77.8%)`**. **`940/945` (`99.47%`)** is strictly **action eligibility**, NOT conformal coverage.

| Governor | SLO | `mu_rel*` | `mu_lat*` | Converged | Iters | Stop Reason | Final Rel (`tau=0.90`) | Final Breach (`<=0.01`) | Primal Feasible |
|:---|---:|---:|---:|:---:|---:|:---|---:|---:|:---:|
| `v23` | `300` | 3.397587 | 2.602064 | `False` | 1000 | `max_iters_reached` | 0.8080 | 0.1232 | `False` |
| `v23` | `500` | 2.059725 | 1.247763 | `False` | 1000 | `max_iters_reached` | 0.8406 | 0.0652 | `False` |
| `v23` | `2000` | 0.898926 | 0.000000 | `True` | 522 | `delta_lt_tol` | 0.8949 | 0.0000 | `False` |
| `v23_dcal_only` | `300` | 3.461896 | 2.643114 | `False` | 1000 | `max_iters_reached` | 0.7899 | 0.1159 | `False` |
| `v23_dcal_only` | `500` | 2.234895 | 1.006130 | `False` | 1000 | `max_iters_reached` | 0.8370 | 0.0580 | `False` |
| `v23_dcal_only` | `2000` | 1.272258 | 0.000000 | `True` | 931 | `delta_lt_tol` | 0.8949 | 0.0000 | `False` |

## 7. Strictly Separated Hardware Profiles (`hardware_profile_notes.json`)

- **Profile A (CPU live context in v2.3):** `live_host_baseline_cuda_mb_mean = 0.000 MB` (`gpu_available = False`).
- **Profile A (Historical Colab T4 context, `t4_slm_profile.json`):** `model = Qwen/Qwen3-4B-Q4_K_M`, `gpu_vram_used_mb = 447.312 MB`, `warm_inf_ms = 58.0`, `cascade_retry_inf_ms = 345.0`, `cold_start_ms = 1820.0`.
- **Profile B (Untouched Physical Tesla T4 Measurement, `t4_slm_hardware_profile.json`):** `vram_baseline_mb = 104.88`, `vram_loaded_mb = 2914.88`, `vram_delta_mb = 2810.0`, `cold_start_ms = 138053.55`, `warm_mean_ms = 1979.8`, `warm_p99_ms = 2410.49`. *Benchmark episodes did NOT execute at Profile B's measured timings.*
