"""Option B.1 — Post-hoc trace-driven physical T4 (Profile B) latency sensitivity.

Strictly READ-ONLY against frozen v2.3 files. Does NOT re-execute GPU inference or
recalibrate primal-dual multipliers. Saves outputs strictly under
05_experiments_and_data/supplementary_option_b/.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(
    r"C:\Users\Admin\.gemini\antigravity\brain\86ecde77-78b6-4545-93b3-26020f51ccfd\scratch\repo_mirror\SYSTEM_1__RESEARCH"
)
OUT_DIR = REPO / "05_experiments_and_data" / "supplementary_option_b"
OUT_DIR.mkdir(parents=True, exist_ok=True)

GPU_HOURLY_RATE_USD = 0.80
USD_PER_MS = GPU_HOURLY_RATE_USD / 3_600_000.0
EVAL_KEYS = ["task_id", "seed", "comparator", "slo_ms", "topology"]
TARGET_COMPS = [
    "C1", "C2", "C4",
    "C6_v22_crn", "C6_v23_dcal_only", "C6_v23_learned", "C6_v23_gated", "C7",
]
SWEEP_MS = [58.0, 150.0, 300.0, 500.0, 800.0, 1200.0, 1600.0, 1979.8]


def main() -> None:
    df_eval = pd.read_parquet(
        REPO / "05_experiments_and_data/datasets/benchmark_results/held_out_eval.parquet"
    )
    df_slm = pd.read_parquet(
        REPO / "05_experiments_and_data/datasets/benchmark_results/slm_event_latencies.parquet"
    )
    prof_b = json.loads(
        (REPO / "05_experiments_and_data/logs/hardware_profiles/t4_slm_hardware_profile.json").read_text(encoding="utf-8")
    )
    warm_mean_b = float(prof_b["warm_mean_ms"])        # 1979.8
    cold_start_b = float(prof_b["cold_start_ms"])      # 138053.55

    # Baseline reconciliation check: sum of SLM event L_e2e_ms vs failed_local_slm_ms / total_e2e_ms
    slm_agg = (
        df_slm.groupby(EVAL_KEYS, as_index=False)
        .agg(
            n_slm_events=("L_inf_ms", "size"),
            slm_inf_sum=("L_inf_ms", "sum"),
            slm_queue_sum=("L_queue_ms", "sum"),
            slm_cold_events=("is_cold_start", "sum"),
            slm_e2e_sum=("L_e2e_ms", "sum"),
        )
    )
    merged = df_eval.merge(slm_agg, on=EVAL_KEYS, how="left")
    for col in ("n_slm_events", "slm_inf_sum", "slm_queue_sum", "slm_cold_events", "slm_e2e_sum"):
        merged[col] = merged[col].fillna(0.0)

    # Check if any episode has slm_invoked=True with n_slm_events=0 or vice versa
    mismatch_flag = int(((merged["slm_invoked"].astype(bool)) != (merged["n_slm_events"] > 0)).sum())
    # Check local_compute_cost_usd implied rate on SLM-invoked episodes
    pos_cost = merged[merged["n_slm_events"] > 0].copy()
    implied_cost_from_inf = pos_cost["slm_inf_sum"] * USD_PER_MS
    implied_cost_from_e2e = pos_cost["slm_e2e_sum"] * USD_PER_MS
    diff_inf = float(np.max(np.abs(pos_cost["local_compute_cost_usd"] - implied_cost_from_inf)))
    diff_e2e = float(np.max(np.abs(pos_cost["local_compute_cost_usd"] - implied_cost_from_e2e)))
    max_4comp = float(np.max(np.abs(merged["L_e2e_ms"] - (merged["L_queue_ms"] + merged["L_net_ms"] + merged["L_inf_ms"] + merged["L_local_exec_ms"]))))
    print(f"[RECON] slm_invoked vs n_slm_events mismatch: {mismatch_flag}")
    print(f"[RECON] max |local_cost - slm_inf_sum*rate|: {diff_inf:.2e}; max |local_cost - slm_e2e_sum*rate|: {diff_e2e:.2e}")
    print(f"[RECON] max 4-comp closure err: {max_4comp:.6f} ms")
    print(f"[RECON] total SLM events: {len(df_slm)} (warm={(~df_slm['is_cold_start']).sum()}, cold={df_slm['is_cold_start'].sum()})")
    print(f"[RECON] SLM L_inf_ms mean (Profile A): overall={df_slm['L_inf_ms'].mean():.2f}, simple={df_slm.loc[~df_slm['is_complex_repair'],'L_inf_ms'].mean():.2f}, complex={df_slm.loc[df_slm['is_complex_repair'],'L_inf_ms'].mean():.2f}")

    # Helper to apply overlay
    def apply_overlay(mode: str, target_ms: float, apply_cold_b: bool = False) -> pd.DataFrame:
        if mode == "uniform":
            new_inf_sum = merged["n_slm_events"] * target_ms
        elif mode == "scaled":
            # Scale relative to Profile A nominal warm base 58.0 ms (preserves simple vs complex ratio)
            scale = target_ms / 58.0
            new_inf_sum = merged["slm_inf_sum"] * scale
        else:
            raise ValueError(mode)
        delta_inf = new_inf_sum - merged["slm_inf_sum"]
        delta_q = np.zeros(len(merged), dtype=float)
        if apply_cold_b:
            # Replace L_queue_ms on cold-start SLM events with Profile B cold_start_ms (138,053.55 ms)
            cold_old_q = df_slm[df_slm["is_cold_start"]].groupby(EVAL_KEYS, as_index=False)["L_queue_ms"].sum().rename(columns={"L_queue_ms": "cold_q_old"})
            tmp = merged[EVAL_KEYS + ["slm_cold_events"]].merge(cold_old_q, on=EVAL_KEYS, how="left")
            tmp["cold_q_old"] = tmp["cold_q_old"].fillna(0.0)
            delta_q = tmp["slm_cold_events"].to_numpy() * cold_start_b - tmp["cold_q_old"].to_numpy()
        out = merged.copy()
        out["new_L_e2e_ms"] = out["L_e2e_ms"] + delta_inf + delta_q
        out["new_local_cost_usd"] = out["local_compute_cost_usd"] + delta_inf * USD_PER_MS
        out["new_total_cost_usd"] = out["frontier_cost_usd"] + out["new_local_cost_usd"]
        return out

    def summarize(df_ov: pd.DataFrame, comps: list[str], extra: dict | None = None) -> list[dict]:
        rows = []
        for slo in (300.0, 500.0, 2000.0):
            for comp in comps:
                sub = df_ov[(df_ov["slo_ms"] == slo) & (df_ov["comparator"] == comp)]
                warm = sub[~sub["is_cold_start"].astype(bool)]
                r = {
                    **(extra or {}),
                    "slo_ms": int(slo),
                    "comparator": comp,
                    "n_eps": len(sub),
                    "n_slm_eps": int((sub["n_slm_events"] > 0).sum()),
                    "n_slm_events": int(sub["n_slm_events"].sum()),
                    "mean_e2e_ms": round(float(sub["new_L_e2e_ms"].mean()), 4),
                    "p99_all_ms": round(float(np.quantile(sub["new_L_e2e_ms"], 0.99)), 4),
                    "p99_warm_ms": round(float(np.quantile(warm["new_L_e2e_ms"], 0.99)), 4),
                    "breach_rate_all": round(float((sub["new_L_e2e_ms"] > slo).mean()), 4),
                    "local_cost_per_1k": round(float(sub["new_local_cost_usd"].mean() * 1000.0), 4),
                    "frontier_cost_per_1k": round(float(sub["frontier_cost_usd"].mean() * 1000.0), 4),
                    "total_cost_per_1k": round(float(sub["new_total_cost_usd"].mean() * 1000.0), 4),
                    "succ_rate": round(float(sub["recovery_succeeded"].mean()), 4),
                    "sc_rate": round(float(sub["silent_corruption"].mean()), 4),
                }
                rows.append(r)
        return rows

    # 1. Primary Profile B warm plug-in table (1,979.8 ms uniform, Profile A cold kept separately; plus baseline)
    base_rows = summarize(apply_overlay("scaled", 58.0, False), TARGET_COMPS, {"overlay": "baseline_v23_profile_a"})
    prof_b_rows = summarize(apply_overlay("uniform", warm_mean_b, False), TARGET_COMPS, {"overlay": "profile_b_warm_1979.8ms_uniform"})
    df_primary = pd.DataFrame(base_rows + prof_b_rows)
    df_primary.to_csv(OUT_DIR / "option_b1_profile_b_primary_table.csv", index=False)

    # 2. Separate Profile B cold-start diagnostic (138,053.55 ms)
    cold_rows = summarize(apply_overlay("uniform", warm_mean_b, True), TARGET_COMPS, {"overlay": "profile_b_warm_plus_cold_138053.55ms"})
    df_cold = pd.DataFrame(cold_rows)
    df_cold.to_csv(OUT_DIR / "option_b1_cold_start_diagnostic.csv", index=False)

    # 3. Sweep across 58..1979.8 ms (both Uniform & Scaled modes) for C6_v23_learned, C6_v23_gated, C6_v22_crn, C6_v23_dcal_only, C7, C4
    sweep_comps = ["C4", "C6_v22_crn", "C6_v23_dcal_only", "C6_v23_learned", "C6_v23_gated", "C7"]
    sweep_rows = []
    for mode in ("uniform", "scaled"):
        for ms in SWEEP_MS:
            sweep_rows.extend(summarize(apply_overlay(mode, ms, False), sweep_comps, {"mode": mode, "target_slm_ms": ms}))
    df_sweep = pd.DataFrame(sweep_rows)
    df_sweep.to_csv(OUT_DIR / "option_b1_slm_latency_sweep.csv", index=False)

    # 4. Exact break-even SLM latency where C6_v23_learned crosses C1 (cost & latency)
    breakeven = {}
    for slo in (300.0, 500.0, 2000.0):
        c1 = merged[(merged["slo_ms"] == slo) & (merged["comparator"] == "C1")]
        c1_cost_1k = float(c1["total_cost_usd"].mean() * 1000.0)
        c1_p99_all = float(np.quantile(c1["L_e2e_ms"], 0.99))
        c1_p99_warm = float(np.quantile(c1.loc[~c1["is_cold_start"].astype(bool), "L_e2e_ms"], 0.99))
        c1_mean = float(c1["L_e2e_ms"].mean())
        c1_ss_p99 = float(np.quantile(c1.loc[c1["topology"] == "single_step", "L_e2e_ms"], 0.99))

        lr = merged[(merged["slo_ms"] == slo) & (merged["comparator"] == "C6_v23_learned")]
        lr_frontier_1k = float(lr["frontier_cost_usd"].mean() * 1000.0)
        lr_events_per_ep = float(lr["n_slm_events"].mean())
        lr_inf_per_ep = float(lr["slm_inf_sum"].mean())
        lr_old_local_1k = float(lr["local_compute_cost_usd"].mean() * 1000.0)
        lr_old_total_1k = float(lr["total_cost_usd"].mean() * 1000.0)

        # Closed-form cost break-even (where new_total_cost = C1 total cost)
        cost_gap_1k = c1_cost_1k - lr_old_total_1k
        # delta_cost_per_ep = delta_inf_per_ep * USD_PER_MS = cost_gap_1k / 1000
        need_delta_inf_per_ep_ms = (cost_gap_1k / 1000.0) / USD_PER_MS
        be_cost_uniform_ms = (lr_inf_per_ep + need_delta_inf_per_ep_ms) / lr_events_per_ep if lr_events_per_ep > 0 else float("inf")
        be_cost_scaled_ms = 58.0 * (lr_inf_per_ep + need_delta_inf_per_ep_ms) / lr_inf_per_ep if lr_inf_per_ep > 0 else float("inf")

        # Binary search for latency break-evens (Uniform mode & Scaled mode)
        def bsearch(mode: str, metric: str, target_val: float, hi_init: float = 20000.0) -> float | None:
            def eval_metric(x: float) -> float:
                new_inf = lr["n_slm_events"] * x if mode == "uniform" else lr["slm_inf_sum"] * (x / 58.0)
                e2e = lr["L_e2e_ms"] + (new_inf - lr["slm_inf_sum"])
                if metric == "p99_all":
                    return float(np.quantile(e2e, 0.99))
                if metric == "p99_warm":
                    return float(np.quantile(e2e[~lr["is_cold_start"].astype(bool)], 0.99))
                if metric == "mean_e2e":
                    return float(e2e.mean())
                if metric == "p99_single_step":
                    return float(np.quantile(e2e[lr["topology"] == "single_step"], 0.99))
                raise ValueError(metric)

            lo = 0.0
            if eval_metric(lo) >= target_val:
                return 0.0  # already >= C1 even at 0 ms SLM inference
            hi = hi_init
            while eval_metric(hi) < target_val and hi < 1e7:
                hi *= 2.0
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                if eval_metric(mid) < target_val:
                    lo = mid
                else:
                    hi = mid
                if hi - lo < 0.005:
                    break
            return round(0.5 * (lo + hi), 2)

        breakeven[str(int(slo))] = {
            "c1_cost_per_1k": round(c1_cost_1k, 4),
            "c1_p99_all_ms": round(c1_p99_all, 2),
            "c1_p99_warm_ms": round(c1_p99_warm, 2),
            "c1_mean_e2e_ms": round(c1_mean, 2),
            "c1_p99_single_step_ms": round(c1_ss_p99, 2),
            "learned_slm_events_per_ep": round(lr_events_per_ep, 4),
            "learned_slm_inf_ms_per_ep": round(lr_inf_per_ep, 2),
            "learned_old_local_cost_per_1k": round(lr_old_local_1k, 4),
            "learned_old_total_cost_per_1k": round(lr_old_total_1k, 4),
            "cost_gap_vs_c1_per_1k": round(cost_gap_1k, 4),
            "be_cost_uniform_ms": round(be_cost_uniform_ms, 1),
            "be_cost_uniform_minutes": round(be_cost_uniform_ms / 60_000.0, 2),
            "be_cost_scaled_base_ms": round(be_cost_scaled_ms, 1),
            "be_p99_all_uniform_ms": bsearch("uniform", "p99_all", c1_p99_all),
            "be_p99_all_scaled_base_ms": bsearch("scaled", "p99_all", c1_p99_all),
            "be_p99_warm_uniform_ms": bsearch("uniform", "p99_warm", c1_p99_warm),
            "be_p99_warm_scaled_base_ms": bsearch("scaled", "p99_warm", c1_p99_warm),
            "be_mean_e2e_uniform_ms": bsearch("uniform", "mean_e2e", c1_mean),
            "be_mean_e2e_scaled_base_ms": bsearch("scaled", "mean_e2e", c1_mean),
            "be_p99_single_step_uniform_ms": bsearch("uniform", "p99_single_step", c1_ss_p99),
            "be_p99_single_step_scaled_base_ms": bsearch("scaled", "p99_single_step", c1_ss_p99),
        }

    summary = {
        "scope_note": "Post-hoc trace-driven counterfactual overlay ONLY (NOT live GPU re-execution and NOT recalibrated primal-dual policy behavior).",
        "profile_b_source": prof_b,
        "gpu_hourly_rate_usd": GPU_HOURLY_RATE_USD,
        "reconciliation": {
            "slm_invoked_flag_mismatch": mismatch_flag,
            "max_local_cost_diff_vs_inf_rate": diff_inf,
            "max_local_cost_diff_vs_e2e_rate": diff_e2e,
            "max_4comp_closure_err_ms": max_4comp,
            "n_slm_events_total": int(len(df_slm)),
            "n_slm_events_warm": int((~df_slm["is_cold_start"]).sum()),
            "n_slm_events_cold": int(df_slm["is_cold_start"].sum()),
        },
        "breakeven_c6_v23_learned_vs_c1": breakeven,
    }
    (OUT_DIR / "option_b1_breakeven_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Save human-readable markdown tables (no external tabulate dependency)
    def df_to_md(df: pd.DataFrame) -> str:
        cols = list(df.columns)
        lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
        for row in df.itertuples(index=False, name=None):
            lines.append("| " + " | ".join(str(x) for x in row) + " |")
        return "\n".join(lines)

    md_p = [
        "# Option B.1 — Profile B (Tesla T4, 1,979.8 ms) Post-Hoc Trace Overlay",
        "",
        "> **Scope:** Post-hoc trace-driven counterfactual overlay on frozen v2.3 decisions (NOT live GPU re-execution and NOT recalibrated primal-dual policy behavior). Local compute scales linearly at USD 0.80/hr.",
        "",
        df_to_md(df_primary),
        "",
    ]
    (OUT_DIR / "option_b1_profile_b_primary_table.md").write_text("\n".join(md_p), encoding="utf-8")

    md_s = [
        "# Option B.1 — SLM Warm Latency Sweep (`C6_v23_learned` & Key Comparators)",
        "",
        df_to_md(df_sweep[df_sweep["comparator"] == "C6_v23_learned"]),
        "",
    ]
    (OUT_DIR / "option_b1_slm_latency_sweep.md").write_text("\n".join(md_s), encoding="utf-8")

    print("\n=== BREAKEVEN SUMMARY (C6_v23_learned vs C1) ===")
    print(json.dumps(breakeven, indent=2))
    print("\n=== PRIMARY OVERLAY (C6_v23_learned & C1) ===")
    print(df_primary[df_primary["comparator"].isin(["C1", "C6_v23_learned", "C6_v23_gated", "C7"])].to_string(index=False))
    print("\n=== COLD-START DIAGNOSTIC (C6_v23_learned) ===")
    print(df_cold[df_cold["comparator"] == "C6_v23_learned"].to_string(index=False))


if __name__ == "__main__":
    main()
