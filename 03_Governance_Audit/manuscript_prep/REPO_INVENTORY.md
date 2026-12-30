# REPO_INVENTORY.md — System 1 (`cost-aware-recovery`) v2.3 Refreshed Inventory

> **WORKSPACE_ROOT:** `SYSTEM_1__RESEARCH/` (top-level directories sit directly under root; no nested `SYSTEM_1/` folder).
> **Basis:** Frozen v2.3 (`v2_3_manifest_sha256.json`: `47/47` verified; Gate A **OPEN**; `P0 = APPROVED`).

## 1. Environment & Toolchain Availability (Read-Only Probe)

| Tool | Status / Version | Note |
|:---|:---|:---|
| `python` | `3.11.18` | Local execution venv |
| `pandas` | `2.2.3` | Parquet/table verification |
| `pyarrow` | `19.0.1` | Parquet reader |
| `pytest` | `8.3.5` | `48 passed, 1 warning` |
| `pdflatex` | `MISSING` | Unavailable locally; compile externally / in Overleaf or CI |
| `bibtex` | `MISSING` | Unavailable locally; compile externally / in Overleaf or CI |
| `git` | `MISSING` | Unavailable locally; SHA-256 manifests track versioning |

## 2. Directory Summary (Authoritative vs. Non-Authoritative)

| Top-Level Path | Role | Files | Total Bytes |
|:---|:---|---:|---:|
| `01_manuscript/` | Active workspace | 26 | 719,728 |
| `03_governance_audit/` | Active workspace | 28 | 284,961 |
| `04_code/` | Active workspace | 37 | 701,808 |
| `05_experiments_and_data/` | Active workspace | 37 | 3,539,591 |
| `archive/` | Frozen historical snapshots (NON-AUTHORITATIVE for active claims) | 56 | 2,139,973 |

> **Non-authoritative flags:** `SYSTEM_1__RESEARCH_FULL_BACKUP.zip` (excluded from local mirror) and all `archive/*` folders (`v1_frozen_2026-12-18/`, `v2_snapshot_2026-12-18/`, `v2_1_snapshot_2026-12-18/`, `v2_2_snapshot_2026-12-18/`, `v2_3_phase1_snapshot_2026-12-21/`) are read-only historical references. `04_code/artifacts/` is scratch execution staging synced into `05_experiments_and_data/`, `03_governance_audit/stage_reports/`, and `01_manuscript/master/`.

## 3. Key Active Files (Relative Path, Size, UTC Modified)

| Relative Path | Bytes | Modified (UTC) |
|:---|---:|:---|
| `01_manuscript/master/declarations.tex` | 34 | 2026-12-18 15:45 |
| `01_manuscript/master/figures/fig1_pareto_3regime.pdf` | 23,710 | 2026-12-21 17:19 |
| `01_manuscript/master/figures/fig1_pareto_3regime.png` | 255,938 | 2026-12-21 17:19 |
| `01_manuscript/master/figures/fig2_taxonomy_breakdown.pdf` | 17,835 | 2026-12-21 17:19 |
| `01_manuscript/master/figures/fig2_taxonomy_breakdown.png` | 159,821 | 2026-12-21 17:19 |
| `01_manuscript/master/figures/fig3_latency_decomposition.pdf` | 16,877 | 2026-12-21 17:19 |
| `01_manuscript/master/figures/fig3_latency_decomposition.png` | 130,360 | 2026-12-21 17:19 |
| `01_manuscript/master/figures/fig_aux_pareto_frontier.pdf` | 19,354 | 2026-12-18 15:45 |
| `01_manuscript/master/figures/fig_aux_pareto_frontier.png` | 70,280 | 2026-12-18 15:45 |
| `01_manuscript/master/macros.tex` | 28 | 2026-12-18 15:45 |
| `01_manuscript/master/main.tex` | 26 | 2026-12-18 15:45 |
| `01_manuscript/master/notation.tex` | 30 | 2026-12-18 15:45 |
| `01_manuscript/master/references.bib` | 32 | 2026-12-18 15:46 |
| `01_manuscript/master/sections/00_abstract_keywords.tex` | 42 | 2026-12-18 15:45 |
| `01_manuscript/master/sections/01_introduction.tex` | 37 | 2026-12-18 15:45 |
| `01_manuscript/master/sections/02_related_work.tex` | 37 | 2026-12-18 15:45 |
| `01_manuscript/master/sections/03_methodology.tex` | 36 | 2026-12-18 15:45 |
| `01_manuscript/master/sections/04_experimental_setup.tex` | 43 | 2026-12-18 15:45 |
| `01_manuscript/master/sections/05_results_analysis.tex` | 41 | 2026-12-18 15:45 |
| `01_manuscript/master/sections/06_discussion_limitations.tex` | 47 | 2026-12-18 15:45 |
| `01_manuscript/master/sections/07_conclusion.tex` | 35 | 2026-12-18 15:45 |
| `01_manuscript/master/tables/table1_main_results.tex` | 4,407 | 2026-12-21 15:26 |
| `01_manuscript/master/tables/table1_results.tex` | 8,461 | 2026-12-21 17:19 |
| `01_manuscript/master/tables/table2_ablation_and_topology.tex` | 7,644 | 2026-12-21 17:19 |
| `01_manuscript/master/tables/table3_hardware_and_conformal.tex` | 1,282 | 2026-12-21 17:19 |
| `01_manuscript/master/tables/table4_v23_primary_ablation.tex` | 3,291 | 2026-12-21 17:19 |
| `03_governance_audit/stage_reports/gate1_gate1_status.json` | 619 | 2026-12-18 17:25 |
| `03_governance_audit/stage_reports/gate1_snapshot_hashes.json` | 1,384 | 2026-12-18 17:25 |
| `03_governance_audit/stage_reports/gate2_gate2_status.json` | 816 | 2026-12-18 15:46 |
| `03_governance_audit/stage_reports/gate3_gate3_status.json` | 29,276 | 2026-12-21 17:07 |
| `03_governance_audit/stage_reports/gate4_gate4_status.json` | 2,258 | 2026-12-21 17:19 |
| `04_code/configs/budget_and_slos.yaml` | 2,272 | 2026-12-18 15:46 |
| `04_code/configs/chaos_schedules.yaml` | 6,271 | 2026-12-18 15:46 |
| `04_code/configs/evaluation_matrix.yaml` | 4,555 | 2026-12-18 16:53 |
| `04_code/notebooks/01_scaffolding_and_snapshots.ipynb` | 21,666 | 2026-12-18 17:25 |
| `04_code/notebooks/02_slm_profiling_and_interceptor.ipynb` | 17,812 | 2026-12-18 16:55 |
| `04_code/notebooks/03_governor_calibration.ipynb` | 44,234 | 2026-12-21 17:07 |
| `04_code/notebooks/04_benchmark_execution.ipynb` | 53,702 | 2026-12-21 17:19 |
| `04_code/notebooks/05_statistical_audit_and_reporting.ipynb` | 220,100 | 2026-12-21 17:19 |
| `04_code/src/governor/__init__.py` | 1,320 | 2026-12-21 16:40 |
| `04_code/src/governor/conformal.py` | 14,225 | 2026-12-21 16:40 |
| `04_code/src/governor/cost_model.py` | 6,689 | 2026-12-18 16:53 |
| `04_code/src/governor/primal_dual.py` | 41,471 | 2026-12-21 16:40 |
| `04_code/src/recovery/__init__.py` | 855 | 2026-12-18 15:47 |
| `04_code/src/recovery/ast_repair.py` | 8,483 | 2026-12-18 15:47 |
| `04_code/src/recovery/interceptor.py` | 37,306 | 2026-12-21 14:46 |
| `04_code/src/recovery/rollback.py` | 2,590 | 2026-12-18 15:47 |
| `04_code/src/recovery/slm_sidecar.py` | 16,185 | 2026-12-18 17:15 |
| `04_code/src/runtime/__init__.py` | 1,538 | 2026-12-18 16:53 |
| `04_code/src/runtime/chaos_harness.py` | 7,826 | 2026-12-18 15:47 |
| `04_code/src/runtime/graph.py` | 22,527 | 2026-12-21 14:46 |
| `04_code/src/runtime/snapshot_env.py` | 13,812 | 2026-12-18 15:47 |
| `04_code/src/runtime/state.py` | 8,094 | 2026-12-21 14:46 |
| `04_code/src/telemetry/__init__.py` | 503 | 2026-12-18 15:47 |
| `04_code/src/telemetry/logger.py` | 16,524 | 2026-12-18 16:53 |
| `04_code/tests/test_budget_termination.py` | 5,427 | 2026-12-18 15:48 |
| `04_code/tests/test_governor_conformal.py` | 33,465 | 2026-12-18 18:25 |
| `04_code/tests/test_latency_accounting.py` | 7,518 | 2026-12-18 17:17 |
| `04_code/tests/test_semantic_interceptor.py` | 21,402 | 2026-12-18 18:25 |
| `04_code/tests/test_snapshot_invariance.py` | 5,429 | 2026-12-18 15:48 |
| `04_code/tests/test_v2_2_scoring_and_escalation.py` | 24,161 | 2026-12-21 14:49 |
| `04_code/tests/test_v2_3_observable_signatures_and_crn.py` | 31,074 | 2026-12-21 16:45 |
| `05_experiments_and_data/datasets/benchmark_results/held_out_eval.parquet` | 852,824 | 2026-12-21 17:19 |
| `05_experiments_and_data/datasets/benchmark_results/slm_event_latencies.parquet` | 151,827 | 2026-12-21 17:19 |
| `05_experiments_and_data/datasets/splits/split_manifest.json` | 63,993 | 2026-12-18 17:25 |
| `05_experiments_and_data/figures_raw/latency_decomposition.pdf` | 16,877 | 2026-12-21 17:19 |
| `05_experiments_and_data/figures_raw/latency_decomposition.png` | 130,360 | 2026-12-21 17:19 |
| `05_experiments_and_data/figures_raw/pareto_3regime.pdf` | 23,710 | 2026-12-21 17:19 |
| `05_experiments_and_data/figures_raw/pareto_3regime.png` | 255,938 | 2026-12-21 17:19 |
| `05_experiments_and_data/figures_raw/pareto_frontier.pdf` | 19,354 | 2026-12-18 15:49 |
| `05_experiments_and_data/figures_raw/pareto_frontier.png` | 70,280 | 2026-12-18 15:49 |
| `05_experiments_and_data/figures_raw/taxonomy_breakdown.pdf` | 17,835 | 2026-12-21 17:19 |
| `05_experiments_and_data/figures_raw/taxonomy_breakdown.png` | 159,821 | 2026-12-21 17:19 |
| `05_experiments_and_data/logs/calibration/calibration_fit_records.json` | 299,120 | 2026-12-18 18:26 |
| `05_experiments_and_data/logs/calibration/calibration_fit_records_v23.json` | 1,222,437 | 2026-12-21 16:54 |
| `05_experiments_and_data/logs/calibration/governor_frozen_2000ms.json` | 13,801 | 2026-12-18 18:29 |
| `05_experiments_and_data/logs/calibration/governor_frozen_300ms.json` | 13,813 | 2026-12-18 18:27 |
| `05_experiments_and_data/logs/calibration/governor_frozen_500ms.json` | 13,815 | 2026-12-18 18:28 |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_2000ms.json` | 23,217 | 2026-12-21 17:03 |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_300ms.json` | 23,231 | 2026-12-21 17:00 |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_500ms.json` | 23,230 | 2026-12-21 17:02 |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_dcal_only_2000ms.json` | 23,112 | 2026-12-21 17:07 |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_dcal_only_300ms.json` | 23,123 | 2026-12-21 17:04 |
| `05_experiments_and_data/logs/calibration/governor_frozen_v23_dcal_only_500ms.json` | 23,124 | 2026-12-21 17:06 |
| `05_experiments_and_data/logs/hardware_profiles/t4_slm_hardware_profile.json` | 496 | 2026-12-18 15:49 |
| `05_experiments_and_data/logs/hardware_profiles/t4_slm_profile.json` | 270 | 2026-12-18 15:49 |
| `05_experiments_and_data/logs/telemetry/phase2_profiling.jsonl` | 20,250 | 2026-12-18 15:49 |
| `05_experiments_and_data/logs/telemetry/phase2_profiling.parquet` | 12,458 | 2026-12-18 15:49 |
| `05_experiments_and_data/tables/ablation_and_topology_table.md` | 6,342 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/ablation_and_topology_table.tex` | 7,644 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/hardware_and_conformal_table.md` | 1,141 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/hardware_and_conformal_table.tex` | 1,282 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/hardware_profile_notes.json` | 325 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/latency_5slice_diagnostic.md` | 945 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/latency_5slice_diagnostic.tex` | 982 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/results_table.md` | 8,056 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/results_table.tex` | 8,461 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/v23_primary_ablation_table.md` | 2,806 | 2026-12-21 17:19 |
| `05_experiments_and_data/tables/v23_primary_ablation_table.tex` | 3,291 | 2026-12-21 17:19 |
