# EXECUTION_PLAN.md — `P1–P8` Drafting Roadmap, Wording Locks & Claim-Boundary Matrix

> **Gate Status:** **Gate A = OPEN (`P0 = APPROVED`)** · **`P3_methodology.md = PENDING` (executing now, evidence-first order)** · `P4, P5, P6, P7, P2, P1, P8 = LOCKED`.
> **Primary Manuscript Variant:** **`C6_v23_learned`** = *"primary evaluated provisional research candidate"* (NOT default code implementation); `C6_v23_gated` = explicit budget-bounded gating ablation; `C6_v22_crn` & `C6_v23_dcal_only` = 3-step causal ladder baselines; `C7*` = non-deployable hindsight oracle reference.
> **Critical v2.3 Override:** The Dec 18 prompt files (`P1_introduction.md`–`P8_integration_audit.md`) contain stale v1 numbers and pre-v2.3 design descriptions (`13,230` rows, `7` comparators, `99.52%`, `\$3.60/1k`, `907.08 ms`, `2.86%/29.95%` SC, `1,440` calibration rows, old `mu_rel*`, `table1–table3` only, and a stale `"Prerequisite: P2 complete"` line inside `P3_methodology.md`). Follow **ONLY** their structural targets (word-count bands, subsection layout, Algorithm 1, Propositions/Remarks, deliverables). Source every number, code detail, wording lock, and disclosure strictly from live v2.3 `04_code/src/`, `04_code/configs/budget_and_slos.yaml`, and refreshed `03_governance_audit/manuscript_prep/{NUMERICAL_SOURCE_OF_TRUTH,DISCREPANCIES_AND_CONFLICTS,CODE_DEPENDENCY_MAP,EXECUTION_PLAN}.md`.
> **Locked Tables & Figures (`01_manuscript/master/`):** Canonical tables are **`table1_results.tex`** (NOT stale `table1_main_results.tex`), `table2_ablation_and_topology.tex`, `table3_hardware_and_conformal.tex`, and `table4_v23_primary_ablation.tex`. Keep `fig_aux_pareto_frontier.{png,pdf}` excluded (`D-11`).

## 1. Four Mandatory Wording Locks (Apply Across ALL Sections `P1–P8`)
1. Describe `extract_error_signature` strictly as a **"deterministic observable error-signature parser"** (NOT a validated NLP classifier).
2. Present identical `97.14%` clean success and `82.86%` `pass^6` across `C6_v22_crn`, `C6_v23_dcal_only`, `C6_v23_learned`, and `C6_v23_gated` strictly as **"unchanged outcomes (0 discordant task clusters)"**, distinguishing them from statistically significant gains vs `C5` (`p_holm = 0.0004`).
3. Designate **all-episode P99** as the **primary operational latency metric** and **warm P99** strictly as a **diagnostic** (never substitute warm for operational).
4. Present the **`20/20` marginal `tax × action` pools** (`>= 90.0%` on `D_test`) as the primary supported conformal result and individual-stratum coverage as **heterogeneous** (explicitly reporting the `3` `read_only` strata below `90%`: `79.5%`, `88.5%`, `77.8%` and explaining calibration-to-test shift; no universal 60-stratum coverage claims).

## 2. Claim-Boundary Matrix (Frozen v2.3)

| Topic | **SUPPORTED by Frozen v2.3** | **PROHIBITED (Unsupported / Overclaim)** |
|:---|:---|:---|
| **Safety (Stage 4)** | `0 / 1,890` SC (`RO=0`, `Mut=0`) on all Stage-4-enabled policies (`C1–C4`, all `C6_*`, `C7*`) vs `798 / 1,890` (`42.22%`) on Stage-4-disabled `C5` across the 14 benchmarked tools. | Generalizing zero-SC guarantees to unseen external tools or unmodeled invariants. |
| **`2,000 ms` SLO Compliance** | Breach rate cut `14.92% -> 6.51–6.67%` (`C7*`: `4.60%`); all-episode P99 `2,223.4 ms` (warm diag: `2,191.6 ms`). | Claiming **overall `2,000 ms` SLO compliance**. |
| **Dual Convergence / Feasibility** | `2,000 ms` converged (`delta < 1e-4`, `522`/`931` iters, `breach=0.0000`). | Claiming **`2,000 ms` primal feasibility** (`0.8949 < 0.90`) or `300/500 ms` convergence. |
| **Observable Parser** | Deterministic simulator-template parse consistency (`TP=343, FP=0, FN=0`), `0/345` false direct-routes, unit-tested generic syntax rules. | Claiming **independent NLP classifier validation** on noisy/unseen real-world errors. |
| **Conformal Validity** | Task-clustered `max`-score quantiles satisfy `<= 0.10` on `20/20` `D_cal` non-fallback strata & `20/20` marginal pools (`D_test` marginal `>= 90%`, `3/60` `read_only` strata `77.8–88.5%` under shift). | Citing **`940/945` (`99.47%`) eligibility** as conformal coverage, or universal `60`-stratum / `D_cal -> D_test` guarantees. |
| **Variant Promotion** | `C6_v23_learned` framed as primary evaluated provisional research candidate alongside `C6_v23_gated` ablation & `C7*` oracle reference. | Claiming code-level **default-implementation promotion** without explicit author approval. |

## 3. Evidence-First Section Drafting Sequence & Final 8-Section Structure

- **Evidence-first drafting sequence:** `P3 (Methodology) -> P4 (Experimental Setup) -> P5 (Results) -> P6 (Discussion + standalone Limitations) -> P7 (Conclusion) -> P2 (Related Work) -> P1 (Introduction) -> P8 (Title, Abstract & Integration Audit)`.
- **Final 8-section publication structure:** `1. Introduction`, `2. Related Work`, `3. Methodology`, `4. Experimental Setup`, `5. Results`, `6. Discussion`, `7. Limitations`, `8. Conclusion` (keeping `sections/06_discussion_limitations.tex` with separate `\section{Discussion}` and `\section{Limitations}` blocks, and `sections/07_conclusion.tex` as Section 8).

| Draft Order | Prompt | Final Sec. | Gate | Outputs (`01_manuscript/master/`) | Primary Authoritative Inputs |
|:---:|:---|:---:|:---:|:---|:---|
| 1 | `P3_methodology.md` | Sec. 3 | B | `sections/03_methodology.tex`, `review_text/03_methodology.txt` | Live `04_code/src/`, `budget_and_slos.yaml`, `CODE_DEPENDENCY_MAP.md`, `NUMERICAL_SOURCE_OF_TRUTH.md` |
| 2 | `P4_experimental_setup.md` | Sec. 4 | C | `sections/04_experimental_setup.tex`, `review_text/04_experimental_setup.txt` | `NUMERICAL_SOURCE_OF_TRUTH.md`, `DISCREPANCIES_AND_CONFLICTS.md`, `table3_hardware_and_conformal.tex` |
| 3 | `P5_results_analysis.md` | Sec. 5 | C | `sections/05_results_analysis.tex`, `review_text/05_results_analysis.txt` | `table1_results.tex`, `table2_ablation_and_topology.tex`, `table3_hardware_and_conformal.tex`, `table4_v23_primary_ablation.tex`, `fig1–fig3`, Section D.3 |
| 4 | `P6_discussion_limitations.md` | Sec. 6 & 7 | D | `sections/06_discussion_limitations.tex` (separate `\section{Discussion}` and `\section{Limitations}`), `review_text/06_discussion_limitations.txt` | `DISCREPANCIES_AND_CONFLICTS.md`, Claim-Boundary Matrix |
| 5 | `P7_conclusion.md` | Sec. 8 | D | `sections/07_conclusion.tex`, `review_text/07_conclusion.txt` | `NUMERICAL_SOURCE_OF_TRUTH.md`, Claim-Boundary Matrix |
| 6 | `P2_related_work.md` | Sec. 2 | B | `sections/02_related_work.tex`, `review_text/02_related_work.txt` | `CITATION_LEDGER.csv` |
| 7 | `P1_introduction.md` | Sec. 1 | B | `sections/01_introduction.tex`, `review_text/01_introduction.txt` | `NUMERICAL_SOURCE_OF_TRUTH.md`, Claim-Boundary Matrix |
| 8 | `P8_integration_audit.md` | Front / Back | D | `00_abstract_keywords.tex`, `main.tex`, `macros.tex`, `notation.tex`, `declarations.tex`, `references.bib`, audits | All verified artifacts |

## 4. `CITATION_LEDGER.csv` Initialization Schema
`cite_key,title,authors,venue,year,doi_or_url,verification_source,status,sections_used`
*(Only primary-source-verified entries enter `references.bib`; pending items stay tagged `[VERIFY_REF]`.)*
