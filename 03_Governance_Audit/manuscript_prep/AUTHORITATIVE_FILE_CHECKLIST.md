# AUTHORITATIVE_FILE_CHECKLIST.md — Frozen v2.3 Readiness Checklist

| Relative Path | Status | Bytes | SHA-256 (prefix) | Role / Notes |
|:---|:---:|---:|:---|:---|
| `GEMINI.md` | `PRESENT_READABLE` | 10,977 | `e6721f6f76ed09ec...` | Governance rules (contains legacy v1 arithmetic baseline — see DISCREPANCIES_AND_CONFLICTS.md) |
| `01_manuscript/master/main.tex` | `STUB` | 26 | `6937d3f8988d5d83...` | Master LaTeX entry (ready for P8) |
| `01_manuscript/master/macros.tex` | `STUB` | 28 | `5dd7c30698833565...` | Macro definitions (ready for P8) |
| `01_manuscript/master/notation.tex` | `STUB` | 30 | `268ffeb5f5857ea7...` | Notation sheet (ready for P8) |
| `01_manuscript/master/declarations.tex` | `STUB` | 34 | `46b20ea85b96d627...` | Declarations (ready for P8) |
| `01_manuscript/master/references.bib` | `STUB` | 32 | `354f2877a6447883...` | Bibliography (ready for P1–P8 verified entries) |
| `01_manuscript/master/tables/table1_results.tex` | `PRESENT_READABLE` | 8,461 | `e91b1c7cdafb02b0...` | 10-comparator main results table (escaped underscores) |
| `01_manuscript/master/tables/table2_ablation_and_topology.tex` | `PRESENT_READABLE` | 7,644 | `1a6050bc71940149...` | Topology & ablation table (escaped underscores) |
| `01_manuscript/master/tables/table3_hardware_and_conformal.tex` | `PRESENT_READABLE` | 1,282 | `c3ad72bbbde3e2e7...` | Hardware context table (escaped underscores) |
| `01_manuscript/master/tables/table4_v23_primary_ablation.tex` | `PRESENT_READABLE` | 3,291 | `81a00e7e469de61f...` | Canonical 3-step ladder table (default_rng(2026)) |
| `01_manuscript/master/figures/fig1_pareto_3regime.pdf` | `PRESENT_READABLE` | 23,710 | `650dfe6f6c57e504...` | 3-regime Pareto scatter (10 comparators) |
| `01_manuscript/master/figures/fig2_taxonomy_breakdown.pdf` | `PRESENT_READABLE` | 17,835 | `26fc404e3f1346ae...` | 2,000 ms taxonomy breakdown (10 comparators, legend above) |
| `01_manuscript/master/figures/fig3_latency_decomposition.pdf` | `PRESENT_READABLE` | 16,877 | `28f03704ccf39669...` | 500 ms latency decomposition |
| `01_manuscript/master/figures/fig_aux_pareto_frontier.pdf` | `PRESENT_READABLE` | 19,354 | `eb76f5ee67901401...` | STALE LEGACY v1/v2 artifact — DO NOT CITE |
| `03_governance_audit/stage_reports/gate1_gate1_status.json` | `PRESENT_READABLE` | 619 | `08ccae647e9b6a07...` | Gate 1 status |
| `03_governance_audit/stage_reports/gate2_gate2_status.json` | `PRESENT_READABLE` | 816 | `4136ffab6f0a4ff6...` | Gate 2 status |
| `03_governance_audit/stage_reports/gate3_gate3_status.json` | `PRESENT_READABLE` | 29,276 | `53e65cd5410db2a4...` | Gate 3 v2.3 revised status & dual/conformal diagnostics |
| `03_governance_audit/stage_reports/gate4_gate4_status.json` | `PRESENT_READABLE` | 2,258 | `0aefaeff49667836...` | Gate 4 v2.3 status (18,900 rows, C7 parity 2,835/2,835) |
| `03_governance_audit/manuscript_prep/v2_2_vs_v2_3_AUDIT.md` | `PRESENT_READABLE` | 29,679 | `8a4cd2237821049f...` | Phase 2 v2.2 vs v2.3 audit (note default_rng(20261221)) |
| `03_governance_audit/manuscript_prep/v2_3_reviewer_4checks_AUDIT.md` | `PRESENT_READABLE` | 37,121 | `642eaaf8f1d5c217...` | Archived read-only 4-check reviewer audit (verbatim) |
| `03_governance_audit/manuscript_prep/v2_3_manifest_sha256.json` | `PRESENT_READABLE` | 10,178 | `df2a79e5b6e6bd60...` | 47-entry frozen v2.3 manifest |
| `04_code/configs/budget_and_slos.yaml` | `PRESENT_READABLE` | 2,272 | `efd866117b65f0af...` | Locked SLOs, costs, and budget bounds |
| `04_code/configs/chaos_schedules.yaml` | `PRESENT_READABLE` | 6,271 | `805298c243bf6661...` | Locked fault taxonomy and cascading schedules |
| `04_code/configs/evaluation_matrix.yaml` | `PRESENT_READABLE` | 4,555 | `f4ff37fc0bcdb892...` | Evaluation matrix configuration |
| `04_code/notebooks/01_scaffolding_and_snapshots.ipynb` | `PRESENT_READABLE` | 21,666 | `bba149362ba521af...` | Untouched NB01 (50/45/105 split generator) |
| `04_code/notebooks/03_governor_calibration.ipynb` | `PRESENT_READABLE` | 44,234 | `6bb8ee26bc354cbb...` | Executed v2.3 NB03 (outputs saved) |
| `04_code/notebooks/04_benchmark_execution.ipynb` | `PRESENT_READABLE` | 53,702 | `8a3e7dbf2c9af030...` | Executed v2.3 NB04 (outputs saved) |
| `04_code/notebooks/05_statistical_audit_and_reporting.ipynb` | `PRESENT_READABLE` | 220,100 | `83de027d98b10a75...` | Executed v2.3 NB05 Cells 0–4 (outputs saved) |
| `04_code/src/runtime/state.py` | `PRESENT_READABLE` | 8,094 | `3dd0d5f2b6600317...` | Enums, BudgetBounds, CORE_ACTION_SPACE, NON_ABORT_CORE_ACTIONS |
| `04_code/src/runtime/chaos_harness.py` | `PRESENT_READABLE` | 7,826 | `507dcadb8e49a8c7...` | Deterministic fault injection engine |
| `04_code/src/runtime/snapshot_env.py` | `PRESENT_READABLE` | 13,812 | `a437879c97f264b0...` | SQLiteTransactionalEnv & CopyOnWriteRegistryEnv |
| `04_code/src/runtime/graph.py` | `PRESENT_READABLE` | 22,527 | `3d4f938f908343a7...` | Bounded episode executor & policy-gated escalation |
| `04_code/src/recovery/interceptor.py` | `PRESENT_READABLE` | 37,306 | `e4b13a20369cdd62...` | 5-stage SafetyInterceptor & 14 DEFAULT_TOOL_SCHEMAS |
| `04_code/src/recovery/slm_sidecar.py` | `PRESENT_READABLE` | 16,185 | `5b6d8052320c8709...` | LocalSLMSidecar (deterministic RNG, is_complex_repair) |
| `04_code/src/governor/cost_model.py` | `PRESENT_READABLE` | 6,689 | `70d863f9bbfae597...` | CompositeCostModel (unified config source) |
| `04_code/src/governor/conformal.py` | `PRESENT_READABLE` | 14,225 | `7ae39cc7e03edaef...` | Task-clustered StratifiedConformalCalibrator |
| `04_code/src/governor/primal_dual.py` | `PRESENT_READABLE` | 41,471 | `daa916511fa90152...` | Observable parser, CRN, dual optimizer, 10-comp factory |
| `04_code/src/telemetry/logger.py` | `PRESENT_READABLE` | 16,524 | `06c0f5f44dc797ad...` | 4-component latency closure & separated VRAM accounting |
| `05_experiments_and_data/datasets/splits/split_manifest.json` | `PRESENT_READABLE` | 63,993 | `61d2323f2b942123...` | Locked 50 / 45 / 105 split manifest |
| `05_experiments_and_data/datasets/benchmark_results/held_out_eval.parquet` | `PRESENT_READABLE` | 852,824 | `b91f9bd8ce2590a4...` | 18,900 paired held-out evaluation rows |
| `05_experiments_and_data/datasets/benchmark_results/slm_event_latencies.parquet` | `PRESENT_READABLE` | 151,827 | `98f312066c3ae828...` | 6,908 pure LocalSLMPatch event rows |
| `05_experiments_and_data/logs/calibration/calibration_fit_records_v23.json` | `PRESENT_READABLE` | 1,222,437 | `e62d1fcf88ba65e2...` | 2,112 v2.3 fit records (22 tasks × 96) |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_300ms.json` | `PRESENT_READABLE` | 23,231 | `67b6d08383b71642...` | Frozen v2.3 300 ms bundle |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_500ms.json` | `PRESENT_READABLE` | 23,230 | `e0f140f22dd79042...` | Frozen v2.3 500 ms bundle |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_2000ms.json` | `PRESENT_READABLE` | 23,217 | `db9daf18e52bc54c...` | Frozen v2.3 2,000 ms bundle |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_dcal_only_300ms.json` | `PRESENT_READABLE` | 23,123 | `7c6d4b4516af6088...` | Frozen bridge 300 ms bundle |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_dcal_only_500ms.json` | `PRESENT_READABLE` | 23,124 | `f9f417a30d5fbe0c...` | Frozen bridge 500 ms bundle |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_dcal_only_2000ms.json` | `PRESENT_READABLE` | 23,112 | `23abdc7aa09c91a0...` | Frozen bridge 2,000 ms bundle |
| `05_experiments_and_data/logs/hardware_profiles/t4_slm_profile.json` | `PRESENT_READABLE` | 270 | `903c8c3c98eef238...` | Profile A simulation benchmark config |
| `05_experiments_and_data/logs/hardware_profiles/t4_slm_hardware_profile.json` | `PRESENT_READABLE` | 496 | `ce095127363606a9...` | Untouched Profile B physical Tesla T4 measurement |
| `05_experiments_and_data/tables/v23_primary_ablation_table.md` | `PRESENT_READABLE` | 2,806 | `b7061ffa018bbc3b...` | CANONICAL 3-step ladder (default_rng(2026)) |
| `05_experiments_and_data/tables/results_table.md` | `PRESENT_READABLE` | 8,056 | `faa2dfb965ab3435...` | 10-comparator table (p_holm_*_vs_C6 references C6_v22_crn) |

*All 7 `01_manuscript/master/sections/*.tex` files are initialized stubs (`< 100 B`) ready for `P1–P7`.*
