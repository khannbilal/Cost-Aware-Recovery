# System 1: Cost-Aware Runtime Recovery (`cost-aware-recovery`)

Adaptive, cost-aware runtime recovery governor for tool-using LLM agents operating under explicit reliability ($\tau$), tail-latency ($L_{\text{P99}} \le \text{SLO}$), and multi-dimensional bounded termination ($n_t \le B$) constraints.

---

## Architecture Overview

Rather than treating tool-use failure recovery as a homogeneous frontier-model retry loop, System 1 decouples **statistical cost-aware routing** from **deterministic safety enforcement**:

1. **Contextual Action-Selection Policy (`src/governor/primal_dual.py`)**: Estimates action-specific recovery success probabilities $\hat{p}(a \mid x_t)$ and upper tail latency quantiles $\hat{q}_{0.99}(L_{\text{e2e}} \mid x_t, a)$ over the discrete heterogeneous action set:

```math
\mathcal{A} = \{\texttt{DeterministicASTFix},\; \texttt{LocalSLMPatch},\; \texttt{StateRollback},\; \texttt{FrontierReprompt},\; \texttt{AbortGracefully}\}
```

2. **Composite Cost Model (`src/governor/cost_model.py`)**: Evaluates expected operational cost per candidate action:

```math
C(x_t, a) = c_{\text{tok}}(x_t, a) + c_{\text{compute}}(x_t, a) + \eta \cdot \mathbb{E}[L_{\text{e2e}}(x_t, a)]
```

3. **Stratified Split-Conformal Risk Filter (`src/governor/conformal.py`)**: Partitions calibration trajectories into strata $g \in \mathcal{G}$ indexed by (`error_taxonomy`, `tool_mutability`) with sample size $n_g$. With nonconformity score $s_i(a) = 1 - \hat{p}(a \mid x_i)$ if $y_i = 1$ else $1$, computes the finite-sample quantile:

```math
\hat{q}_{1-\alpha}^{(g)}(a) = \text{Quantile}\!\left(\{s_i(a)\}_{i \in I_g} \cup \{1\},\; \frac{\lceil (n_g + 1)(1 - \alpha) \rceil}{n_g + 1}\right)
```

   At runtime, candidate action $a$ is pruned from $\mathcal{A}_{\text{elig}}(x_t)$ whenever $1 - \hat{p}(a \mid x_t) > \hat{q}_{1-\alpha}^{(g)}(a)$, giving bounded risk $\hat{R}_{1-\alpha}(x_t, a) = \min(1, 1 - \hat{p}(a \mid x_t) + \hat{q}_{1-\alpha}^{(g)}(a))$. *Validity scope: finite-sample stratum-marginal risk control under within-stratum exchangeability.*

4. **Primal-Dual Constrained Selector (`src/governor/primal_dual.py`)**: Selects $a_t^* = \arg\min_{a \in \mathcal{A}_{\text{elig}}(x_t)} J(x_t, a)$ using projected subgradient dual multipliers $(\mu_{\text{rel}}^*, \mu_{\text{lat}}^*) \ge 0$.

5. **Independent 5-Stage Safety Interceptor & Vector Budget Gate (`src/recovery/interceptor.py`, `src/runtime/graph.py`)**: Non-overridable gate enforcing $n_t = (n_{\text{retries}}, n_{\text{tools}}, n_{\text{tokens}}, t_{\text{elapsed}}) \le B$, strict Pydantic V2 schemas, read-only Stage 4 semantic invariants, and mutability-aware transactional rollback (`SAVEPOINT` / `ROLLBACK TO` for SQLite; copy-on-write cloning for BFCL v4) with SHA-256 verification $H(s_t^{(1)}) = \dots = H(s_t^{(k)}) = H(s_t^{(0)})$.

6. **Exhaustive 4-Component Latency Telemetry (`src/telemetry/logger.py`)**: Measures wall-clock duration via `CLOCK_MONOTONIC_RAW` enforcing:

```math
L_{\text{e2e}} = L_{\text{queue}} + L_{\text{net}} + L_{\text{inf}} + L_{\text{local\_exec}}, \qquad |L_{\text{e2e}} - (L_{\text{queue}} + L_{\text{net}} + L_{\text{inf}} + L_{\text{local\_exec}})| < 0.1\text{ ms}
```

   with explicit `is_cold_start` lifecycle tagging (`all_traffic` and `warm_only` P50/P95/P99 reporting) and `pynvml` GPU VRAM tracking.

---

## Standardized Top-Level Layout (`System1_Research/`)

- `01_Manuscript/` — Authoritative LaTeX source (`Master/`), five journal wrappers (`Journal_Wrappers/`), and neutral compiled PDF (`Master_Build/`).
- `02_Submission_Packages/` — Ready-to-submit journal packages (`01_ESWA/` through `05_EAAI/`), `Graphical_Abstract/`, and `SUBMISSION_MATRIX.md`.
- `03_Governance_Audit/` — Active v2.3 audits, manifests (`v2_3_manifest_sha256.json`), `PATH_RENAME_MAP.json`, citation ledger, and gate reports.
- `04_Code/` — Runtime, safety interceptor, governor source code, configs, tests, and execution notebooks (`cost-aware-recovery/` layout below).
- `05_Experiments_And_Data/` — Frozen v2.3 datasets, tables, figures, calibration logs, and supplementary Option B archive.
- `06_Releases/` — Clean public release bundle (`System1_Public_Release_v2.3.zip`).
- `Secret/` — Private historical snapshots, internal prompts, and review drafts (excluded from public releases).

## Repository Layout (`04_Code/`)

```text
04_Code/
├── pyproject.toml
├── configs/
│   ├── budget_and_slos.yaml      # Vector budget B=(4,12,16000,30000.0), 3 SLOs (300/500/2000 ms), cost constants
│   ├── chaos_schedules.yaml      # Seed-indexed single-step & compound cascading fault topologies
│   └── evaluation_matrix.yaml    # Comparator/split/power/gate constants
├── src/
│   ├── telemetry/logger.py       # 4-component & 5-part latency closures (< 0.1 ms)
│   ├── runtime/{state.py, snapshot_env.py, chaos_harness.py, graph.py}
│   ├── recovery/{ast_repair.py, slm_sidecar.py, rollback.py, interceptor.py}
│   └── governor/{cost_model.py, conformal.py, primal_dual.py}
├── tests/                        # 7 test suites (48/48 passing under pytest)
│   ├── test_budget_termination.py
│   ├── test_snapshot_invariance.py
│   ├── test_latency_accounting.py
│   ├── test_semantic_interceptor.py
│   ├── test_governor_conformal.py
│   ├── test_v2_2_scoring_and_escalation.py
│   └── test_v2_3_observable_signatures_and_crn.py
└── notebooks/
    ├── 01_scaffolding_and_snapshots.ipynb
    ├── 02_slm_profiling_and_interceptor.ipynb
    ├── 03_governor_calibration.ipynb
    ├── 04_benchmark_execution.ipynb
    └── 05_statistical_audit_and_reporting.ipynb
```

---

## Frozen v2.3 Evaluation Summary & Pipeline

All five notebooks and frozen v2.3 outputs reside under `04_Code/` and `05_Experiments_And_Data/` (governance & gate records under `03_Governance_Audit/`):

- **Workload & Disjoint Split:** 200 controlled, deterministic, schema-faithful synthetic tasks modeled on `tau-bench` and `BFCL-v4` tool schemas (50 pilot / 45 calibration / 105 held-out test; zero overlap) across **14 tools** (11 SQLite transactional tools + 3 `bfcl_v4` copy-on-write registry tools) and **18 read-only Stage 4 invariants**.
- **Ten Comparators (`18,900` paired held-out episodes; `630`/cell across 300/500/2,000 ms SLOs):** `C1`–`C4` baselines, `C5` Stage-4-disabled ablation, three-step causal ladder (`C6_v22_crn`, `C6_v23_dcal_only`, provisional candidate `C6_v23_learned`, budget-bounded gating ablation `C6_v23_gated`), and non-deployable hindsight oracle `C7*`.
- **Dual Hardware Profiles (Strictly Separated):**
  - *Profile A (CPU simulation):* Executed the 18,900 episodes (`Qwen/Qwen3-4B-Q4_K_M` timing model; `host_baseline_cuda_mb = 0.000 MB`).
  - *Profile B (physical Tesla T4 telemetry):* `t4_slm_hardware_profile.json` (`Qwen/Qwen3-4B`, PyTorch 2.14, CUDA 13.0, BitsAndBytes 4-bit NF4: `2,810.0 MB` VRAM delta, `1,979.8 ms` warm mean) — preserved separately, not used to execute the benchmark.
- **Supplementary Archive:** Post-hoc trace-driven Profile B sensitivity (`option_b1_*`) and 240-case synthetic out-of-template parser stress test (`option_b2_*`) under `05_Experiments_And_Data/supplementary_option_b/`.
- **Execution Pipeline:**
  1. `01_scaffolding_and_snapshots.ipynb` — Synthetic corpus, disjoint split manifest (`split_manifest.json`), snapshot invariance & termination checks (`gate1_gate1_status.json`).
  2. `02_slm_profiling_and_interceptor.ipynb` — `SafetyInterceptor` Stage 3–4 checks, latency closure, Profile A/B metadata (`gate2_gate2_status.json`).
  3. `03_governor_calibration.ipynb` — Expanded de-mirrored calibration (`45` tasks, stratified 22/23 split, task-clustered max-score split-conformal filtering, primal-dual optimization; `gate3_gate3_status.json`).
  4. `04_benchmark_execution.ipynb` — Paired 10-comparator evaluation under shared CRN jitter (`held_out_eval.parquet`, `slm_event_latencies.parquet`; `gate4_gate4_status.json`).
  5. `05_statistical_audit_and_reporting.ipynb` — Two-stage cluster bootstrap (`K=105`), Holm-Bonferroni corrections, Stage 4 ablation, tables, and figures.

---

## Local Verification (CPU / CI)

```bash
pip install -r requirements.txt
pytest -v
```
