# System 1 — v2.2 vs v2.3 (Revised) Audit Report

> **Governance Status:** `PAUSED_FOR_V2_3_AUDIT_REVIEW` · Gate A **CLOSED** · `P1–P8` **LOCKED** · **Neither `C6_v23_learned` nor `C6_v23_gated` is promoted to default.**
>
> **Execution Basis:** Single CPU-only rerun across `10` comparators (`18,900` rows = `1,890` eps/comparator) under shared SHA-256 CRN jitter keyed strictly on `(task_id, seed, step_t, schedule_name)`. Frozen v2.2 bundles, Profile B (`t4_slm_hardware_profile.json`), `split_manifest.json` (`50/45/105`), `NB01`, `budget_and_slos.yaml`, and all prior archives (`v1`, `v2`, `v2.1`, `v2.2`, `v2_3_phase1`) were kept untouched.
>
> **Core Integrity Gates:** `oracle_missing_keys == 0` & `oracle_hit_rate == 1.0` per SLO · `c7_replay_parity_verified == True` (`2835` events) · max 4-component closure err = `0.000000 ms` (`< 0.1 ms`) · max 5-part attribution closure err = `0.000000 ms` (`< 0.1 ms`) · `n_t <= B` verified on all `18,900` rows · `C6_v23_gated` pure direct-Frontier episodes with `escalation_count == 0`: `558/558` · pure SLM event rows: `6908`.

## 1. Full `300 / 500 / 2,000 ms` × `10`-Comparator Results Table

Per-episode clean recovery (`success_rate`) and task-level `pass^6` (`all 6 eps = 3 seeds × 2 topologies`) are kept strictly separate. `C7` is labeled strictly as a **non-deployable hindsight oracle reference**.

| SLO | Comp | Clean Succ | `pass^6` | SC (`RO` / `Mut`) | `Cost/1k` (`Front` / `Loc`) | `fail_loc` | `succ_loc` | `dir_F` | `esc_F` | `ovhd` | Warm P99 | All P99 | Breach |
|---:|:---|---:|---:|:---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `300` | `C1` | 96.35% | 82.86% | `0/0` | \$12.84 (\$12.84/\$0.00) | 0.0 | 0.0 | 1402.0 | 0.0 | 0.18 | 2185.6 | 2185.6 | 100.00% |
| `300` | `C2` | 29.68% | 0.00% | `0/0` | \$0.00 (\$0.00/\$0.00) | 0.2 | 0.0 | 0.0 | 0.0 | 0.21 | 1.2 | 1.2 | 0.00% |
| `300` | `C3` | 95.08% | 76.19% | `0/0` | \$21.32 (\$21.32/\$0.00) | 0.0 | 0.0 | 1938.5 | 0.0 | 0.18 | 3042.9 | 3042.9 | 100.00% |
| `300` | `C4` | 34.44% | 0.00% | `0/0` | \$1.40 (\$1.35/\$0.05) | 201.4 | 16.9 | 147.3 | 0.0 | 0.22 | 1113.2 | 1130.4 | 68.89% |
| `300` | `C5` | 63.33% | 26.67% | `132/99` | \$3.31 (\$3.31/\$0.00) | 0.1 | 7.1 | 228.8 | 132.8 | 0.29 | 2050.5 | 2050.4 | 30.79% |
| `300` | `C6_v22_crn` | 97.14% | 82.86% | `0/0` | \$7.63 (\$7.63/\$0.00) | 0.1 | 7.1 | 362.2 | 471.3 | 0.21 | 2182.7 | 2182.6 | 64.29% |
| `300` | `C6_v23_dcal_only` | 97.14% | 82.86% | `0/0` | \$7.49 (\$7.48/\$0.01) | 13.9 | 19.1 | 373.7 | 443.1 | 0.20 | 2191.6 | 2223.3 | 62.54% |
| `300` | `C6_v23_learned` | 97.14% | 82.86% | `0/0` | \$7.34 (\$7.33/\$0.01) | 14.0 | 24.8 | 353.9 | 447.2 | 0.20 | 2191.6 | 2223.3 | 62.54% |
| `300` | `C6_v23_gated` | 97.14% | 82.86% | `0/0` | \$7.37 (\$7.36/\$0.01) | 13.5 | 23.6 | 504.8 | 299.2 | 0.17 | 2191.5 | 2223.4 | 62.54% |
| `300` | `C7*` | 97.14% | 82.86% | `0/0` | \$7.09 (\$7.09/\$0.01) | 0.0 | 24.7 | 774.0 | 0.0 | 0.14 | 2182.2 | 2185.5 | 61.90% |
| `500` | `C1` | 96.35% | 82.86% | `0/0` | \$12.84 (\$12.84/\$0.00) | 0.0 | 0.0 | 1402.0 | 0.0 | 0.10 | 2185.5 | 2185.5 | 100.00% |
| `500` | `C2` | 29.68% | 0.00% | `0/0` | \$0.00 (\$0.00/\$0.00) | 0.1 | 0.0 | 0.0 | 0.0 | 0.13 | 0.6 | 0.6 | 0.00% |
| `500` | `C3` | 95.08% | 76.19% | `0/0` | \$21.32 (\$21.32/\$0.00) | 0.0 | 0.0 | 1938.5 | 0.0 | 0.11 | 3042.9 | 3042.9 | 100.00% |
| `500` | `C4` | 34.44% | 0.00% | `0/0` | \$1.40 (\$1.35/\$0.05) | 201.3 | 16.9 | 147.3 | 0.0 | 0.14 | 1113.1 | 1130.3 | 16.51% |
| `500` | `C5` | 61.27% | 26.67% | `111/133` | \$3.77 (\$3.74/\$0.04) | 3.9 | 157.6 | 326.5 | 81.7 | 0.07 | 1930.1 | 1947.9 | 42.06% |
| `500` | `C6_v22_crn` | 97.14% | 82.86% | `0/0` | \$7.24 (\$7.20/\$0.04) | 95.8 | 65.5 | 326.5 | 460.1 | 0.18 | 2523.6 | 2559.0 | 59.37% |
| `500` | `C6_v23_dcal_only` | 97.14% | 82.86% | `0/0` | \$7.17 (\$7.14/\$0.03) | 89.1 | 53.6 | 325.1 | 454.7 | 0.19 | 2191.6 | 2223.3 | 58.57% |
| `500` | `C6_v23_learned` | 97.14% | 82.86% | `0/0` | \$7.11 (\$7.09/\$0.02) | 45.8 | 53.6 | 349.9 | 424.1 | 0.20 | 2191.6 | 2223.4 | 57.94% |
| `500` | `C6_v23_gated` | 97.14% | 82.86% | `0/0` | \$7.15 (\$7.13/\$0.02) | 18.2 | 51.5 | 504.8 | 274.7 | 0.17 | 2191.5 | 2223.3 | 58.57% |
| `500` | `C7*` | 97.14% | 82.86% | `0/0` | \$7.09 (\$7.09/\$0.01) | 0.0 | 24.7 | 774.0 | 0.0 | 0.14 | 2182.2 | 2185.5 | 58.10% |
| `2000` | `C1` | 96.35% | 82.86% | `0/0` | \$12.84 (\$12.84/\$0.00) | 0.0 | 0.0 | 1402.0 | 0.0 | 0.10 | 2185.5 | 2185.5 | 8.41% |
| `2000` | `C2` | 29.68% | 0.00% | `0/0` | \$0.00 (\$0.00/\$0.00) | 0.1 | 0.0 | 0.0 | 0.0 | 0.13 | 0.6 | 0.6 | 0.00% |
| `2000` | `C3` | 95.08% | 76.19% | `0/0` | \$21.32 (\$21.32/\$0.00) | 0.0 | 0.0 | 1938.5 | 0.0 | 0.11 | 3042.9 | 3042.9 | 49.84% |
| `2000` | `C4` | 34.44% | 0.00% | `0/0` | \$1.40 (\$1.35/\$0.05) | 201.3 | 16.9 | 147.3 | 0.0 | 0.14 | 1113.1 | 1130.3 | 0.16% |
| `2000` | `C5` | 48.73% | 4.76% | `99/224` | \$2.69 (\$2.65/\$0.05) | 3.9 | 204.5 | 207.3 | 81.7 | 0.07 | 1506.6 | 1509.7 | 0.16% |
| `2000` | `C6_v22_crn` | 97.14% | 82.86% | `0/0` | \$7.28 (\$7.23/\$0.05) | 143.1 | 65.1 | 207.3 | 582.3 | 0.19 | 2523.8 | 2559.0 | 14.92% |
| `2000` | `C6_v23_dcal_only` | 97.14% | 82.86% | `0/0` | \$7.27 (\$7.26/\$0.02) | 39.4 | 39.4 | 462.4 | 330.0 | 0.20 | 2191.6 | 2223.4 | 6.51% |
| `2000` | `C6_v23_learned` | 97.14% | 82.86% | `0/0` | \$7.10 (\$7.09/\$0.01) | 22.1 | 33.7 | 490.1 | 283.9 | 0.20 | 2191.6 | 2223.4 | 6.67% |
| `2000` | `C6_v23_gated` | 97.14% | 82.86% | `0/0` | \$7.15 (\$7.13/\$0.01) | 18.2 | 31.5 | 504.8 | 274.7 | 0.18 | 2191.5 | 2223.7 | 6.67% |
| `2000` | `C7*` | 97.14% | 82.86% | `0/0` | \$7.10 (\$7.10/\$0.01) | 0.0 | 24.1 | 775.2 | 0.0 | 0.14 | 2182.2 | 2182.2 | 4.60% |

*`C7*` = non-deployable hindsight oracle reference. Latency attribution columns (`fail_loc`, `succ_loc`, `dir_F`, `esc_F`, `ovhd`) are episode means in ms and sum identically to mean `L_e2e_ms` (`< 0.1 ms` closure). Silent corruption counts (`RO`/`Mut`) are out of `630` episodes per `(SLO, comparator)`.*

### 1B. Silent Corruption Breakdown (Non-Zero `(comparator, tool_name)` Across All `14` Tools & `1,890` eps/comp)

| Comp | Tool | Total SC | `read_only_inv_viol` | `mutating_sc` |
|:---|:---|---:|---:|---:|
| `C5` | `book_flight_segment` | 41 | 0 | 41 |
| `C5` | `cancel_flight_reservation` | 71 | 0 | 71 |
| `C5` | `cancel_order` | 34 | 0 | 34 |
| `C5` | `get_order_details` | 36 | 36 | 0 |
| `C5` | `get_telecom_plan` | 91 | 91 | 0 |
| `C5` | `get_user_balance` | 43 | 43 | 0 |
| `C5` | `issue_refund` | 14 | 0 | 14 |
| `C5` | `move_file_registry` | 83 | 0 | 83 |
| `C5` | `read_file_registry` | 149 | 149 | 0 |
| `C5` | `search_flights` | 23 | 23 | 0 |
| `C5` | `transfer_funds` | 39 | 0 | 39 |
| `C5` | `update_shipping_address` | 35 | 0 | 35 |
| `C5` | `update_telecom_roaming` | 41 | 0 | 41 |
| `C5` | `write_file_registry` | 98 | 0 | 98 |

*Comparators with **0 / 1,890** silent corruptions across all 14 tools and 3 SLOs:* `C1, C2, C3, C4, C6_v22_crn, C6_v23_dcal_only, C6_v23_learned, C6_v23_gated, C7`.

## 2. Clean 3-Step Causal Ablation Ladder + CRN Bridge (`B = 10,000` Paired Cluster Bootstrap, `K = 105`)

Each pairwise step isolates one well-defined change:
- `v2.2 C6 (non-CRN) -> C6_v22_crn`: **CRN jitter only** (identical frozen v2.2 bundle, `use_v23_features=False`, Stage 4 ON, escalation ON)
- `C6_v22_crn -> C6_v23_dcal_only`: **updated calibration pipeline** (expanded non-mirroring `D_cal` + stratified 22/23 split + task-clustered max conformal)
- `C6_v23_dcal_only -> C6_v23_learned`: **observable contextual features** (`error_signature` + `prior_fault_count_in_episode`)
- `C6_v23_learned -> C6_v23_gated`: **explicit budget-bounded direct-routing gate** (`authorization_mismatch`, `missing_entity_fk` only)

### 2.A. Slice: `overall`

| SLO | Contrast (A − B) | Factor | ΔSucc pp [95% CI] (`p_holm`) | Δ`pass^6` pp [95% CI] (`p_holm`) | ΔCost/1k [95% CI] (`p_holm`) | ΔP99 ms [95% CI] (`p_holm`) | ΔMean ms |
|---:|:---|:---|:---|:---|:---|:---|---:|
| `300` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.110 [\$-0.082, \$+0.297] (`p=0.2556`) | -116.2 [-251.9, +28.1] (`p=0.1530`) | +9.1 |
| `300` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.147 [\$-0.296, \$-0.034] (`0.0060`) | +40.7 [-0.0, +144.0] (`0.1860`) | +9.2 |
| `300` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.144 [\$-0.280, \$-0.041] (`0.0003`) | +0.0 [-0.1, +0.1] (`1.0000`) | -9.9 |
| `300` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.027 [\$-0.000, \$+0.091] (`0.3328`) | +0.1 [-0.1, +0.2] (`1.0000`) | +1.2 |
| `500` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.081 [\$-0.109, \$+0.267] (`p=0.3952`) | -31.4 [-236.5, +142.4] (`p=0.7150`) | +7.1 |
| `500` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.066 [\$-0.185, \$+0.041] (`0.3660`) | -335.6 [-422.9, -143.2] (`0.0180`) | -25.5 |
| `500` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.062 [\$-0.157, \$+0.017] (`0.3660`) | +0.0 [-121.2, +112.2] (`1.0000`) | -49.0 |
| `500` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.042 [\$-0.007, \$+0.116] (`0.3660`) | -0.1 [-0.1, +0.1] (`1.0000`) | -24.4 |
| `2000` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.097 [\$-0.089, \$+0.278] (`p=0.2982`) | -33.3 [-223.8, +140.5] (`p=0.7520`) | +8.2 |
| `2000` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.003 [\$-0.109, \$+0.114] (`0.9036`) | -335.6 [-416.0, -144.8] (`0.0240`) | -126.6 |
| `2000` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.175 [\$-0.320, \$-0.060] (`0.0003`) | -0.0 [-86.4, +90.5] (`0.9810`) | -41.4 |
| `2000` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.047 [\$-0.001, \$+0.121] (`0.2704`) | +0.4 [-0.1, +0.5] (`0.8380`) | -0.7 |

### 2.B. Slice: `single_step`

| SLO | Contrast (A − B) | Factor | ΔSucc pp [95% CI] (`p_holm`) | ΔCost/1k [95% CI] (`p_holm`) | ΔP99 ms [95% CI] (`p_holm`) | ΔMean ms |
|---:|:---|:---|:---|:---|:---|---:|
| `300` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.059 [\$-0.080, \$+0.207] (`p=0.4276`) | +93.0 [-49.6, +216.6] (`p=0.3250`) | +4.9 |
| `300` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.304 [\$-0.575, \$-0.083] (`0.0020`) | +0.8 [-701.7, +166.6] (`1.0000`) | -22.3 |
| `300` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.287 [\$-0.538, \$-0.087] (`0.0006`) | +10.9 [-103.8, +131.2] (`1.0000`) | -16.0 |
| `300` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.053 [\$-0.001, \$+0.162] (`0.3788`) | -8.1 [-113.7, +0.0] (`0.9450`) | +2.6 |
| `500` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.001 [\$-0.114, \$+0.122] (`p=0.9894`) | +116.6 [-104.1, +312.6] (`p=0.3070`) | -0.1 |
| `500` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.131 [\$-0.364, \$+0.079] (`0.3800`) | -47.9 [-1265.3, +54.2] (`1.0000`) | -42.0 |
| `500` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.102 [\$-0.280, \$+0.046] (`0.3800`) | +47.9 [-0.0, +1325.3] (`1.0000`) | -0.6 |
| `500` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.091 [\$-0.005, \$+0.232] (`0.3510`) | -138.1 [-354.5, +0.0] (`0.2220`) | -16.9 |
| `2000` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.034 [\$-0.069, \$+0.146] (`p=0.5426`) | +41.7 [-182.0, +312.6] (`p=0.9730`) | +2.8 |
| `2000` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.036 [\$-0.169, \$+0.256] (`0.7618`) | -155.2 [-406.1, +27.6] (`0.2760`) | -64.0 |
| `2000` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.337 [\$-0.611, \$-0.116] (`0.0006`) | +86.8 [-29.1, +1493.4] (`0.3140`) | -28.7 |
| `2000` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.094 [\$-0.002, \$+0.237] (`0.2216`) | -0.1 [-75.2, +0.1] (`0.9790`) | -1.4 |

### 2.C. Slice: `cascade_syntax_then_semantic`

| SLO | Contrast (A − B) | Factor | ΔSucc pp [95% CI] (`p_holm`) | ΔCost/1k [95% CI] (`p_holm`) | ΔP99 ms [95% CI] (`p_holm`) | ΔMean ms |
|---:|:---|:---|:---|:---|:---|---:|
| `300` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.160 [\$-0.181, \$+0.492] (`p=0.3346`) | -85.5 [-388.7, +17.4] (`p=0.1240`) | +13.4 |
| `300` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.009 [\$+0.007, \$+0.013] (`0.0003`) | +77.6 [+0.0, +1378.5] (`0.0900`) | +40.7 |
| `300` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.001 [\$-0.001, \$-0.000] (`0.0003`) | -0.1 [-0.1, +0.1] (`1.0000`) | -3.9 |
| `300` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.000 [\$-0.000, \$+0.000] (`0.2600`) | -0.0 [-0.1, +0.2] (`1.0000`) | -0.1 |
| `500` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.160 [\$-0.181, \$+0.492] (`p=0.3534`) | -128.8 [-232.5, +142.1] (`p=0.4080`) | +14.3 |
| `500` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.002 [\$-0.013, \$+0.010] (`0.7220`) | -257.9 [-393.3, +516.0] (`0.3030`) | -9.1 |
| `500` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.022 [\$-0.029, \$-0.015] (`0.0003`) | -15.0 [-829.4, +0.1] (`1.0000`) | -97.4 |
| `500` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.007 [\$-0.011, \$-0.004] (`0.0003`) | +0.0 [-0.1, +0.1] (`1.0000`) | -31.9 |
| `2000` | `C6_v22_crn − v2.2 C6` | CRN jitter only | +0.00 [+0.00, +0.00] (`p=1.0000`) | \$+0.160 [\$-0.176, \$+0.499] (`p=0.3456`) | -140.2 [-220.1, +129.6] (`p=0.3830`) | +13.5 |
| `2000` | `C6_v23_dcal_only − C6_v22_crn` | Calibration pipeline | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.042 [\$-0.052, \$-0.032] (`0.0003`) | -264.9 [-872.8, +993.8] (`0.3120`) | -189.2 |
| `2000` | `C6_v23_learned − C6_v23_dcal_only` | Observable features | +0.00 [+0.00, +0.00] (`1.0000`) | \$-0.012 [\$-0.018, \$-0.007] (`0.0003`) | -14.9 [-1368.4, +0.1] (`0.7200`) | -54.1 |
| `2000` | `C6_v23_gated − C6_v23_learned` | Direct-routing gate | +0.00 [+0.00, +0.00] (`1.0000`) | \$+0.000 [\$-0.000, \$+0.000] (`0.1322`) | -0.0 [-0.1, +0.5] (`0.7200`) | -0.0 |

*Note: CRN bridge row reports raw unadjusted paired cluster-bootstrap `p`; the 3-step ladder applies Holm correction within each 3-comparison family per `(SLO, slice)` (`B=10,000` for mean metrics, `B=2,000` for P99).*

## 3. Escalation & Direct-Gating Attribution (vs `v2_2_performance_attribution.md` & `C7` Floor)

Reference v2.2 baseline (`C6` non-CRN, `v2_2_performance_attribution.md`): `300 ms`: `316` esc (`0` 2-esc, mean `failed_loc = 0.2 ms`, `C6−C7 P99 = +100.7 ms`); `500 ms`: `310` esc (`50` 2-esc, mean `failed_loc = 96.0 ms`, `C6−C7 P99 = +392.6 ms`, cascade `152.1 ms` / `C6−C7 = +440.7 ms`); `2,000 ms`: `393` esc (`67` 2-esc, mean `failed_loc = 143.3 ms`, `C6−C7 P99 = +397.7 ms`, cascade `257.1 ms` / `C6−C7 = +459.0 ms`). Total v2.2 `C6` escalations = `1,019`.

| SLO | Comp | Total Esc | `2`-Esc Eps | `dir_F` Eps | `fail_ast` ms | `fail_slm` ms | `fail_rb` ms | `fail_loc` ms (Δ vs v2.2) | `succ_loc` ms | `dir_F` ms | `esc_F` ms | `ovhd` ms | P99 Gap vs `C7` (ALL / `casc`) |
|---:|:---|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|:---:|
| `300` | `C6_v22_crn` | 316 | 0 | 245 | 0.03 | 0.00 | 0.07 | 0.10 (-0.10) | 7.1 | 362.2 | 471.3 | 0.21 | -2.9 / +0.2 |
| `300` | `C6_v23_dcal_only` | 298 | 0 | 252 | 0.01 | 13.77 | 0.07 | 13.86 (+13.66) | 19.1 | 373.7 | 443.1 | 0.20 | +37.8 / +77.7 |
| `300` | `C6_v23_learned` | 301 | 0 | 239 | 0.01 | 13.89 | 0.07 | 13.98 (+13.78) | 24.8 | 353.9 | 447.2 | 0.20 | +37.8 / +77.7 |
| `300` | `C6_v23_gated` | 199 | 0 | 343 | 0.01 | 13.42 | 0.04 | 13.47 (+13.27) | 23.6 | 504.8 | 299.2 | 0.17 | +37.9 / +77.6 |
| `500` | `C6_v22_crn` | 310 | 50 | 221 | 0.00 | 95.77 | 0.07 | 95.84 (-0.2 / +0.2% rem) | 65.5 | 326.5 | 460.1 | 0.18 | +373.5 / +335.6 |
| `500` | `C6_v23_dcal_only` | 305 | 0 | 221 | 0.01 | 89.00 | 0.06 | 89.07 (-6.9 / +7.2% rem) | 53.6 | 325.1 | 454.7 | 0.19 | +37.8 / +77.7 |
| `500` | `C6_v23_learned` | 286 | 0 | 236 | 0.01 | 45.73 | 0.06 | 45.80 (-50.2 / +52.3% rem) | 53.6 | 349.9 | 424.1 | 0.20 | +37.9 / +62.8 |
| `500` | `C6_v23_gated` | 183 | 0 | 343 | 0.01 | 18.14 | 0.03 | 18.19 (-77.8 / +81.1% rem) | 51.5 | 504.8 | 274.7 | 0.17 | +37.8 / +62.8 |
| `2000` | `C6_v22_crn` | 393 | 67 | 139 | 0.00 | 143.00 | 0.11 | 143.11 (-0.2 / +0.1% rem) | 65.1 | 207.3 | 582.3 | 0.19 | +376.8 / +342.6 |
| `2000` | `C6_v23_dcal_only` | 221 | 0 | 313 | 0.01 | 39.36 | 0.04 | 39.41 (-103.9 / +72.5% rem) | 39.4 | 462.4 | 330.0 | 0.20 | +41.2 / +77.7 |
| `2000` | `C6_v23_learned` | 190 | 0 | 332 | 0.01 | 22.06 | 0.03 | 22.10 (-121.2 / +84.6% rem) | 33.7 | 490.1 | 283.9 | 0.20 | +41.2 / +62.8 |
| `2000` | `C6_v23_gated` | 183 | 0 | 343 | 0.01 | 18.14 | 0.03 | 18.19 (-125.1 / +87.3% rem) | 31.5 | 504.8 | 274.7 | 0.18 | +41.5 / +62.7 |

- **`C6_v22_crn` total escalations across 3 SLOs:** `1019` (v2.2 baseline: `1,019`; change: `+0`), `2`-esc cascades: `117`, pure direct-`Frontier` eps (`esc=0`): `251`.
- **`C6_v23_dcal_only` total escalations across 3 SLOs:** `824` (v2.2 baseline: `1,019`; change: `-195`), `2`-esc cascades: `0`, pure direct-`Frontier` eps (`esc=0`): `315`.
- **`C6_v23_learned` total escalations across 3 SLOs:** `777` (v2.2 baseline: `1,019`; change: `-242`), `2`-esc cascades: `0`, pure direct-`Frontier` eps (`esc=0`): `336`.
- **`C6_v23_gated` total escalations across 3 SLOs:** `565` (v2.2 baseline: `1,019`; change: `-454`), `2`-esc cascades: `0`, pure direct-`Frontier` eps (`esc=0`): `558`.

## 4. Post-Hoc Read-Only `extract_error_signature` Confusion Matrix (`D_test`) & Conformal Eligibility

> **Post-hoc diagnostic ONLY** — `fault_id` is NEVER accessed at runtime. Reconstructed deterministically via `ChaosHarness` on `105` `D_test` tasks × `3` seeds × `2` topologies (`315` `single_step` turns + `630` `cascade` turns = `945` faulted turns).

- **Direct-gate target (`authorization_mismatch`, `missing_entity_fk`) vs ground-truth (`semantic_ownership_violation`, `semantic_missing_fk`):** TP=`343`, FP=`0`, FN=`0` → **Precision = `1.0000`**, **Recall = `1.0000`**.
- **False-direct-route rate on AST+Stage-4 locally-recoverable `D_test` turns:** **`0 / 345` (`0.00%`)**.

| Ground-Truth `fault_id` | Predicted `error_signature` | Count | Direct-Gated in `C6_v23_gated`? |
|:---|:---|---:|:---:|
| `semantic_invalid_state_transition` | `state_transition_violation` | 19 | no |
| `semantic_missing_fk` | `missing_entity_fk` | 10 | YES |
| `semantic_negative_amount` | `numeric_bound_violation` | 19 | no |
| `semantic_ownership_violation` | `authorization_mismatch` | 333 | YES |
| `state_http_429` | `state_http_transient` | 28 | no |
| `state_http_500` | `state_http_transient` | 20 | no |
| `state_http_503` | `state_http_transient` | 24 | no |
| `state_partial_write_crash` | `state_partial_write` | 20 | no |
| `syntax_single_quotes` | `recoverable_syntax` | 25 | no |
| `syntax_truncation` | `probable_destructive_truncation` | 334 | no |
| `syntax_truncation` | `unknown_or_ambiguous` | 16 | no |
| `syntax_unbalanced_braces` | `recoverable_syntax` | 23 | no |
| `timeout_delay` | `timeout_deadline` | 20 | no |
| `value_type_currency_float` | `type_currency_or_float` | 24 | no |
| `value_type_string_int` | `type_string_or_int` | 30 | no |

### 4B. Task-Clustered Max Conformal Eligibility Rate (`D_test`, `945` Faulted Turns)

- **Turns with ALL 4 non-abort actions kept eligible** (`(1 - p_hat) <= max(q_hat, 0.10)`): **`940 / 945` (`99.47%`)**.
- **Distribution of pruned action counts:** `{0: 940, 1: 5}`.
- **Finite-sample note on `read_only` (`n_g = 9`):** At `alpha = 0.10` and `n_g = 9`, `k = ceil((9 + 1) * 0.90) = 9` in the `10`-element augmented set `{s_1, ..., s_9, 1.0}`, which equals the **sample maximum** of the 9 task-clustered max scores (non-vacuous only because `s_(9) <= 1.0`, yet maximally conservative — hence `q_hat = 1.0` whenever even 1 of the 9 tasks fails!).

## 5. Expanded `D_cal` Diagnostics (`gate3_status.json`)

- **Independent tasks vs counterfactual records:** `45` unique `D_cal` tasks (`22` fit / `23` conf; `0` overlap with `105` `D_test` tasks). Total: **`1080` turns / `4320` records** (`24` turns = `96` records/task). Fit: `22` tasks / `528` turns / `2112` records. Conf: `23` tasks / `552` turns / `2208` records.
- **Mutability stratification (`Random(20261221)`):** Fit = `{'mutating_idempotent': 7, 'mutating_non_idempotent': 5, 'read_only': 10}`; Conf = `{'mutating_idempotent': 8, 'mutating_non_idempotent': 6, 'read_only': 9}`.
- **De-mirrored `CAL_COMPOUND_SCHEDULES` (`0` 2-step overlap with `chaos_schedules.yaml`):** `['single_step', 'cal_compound_truncation_then_state', 'cal_compound_timeout_then_ownership', 'cal_compound_braces_then_missing_fk', 'cal_compound_valuetype_then_quotes']`.
- **Conformal unit & fallback diagnostics:** `unit_mode = unique_task_id_max_score`, `n_strata_total = 60`, `stratum_fallback_count (<9 unique tasks) = 40 / 60` (`20` `mutating_idempotent` [`n=8`] + `20` `mutating_non_idempotent` [`n=6`]; `20` `read_only` [`n=9`] non-vacuous), `q_hat < alpha` count = **`25`**, empty-set fallback = `0 / 552` (`bridge: 0`).
- **Exchangeability note:** Task clustering (1 max-score exchangeable unit per unique task_id per stratum) mitigates within-task correlation across repeated counterfactual turns; mutability stratification introduces stratified sampling rather than unconditional IID draws; task-level clustering alone does NOT guarantee exchangeability across D_cal -> D_test shifts or compound-topology shifts. No independent finite-sample coverage claims are made from raw counterfactual record counts (4,320 records / 2,208 conf records).

### 5B. Fallback Subset Miscoverage vs 23-Task Marginal Pools (`alpha = 0.10`)

- **Non-fallback strata (`20/60`, `n_g = 9`) and all `20/20` marginal `tax|action` pools (`n = 23`):** **ALL `<= 0.10`** (max marginal miscoverage = `0.0435`).
- **Fallback subsets (`n_g = 8`) with empirical subset miscoverage `> 0.10` (`1/8 = 0.125`):** `v23` = `{'StateException|mutating_idempotent|LocalSLMPatch': 0.125, 'Timeout|mutating_idempotent|LocalSLMPatch': 0.125, 'ValueType|mutating_idempotent|LocalSLMPatch': 0.125}`; `v23_dcal_only` = `{'StateException|mutating_idempotent|LocalSLMPatch': 0.125, 'StateException|mutating_idempotent|StateRollback': 0.125, 'Timeout|mutating_idempotent|LocalSLMPatch': 0.125, 'Timeout|mutating_idempotent|StateRollback': 0.125, 'ValueType|mutating_idempotent|LocalSLMPatch': 0.125}` (expected under marginal-only pooling).

### 5C. 5-Fold Task-Grouped CV Calibration by Observable `error_signature` (`v23`)

| Signature | Records | Mean `p_hat` | Empirical Clean | Gap (pp) | Conf Fallback Rate |
|:---|---:|---:|---:|---:|---:|
| `authorization_mismatch` | 440 | 0.2597 | 0.2432 | -1.65 | 59.6% |
| `missing_entity_fk` | 456 | 0.3847 | 0.3794 | -0.53 | 58.6% |
| `numeric_bound_violation` | 108 | 0.4364 | 0.4352 | -0.12 | 90.0% |
| `probable_destructive_truncation` | 456 | 0.4590 | 0.4430 | -1.60 | 61.0% |
| `recoverable_syntax` | 936 | 0.7400 | 0.7457 | +0.57 | 61.0% |
| `state_http_transient` | 260 | 0.9815 | 0.9962 | +1.46 | 60.0% |
| `state_partial_write` | 484 | 0.9843 | 0.9959 | +1.16 | 56.7% |
| `state_transition_violation` | 128 | 0.4468 | 0.4375 | -0.93 | 62.5% |
| `timeout_deadline` | 464 | 0.9771 | 0.9914 | +1.43 | 60.0% |
| `type_currency_or_float` | 460 | 0.5421 | 0.5413 | -0.08 | 59.0% |
| `type_string_or_int` | 92 | 0.5132 | 0.4783 | -3.50 | 71.4% |
| `unknown_or_ambiguous` | 36 | 0.7287 | 0.7500 | +2.13 | 100.0% |

### 5D. Dual Optimizer Convergence Diagnostics (Unchanged `lr_init=0.45, max_iters=1000, tol=1e-4`)

| Governor | SLO | `mu_rel*` | `mu_lat*` | Converged | Iters | Stop Reason | `last_delta` | Final Rel (`tau=0.90`) | Final Breach (`<=0.01`) | Primal Feasible |
|:---|---:|---:|---:|:---:|---:|:---|---:|---:|---:|:---:|
| `v23` | `300` | 3.397587 | 2.602064 | `False` | 1000 | `max_iters_reached` | 2.92e-03 | 0.8080 | 0.1232 | `False` |
| `v23` | `500` | 2.059725 | 1.247763 | `False` | 1000 | `max_iters_reached` | 1.63e-03 | 0.8406 | 0.0652 | `False` |
| `v23` | `2000` | 0.898926 | 0.000000 | `True` | 522 | `delta_lt_tol` | 9.99e-05 | 0.8949 | 0.0000 | `False` |
| `v23_dcal_only` | `300` | 3.461896 | 2.643114 | `False` | 1000 | `max_iters_reached` | 3.07e-03 | 0.7899 | 0.1159 | `False` |
| `v23_dcal_only` | `500` | 2.234895 | 1.006130 | `False` | 1000 | `max_iters_reached` | 1.58e-03 | 0.8370 | 0.0580 | `False` |
| `v23_dcal_only` | `2000` | 1.272258 | 0.000000 | `True` | 931 | `delta_lt_tol` | 7.48e-05 | 0.8949 | 0.0000 | `False` |

*Do NOT claim dual convergence at `300 ms` or `500 ms` (`converged=False`, `max_iters_reached`). At `2,000 ms`, both governors converged (`delta_lt_tol`), though `final_reliability = 0.8949` sits `0.51 pp` below `tau = 0.90` (`primal_feasible=False`).*

### 5E. Live CPU Timing Sensitivity & Pure SLM Slices

- Pure `LocalSLMPatch` `simple_repair` (`is_complex_repair=False`): `n=4058`, mean `L_inf_ms=59.25`, P99 `L_inf_ms=83.17`.
- Pure `LocalSLMPatch` `complex_repair` (`is_complex_repair=True`): `n=2850`, mean `L_inf_ms=349.99`, P99 `L_inf_ms=486.52`.
- All live CPU `host_baseline_cuda_mb` readings are `0.0 MB` (CUDA unavailable); historical Profile A (`447.312 MB`) and Profile B (`2,810.0 MB` VRAM delta) remain strictly separated in `hardware_profile_notes.json`.

## 6. Acceptance-Criteria Scorecard & Neutral Variant Comparison

| Criterion | Status | Evidence |
|:---|:---:|:---|
| Safety: `0` silent corruptions (`C6_v22_crn`, `C6_v23_dcal_only`, `C6_v23_learned`, `C6_v23_gated`, `C7`) | **PASS** | All Stage-4-enabled policy variants achieved `0 / 1,890` silent corruptions (`RO=0`, `Mut=0`) across all 14 tools. |
| Latency closure (`4`-comp & `5`-part `< 0.1 ms`) | **PASS** | Max 4-comp err = `0.000000 ms`; max 5-part err = `0.000000 ms`. |
| Budget invariants (`n_t <= B` across all `18,900` rows) | **PASS** | Verified in `NB04` & `NB05` Cell 2. |
| `C7` oracle coverage & replay parity | **PASS** | `oracle_missing_keys == 0`, `oracle_hit_rate == 1.0` per SLO, `2835` events parity-matched under CRN. |
| Unchanged SLOs, seeds, workload, optimizer hyperparameters | **PASS** | `300/500/2000 ms`, seeds `101/202/303`, `105` `D_test` tasks, `lr_init=0.45, max_iters=1000, tol=1e-4`. |
| Zero `D_test` leakage & non-mirroring `D_cal` | **PASS** | `45` `D_cal` ∩ `105` `D_test` = `0`; `0` 2-step overlap with `chaos_schedules.yaml`; `extract_error_signature` ignores `fault_id`/`schedule_name`. |
| Split cost & latency attribution | **PASS** | `frontier_cost_usd` vs `local_compute_cost_usd` and 5-part latency breakdown stored per row. |
| Dual convergence across all SLOs | **PARTIAL** | `2,000 ms` converged (`delta_lt_tol`, `primal_feasible=False`); `300/500 ms` hit `max_iters=1000`. |
| Default neutrality | **PASS** | Neither `C6_v23_learned` nor `C6_v23_gated` promoted to default; awaiting human review. |

### Neutral Variant Summary (`300 / 500 / 2,000 ms`)

| Variant | Overall Clean Succ (`300 / 500 / 2000`) | Overall `pass^6` (`300 / 500 / 2000`) | Mean `Cost/1k` (`300 / 500 / 2000`) | All P99 ms (`300 / 500 / 2000`) | Total Esc (`3 SLOs`) |
|:---|:---:|:---:|:---:|:---:|---:|
| `C6_v22_crn` | 97.14% / 97.14% / 97.14% | 82.86% / 82.86% / 82.86% | \$7.63 / \$7.24 / \$7.28 | 2182.6 / 2559.0 / 2559.0 | 1019 |
| `C6_v23_dcal_only` | 97.14% / 97.14% / 97.14% | 82.86% / 82.86% / 82.86% | \$7.49 / \$7.17 / \$7.27 | 2223.3 / 2223.3 / 2223.4 | 824 |
| `C6_v23_learned` | 97.14% / 97.14% / 97.14% | 82.86% / 82.86% / 82.86% | \$7.34 / \$7.11 / \$7.10 | 2223.3 / 2223.4 / 2223.4 | 777 |
| `C6_v23_gated` | 97.14% / 97.14% / 97.14% | 82.86% / 82.86% / 82.86% | \$7.37 / \$7.15 / \$7.15 | 2223.4 / 2223.3 / 2223.7 | 565 |
| `C7*` | 97.14% / 97.14% / 97.14% | 82.86% / 82.86% / 82.86% | \$7.09 / \$7.09 / \$7.10 | 2185.5 / 2185.5 / 2182.2 | 0 |

*No variant is promoted to default; awaiting explicit human decision after reviewing this audit.*
