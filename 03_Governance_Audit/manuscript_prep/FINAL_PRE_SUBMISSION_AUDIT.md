# FINAL_PRE_SUBMISSION_AUDIT.md — System 1 v2.3 Independent 6-Status Audit

> **Updated:** 2026-12-25 (Unified Neutral Master Blueprint COMPLETE: `49/49` shared Master preamble tokens, `a4paper` + `\geometry`, `\linespread{1.08}`, `\usepackage[scaled=0.90]{inconsolata}`, `\emergencystretch=3.0em`, `0` `\sloppy`, dark-blue clickable hyperlinks [`blue!60!black`], `>= 8.07 bp` serif / `>= 7.53 bp` mono, no `\resizebox`, continuous landscape Appendix A.2–A.4 incl. `table2_ablation_and_topology_panels.tex`; System 1 master PDF **`34` pp., `357,320` B, SHA-256 `45a2bf1d...`**; all 6 System 1 main/wrapper PDFs `0` errors/warnings/`.pk`/dup-dest/hyperref/caption warns/`0.00 pt` overfull; `ESWA` double-blind audit `0` hits; `46/46` `v2_3_manifest_sha256.json` + `17/17` immutability checks intact; post-audit R-05, R-13, R-16 applied).
> **Master Entry Point:** `01_Manuscript/Master/main.tex` (Elsevier `elsarticle` driver, `preprint,3p,times`, sole author Muhammad Bilal Khan, title: *Safety-Constrained, Cost-Aware Recovery for Tool-Using Language Model Agents*, journal-neutral header used by all 5 wrappers under `01_manuscript/journal_wrappers/`).
> **Full Plain-Text Review Copy:** `01_Manuscript/Master/FULL_MANUSCRIPT_REVIEW.md` (`91,697` bytes).

---

## 1. Six Independent Final Audit Statuses

> These six dimensions are **strictly independent** and must NOT be collapsed into a single "ready" label.

| # | Audit Dimension | Independent Status | Summary Evidence & Remaining Gate |
|---:|:---|:---|:---|
| 1 | **Compilation & Structural Integrity** | **`PASS`** | Settled TeX Live 2026 / TinyTeX compile inside isolated `01_Manuscript/Master_Build/` (`pdflatex -> bibtex -> pdflatex -> pdflatex`): exit codes `[0,0,0,0]`, **`34` pages (`A4`, `P(28)L(6)`)**, **`357,320` bytes**, SHA-256 `45a2bf1d5e68f3b5f373e2ceaedd2fff5ccadcc1117da65002dd4cf4a495939f`, `0` fatal/BibTeX errors/warnings, `52` bibitems (`0` placeholder leaks, `0` lowercased acronym/proper-noun hits), `0` undefined citations/references, `0` multiply-defined labels, `0` missing characters, **`0` `.pk` bitmap fonts** (scalable Type 1 `inconsolata`, `scaled=0.90`), **`0` duplicate PDF destinations** (`.log` and `/Names` tree), **`0` hyperref/caption warnings**, **`0` cross-project/`zenodo.0000000` leaks**, **`0` `[AUTHOR_CONFIRM]` leaks**, `overfull_hbox_total=0` (`max_ovf=0.0 pt`, `0` `> 5 pt`, `0` `> 10 pt`), `overfull_vbox_gt_5pt=0`, `rerun_needed=false`. Unified Neutral Master Blueprint (`49/49` shared Master preamble tokens, `a4paper` + `\geometry`, `\linespread{1.08}`, `\emergencystretch=3.0em`, `0` `\sloppy`, dark-blue clickable hyperlinks `blue!60!black`, `>= 8.07 bp` serif / `>= 7.53 bp` mono, no `\resizebox`) + continuous landscape Appendix A.2–A.4 (`table1_results_panels.tex` A–C, `table2_ablation_and_topology_panels.tex` A–B, `table4_v23_primary_ablation_panels.tex` A–B). Static checks: `68` unique labels, `99` `\ref`/`\eqref` (`0` undefined; P8 snapshot had `37` refs prior to Appendix A panel/R-13 updates), `0` Drive/Windows leaks in `sections/00–07`, `0` build artifacts in `master/`. **`D-12` RESOLVED.** |
| 2 | **Numerical Consistency** | **`PASS`** | Every number verified against frozen v2.3 `NUMERICAL_SOURCE_OF_TRUTH.md` (not modified). Key checks: `C5` at `300 ms` = `USD 3.312/1k` (not stale v1 `USD 1.81/1k`), `C6_v23_learned` vs `C1` = `42.80%–44.70%` cost reduction (`USD 7.343/7.109/7.099` vs `12.837/1k`), vs `C3` = `65.56%–66.70%` (`USD 21.319/1k`), exact cold-start quantile-index math (`621.72` warm vs `622.71` all-ep), full split costs preserved (`USD 0.002–0.049/1k` local SLM compute), `0/1,890` SC on Stage-4-enabled policies vs `798/1,890` (`42.22%`: `342 RO + 456 Mut`) on `C5`. See Section 4 below for the Sec. 1 cross-reference ledger check. |
| 3 | **Statistical Interpretation** | **`PASS`** | `K = 105` independent `task_id` clusters vs `18,900` paired episodes kept strictly distinct across Abstract + Secs. 1–8; identical `97.14%` clean recovery / `82.86%` `pass^6` across `C6_*` reported strictly as *"unchanged outcomes (0 discordant task clusters)"*; non-significance vs `C1` (Holm `p = 0.3078–0.3168`) explicitly NOT interpreted as equivalence (no TOST performed); canonical `default_rng(2026)` locked for 3-step ladder vs `20261221` note; `results_table.md`'s `p_holm_*_vs_C6` referencing `C6_v22_crn` disclosed. |
| 4 | **Code-to-Equation Fidelity** | **`PASS`** | Verified against live `04_code/src/`: 5-stage `SafetyInterceptor`, `18` read-only Stage 4 invariants, `11 + 3 = 14` tools, `AbortGracefully` enum (not `AbortAndEscalate`), `effective_thresh = max(q_hat, alpha)`, `unit_mode = "unique_task_id_max_score"`, `extract_error_signature` described strictly as a *"deterministic observable error-signature parser"*, and hardware separation strictly enforced (Profile A CPU `0.000 MB` / historical Colab `447.312 MB` vs untouched physical T4 Profile B `2,810.0 MB` delta, `1,979.8 ms` warm mean). |
| 5 | **Primary-Source Citation Verification** | **`PASS (52/52 VERIFIED)`** | All **`52`** unique entries in `references.bib` were independently verified against official primary sources (CrossRef REST API, arXiv Atom API, PMLR proceedings, official docs) and mapped in `CITATION_LEDGER.csv`. `[CITES] total=52, bib_keys=52, undefined=[], uncited_bib=[], pending_markers_in_bib=0, missing_from_ledger=[]`. Remaining `[VERIFY_REF]` markers in `sections/00–07*.tex`: **`0`**. Zero citations in `00_abstract_keywords.tex` (250 words) or `07_conclusion.tex`. (`gupta2024cascades` verified via arXiv:2404.10136, omitted solely to hold the 52-entry target band.) |
| 6 | **Human Author Sign-Off** | **`READY_FOR_AUTHOR_ARCHIVE_UPLOAD`** | Finalized title, sole author frontmatter (`Muhammad Bilal Khan`, Independent Researcher, Pakistan, `raeesbil5@gmail.com`), tailored System 1 declarations with **`Gemini` confirmed** (`0` `[AUTHOR_CONFIRM]` tags in `.tex` or compiled PDFs), and blinded companion `declarations_blinded.tex`. **Single remaining manual action:** replace temporary `SYSTEM_1__RESEARCH` Drive link (`% TODO` in `declarations.tex:11` and `title_page_<CODE>.tex`) with permanent public GitHub repository URL and Zenodo DOI after archival upload, and confirm portal settings before clicking Submit. |

---

## 2. Automated Verification Outputs (Verbatim)

### 2.1 Abstract Word Count & Keywords
- `raw_ws_words = 250`, `plain_ws_words = 250` (Elsevier `230–250` word cap: **PASS**)
- `stripped_tokens = 306`, `keywords = 6` (`\sep`-delimited)

### 2.2 `verify_latex_sync.py --min-jaccard 0.85` (All 8 Pairs)

| Pair | Exit Code | Stripped `.tex` | Stripped `.txt` | Token Jaccard | Seq. Ratio | Status |
|:---|---:|---:|---:|---:|---:|:---:|
| `00_abstract_keywords` | `0` | `325` | `350` | `0.9551` | `0.9541` | PASS (untouched, `250` words) |
| `01_introduction` | `0` | `1339` | `1350` | `0.9905` | `0.9929` | PASS (`1,250–1,450`) |
| `02_related_work` | `0` | `1604` | `1857` | `0.9651` | `0.9263` | PASS (`1,600–1,900` excl. `table*`) |
| `03_methodology` | `0` | `2435` | `2846` | `0.9326` | `0.9063` | PASS (`\ref{app:notation}` layout fix) |
| `04_experimental_setup` | `0` | `1381` | `1414` | `0.9724` | `0.9832` | PASS |
| `05_results_analysis` | `0` | `2333` | `2408` | `0.9696` | `0.9825` | PASS |
| `06_discussion_limitations` | `0` | `2215` | `2215` | `0.9949` | `0.9955` | PASS |
| `07_conclusion` | `0` | `663` | `665` | `0.9949` | `0.9985` | PASS (`550–700`, `0` cites) |

### 2.3 Frozen `audit_manuscript_numbers.py` Raw Output
*(Unmodified script executed read-only prior to final TeX Live 2026 build. **Note — superseded lines:** `[BBL] not yet compiled` and `[FLAGS] [AUTHOR_CONFIRM]=1` in the frozen script output below are superseded by the settled Phase 2 / Unified Blueprint build in Sections 2.4–2.5: `52` compiled bibitems, `0` inline/PDF `[AUTHOR_CONFIRM]` tags, and `0` hits against legacy v1 strings in static `BANNED_PATTERNS`.)*

```text
========================================================================
SYSTEM 1 MANUSCRIPT AUTOMATED AUDIT
========================================================================

[LABELS] total=68, duplicates={}
[REFS]   total=37, undefined=[]
[CITES]  total=52, bib_keys=52, undefined=[], pending_markers_in_bib=0
[BBL]    not yet compiled
[LEDGER] cited_keys_missing_from_ledger=[]
[HW-SEP] files_flagged=0
[FLAGS]  [VERIFY_REF]=0, [AUTHOR_CONFIRM]=1
[BANNED] total_hits=0
```

### 2.4 Global v2.3 Hygiene, Wording-Lock & Path Audit
- **Readiness:** `31/31` master/table/figure/ledger files present (`missing = []`)
- **Labels / Refs / Cites:** `68` unique labels (`0` duplicates), `99` `\ref`/`\eqref` (`0` undefined — resolved `app:notation`, `tab:app_raw_results`, `tab:app_raw_topology`, `tab:app_raw_ablation` in `notation.tex`; P8 snapshot had `37` refs prior to Appendix A panel/R-13 updates), **`52` unique `\cite{}` keys**, **`52` `bib_entries`**, `0` undefined, `0` uncited, `0` `bib_pending`.
- **Escaped placeholder counts in `.tex`:** **`0` inline `[VERIFY\_REF: ...]`**, **`0` bare `[VERIFY\_REF]` tags**, **`0` inline `[AUTHOR\_CONFIRM]` markers** (`Gemini` confirmed in `declarations.tex` and `declarations_blinded.tex`), plus `1` `% TODO` comment (`declarations.tex:11` replace temporary `SYSTEM_1__RESEARCH` Google Drive link with permanent GitHub/Zenodo DOI after upload). Title and neutral journal frontmatter finalized in `main.tex`.
- **Per-section unique cited keys:** Sec. 0 `0` | Sec. 1 `8` (all shared with Sec. 2) | Sec. 2 `26` | Sec. 3 `12` | Sec. 4 `10` | Sec. 5 `0` | Sec. 6/7 `6` | Sec. 8 `0`.
- **Per-area verified entries (`52` total):** Area 1 `7` | Area 2 `7` | Area 3 `7` | Area 4 `8` | Area 5 `5` | Area 6 `8` | Area 7 `10`.
- **`check_latex_bugs.py`:** `0` macro double-subscripts, `0` bare text-mode `<`/`>` across all `.tex` files under `01_Manuscript/Master/`.
- **Hygiene:** `literal_dollar = []`, `path_leaks = []`, `legacy_refs = []` (`fig_aux_pareto_frontier` and `table1_main_results` absent). Raw underscore hits appeared strictly inside LaTeX math definitions (`macros.tex`, `03_methodology.tex` equations) and `\includegraphics` filenames (`05_results_analysis.tex`); `0` unescaped underscores in prose or tables.
- **Wording locks across `00–07` (`8/8` `True`):** `deterministic observable error-signature parser`, `not a validated nlp classifier`, `primary evaluated provisional research candidate`, `unchanged outcomes (0 discordant task clusters)`, `primary operational latency metric`, `20 marginal taxonomy-by-action pools`, `79.5, 88.5, and 77.8 percent`, `940/945`.

### 2.5 TeX Compilation Status (`D-12` RESOLVED — `PASS`)
- **Toolchain located (portable TinyTeX, TeX Live 2026):**
  - `pdflatex.exe`: `C:\Users\Admin\AppData\Roaming\TinyTeX\bin\windows\pdflatex.exe` — `pdfTeX 3.141592653-2.6-1.40.29 (TeX Live 2026)`
  - `bibtex.exe`: `C:\Users\Admin\AppData\Roaming\TinyTeX\bin\windows\bibtex.exe` — `BibTeX 0.99e (TeX Live 2026)`
- **Isolated settled build (`01_Manuscript/Master_Build/`, keeping `01_Manuscript/Master/` spotless with `0` build artifacts):**
  - Artifacts saved: `01_Manuscript/Master_Build/{main.pdf, build_summary.json, main.log}`
  - Sequence & exit codes: `pdflatex -> bibtex -> pdflatex -> pdflatex` = **`[0, 0, 0, 0]`**
  - Output: **`34` pages (`A4`, `P(28)L(6)`)**, **`357,320` bytes**, **SHA-256: `45a2bf1d5e68f3b5f373e2ceaedd2fff5ccadcc1117da65002dd4cf4a495939f`**
  - Diagnostics: `fatal_latex_errors=0`, `bibtex_errors=0`, `bibtex_warnings=0`, `bbl_bibitem_count=52`, `bbl_placeholder_leaks=0`, `undefined_citations=0`, `undefined_references=0`, `multiply_defined_labels=0`, `missing_characters=0`, **`pk_bitmap_fonts=0`** (scalable Type 1 `Inconsolata-zi4r.pfb` & `Inconsolata-zi4b.pfb`), **`duplicate_pdf_destinations=0`** (`.log` + `/Names` tree), **`hyperref_warnings=0`**, **`caption_warnings=0`**, **`cross_project_or_zenodo_leaks=0`**, **`author_confirm_leaks=0`**, `overfull_hbox_total=0` (`0.0 pt`), **`overfull_hbox_gt_5pt=0`**, **`overfull_hbox_gt_10pt=0`**, `overfull_vbox_gt_5pt=0`, **`rerun_needed=false`**, `warnings=[]`.
  - *Unified Blueprint parity:* `49/49` shared neutral Master preamble tokens (`a4paper` + `\geometry{a4paper,left=18mm,right=18mm,top=20mm,bottom=22mm,footskip=12mm}`, `\linespread{1.08}`, `\usepackage[scaled=0.90]{inconsolata}`, `\emergencystretch=3.0em`, `0` `\sloppy`, `pdflscape`, `[section]{placeins}`, unified float fractions, `blue!60!black` hyperlinks, `>= 8.07 bp` serif / `>= 7.53 bp` mono, no `\resizebox`); continuous landscape Appendix A.2–A.4 incl. `table2_ablation_and_topology_panels.tex`; layout-only `\raggedright\arraybackslash` (`02_related_work.tex`) and `\allowbreak` (`03_methodology.tex`, `04_experimental_setup.tex`, `declarations*.tex`) verified `0` word/number/equation changes.
  - *Benign font-shape note:* `inconsolata` substitutes upright `T1/zi4/m/n` when `\texttt{...}` appears inside italic `proposition`/`remark` blocks (`T1/zi4/m/it` undefined info in `.log`), with `0` `.pk` bitmap fonts embedded.
- **Phase 1 final polish applied (zero empirical numbers, claims, or wording locks altered):**
  1. `01_Manuscript/Master/main.tex`: finalized `\title{Safety-Constrained, Cost-Aware Recovery for Tool-Using Language Model Agents}`, neutral `\journal{Master Manuscript (Journal-Neutral elsarticle Format)}`, `\usepackage[T1]{fontenc}`, `\usepackage[scaled=0.90]{inconsolata}`, `\def\UrlBreaks{\do\/\do-\do.}`, and `\pdfstringdefDisableCommands{\def\corref#1{}\def\cnotenum#1{}}`.
  2. `01_Manuscript/Master/declarations.tex` (+ `declarations_blinded.tex`): tailored System 1 Data and Code Availability with verified temporary `SYSTEM_1__RESEARCH` Drive link (`% TODO` for GitHub/Zenodo migration), sole-author wording, and **`Gemini` confirmed** (`0` inline `[AUTHOR_CONFIRM]` tags).
  3. `01_Manuscript/Master/notation.tex`: added `\renewcommand{\theHtable}{\Alph{section}.\arabic{table}}` right after `\setcounter{table}{0}` (zero duplicate PDF destination warnings).
  4. `01_Manuscript/Master/references.bib` + `CITATION_LEDGER.csv`: braced `23` titles (proper nouns/acronyms) and `4` author accents (`dean2013tail`, `lakens2017equivalence`, `nedic2009subgradient`, `willard2023outlines`); `0` lowercased acronym/proper-noun hits in `main.bbl`, `0` non-ASCII, `0` unbraced accents, `27` ledger rows synced.
- **Visual PNG inspection (pages `1, 24, 25–28, 29–33`):** Page 1 finalized title/sole-author superscript/abstract (`0.8949 < 0.90`) crisp in Inconsolata; p. 24 Declarations with cleanly wrapped `SYSTEM_1__RESEARCH` Drive URL; pp. 25–28 unbroken References `[1]–[52]` with proper acronym/noun casing and accents; pp. 29–33 clean `Table A.1`–`A.4` (landscape `A.2` & `A.4`, portrait `A.3`). *Pre-existing non-blocking note:* frozen `fig1_pareto_3regime.pdf` retains tight label overlap near `97.14%` inside the exported vector PDF.

### 2.6 Immutable Artifact Integrity (SHA-256)
- `v2_3_manifest_sha256.json` (non-`RUN_STATE` entries): **`46/46` OK, `0` FAIL**
- `phase2_pre_immut.json` (immutable local archives/configs/Profile B): **`17/17` OK, `0` FAIL**

---

## 3. Section 1 (`01_introduction.tex`) Numerical Cross-Reference Ledger Check
*(Recorded here so frozen `NUMERICAL_SOURCE_OF_TRUTH.md` remains unmodified.)*

| Sec. 1 Claim / Value | Frozen v2.3 Ledger Source | Check |
|:---|:---|:---:|
| `14` tools (`11` SQLite across 4 domains + `3` `bfcl_v4` CoW) | `NUMERICAL_SOURCE_OF_TRUTH.md` §1 (`N_TOOLS_TOTAL`) | PASS |
| `C1`: `96.35%` clean / `82.86%` `pass^6`, `0/1,890` SC, `USD 12.837/1k`, `2,185.5–2,185.6 ms` P99 | §2 (`300/500/2000`, `C1`) | PASS |
| `C3`: `95.08%` / `76.19%`, `0/1,890` SC, `USD 21.319/1k`, `3,042.9 ms` P99 | §2 (`300/500/2000`, `C3`) | PASS |
| `C2`: `29.68%` / `0.00%`, `0/1,890` SC, `USD 0.000/1k`, `0.6–1.2 ms` P99 | §2 (`300/500/2000`, `C2`) | PASS |
| `C4`: `34.44%` / `0.00%`, `0/1,890` SC, `USD 1.398/1k` (`USD 0.048–0.049/1k` local), `1,130.3–1,130.4 ms` P99 | §2 (`300/500/2000`, `C4`) | PASS |
| `C5`: `48.73–63.33%` / `4.76–26.67%`, `798/1,890` (`42.22%`: `342 RO, 456 Mut`), `2,000 ms` `1,509.7 ms` P99 / `0.16%` breach | §2 (`300/500/2000`, `C5`) | PASS |
| `C6_v23_learned`: `97.14%` / `82.86%` (`0` discordant), `0/1,890` SC, vs `C1` `+0.79 pp` (`p=0.3078–0.3168`) / `0.00 pp` (`p=1.0000`), vs `C5` `+33.81–+48.41 pp` / `+56.19–+78.10 pp` (`p=0.0004`) | §2, §5 (D.3) | PASS |
| Cost: `USD 7.343/7.109/7.099` vs `C1` (`-42.80–44.70%`), vs `C3` (`-65.56–66.70%`), vs `C7*` (`+USD 0.017/1k` at `500 ms`, `-USD 0.003/1k` at `2,000 ms`) | §2, §5 (D.3) | PASS |
| Ladder: `117 -> 0` two-esc. cascades (`-335.6 ms` P99 at `500/2,000 ms`), `C6_v23_gated` `777 -> 565` esc. (`+USD 0.027–0.047/1k` n.s.) | §2, §4 | PASS |
| Boundaries: `2,000 ms` all-ep P99 `2,223.4 ms` (`6.67%` breach; warm `2,191.6 ms`, `+9.32 ms` vs `C7*` at `2,000 ms`, `+9.32–9.35 ms` across 3 SLOs), `C7*` `2,182.2 ms` (`4.60%` breach), `0.8949 < 0.90`, `3` `read_only` strata (`79.5, 88.5, 77.8%`), `940/945`, Profile B `2,810.0 MB` / `1,979.8 ms` | §2, §3, §6, §7 | PASS |

---

## 4. Phase 2 Journal-Wrapper & Submission-Package Readiness
`01_Manuscript/Master/` serves as the single authoritative source for all 5 journal wrappers under `01_manuscript/journal_wrappers/` (`main_ESWA.tex`, `main_KBS.tex`, `main_FGCS.tex`, `main_INS.tex`, `main_EAAI.tex`) and submission packages under `02_submission_packages/{01_ESWA, 02_KBS, 03_FGCS, 04_INS, 05_EAAI}/` (see `02_submission_packages/SUBMISSION_MATRIX.md`). Master build `01_Manuscript/Master_Build/main.pdf` (`34` pp., `357,320 B`, SHA-256 `45a2bf1d5e68f3b5f373e2ceaedd2fff5ccadcc1117da65002dd4cf4a495939f`) and all 5 journal PDFs (`ESWA` `34` pp. blinded/APA, `358,890 B`, `a4f0fb29...`; `KBS` `34` pp., `357,426 B`, `701ae9f0...`; `FGCS` `34` pp., `356,938 B`, `21c3aa6b...`; `INS` `34` pp. `<=200`w abstract, `356,763 B`, `7175a278...`; `EAAI` `34` pp. `0` undef. acronyms, `357,141 B`, `31df5955...`) + 5 single-page `elsarticle` `title_page_<CODE>.pdf` compiled with `0` errors, `0` BibTeX warnings, `0` `.pk` bitmap fonts, `0` duplicate PDF destinations, `0` hyperref/caption warnings, `0.00 pt` overfull hboxes, and `0` `[AUTHOR_CONFIRM]` / cross-project / `zenodo.0000000` leaks. Unified Neutral Master Blueprint (`49/49` shared Master preamble tokens, `a4paper` + `\geometry`, `\linespread{1.08}`, `\emergencystretch=3.0em`, `>= 8.07 bp` serif / `>= 7.53 bp` mono, no `\resizebox`), dark-blue clickable hyperlinks (`blue!60!black`), and continuous landscape Appendix A.2–A.4 (`table1_results_panels.tex` A–C, `table2_ablation_and_topology_panels.tex` A–B, `table4_v23_primary_ablation_panels.tex` A–B; canonical raw exports untouched). Immutability verified: `46/46` `v2_3_manifest_sha256.json`, `17/17` `phase2_pre_immut.json`.

---

## 5. Changelog — 2026-12-25 (Unified Disclosure-Only Update Under Submission Freeze)

- **Canonical GenAI Disclosure Applied:** Updated `declarations.tex`, `declarations_blinded.tex`, all 5 `title_page_*.tex`, all 5 `cover_letter_*.md`, all 5 `SUBMISSION_CHECKLIST_*.md`, and `SUBMISSION_MATRIX.md` to the unified canonical statement naming `Google Antigravity, developed by Google and incorporating Gemini models`. Prior audit records above are preserved intact.
- **Fresh Master PDF (`01_Manuscript/Master_Build/main.pdf`):** `36` pages, **`361,224` bytes**, SHA-256 `a20e7c5ee2f50c80f73773ed7354486d2498d11c86e729ea67acfd7f57f92356` (`0` fatal/BibTeX errors/warnings, `52` bibitems, `0` `.pk` fonts, `0` dup destinations, `0` hyperref warnings, `0` overfull hboxes `> 5 pt`, `rerun_needed=false`).
- **Submission Freeze & Code Debugging (Safeguard #2):** Read-only check confirmed pre-freeze software development records mention Antigravity / corrective code passes (`Secret/GEMINI.md`, `Secret/manuscript_prompts/RUN_STATE.md`, `03_Governance_Audit/VERIFICATION_REPORT.md`, `v2_2_vs_v2_3_AUDIT.md`); code debugging is excluded from the manuscript-preparation declaration and zero edits were made to `03_methodology.tex`, `sections/00–07`, `references.bib`, `macros.tex`, `notation.tex`, `tables/`, `figures/`, `highlights_*.txt`, `04_Code/`, or `05_Experiments_And_Data/`.
- **Blinding & Release Archive:** `01_ESWA/main_ESWA.pdf` double-blind check passed (`text_hits=[]`, `raw_hits=[]`); `06_Releases/System1_Public_Release_v2.3.zip` rebuilt and verified.

## 6. Changelog — 2026-12-25 (Release-ZIP Blocker & Code-Hygiene Fix Pass)

- **Blocker Fixes & Hygiene:**
  - **F-1 (`04_Code/notebooks/05_statistical_audit_and_reporting.ipynb`):** Removed stray ad-hoc `cell[6]` (`LaSPsnFSuA2u`) containing cross-paper Google Drive stdout for an unrelated project archive. Prior SHA-256: `83de027d98b10a75a28553578be9f3cd7740a0dd61ac373be2bcb790bb812894` (`220100` B) -> New SHA-256: `3fbe696ab07cc49b991e86d219bd83e29dc03ca0c014ae2e580c667a05ea95ae` (`184291` B).
  - **F-3 (`04_Code/tests/test_v2_3_observable_signatures_and_crn.py`):** Updated `split_manifest.json` paths (`x2`) to Title Case `05_Experiments_And_Data/` for Linux/macOS portability, and wrapped only the trailing optional v2.2 archived-snapshot checksum check (`Secret/archive/...` fallback) with `pytest.skip` when absent in public releases. Prior SHA-256: `a5c9c3fea00bfb2e4f97ea2a2979a14e10389ac1c8c2bae677a5109a0e8648f8` (`31074` B) -> New SHA-256: `f6c022b1acc9f464e1e3be057c49991697629dcce26a1fa76282a543ca1105cf` (`32029` B).
  - **Comment Alignment (`04_Code/notebooks/02_slm_profiling_and_interceptor.ipynb`):** Updated `cell[3]:L1` comment to `(Qwen3-4B, zero fine-tuning)` (not in `v2_3_manifest_sha256.json`).
  - **Hygiene:** Added `.env`, `.env.*`, `.ipynb_checkpoints/` to `.gitignore`; removed stray local `.pytest_cache/`, `__pycache__/`, and `Master_Build/{main.blg,main.out,main.spl}`; rebuilt `06_Releases/System1_Public_Release_v2.3.zip` without stray cache files.
- **Manifest & Freeze:** Updated strictly the 2 hashed entries above in `v2_3_manifest_sha256.json` (`46/46` non-`RUN_STATE` verified). Zero edits to any compiled PDF, manuscript `.tex`, `references.bib`, `declarations*.tex`, `title_page_*.tex`, `cover_letter_*.md`, `highlights_*.txt`, `tables/`, `figures/`, or `05_Experiments_And_Data/`.

## 7. Changelog — 2026-12-25 (Post-Audit Packaging & Consistency Cycle: R-05, R-13, R-16)

- **R-05 (`01_Manuscript/Master/notation.tex`):** Corrected two stale Table A.1 provenance paths (`\Lqueue, \Lnet` and `\Linf, \Llocal`) from `04_code/src/runtime/interceptor.py` to live `04_code/src/recovery/interceptor.py` (`37,306` B). Confirmed crisp single-line wrapping at `7.532 bp` monospace on p. 28.
- **R-13 (`01_Manuscript/Master/sections/05_results_analysis.tex`):** Replaced stale `"reserved for supplementary appendix inclusion"` clauses in Tables 3, 5, and 6 captions with live `\ref{app:notation}` cross-references resolving cleanly (without doubled prefix) to `Appendix A (Table A.2)` (p. 14), `Appendix A (Table A.4)` (p. 16), and `Appendix A (Table A.3)` (p. 16).
- **R-16 (metadata & cross-project wording cleanup):** Replaced stale 2026-12-23 layout specs (`30/30` tokens, `\emergencystretch=1.5em`, `native-\scriptsize`, missing `Table A.3`, `37 refs`) with current 2026-12-25 specs (`49/49` shared Master preamble tokens, `a4paper` + `\geometry`, `\linespread{1.08}`, `\emergencystretch=3.0em`, `>= 8.07 bp` serif / `>= 7.53 bp` mono, continuous landscape Appendix A.2–A.4, `99` `\ref`/`\eqref`), and generalized cross-project naming in Section 6 (F-1) to `an unrelated project archive`. Section 5 historical notes preserved intact.
- **Recompiled System 1 PDFs (TinyTeX 2026; `0` errors/warnings/`.pk`/dup-dest/hyperref/caption/`0.00 pt` overfull; `A4 P(28)L(6)`; `ESWA` double-blind `0` author leaks; Inconsolata font copyright template comment noted):**
  - `01_Manuscript/Master_Build/main.pdf`: `34` pp., `356,701` B, SHA-256 `044fd2e84c3265d5273f2a0618fe87a81d4f0f088d70dae7e86528f8caf895ec`
  - `02_Submission_Packages/01_ESWA/main_ESWA.pdf`: `34` pp., `358,215` B, SHA-256 `a87c30ec86df89506daa5a4a1351fa253c9436fc3a1826b968bcc1478477c023`
  - `02_Submission_Packages/02_KBS/main_KBS.pdf`: `34` pp., `356,799` B, SHA-256 `9a8ea6496b63aa0d9a0d4c98ea9eda98b2f49e8c8b5c19a0bcb5b79f241328ad`
  - `02_Submission_Packages/03_FGCS/main_FGCS.pdf`: `34` pp., `356,291` B, SHA-256 `c35e591fea1e1aadf227d016569b6304b9bbee3aeacc49fe6abbea7414d4b52e`
  - `02_Submission_Packages/04_INS/main_INS.pdf`: `34` pp., `356,103` B, SHA-256 `91de463c8d3b6366b7631c537ce53eeba35fbe5112acccffb658f54fdcc2c58c`
  - `02_Submission_Packages/05_EAAI/main_EAAI.pdf`: `34` pp., `356,511` B, SHA-256 `de5d5a3511ef9d907076993b09d8b858f293e1beea7eb0b3286ce9cdce7b80b6`
- **Public release ZIP & immutability:** Rebuilt `06_Releases/System1_Public_Release_v2.3.zip` with `0` cross-project mentions; `v2_3_manifest_sha256.json` stays `46/46` non-`RUN_STATE` verified. All 5 `title_page_*.pdf` untouched.

## 8. Changelog — 2026-12-25 (Final Closure Pass: R-06 Methods Disclosure & Cover-Letter Dates)

- **R-06 (`01_Manuscript/Master/sections/04_experimental_setup.tex`):** Appended the concise, neutral, blinded-safe 1-sentence Methods-level AI coding/debugging disclosure at the end of Section 4.4 (p. 13), noting exact pre-freeze model version was not separately logged. Kept strictly distinct from the canonical 2-sentence manuscript-preparation declaration in `declarations*.tex` / `title_page_*.tex` / `cover_letter_*.md`. Confirmed `04_experimental_setup.tex` is NOT hashed inside `v2_3_manifest_sha256.json` (`46/46` non-`RUN_STATE` untouched).
- **Housekeeping:** Added `**Date:** December 25, 2026` at the top of all 5 `cover_letter_*.md` files.
- **Recompiled System 1 PDFs (TinyTeX 2026; `35` pp. `A4 P(29)L(6)`; `0` errors/warnings/`.pk`/dup-dest/hyperref/caption/`0.00 pt` overfull; `ESWA` double-blind `0` leaks):**
  - `01_Manuscript/Master_Build/main.pdf`: `35` pp., `357,561` B, SHA-256 `cf86bc7b988d7243b7f236bf6b9f1cc83745738f8f6fb92a586be7797b785f8a`
  - `02_Submission_Packages/01_ESWA/main_ESWA.pdf`: `35` pp., `359,231` B, SHA-256 `20cdaa047f5b1f47b54517ed2abcb53bf693f6f552f2ae4798798bcb1e58af93`
  - `02_Submission_Packages/02_KBS/main_KBS.pdf`: `35` pp., `357,670` B, SHA-256 `172cdea8db971e658cbbbb5b4f8a65083a12a739c9f7eb2ad9a972c508b11d4c`
  - `02_Submission_Packages/03_FGCS/main_FGCS.pdf`: `35` pp., `357,187` B, SHA-256 `13ae07b8ec3f185946aada6b7094ae70641be60f1c73cb04cd289acaa292e9ab`
  - `02_Submission_Packages/04_INS/main_INS.pdf`: `35` pp., `357,008` B, SHA-256 `25e4c6ebbadfb33fa7ea7a6989726972beb2449abfc574abfb54d5ff52dbe360`
  - `02_Submission_Packages/05_EAAI/main_EAAI.pdf`: `35` pp., `357,381` B, SHA-256 `f7af2b59ffbe7ba1d55b16b13ebea19651b065feb3881c132a1f8274403beb3b`
- **Public release ZIP:** Rebuilt `06_Releases/System1_Public_Release_v2.3.zip` (`0` cross-project mentions; all 5 `title_page_*.pdf` untouched).

## 9. Changelog — 2026-12-25 (Final 6-Item Non-Scientific Polish Pass)

- **Table A.1 layout (`01_Manuscript/Master/notation.tex`):** Set `\begin{table*}[!htbp]`, `\renewcommand{\arraystretch}{1.04}`, and `\setlength{\tabcolsep}{3.0pt}` inside `tab:app_notation` only (keeping `8.1 pt` serif / `8.4 pt` local `\texttt` unchanged). Table A.1 now sits directly beneath the Appendix A intro paragraph on p. 28, restoring all 6 System 1 PDFs from `35` pp. back to **`34` pp. (`A4`, `P(28)L(6)`)**.
- **Table 7 Row 1 label (`01_Manuscript/Master/sections/05_results_analysis.tex`):** Clarified `20/20 (100.0%) [85.2, 100.0]` -> `20/20 (100.0%) min LB 85.2% (23/23)` while keeping Row 2 (`23/23 (100.0%) [85.2, 100.0]`) untouched.
- **Recompiled System 1 PDFs (`34` pp. `A4 P(28)L(6)`; `0` errors/warnings/`.pk`/dup-dest/hyperref/caption/`0.00 pt` overfull; `ESWA` double-blind `0` leaks; rotated landscape page numbers `30`/`32` verified visually with zero print artifacts):**
  - `01_Manuscript/Master_Build/main.pdf`: `34` pp., `357,320` B, SHA-256 `45a2bf1d5e68f3b5f373e2ceaedd2fff5ccadcc1117da65002dd4cf4a495939f`
  - `02_Submission_Packages/01_ESWA/main_ESWA.pdf`: `34` pp., `358,890` B, SHA-256 `a4f0fb2989524904de7ee762aae7e9d10ddfc0c3044ee4f83990abc0afccad14`
  - `02_Submission_Packages/02_KBS/main_KBS.pdf`: `34` pp., `357,426` B, SHA-256 `701ae9f057275477deb95256f3bd4a97a4c7d3ad6aec92f9dc2c96e908e97703`
  - `02_Submission_Packages/03_FGCS/main_FGCS.pdf`: `34` pp., `356,938` B, SHA-256 `21c3aa6b5da2b200beb1eca3fdca7b080dd90da2bca55e5ab1cdc1bc140b6b66`
  - `02_Submission_Packages/04_INS/main_INS.pdf`: `34` pp., `356,763` B, SHA-256 `7175a278b785373144530efeaa108d6772b7437c6290d4219323034d4fc7e9af`
  - `02_Submission_Packages/05_EAAI/main_EAAI.pdf`: `34` pp., `357,141` B, SHA-256 `31df5955372ebdc096844f01ca0468c7e18149426543ba5581d5d45d9854b339`
- **Public release ZIP & immutability:** Rebuilt `06_Releases/System1_Public_Release_v2.3.zip` (`139/139` parity, `0` cross-project mentions); `v2_3_manifest_sha256.json` remains `46/46` non-`RUN_STATE` verified. All 5 `title_page_*.pdf` untouched.
