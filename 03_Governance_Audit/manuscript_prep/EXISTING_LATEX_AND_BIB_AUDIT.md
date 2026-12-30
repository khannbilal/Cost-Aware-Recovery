# EXISTING_LATEX_AND_BIB_AUDIT.md — Manuscript Assets Audit (v2.3)

## 1. Master Tables (`01_manuscript/master/tables/`)

| LaTeX File | Markdown Mirror | Bytes | Escaped / Unescaped `_` | Status |
|:---|:---|---:|:---:|:---:|
| `table1_results.tex` | `results_table.md` | 8,461 | `80` / `0` | Match verified |
| `table2_ablation_and_topology.tex` | `ablation_and_topology_table.md` | 7,644 | `190` / `0` | Match verified |
| `table3_hardware_and_conformal.tex` | `hardware_and_conformal_table.md` | 1,282 | `29` / `0` | Match verified |
| `table4_v23_primary_ablation.tex` | `v23_primary_ablation_table.md` | 3,291 | `120` / `0` | Match verified |

## 2. Figures (`01_manuscript/master/figures/`)
- `fig1_pareto_3regime.{png,pdf}`: Fresh v2.3 export (3 SLO regimes, all `10` comparators).
- `fig2_taxonomy_breakdown.{png,pdf}`: Fresh v2.3 export (`2,000 ms` regime, all `10` comparators, legend outside/above bars).
- `fig3_latency_decomposition.{png,pdf}`: Fresh v2.3 export (`500 ms` regime, log scale).
- **`fig_aux_pareto_frontier.{png,pdf}`:** **STALE LEGACY v1/v2 artifact** (not freshly exported by v2.3 `NB05`; **do NOT reference or include in manuscript**).

## 3. Manuscript Stubs & Bibliography (`01_manuscript/master/`)
- `main.tex` (`26 B`), `macros.tex` (`28 B`), `notation.tex` (`30 B`), `declarations.tex` (`34 B`), `references.bib` (`32 B`), and all 8 `sections/*.tex` files are initialized stubs awaiting `P1–P8`.
- All BibTeX entries added in `P1–P8` must be primary-source verified and logged in `03_governance_audit/manuscript_prep/CITATION_LEDGER.csv`.
