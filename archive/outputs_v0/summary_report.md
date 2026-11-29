# Empirical Audit of Colombia's 2026 Minimum Wage Increase (+23% Nominal)

**Data Coverage:** DANE GEIH microdata (`2024-01` to `2026-09`, 33 months, `2,247,508` person-month rows), DANE official CPI (`anex-IPC-Indices-oct2026.xlsx`, rebased to `2025-12 = 100`), DANE GEIH-EISS (`anex-GEIHEISS-jul-sep2026.xlsx`), and DANE/PILA RELAB (`anex-RELAB-empleo-ago2026.xlsx`, through `2026-08`).
**Policy Shock:** Nominal SMMLV increased `+23.0%` from COP \$1,423,500 (2025) to \$1,750,905 (2026); transport allowance increased from \$200,000 to \$249,095 (combined SMMLV + transport = COP \$2,000,000, or `114.23%` of SMMLV). Real SMMLV (constant Dec 2025 COP) increased `+16.24%` (Jan–Sep 2026 vs. Jan–Sep 2025).

---

## Pipeline Scripts & Outputs

| Step | Script | Primary Outputs |
|---|---|---|
| 0 & 1 | [`src/01_build_panel.py`](../src/01_build_panel.py) | [`geih_panel.parquet`](processed/geih_panel.parquet), [`00_data_inventory.csv`](tables/00_data_inventory.csv), [`00_module_schemas.json`](tables/00_module_schemas.json), [`01_validation_gate_monthly.csv`](tables/01_validation_gate_monthly.csv) |
| 2 | [`src/02_audit_cruz_ossa.py`](../src/02_audit_cruz_ossa.py) | [`02_cpi_monthly_2003_2026.csv`](tables/02_cpi_monthly_2003_2026.csv), [`02_ossa_monthly_bands.csv`](tables/02_ossa_monthly_bands.csv), [`02_pradatos_vs_ossa_summary.csv`](tables/02_pradatos_vs_ossa_summary.csv), [`02_mechanical_vs_real_decomposition.csv`](tables/02_mechanical_vs_real_decomposition.csv), [`02_weighting_diagnostic.csv`](tables/02_weighting_diagnostic.csv), [`02_intensive_margin_hours.csv`](tables/02_intensive_margin_hours.csv) |
| 3 | [`src/03_disagg_and_pila.py`](../src/03_disagg_and_pila.py) | [`03_disagg_monthly_2024_2026.csv`](tables/03_disagg_monthly_2024_2026.csv), [`03_disagg_jansep_2025_vs_2026.csv`](tables/03_disagg_jansep_2025_vs_2026.csv), [`03_geih_vs_relab_pila.csv`](tables/03_geih_vs_relab_pila.csv) |
| 4 | [`src/04_causal_bunching_did.py`](../src/04_causal_bunching_did.py) | [`04_bunching_50k_bins.csv`](tables/04_bunching_50k_bins.csv), [`04_bunching_summary.csv`](tables/04_bunching_summary.csv), [`04_city_2025_bite_kaitz.csv`](tables/04_city_2025_bite_kaitz.csv), [`04_city_month_panel.csv`](tables/04_city_month_panel.csv), [`04_did_23city_results.csv`](tables/04_did_23city_results.csv), [`04_event_study_quarterly.csv`](tables/04_event_study_quarterly.csv), [`04_event_study_pretrends.csv`](tables/04_event_study_pretrends.csv) |

---

## 1. Validation Gate & Data Anomalies (Step 0 & 1)

- **Bulletin Verification (Jul–Sep 2026 rolling quarter):** Panel produces `24,160.50k` occupied workers and `54.51%` DANE informality (replicating DANE's `Código_STATA` syntax), matching `anex-GEIHEISS-jul-sep2026.xlsx` (`24,160.4959k` and `54.5129%`) to 2 decimal places.
- **Data Anomalies Logged:**
  - `2025-12` `Ocupados.CSV` uses `cp1252` encoding (all other 32 months are `utf-8-sig`); `2024-03` names the third module `No ocupado.CSV`; `2025-08` and `2026-04` contain non-breaking spaces / prefix variations.
  - Weighted missing `INGLABO` among occupied workers dropped from `4.67%–5.81%` in Jan–Sep 2024 to `1.94%–3.35%` in 2025–2026.
  - Among salaried workers (`P6430 ∈ {1,2,3}`, `n = 490,648`) with both `INGLABO` and `P6500`, `INGLABO == P6500` in `88.8%` of cases and `INGLABO > P6500` in `11.2%` (`0.0%` below).

---

## 2. Forensic Audit: Cruz/Pradatos vs. Ossa, Weighting, & Intensive Margin (Step 2)

### 2.1 Pradatos 12-Month Rolling vs. Ossa Monthly Bands & Sensitivity

- Charts: [`02_ossa_bands_and_sensitivity.png`](charts/02_ossa_bands_and_sensitivity.png) | [`02_mechanical_vs_real_income.png`](charts/02_mechanical_vs_real_income.png)
- Tables: [`02_pradatos_vs_ossa_summary.csv`](tables/02_pradatos_vs_ossa_summary.csv) | [`02_ossa_monthly_bands.csv`](tables/02_ossa_monthly_bands.csv)

| Metric (% of Occupied with `INGLABO > 0`) | Pradatos 12m: Sep24–Aug25 | Pradatos 12m: Sep25–Aug26 | Diff 12m (pp) | Ossa 9m: Jan–Sep 2025 | Ossa 9m: Jan–Sep 2026 | Diff 9m YoY (pp) |
|---|---:|---:|---:|---:|---:|---:|
| Exact `< 1 SMMLV` | 45.28 | 44.86 | -0.42 | 46.44 | 45.53 | -0.91 |
| Exact `= 1 SMMLV` | 12.90 | 11.02 | -1.88 | 10.82 | 10.63 | -0.19 |
| Exact `> 1 SMMLV` | 41.82 | 44.12 | +2.30 | 42.74 | 43.84 | +1.10 |
| `±5%` band (`95–105%`) | 16.01 | 15.06 | -0.95 | 15.10 | 14.57 | -0.52 |
| `±10%` band (`90–110%`) | 23.02 | 19.27 | -3.75 | 22.83 | 17.65 | -5.18 |
| Sensitivity: `90–94%` (92% net after 8% payroll) | 3.11 | 1.71 | -1.40 | 2.87 | 1.89 | -0.98 |
| Sensitivity: `98–102%` (exact 1 SMMLV) | 15.50 | 12.56 | -2.94 | 14.68 | 10.99 | -3.70 |
| Sensitivity: `110–117%` (114.2% SMMLV + transp.) | 5.27 | 7.99 | +2.72 | 4.81 | 9.81 | +5.00 |
| Real `< $1,423.5k` (constant Dec 2025 COP) | 50.01 | 40.12 | -9.89 | 44.96 | 38.77 | -6.19 |
| Real Median `INGLABO` (constant Dec 2025 COP) | \$1,414,554 | \$1,579,038 | +\$164,484 | \$1,435,105 | \$1,654,941 | +\$219,836 |

- **Mechanical vs. Real Decomposition** ([`02_mechanical_vs_real_decomposition.csv`](tables/02_mechanical_vs_real_decomposition.csv), Jan–Sep 2025 vs. Jan–Sep 2026):
  - Mean real SMMLV rose `+16.24%` (COP \$1,449,169 → \$1,684,446 in Dec 2025 COP).
  - Observed share below contemporaneous real SMMLV changed by **`-2.20 pp`** (`54.05% → 51.84%`).
  - Shapley decomposition: **`+12.34 pp`** mechanical upward push from raising the real threshold, offset by **`-14.55 pp`** upward shift in the real labor-income distribution.
  - Because `2026 SMMLV + transport = COP $2,000,000` exactly (`114.23%` of SMMLV), mass shifted out of `98–102%` (`-3.70 pp`) into `110–117%` (`+5.00 pp`), explaining the apparent `-5.18 pp` drop in Ossa's `90–110%` band.

### 2.2 UdeA / Javeriana Weighting Diagnostic

- Chart: [`02_weighting_diagnostic.png`](charts/02_weighting_diagnostic.png) | Table: [`02_weighting_diagnostic.csv`](tables/02_weighting_diagnostic.csv)
- **Jan–Sep 2024:** Pension formal rate Weighted `42.90%` vs. Unweighted `42.52%` (gap `+0.37 pp`, mean `FEX_C18` ratio formal/informal = `1.0155`).
- **Jan–Sep 2025:** Weighted `43.28%` vs. Unweighted `42.22%` (gap widened to `+1.06 pp`, `FEX` ratio = `1.0446`; weighted formal YoY `+4.27%` vs. unweighted `-1.00%`).
- **Jan–Sep 2026:** Weighted `44.20%` (`+0.92 pp`) vs. Unweighted `43.68%` (`+1.46 pp`) — gap **narrowed** to `+0.52 pp` (`FEX` ratio = `1.0217`; weighted YoY `+4.46%` vs. unweighted `+2.52%`).

### 2.3 Intensive Margin (Usual Weekly Hours `P6800`)

- Chart: [`02_intensive_margin_hours.png`](charts/02_intensive_margin_hours.png) | Table: [`02_intensive_margin_hours.csv`](tables/02_intensive_margin_hours.csv)
- **All Occupied:** H1 2025 `43.69h` → H1 2026 `42.68h` (`-1.01h`); Q3 2025 `43.20h` → Q3 2026 `41.94h` (`-1.26h`).
- **Low-Wage Private Salaried (`<= $1.8M` Dec 2025 COP):**
  - **H1 2026 (prior to July 2026 42h law):** mean hours fell `46.07h → 44.00h` (`-2.07h`); `<30h` share rose `6.40% → 8.55%` (`+2.15 pp`); `<40h` share rose `10.29% → 13.85%` (`+3.56 pp`).
  - **Q3 2026 (post 42h law):** mean hours fell `45.21h → 42.66h` (`-2.55h`); `<30h` share rose `6.22% → 10.02%` (`+3.80 pp`); `<40h` share rose `10.23% → 15.65%` (`+5.42 pp`).

---

## 3. Disaggregated Breakdown & RELAB/PILA Cross-Check (Step 3)

- Charts: [`03_disagg_yoy_summary.png`](charts/03_disagg_yoy_summary.png) | [`03_disagg_firmsize_occpos_yoy.png`](charts/03_disagg_firmsize_occpos_yoy.png) | [`03_geih_vs_relab_pila.png`](charts/03_geih_vs_relab_pila.png)
- Tables: [`03_disagg_jansep_2025_vs_2026.csv`](tables/03_disagg_jansep_2025_vs_2026.csv) | [`03_disagg_monthly_2024_2026.csv`](tables/03_disagg_monthly_2024_2026.csv) | [`03_geih_vs_relab_pila.csv`](tables/03_geih_vs_relab_pila.csv)

### 3.1 Key Disaggregated Shifts (Jan–Sep 2026 vs. Jan–Sep 2025)

- **Education:** Higher Education (`Tech/Univ+`) employment `+7.56%` (`+601.7k`, formal rate `+0.58 pp`); Low Education (`<=HS`) employment **`-0.48%`** (`-75.4k`, formal rate `-0.12 pp`).
- **Age:** Adults (29+) `+2.79%` (`+515.1k`, formal rate `+1.14 pp`); Youth (18–28) `+0.18%` (`+8.8k`, formal rate `+0.12 pp`).
- **Firm Size:** Large (201+) `+4.81%`, Small (11–50) `+6.63%`, Medium (51–200) `+1.06%` (formal rate `-0.47 pp`), Micro (1–10) `+0.76%` (formal rate `+0.37 pp`).
- **Occupational Position:** Private Salaried `+2.49%` (`+260.4k`, formal rate `+0.50 pp`, hours `-1.57h`), Public Salaried `+3.82%`, Self-Employed `+2.10%` (formal rate `+1.19 pp`, real mean wage `+15.14%`).
- **Sectors:** Services `+4.60%`, Mining/Util/Constr `+5.18%` (formal rate `-1.28 pp`), Accommodation/Food `+2.01%`, Retail/Wholesale `+1.08%` (formal rate `+1.66 pp`), Manufacturing `+0.65%` (formal rate `-0.17 pp`), Agriculture **`-3.75%`** (`-126.1k`).

### 3.2 GEIH Private Salaried Formal vs. RELAB/PILA Dependent Contributors

- **Jan–Aug 2025 Avg YoY:** GEIH Private Salaried Pension `+4.40%` vs. RELAB Private Dependent `+0.85%` (RELAB Total Dependent 1m-updated `+1.72%`).
- **Jan–Aug 2026 Avg YoY:** GEIH Private Salaried Pension `+3.34%` vs. RELAB Private Dependent `+0.46%` (RELAB Total Dependent 1m-updated `+1.23%`).
- **2026 Monthly Deceleration:**
  - RELAB Private Dependent YoY slowed from `+1.97%` (Jan) and `+2.06%` (Feb) to `+0.94%` (May), `+0.81%` (Jun), **`-1.19%` (Jul)**, and **`-4.11%` (Aug, preliminary; 1m-updated total dependent is `-0.40%` in Jul and `-0.63%` in Aug)**.
  - GEIH Private Salaried Pension YoY slowed from `+2.54%–6.68%` in H1 2026 to **`+0.25%` (Jul)** and **`+0.06%` (Aug)**.

---

## 4. Causal Identification: Bunching & 23-City Kaitz DiD / Event Study (Step 4)

### 4.1 Cengiz et al. (2019) Fine-Bin Real-Wage Bunching (Mar–Jun 2026 vs. Mar–Jun 2025)

- Chart: [`04_bunching_formal_vs_informal.png`](charts/04_bunching_formal_vs_informal.png) | Tables: [`04_bunching_summary.csv`](tables/04_bunching_summary.csv), [`04_bunching_50k_bins.csv`](tables/04_bunching_50k_bins.csv)
- Clean H1 window (prior to July 2026 42h cut and Sept 2026 PILA Cotizante 76); COP \$50k constant Dec 2025 bins; missing window `[1.25M, 1.65M)` vs. excess window `[1.65M, 2.15M)`.

| Segment | Missing Mass (k) | Excess Mass (k) | Net Change (k) | Excess/Missing (k) | Missing EPOP (pp) | Excess EPOP (pp) | Net EPOP (pp) | Placebo `[2.5M, 4.5M)` EPOP (pp) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All Occupied | -3,982.2 | +3,904.3 | -77.9 | 0.980 | -9.883 | +9.395 | -0.487 | +1.385 |
| Formal (Pension) | -3,756.5 | +3,056.3 | -700.2 | 0.814 | -9.263 | +7.366 | -1.898 | +0.956 |
| Informal (Non-Pension) | -225.7 | +848.0 | +622.3 | 3.757 | -0.619 | +2.030 | +1.410 | +0.429 |

### 4.2 23-City Kaitz-Index Difference-in-Differences & Event Study (2024-01 to 2026-09)

- Charts: [`04_event_study_bite2025.png`](charts/04_event_study_bite2025.png) | [`04_event_study_kaitz2025.png`](charts/04_event_study_kaitz2025.png)
- Tables: [`04_city_2025_bite_kaitz.csv`](tables/04_city_2025_bite_kaitz.csv) | [`04_did_23city_results.csv`](tables/04_did_23city_results.csv) | [`04_event_study_pretrends.csv`](tables/04_event_study_pretrends.csv) | [`04_event_study_quarterly.csv`](tables/04_event_study_quarterly.csv)
- Sample: Balanced panel of 23 cities × 33 months (`N = 759`), city FE + month FE, SEs clustered by city.
  - `Bite_2025` (share earning `[$1,423.5k, $1,750.9k)` in 2025): ranges from `0.1388` (Quibdó) to `0.3772` (Manizales).
  - `Kaitz_2025` (`SMMLV_2025 / median_wage_2025`): ranges from `0.8259` (Bogotá) to `1.4235` (Sincelejo); 10 of 23 cities bunch exactly at `1.0000`.

| Exposure | Outcome | β H1 2026 (SE) | p H1 | β Q3 2026 (SE) | p Q3 | Pre-Trend F-test p |
|---|---|---:|---:|---:|---:|---:|
| `Bite_2025` | Log Formal Salaried Emp | -0.0841 (0.0965) | 0.384 | -0.0778 (0.2034) | 0.702 | 0.024 |
| `Bite_2025` | Log Priv Formal Salaried Emp | -0.1777 (0.1325) | 0.180 | -0.1497 (0.1857) | 0.420 | — |
| `Bite_2025` | Pension Informality Rate (pp) | -5.0485 (5.5936) | 0.367 | -8.1850 (7.9709) | 0.305 | 0.066 |
| `Bite_2025` | Mean Usual Hours (Priv Sal) | -1.9399 (1.5047) | 0.197 | **-5.4783 (2.0195)** | **0.007** | **0.139** |
| `Bite_2025` | Log Real Median Wage | +0.1104 (0.1384) | 0.425 | +0.0860 (0.1772) | 0.628 | 0.003 |
| `Kaitz_2025` | Log Formal Salaried Emp | **+0.1355 (0.0503)** | **0.007** | +0.0588 (0.0865) | 0.497 | 0.058 |
| `Kaitz_2025` | Log Priv Formal Salaried Emp | **+0.1696 (0.0240)** | **<0.001** | +0.1032 (0.0919) | 0.261 | — |
| `Kaitz_2025` | Pension Informality Rate (pp) | -0.2392 (2.3676) | 0.920 | -0.5096 (2.5818) | 0.844 | 0.466 |
| `Kaitz_2025` | Mean Usual Hours (Priv Sal) | +1.0090 (1.0739) | 0.347 | +1.2554 (1.2705) | 0.323 | <0.001 |
| `Kaitz_2025` | Log Real Mean Wage | +0.0763 (0.0915) | 0.404 | **+0.1167 (0.0578)** | **0.044** | <0.001 (med) |

- **Pre-trend diagnostic:** Joint F-tests on 2024Q1–2025Q3 quarterly leads reject parallel trends for `Kaitz_2025` on hours (`p < 0.001`) and median wages (`p < 0.001`), and for `Bite_2025` on log formal salaried employment (`p = 0.024`) and median wages (`p = 0.003`). `Bite_2025` on private salaried hours (`p = 0.139`) and `Kaitz_2025` on pension informality (`p = 0.466`) do not reject parallel trends.
