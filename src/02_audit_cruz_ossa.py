"""
Step 2: Forensic Audit of Cruz/Pradatos vs. Ossa, Ley 2101 Hours Decomposition,
DDD & Placebo Tests, Real Hourly Wages, and Deflator Consistency (2024-01 to 2026-09).

1. Replicates Pradatos 12-month rolling averages (Sep 2024-Aug 2025 vs. Sep 2025-Aug 2026)
   and Ossa monthly series across bands: exact 1 SMMLV, +/-5% [95-105%], +/-10% [90-110%],
   plus sensitivity isolating 92% (net after 8% payroll deduction) and 114.2% (SMMLV + transport).
2. Decomposes mechanical threshold shift (+23% nominal SMMLV) vs. real wage shifts using
   official DANE CPI (constant Dec 2025 COP), and produces a unified deflator & old-minimum
   consistency table (3 real SMMLV conventions + fixed $1,423,500 Dec 2025 bar vs. $1,449,169).
3. UdeA / Javeriana weighting diagnostic: compares weighted (FEX_C18) vs. unweighted
   formal employment (pension contributors & DANE formal) trends and mean expansion factors.
4. Intensive margin, Ley 2101 simulation, DDD & 2024-2025 Placebo, and Real Hourly Wage:
   - Simulates Ley 2101 statutory caps: min(P6800, 44) in S1-2025, min(P6800, 42) in T3-2025,
     and placebo min(P6800, 46) in S1-2024.
   - Estimates DiD & 3-way DDD on private salaried workers excluding Art. 162 CST exempt
     managers (CIUO-08 Major Group 1, plus top-decile wage robustness): low-wage (<= $1.8M real)
     vs. mid-wage subject to Ley 2101 ($2.2M-$4.0M real), 2026 vs. 2025 and 2025 vs. 2024 placebo.
   - Computes <30h, <40h, and real hourly wage INGLABO_real / (P6800 * 4.33) in S1 & T3 (2024-2026).
"""

from __future__ import annotations

import pathlib
import numpy as np
import openpyxl
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = pathlib.Path(__file__).resolve().parents[1]
PANEL_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
IPC_PATH = ROOT / "data" / "external" / "anex-IPC-Indices-oct2026.xlsx"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"
OUT_TABLES.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

SMMLV = {2024: 1_300_000.0, 2025: 1_423_500.0, 2026: 1_750_905.0}
AUX_TRANS = {2024: 162_000.0, 2025: 200_000.0, 2026: 249_095.0}

MONTH_MAP_ES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
    "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
    "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}

plt.rcParams.update({
    "figure.dpi": 150,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 9.5,
})


def load_cpi_monthly() -> pd.DataFrame:
    wb = openpyxl.load_workbook(IPC_PATH, read_only=True, data_only=True)
    ws = wb["IndicesIPC"]
    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    hdr_idx = None
    for i, r in enumerate(rows):
        if r and str(r[0]).strip().lower() == "mes":
            hdr_idx = i
            break
    if hdr_idx is None:
        raise ValueError("Could not find 'Mes' header row in IndicesIPC")

    years = {}
    for j, val in enumerate(rows[hdr_idx]):
        if j == 0 or val is None:
            continue
        try:
            yr = int(float(str(val).strip()))
            if 2000 <= yr <= 2030:
                years[j] = yr
        except ValueError:
            pass

    records = []
    for r in rows[hdr_idx + 1 : hdr_idx + 15]:
        if not r or r[0] is None:
            continue
        m_name = str(r[0]).strip().lower()
        if m_name not in MONTH_MAP_ES:
            continue
        mo = MONTH_MAP_ES[m_name]
        for j, yr in years.items():
            if j < len(r) and r[j] is not None:
                try:
                    cpi_val = float(str(r[j]).replace(",", "."))
                    records.append({"PER": yr, "MES": mo, "YEAR_MONTH": f"{yr}-{mo:02d}", "CPI": cpi_val})
                except ValueError:
                    pass

    cpi = pd.DataFrame(records).sort_values("YEAR_MONTH").reset_index(drop=True)
    base_val = float(cpi.loc[cpi["YEAR_MONTH"] == "2025-12", "CPI"].iloc[0])
    cpi["CPI_DEC2025"] = cpi["CPI"] / base_val * 100.0
    cpi.to_csv(OUT_TABLES / "02_cpi_monthly_2003_2026.csv", index=False)
    return cpi


def weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not np.any(mask):
        return np.nan
    v = values[mask]
    w = weights[mask]
    idx = np.argsort(v)
    v, w = v[idx], w[idx]
    cum_w = np.cumsum(w)
    cutoff = q * cum_w[-1]
    return float(v[np.searchsorted(cum_w, cutoff)])


def weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not np.any(mask):
        return np.nan
    return float(np.sum(values[mask] * weights[mask]) / np.sum(weights[mask]))


def fast_wls_cluster(
    X: np.ndarray, y: np.ndarray, w: np.ndarray, cluster_ids: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """
    Exact WLS estimator with Stata/statsmodels-equivalent cluster-robust SEs
    clustered by primary sampling unit (DIRECTORIO x month).
    """
    sw = np.sqrt(w)
    Xw = X * sw[:, None]
    yw = y * sw
    XtX_inv = np.linalg.inv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw)
    resid = y - X @ beta
    U = X * (w * resid)[:, None]
    codes, uniques = pd.factorize(cluster_ids, sort=False)
    G = len(uniques)
    N, K = X.shape
    U_cl = np.column_stack([np.bincount(codes, weights=U[:, j], minlength=G) for j in range(K)])
    meat = U_cl.T @ U_cl
    scale = (G / (G - 1.0)) * ((N - 1.0) / (N - K))
    V = scale * (XtX_inv @ meat @ XtX_inv)
    se = np.sqrt(np.maximum(np.diag(V), 0.0))
    tstat = np.where(se > 0, beta / se, 0.0)
    pval = 2.0 * stats.t.sf(np.abs(tstat), df=max(G - 1, 1))
    return beta, se, pval, G


def wls_mean_and_se(y: np.ndarray, w: np.ndarray, cl: np.ndarray) -> tuple[float, float]:
    X = np.ones((len(y), 1), dtype=np.float64)
    b, se, _, _ = fast_wls_cluster(X, y, w, cl)
    return float(b[0]), float(se[0])


def wls_two_sample_diff(
    y0: np.ndarray, w0: np.ndarray, cl0: np.ndarray,
    y1: np.ndarray, w1: np.ndarray, cl1: np.ndarray,
) -> tuple[float, float, float, int]:
    y = np.concatenate([y0, y1])
    w = np.concatenate([w0, w1])
    t = np.concatenate([np.zeros(len(y0)), np.ones(len(y1))])
    cl = np.concatenate([cl0, cl1])
    X = np.column_stack([np.ones(len(y)), t])
    b, se, p, g = fast_wls_cluster(X, y, w, cl)
    return float(b[1]), float(se[1]), float(p[1]), g


def run_ley2101_simulation_and_ddd(occ: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Implements external review Block 2.1, 2.2, 2.3, and 2.4:
      - 2.1: Ley 2101 simulation on private salaried (P6430 == 1)
      - 2.2: DDD excluding Art. 162 CST managers (CIUO-08 Major Group 1, + top decile robustness)
      - 2.3: Placebo S1-2024 vs S1-2025 (cap 47h -> 46h, SMMLV +9.54%) + 3-way DDD
      - 2.4: <30h, <40h, and real hourly wage INGLABO_real / (P6800 * 4.33) in S1 & T3 (2024-2026)
    """
    priv = occ[(occ["P6430"] == 1) & occ["P6800"].notna() & (occ["P6800"] > 0)].copy()
    priv["CL_KEY"] = (
        priv["PER"].astype("int64") * 100_000_000_000
        + priv["MES"].astype("int64") * 1_000_000_000
        + priv["DIRECTORIO"].astype("int64")
    )

    oficio_4d = (
        priv["OFICIO_C8"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
        .str.zfill(4)
    )
    priv["IS_MGR_GG1"] = oficio_4d.str[0] == "1"

    # Monthly p90 of REAL_INGLABO among private salaried workers with positive income
    p90_map = {}
    for ym, g in priv[priv["REAL_INGLABO"] > 0].groupby("YEAR_MONTH"):
        p90_map[ym] = weighted_quantile(
            g["REAL_INGLABO"].to_numpy(dtype=np.float64),
            g["FEX_C18"].to_numpy(dtype=np.float64),
            0.90,
        )
    priv["IS_TOP10_WAGE"] = priv["REAL_INGLABO"] > priv["YEAR_MONTH"].map(p90_map)

    # -------------------------------------------------------------------------
    # 2.1 LEY 2101 COMPLIANCE SIMULATION
    # -------------------------------------------------------------------------
    sim_windows = [
        (
            "S1_2025_vs_2026",
            "S1 (Ene-Jun): 2025 -> 2026",
            ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"],
            ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"],
            46.0, 44.0,
        ),
        (
            "T3_2025_vs_2026",
            "T3 (Jul-Sep): 2025 -> 2026",
            ["2025-07", "2025-08", "2025-09"],
            ["2026-07", "2026-08", "2026-09"],
            44.0, 42.0,
        ),
        (
            "Placebo_S1_2024_vs_2025",
            "Placebo S1 (Ene-Jun): 2024 -> 2025",
            ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06"],
            ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"],
            47.0, 46.0,
        ),
    ]

    sim_groups = [
        ("low_wage_real1800k", "Bajos ingresos (<= $1.8M real)", (priv["REAL_INGLABO"] > 0) & (priv["REAL_INGLABO"] <= 1_800_000.0)),
        ("low_wage_real1800k_excl_gg1", "Bajos ingresos (<= $1.8M real, sin CIUO GG1)", (priv["REAL_INGLABO"] > 0) & (priv["REAL_INGLABO"] <= 1_800_000.0) & (~priv["IS_MGR_GG1"])),
        ("private_salaried_all", "Total asalariados privados", pd.Series(True, index=priv.index)),
        ("private_salaried_excl_gg1", "Total asalariados privados (sin CIUO GG1)", ~priv["IS_MGR_GG1"]),
        ("mid_wage_2200k_4000k_excl_gg1", "Ingresos medios ($2.2M-$4.0M real, sin CIUO GG1)", (priv["REAL_INGLABO"] >= 2_200_000.0) & (priv["REAL_INGLABO"] <= 4_000_000.0) & (~priv["IS_MGR_GG1"])),
    ]

    sim_rows = []
    for w_code, w_lbl, pre_m, post_m, cap_pre, cap_post in sim_windows:
        n_m = float(len(pre_m))
        for g_code, g_lbl, g_mask in sim_groups:
            d0 = priv[priv["YEAR_MONTH"].isin(pre_m) & g_mask]
            d1 = priv[priv["YEAR_MONTH"].isin(post_m) & g_mask]

            h0 = d0["P6800"].to_numpy(dtype=np.float64)
            w0 = d0["FEX_C18"].to_numpy(dtype=np.float64)
            c0 = d0["CL_KEY"].to_numpy()

            h1 = d1["P6800"].to_numpy(dtype=np.float64)
            w1 = d1["FEX_C18"].to_numpy(dtype=np.float64)
            c1 = d1["CL_KEY"].to_numpy()

            # Exact prompt simulation: min(P6800, cap_post) on pre distribution
            h0_sim_full = np.minimum(h0, cap_post)
            # Incremental statutory step simulation: only workers in (cap_post, cap_pre] or capped at cap_pre step down
            h0_sim_step = h0 + (np.minimum(h0, cap_post) - np.minimum(h0, cap_pre))

            m_pre = weighted_mean(h0, w0)
            m_sim_full = weighted_mean(h0_sim_full, w0)
            m_sim_step = weighted_mean(h0_sim_step, w0)
            m_post = weighted_mean(h1, w1)
            pct_gt_cap = float(np.sum(w0[h0 > cap_post]) / np.sum(w0) * 100.0)

            obs_diff, se_obs, p_obs, g_cl = wls_two_sample_diff(h0, w0, c0, h1, w1, c1)
            res_full, se_full, p_full, _ = wls_two_sample_diff(h0_sim_full, w0, c0, h1, w1, c1)
            res_step, se_step, p_step, _ = wls_two_sample_diff(h0_sim_step, w0, c0, h1, w1, c1)

            mech_full = m_sim_full - m_pre
            mech_step = m_sim_step - m_pre
            comp_share = (obs_diff / mech_full * 100.0) if mech_full < 0 else np.nan

            sim_rows.append({
                "window": w_code,
                "window_label": w_lbl,
                "group": g_code,
                "group_label": g_lbl,
                "cap_pre_h": cap_pre,
                "cap_sim_h": cap_post,
                "n_pre": len(d0),
                "n_post": len(d1),
                "n_clusters": g_cl,
                "w_pre_monthly_k": round(float(np.sum(w0) / n_m / 1000.0), 2),
                "w_post_monthly_k": round(float(np.sum(w1) / n_m / 1000.0), 2),
                "pct_above_sim_cap_pre": round(pct_gt_cap, 2),
                "mean_obs_pre": round(m_pre, 3),
                "mean_sim_full_pre": round(m_sim_full, 3),
                "mech_cut_full": round(mech_full, 3),
                "mean_obs_post": round(m_post, 3),
                "obs_diff": round(obs_diff, 3),
                "se_obs_diff": round(se_obs, 3),
                "p_obs_diff": round(p_obs, 4),
                "residual_obs_minus_sim": round(res_full, 3),
                "se_residual": round(se_full, 3),
                "p_residual": round(p_full, 4),
                "implied_compliance_pct": round(comp_share, 1),
                "mean_sim_step_pre": round(m_sim_step, 3),
                "mech_cut_step": round(mech_step, 3),
                "residual_step": round(res_step, 3),
                "se_residual_step": round(se_step, 3),
                "p_residual_step": round(p_step, 4),
            })

    sim_df = pd.DataFrame(sim_rows)
    sim_df.to_csv(OUT_TABLES / "02_hours_ley2101_simulation.csv", index=False)

    # -------------------------------------------------------------------------
    # 2.2 & 2.3 TRIPLE DIFFERENCE (DDD) & PLACEBO 2024 vs 2025
    # -------------------------------------------------------------------------
    priv_pos = priv[priv["REAL_INGLABO"].notna() & (priv["REAL_INGLABO"] > 0)].copy()
    priv_pos["WAGE_BAND"] = np.where(
        priv_pos["REAL_INGLABO"] <= 1_800_000.0,
        "low",
        np.where(
            (priv_pos["REAL_INGLABO"] >= 2_200_000.0) & (priv_pos["REAL_INGLABO"] <= 4_000_000.0),
            "mid",
            "other",
        ),
    )
    priv_pos["LT30"] = (priv_pos["P6800"] < 30.0).astype(np.float64) * 100.0
    priv_pos["LT40"] = (priv_pos["P6800"] < 40.0).astype(np.float64) * 100.0

    ddd_specs = [
        ("excl_ciuo_gg1", "Sin CIUO Gran Grupo 1 (Art. 162 CST)", ~priv_pos["IS_MGR_GG1"]),
        ("excl_ciuo_gg1_and_top10", "Sin CIUO GG1 ni decil superior (>p90)", (~priv_pos["IS_MGR_GG1"]) & (~priv_pos["IS_TOP10_WAGE"])),
        ("excl_top10_only", "Sin decil superior (>p90)", ~priv_pos["IS_TOP10_WAGE"]),
    ]

    ddd_windows = [
        (
            "S1_2026_vs_2025",
            ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"],
            ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"],
        ),
        (
            "T3_2026_vs_2025",
            ["2025-07", "2025-08", "2025-09"],
            ["2026-07", "2026-08", "2026-09"],
        ),
        (
            "Placebo_S1_2025_vs_2024",
            ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06"],
            ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"],
        ),
    ]

    outcomes_ddd = [
        ("P6800", "mean_usual_hours"),
        ("LT30", "lt30_pct"),
        ("LT40", "lt40_pct"),
    ]

    ddd_rows = []
    for sp_code, sp_lbl, sp_mask in ddd_specs:
        # 2-way differences within each window (Low <=1.8M vs Mid 2.2M-4.0M x Post)
        for w_code, pre_m, post_m in ddd_windows:
            sub = priv_pos[
                sp_mask
                & priv_pos["WAGE_BAND"].isin(["low", "mid"])
                & priv_pos["YEAR_MONTH"].isin(pre_m + post_m)
            ].copy()

            tr = (sub["WAGE_BAND"] == "low").to_numpy(dtype=np.float64)
            po = sub["YEAR_MONTH"].isin(post_m).to_numpy(dtype=np.float64)
            tp = tr * po
            w_s = sub["FEX_C18"].to_numpy(dtype=np.float64)
            cl_s = sub["CL_KEY"].to_numpy()

            X_raw = np.column_stack([np.ones(len(sub)), tr, po, tp])
            ym_d = pd.get_dummies(sub["YEAR_MONTH"], drop_first=True, dtype=np.float64).to_numpy()
            dp_d = pd.get_dummies(sub["DPTO"], drop_first=True, dtype=np.float64).to_numpy()
            X_fe = np.column_stack([np.ones(len(sub)), tr, tp, ym_d, dp_d])

            m_l0 = (tr == 1) & (po == 0)
            m_l1 = (tr == 1) & (po == 1)
            m_c0 = (tr == 0) & (po == 0)
            m_c1 = (tr == 0) & (po == 1)

            for y_col, y_name in outcomes_ddd:
                yv = sub[y_col].to_numpy(dtype=np.float64)
                b_r, se_r, p_r, g_cl = fast_wls_cluster(X_raw, yv, w_s, cl_s)
                b_f, se_f, p_f, _ = fast_wls_cluster(X_fe, yv, w_s, cl_s)

                ml0 = weighted_mean(yv[m_l0], w_s[m_l0])
                ml1 = weighted_mean(yv[m_l1], w_s[m_l1])
                mc0 = weighted_mean(yv[m_c0], w_s[m_c0])
                mc1 = weighted_mean(yv[m_c1], w_s[m_c1])

                ddd_rows.append({
                    "spec": sp_code,
                    "spec_label": sp_lbl,
                    "comparison": w_code,
                    "outcome": y_name,
                    "n_total": len(sub),
                    "n_clusters": g_cl,
                    "n_low_pre": int(np.sum(m_l0)),
                    "n_low_post": int(np.sum(m_l1)),
                    "n_mid_pre": int(np.sum(m_c0)),
                    "n_mid_post": int(np.sum(m_c1)),
                    "mean_low_pre": round(ml0, 3),
                    "mean_low_post": round(ml1, 3),
                    "diff_low": round(ml1 - ml0, 3),
                    "mean_mid_pre": round(mc0, 3),
                    "mean_mid_post": round(mc1, 3),
                    "diff_mid": round(mc1 - mc0, 3),
                    "est_raw": round(float(b_r[3]), 3),
                    "se_raw": round(float(se_r[3]), 3),
                    "p_raw": round(float(p_r[3]), 4),
                    "est_fe_month_dpto": round(float(b_f[2]), 3),
                    "se_fe_month_dpto": round(float(se_f[2]), 3),
                    "p_fe_month_dpto": round(float(p_f[2]), 4),
                })

        # Full 3-way DDD: (S1 2026 vs 2025) minus (Placebo S1 2025 vs 2024)
        s1_24 = ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06"]
        s1_25 = ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"]
        s1_26 = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]

        c_pre = priv_pos[sp_mask & priv_pos["WAGE_BAND"].isin(["low", "mid"]) & priv_pos["YEAR_MONTH"].isin(s1_24 + s1_25)].copy()
        c_pre["cohort"] = 0.0
        c_pre["post"] = c_pre["YEAR_MONTH"].isin(s1_25).astype(np.float64)

        c_post = priv_pos[sp_mask & priv_pos["WAGE_BAND"].isin(["low", "mid"]) & priv_pos["YEAR_MONTH"].isin(s1_25 + s1_26)].copy()
        c_post["cohort"] = 1.0
        c_post["post"] = c_post["YEAR_MONTH"].isin(s1_26).astype(np.float64)

        s3 = pd.concat([c_pre, c_post], ignore_index=True)
        tr3 = (s3["WAGE_BAND"] == "low").to_numpy(dtype=np.float64)
        po3 = s3["post"].to_numpy(dtype=np.float64)
        co3 = s3["cohort"].to_numpy(dtype=np.float64)
        ddd_term = tr3 * po3 * co3
        w3 = s3["FEX_C18"].to_numpy(dtype=np.float64)
        cl3 = s3["CL_KEY"].to_numpy()

        X3_raw = np.column_stack([np.ones(len(s3)), tr3, po3, co3, tr3 * po3, tr3 * co3, po3 * co3, ddd_term])
        dp3_d = pd.get_dummies(s3["DPTO"], drop_first=True, dtype=np.float64).to_numpy()
        mo3_d = pd.get_dummies(s3["MES"], drop_first=True, dtype=np.float64).to_numpy()
        X3_fe = np.column_stack([np.ones(len(s3)), tr3, po3, co3, tr3 * po3, tr3 * co3, po3 * co3, ddd_term, mo3_d, dp3_d])

        for y_col, y_name in outcomes_ddd:
            yv3 = s3[y_col].to_numpy(dtype=np.float64)
            b3_r, se3_r, p3_r, g3_cl = fast_wls_cluster(X3_raw, yv3, w3, cl3)
            b3_f, se3_f, p3_f, _ = fast_wls_cluster(X3_fe, yv3, w3, cl3)
            ddd_rows.append({
                "spec": sp_code,
                "spec_label": sp_lbl,
                "comparison": "DDD_3way_S1_26v25_minus_25v24",
                "outcome": y_name,
                "n_total": len(s3),
                "n_clusters": g3_cl,
                "n_low_pre": int(np.sum((tr3 == 1) & (co3 == 0))),
                "n_low_post": int(np.sum((tr3 == 1) & (co3 == 1))),
                "n_mid_pre": int(np.sum((tr3 == 0) & (co3 == 0))),
                "n_mid_post": int(np.sum((tr3 == 0) & (co3 == 1))),
                "mean_low_pre": np.nan,
                "mean_low_post": np.nan,
                "diff_low": np.nan,
                "mean_mid_pre": np.nan,
                "mean_mid_post": np.nan,
                "diff_mid": np.nan,
                "est_raw": round(float(b3_r[7]), 3),
                "se_raw": round(float(se3_r[7]), 3),
                "p_raw": round(float(p3_r[7]), 4),
                "est_fe_month_dpto": round(float(b3_f[7]), 3),
                "se_fe_month_dpto": round(float(se3_f[7]), 3),
                "p_fe_month_dpto": round(float(p3_f[7]), 4),
            })

    ddd_df = pd.DataFrame(ddd_rows)
    ddd_df.to_csv(OUT_TABLES / "02_hours_ddd_placebo.csv", index=False)

    # -------------------------------------------------------------------------
    # 2.4 PART-TIME MARGIN (<30h, <40h) & REAL HOURLY WAGE (2024-2026, S1 & T3)
    # -------------------------------------------------------------------------
    priv_pos["REAL_HOURLY_WAGE"] = priv_pos["REAL_INGLABO"] / (priv_pos["P6800"] * 4.33)

    hw_periods = [
        ("S1", 2024, ["2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06"]),
        ("S1", 2025, ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"]),
        ("S1", 2026, ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]),
        ("T3", 2024, ["2024-07", "2024-08", "2024-09"]),
        ("T3", 2025, ["2025-07", "2025-08", "2025-09"]),
        ("T3", 2026, ["2026-07", "2026-08", "2026-09"]),
    ]

    hw_groups = [
        ("low_wage_real1800k", "Bajos ingresos (<= $1.8M real)", priv_pos["REAL_INGLABO"] <= 1_800_000.0),
        ("private_salaried_all", "Total asalariados privados", pd.Series(True, index=priv_pos.index)),
    ]

    hw_cache: dict[tuple[str, str, int], pd.DataFrame] = {}
    hw_rows = []

    for g_code, g_lbl, g_mask in hw_groups:
        for win, yr, m_list in hw_periods:
            sub = priv_pos[g_mask & priv_pos["YEAR_MONTH"].isin(m_list)].copy()
            hw_cache[(g_code, win, yr)] = sub

            w = sub["FEX_C18"].to_numpy(dtype=np.float64)
            cl = sub["CL_KEY"].to_numpy()
            h = sub["P6800"].to_numpy(dtype=np.float64)
            lt30 = sub["LT30"].to_numpy(dtype=np.float64)
            lt40 = sub["LT40"].to_numpy(dtype=np.float64)
            rw_m = sub["REAL_INGLABO"].to_numpy(dtype=np.float64)
            hw = sub["REAL_HOURLY_WAGE"].to_numpy(dtype=np.float64)

            mean_hw, se_hw = wls_mean_and_se(hw, w, cl)
            med_hw = weighted_quantile(hw, w, 0.50)
            mean_h, se_h = wls_mean_and_se(h, w, cl)
            mean_lt30, se_lt30 = wls_mean_and_se(lt30, w, cl)
            mean_lt40, se_lt40 = wls_mean_and_se(lt40, w, cl)

            row: dict[str, object] = {
                "group": g_code,
                "group_label": g_lbl,
                "window": win,
                "year": yr,
                "period": f"{win}-{yr}",
                "n_obs": len(sub),
                "w_monthly_k": round(float(np.sum(w) / len(m_list) / 1000.0), 2),
                "mean_usual_h": round(mean_h, 2),
                "se_usual_h": round(se_h, 3),
                "lt30_pct": round(mean_lt30, 2),
                "se_lt30_pct": round(se_lt30, 3),
                "lt40_pct": round(mean_lt40, 2),
                "se_lt40_pct": round(se_lt40, 3),
                "mean_real_monthly_wage": round(weighted_mean(rw_m, w), 0),
                "mean_real_hourly_wage": round(mean_hw, 1),
                "se_real_hourly_wage": round(se_hw, 1),
                "median_real_hourly_wage": round(med_hw, 1),
            }

            if (g_code, win, yr - 1) in hw_cache:
                prev = hw_cache[(g_code, win, yr - 1)]
                w0 = prev["FEX_C18"].to_numpy(dtype=np.float64)
                cl0 = prev["CL_KEY"].to_numpy()
                hw0 = prev["REAL_HOURLY_WAGE"].to_numpy(dtype=np.float64)
                lt30_0 = prev["LT30"].to_numpy(dtype=np.float64)
                lt40_0 = prev["LT40"].to_numpy(dtype=np.float64)

                d_hw, se_dhw, p_dhw, _ = wls_two_sample_diff(hw0, w0, cl0, hw, w, cl)
                d_30, se_d30, p_d30, _ = wls_two_sample_diff(lt30_0, w0, cl0, lt30, w, cl)
                d_40, se_d40, p_d40, _ = wls_two_sample_diff(lt40_0, w0, cl0, lt40, w, cl)
                med_hw0 = weighted_quantile(hw0, w0, 0.50)
                mean_hw0 = weighted_mean(hw0, w0)

                row["yoy_hourly_mean_diff"] = round(d_hw, 1)
                row["se_yoy_hourly_diff"] = round(se_dhw, 1)
                row["p_yoy_hourly_diff"] = round(p_dhw, 4)
                row["yoy_hourly_mean_pct"] = round((mean_hw / mean_hw0 - 1.0) * 100.0, 2)
                row["yoy_hourly_median_pct"] = round((med_hw / med_hw0 - 1.0) * 100.0, 2)
                row["yoy_lt30_pp"] = round(d_30, 2)
                row["se_yoy_lt30"] = round(se_d30, 3)
                row["p_yoy_lt30"] = round(p_d30, 4)
                row["yoy_lt40_pp"] = round(d_40, 2)
                row["se_yoy_lt40"] = round(se_d40, 3)
                row["p_yoy_lt40"] = round(p_d40, 4)
            else:
                for k in [
                    "yoy_hourly_mean_diff", "se_yoy_hourly_diff", "p_yoy_hourly_diff",
                    "yoy_hourly_mean_pct", "yoy_hourly_median_pct",
                    "yoy_lt30_pp", "se_yoy_lt30", "p_yoy_lt30",
                    "yoy_lt40_pp", "se_yoy_lt40", "p_yoy_lt40",
                ]:
                    row[k] = np.nan
            hw_rows.append(row)

    hw_df = pd.DataFrame(hw_rows)
    hw_df.to_csv(OUT_TABLES / "02_hourly_wage.csv", index=False)

    return sim_df, ddd_df, hw_df


def run_deflactor_and_smmlv_consistency(cpi: pd.DataFrame, pos: pd.DataFrame) -> pd.DataFrame:
    """
    Implements Block 2.5: Unified table of (A) the 3 real SMMLV increase conventions and
    (B) occupied workers below the old minimum under a single fixed Dec 2025 COP bar
    ($1,423,500) vs. the Jan-Sep 2025 mean real SMMLV ($1,449,169).
    """
    cpi_idx = dict(zip(cpi["YEAR_MONTH"], cpi["CPI"]))
    cpi_d25 = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    # Convention (a): vs. Dec 2025 annual CPI (5.10%)
    ipc_dec25_exact = (cpi_idx["2025-12"] / cpi_idx["2024-12"] - 1.0) * 100.0  # 5.1008%
    real_hike_dec25_pub = (SMMLV[2026] / SMMLV[2025]) / 1.0510 - 1.0
    real_hike_dec25_exact = (SMMLV[2026] / SMMLV[2025]) / (cpi_idx["2025-12"] / cpi_idx["2024-12"]) - 1.0

    # Convention (b): Mean real SMMLV Jan-Sep 2026 vs Jan-Sep 2025 in Dec 2025 COP
    g25 = pos[(pos["YEAR_MONTH"] >= "2025-01") & (pos["YEAR_MONTH"] <= "2025-09")].copy()
    g26 = pos[(pos["YEAR_MONTH"] >= "2026-01") & (pos["YEAR_MONTH"] <= "2026-09")].copy()
    g24 = pos[(pos["YEAR_MONTH"] >= "2024-01") & (pos["YEAR_MONTH"] <= "2024-09")].copy()

    t25_w = float(np.average(g25["SMMLV"] / (g25["CPI_DEC2025"] / 100.0), weights=g25["FEX_C18"]))
    t26_w = float(np.average(g26["SMMLV"] / (g26["CPI_DEC2025"] / 100.0), weights=g26["FEX_C18"]))
    real_hike_jansep = t26_w / t25_w - 1.0

    # Convention (c): Real at Oct 2026 (annual IPC Oct 2026 = 6.30%; YTD Dec 2025->Oct 2026 = 5.94%)
    ipc_oct26_yoy_exact = (cpi_idx["2026-10"] / cpi_idx["2025-10"] - 1.0) * 100.0  # 6.2994%
    ipc_oct26_ytd_exact = (cpi_idx["2026-10"] / cpi_idx["2025-12"] - 1.0) * 100.0  # 5.9434%
    sm25_oct25_real = SMMLV[2025] / (cpi_d25["2025-10"] / 100.0)
    sm26_oct26_real = SMMLV[2026] / (cpi_d25["2026-10"] / 100.0)
    real_hike_oct26_yoy_pub = (SMMLV[2026] / SMMLV[2025]) / 1.0630 - 1.0
    real_hike_oct26_yoy_exact = sm26_oct26_real / sm25_oct25_real - 1.0
    real_hike_oct26_vs_dec25 = sm26_oct26_real / SMMLV[2025] - 1.0

    rows = [
        {
            "section": "A_SMMLV_Real_Conventions",
            "metric_id": "conv_a_ipc_dic2025_510",
            "description": "(a) Aumento real SMMLV ex ante contra IPC anual dic. 2025 (5,10 %)",
            "base_smmlv_cop": round(SMMLV[2025], 0),
            "target_smmlv_cop": round(SMMLV[2026] / 1.0510, 0),
            "deflator_pct": round(ipc_dec25_exact, 2),
            "real_increase_pct": round(real_hike_dec25_pub * 100.0, 2),
            "exact_index_increase_pct": round(real_hike_dec25_exact * 100.0, 2),
            "share_bar_1423k_pct": np.nan,
            "count_bar_1423k_k": np.nan,
            "share_bar_1449k_pct": np.nan,
            "count_bar_1449k_k": np.nan,
            "diff_1449k_minus_1423k_pp": np.nan,
            "diff_1449k_minus_1423k_k": np.nan,
            "n_obs": np.nan,
            "se_pct": np.nan,
            "p_value": np.nan,
        },
        {
            "section": "A_SMMLV_Real_Conventions",
            "metric_id": "conv_b_jansep_2026_vs_2025_dec25cop",
            "description": "(b) Aumento real SMMLV promedio ene.-sep. 2026 vs. ene.-sep. 2025 (pesos dic. 2025)",
            "base_smmlv_cop": round(t25_w, 0),
            "target_smmlv_cop": round(t26_w, 0),
            "deflator_pct": round(((SMMLV[2026] / SMMLV[2025]) / (t26_w / t25_w) - 1.0) * 100.0, 2),
            "real_increase_pct": round(real_hike_jansep * 100.0, 2),
            "exact_index_increase_pct": round(real_hike_jansep * 100.0, 2),
            "share_bar_1423k_pct": np.nan,
            "count_bar_1423k_k": np.nan,
            "share_bar_1449k_pct": np.nan,
            "count_bar_1449k_k": np.nan,
            "diff_1449k_minus_1423k_pp": np.nan,
            "diff_1449k_minus_1423k_k": np.nan,
            "n_obs": len(g25) + len(g26),
            "se_pct": np.nan,
            "p_value": np.nan,
        },
        {
            "section": "A_SMMLV_Real_Conventions",
            "metric_id": "conv_c_oct2026_yoy_ipc630",
            "description": "(c) Aumento real SMMLV a oct. 2026 interanual (IPC anual oct. 2026 = 6,30 %)",
            "base_smmlv_cop": round(sm25_oct25_real, 0),
            "target_smmlv_cop": round(sm26_oct26_real, 0),
            "deflator_pct": round(ipc_oct26_yoy_exact, 2),
            "real_increase_pct": round(real_hike_oct26_yoy_pub * 100.0, 2),
            "exact_index_increase_pct": round(real_hike_oct26_yoy_exact * 100.0, 2),
            "share_bar_1423k_pct": np.nan,
            "count_bar_1423k_k": np.nan,
            "share_bar_1449k_pct": np.nan,
            "count_bar_1449k_k": np.nan,
            "diff_1449k_minus_1423k_pp": np.nan,
            "diff_1449k_minus_1423k_k": np.nan,
            "n_obs": np.nan,
            "se_pct": np.nan,
            "p_value": np.nan,
        },
        {
            "section": "A_SMMLV_Real_Conventions",
            "metric_id": "conv_c_alt_oct2026_ytd_vs_dic2025",
            "description": "(c-nota) Poder adquisitivo SMMLV oct. 2026 vs. dic. 2025 (IPC año corrido 5,94 %)",
            "base_smmlv_cop": round(SMMLV[2025], 0),
            "target_smmlv_cop": round(sm26_oct26_real, 0),
            "deflator_pct": round(ipc_oct26_ytd_exact, 2),
            "real_increase_pct": round(real_hike_oct26_vs_dec25 * 100.0, 2),
            "exact_index_increase_pct": round(real_hike_oct26_vs_dec25 * 100.0, 2),
            "share_bar_1423k_pct": np.nan,
            "count_bar_1423k_k": np.nan,
            "share_bar_1449k_pct": np.nan,
            "count_bar_1449k_k": np.nan,
            "diff_1449k_minus_1423k_pp": np.nan,
            "diff_1449k_minus_1423k_k": np.nan,
            "n_obs": np.nan,
            "se_pct": np.nan,
            "p_value": np.nan,
        },
    ]

    # Section B: Fixed bar $1,423,500 (Dec 2025 COP) vs $1,449,169 (mean real SMMLV Jan-Sep 2025)
    bar_fixed = 1_423_500.0
    bar_avg25 = t25_w  # 1,449,169.0

    pos_cl = pos.copy()
    pos_cl["CL_KEY"] = (
        pos_cl["PER"].astype("int64") * 100_000_000_000
        + pos_cl["MES"].astype("int64") * 1_000_000_000
        + pos_cl["DIRECTORIO"].astype("int64")
    )

    period_defs = [
        ("JanSep_2024", "Ene.-Sep. 2024 (ocupados con INGLABO > 0)", pos_cl[(pos_cl["YEAR_MONTH"] >= "2024-01") & (pos_cl["YEAR_MONTH"] <= "2024-09")], 9.0),
        ("JanSep_2025", "Ene.-Sep. 2025 (ocupados con INGLABO > 0)", pos_cl[(pos_cl["YEAR_MONTH"] >= "2025-01") & (pos_cl["YEAR_MONTH"] <= "2025-09")], 9.0),
        ("JanSep_2026", "Ene.-Sep. 2026 (ocupados con INGLABO > 0)", pos_cl[(pos_cl["YEAR_MONTH"] >= "2026-01") & (pos_cl["YEAR_MONTH"] <= "2026-09")], 9.0),
    ]

    cache_b = {}
    for p_id, p_desc, sub, n_m in period_defs:
        w = sub["FEX_C18"].to_numpy(dtype=np.float64)
        r = sub["REAL_INGLABO"].to_numpy(dtype=np.float64)
        cl = sub["CL_KEY"].to_numpy()
        y_1423 = (r < bar_fixed).astype(np.float64) * 100.0
        y_1449 = (r < bar_avg25).astype(np.float64) * 100.0
        sh_1423, se_1423 = wls_mean_and_se(y_1423, w, cl)
        sh_1449, _ = wls_mean_and_se(y_1449, w, cl)
        cnt_1423 = float(np.sum(w[r < bar_fixed]) / n_m / 1000.0)
        cnt_1449 = float(np.sum(w[r < bar_avg25]) / n_m / 1000.0)
        cache_b[p_id] = (y_1423, y_1449, w, cl, cnt_1423, cnt_1449)

        rows.append({
            "section": "B_Fixed_Bar_1423500_vs_1449169",
            "metric_id": p_id,
            "description": p_desc,
            "base_smmlv_cop": bar_fixed,
            "target_smmlv_cop": round(bar_avg25, 0),
            "deflator_pct": np.nan,
            "real_increase_pct": np.nan,
            "exact_index_increase_pct": np.nan,
            "share_bar_1423k_pct": round(sh_1423, 2),
            "count_bar_1423k_k": round(cnt_1423, 1),
            "share_bar_1449k_pct": round(sh_1449, 2),
            "count_bar_1449k_k": round(cnt_1449, 1),
            "diff_1449k_minus_1423k_pp": round(sh_1449 - sh_1423, 2),
            "diff_1449k_minus_1423k_k": round(cnt_1449 - cnt_1423, 1),
            "n_obs": len(sub),
            "se_pct": round(se_1423, 3),
            "p_value": np.nan,
        })

    # YoY change Jan-Sep 2026 vs Jan-Sep 2025 under both bars
    y25_1423, y25_1449, w25, cl25, c25_1423, c25_1449 = cache_b["JanSep_2025"]
    y26_1423, y26_1449, w26, cl26, c26_1423, c26_1449 = cache_b["JanSep_2026"]
    d_1423, se_d1423, p_d1423, _ = wls_two_sample_diff(y25_1423, w25, cl25, y26_1423, w26, cl26)
    d_1449, se_d1449, p_d1449, _ = wls_two_sample_diff(y25_1449, w25, cl25, y26_1449, w26, cl26)

    rows.append({
        "section": "B_Fixed_Bar_1423500_vs_1449169",
        "metric_id": "YoY_Diff_JanSep_2026_vs_2025",
        "description": "Cambio interanual ene.-sep. 2026 vs. 2025 (vara fija $1.423.500 vs. $1.449.169)",
        "base_smmlv_cop": bar_fixed,
        "target_smmlv_cop": round(bar_avg25, 0),
        "deflator_pct": np.nan,
        "real_increase_pct": np.nan,
        "exact_index_increase_pct": np.nan,
        "share_bar_1423k_pct": round(d_1423, 2),
        "count_bar_1423k_k": round(c26_1423 - c25_1423, 1),
        "share_bar_1449k_pct": round(d_1449, 2),
        "count_bar_1449k_k": round(c26_1449 - c25_1449, 1),
        "diff_1449k_minus_1423k_pp": round(d_1449 - d_1423, 2),
        "diff_1449k_minus_1423k_k": round((c26_1449 - c25_1449) - (c26_1423 - c25_1423), 1),
        "n_obs": len(w25) + len(w26),
        "se_pct": round(se_d1423, 3),
        "p_value": round(p_d1423, 4),
    })

    cons_df = pd.DataFrame(rows)
    cons_df.to_csv(OUT_TABLES / "02_deflactor_and_smmlv_consistency.csv", index=False)
    return cons_df


def main() -> None:
    print("=" * 85)
    print("STEP 2: FORENSIC AUDIT, LEY 2101 SIMULATION, DDD/PLACEBO, & DEFLATOR CONSISTENCY")
    print("=" * 85)

    cpi = load_cpi_monthly()
    cpi_map = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    cols = [
        "YEAR_MONTH", "PER", "MES", "DPTO", "DIRECTORIO", "FEX_C18", "OCI",
        "INGLABO", "P6500", "P6585S2A1", "P6430", "P6800", "P6850",
        "P6920", "OFICIO_C8", "FORMAL_DANE", "PENSION_COTIZ",
    ]
    df = pd.read_parquet(PANEL_PATH, columns=cols)
    occ = df[df["OCI"] == 1].copy()
    del df

    occ["SMMLV"] = occ["PER"].map(SMMLV)
    occ["SMMLV_AUX"] = occ["PER"].map(lambda y: SMMLV[y] + AUX_TRANS[y])
    occ["CPI_DEC2025"] = occ["YEAR_MONTH"].map(cpi_map)
    occ["REAL_INGLABO"] = occ["INGLABO"] / (occ["CPI_DEC2025"] / 100.0)
    occ["RATIO_SMMLV"] = occ["INGLABO"] / occ["SMMLV"]
    occ["DATE"] = pd.to_datetime(occ["YEAR_MONTH"] + "-01")

    pos = occ[occ["INGLABO"].notna() & (occ["INGLABO"] > 0)].copy()

    # -------------------------------------------------------------------------
    # PART 1: OSSA MONTHLY SERIES & SENSITIVITY BANDS + PRADATOS 12M ROLLING
    # -------------------------------------------------------------------------
    monthly_rows = []
    for ym, g in pos.groupby("YEAR_MONTH", sort=True):
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        w_tot = np.sum(w)
        r = g["RATIO_SMMLV"].to_numpy(dtype=np.float64)
        ing = g["INGLABO"].to_numpy(dtype=np.float64)
        real_ing = g["REAL_INGLABO"].to_numpy(dtype=np.float64)
        sm = float(g["SMMLV"].iloc[0])
        cpi_idx = float(g["CPI_DEC2025"].iloc[0])

        def sh(cond):
            return float(np.sum(w[cond]) / w_tot * 100.0)

        def cnt(cond):
            return float(np.sum(w[cond]) / 1000.0)

        exact_eq = np.abs(ing - sm) <= 1000.0
        b5_lt = r < 0.95
        b5_eq = (r >= 0.95) & (r <= 1.05)
        b5_gt = r > 1.05
        b10_lt = r < 0.90
        b10_eq = (r >= 0.90) & (r <= 1.10)
        b10_gt = r > 1.10

        s_lt90 = r < 0.90
        s_90_94 = (r >= 0.90) & (r < 0.94)
        s_94_98 = (r >= 0.94) & (r < 0.98)
        s_98_102 = (r >= 0.98) & (r <= 1.02)
        s_102_110 = (r > 1.02) & (r <= 1.10)
        s_110_117 = (r > 1.10) & (r <= 1.17)
        s_gt117 = r > 1.17

        real_lt_1423k = real_ing < 1_423_500.0
        real_1423k_1680k = (real_ing >= 1_423_500.0) & (real_ing < 1_680_000.0)
        real_ge_1680k = real_ing >= 1_680_000.0

        monthly_rows.append({
            "YEAR_MONTH": ym,
            "n_pos_inglabo": len(g),
            "w_pos_inglabo_k": round(w_tot / 1000.0, 2),
            "SMMLV": sm,
            "CPI_DEC2025": round(cpi_idx, 3),
            "REAL_SMMLV_DEC2025": round(sm / (cpi_idx / 100.0), 0),
            "exact_lt_pct": round(sh(ing < sm - 1000.0), 2),
            "exact_eq_pct": round(sh(exact_eq), 2),
            "exact_gt_pct": round(sh(ing > sm + 1000.0), 2),
            "exact_lt_k": round(cnt(ing < sm - 1000.0), 1),
            "exact_eq_k": round(cnt(exact_eq), 1),
            "exact_gt_k": round(cnt(ing > sm + 1000.0), 1),
            "b5_lt_pct": round(sh(b5_lt), 2),
            "b5_eq_pct": round(sh(b5_eq), 2),
            "b5_gt_pct": round(sh(b5_gt), 2),
            "b5_lt_k": round(cnt(b5_lt), 1),
            "b5_eq_k": round(cnt(b5_eq), 1),
            "b5_gt_k": round(cnt(b5_gt), 1),
            "b10_lt_pct": round(sh(b10_lt), 2),
            "b10_eq_pct": round(sh(b10_eq), 2),
            "b10_gt_pct": round(sh(b10_gt), 2),
            "b10_lt_k": round(cnt(b10_lt), 1),
            "b10_eq_k": round(cnt(b10_eq), 1),
            "b10_gt_k": round(cnt(b10_gt), 1),
            "sens_lt90_pct": round(sh(s_lt90), 2),
            "sens_90_94_net_pct": round(sh(s_90_94), 2),
            "sens_94_98_pct": round(sh(s_94_98), 2),
            "sens_98_102_smmlv_pct": round(sh(s_98_102), 2),
            "sens_102_110_pct": round(sh(s_102_110), 2),
            "sens_110_117_aux_pct": round(sh(s_110_117), 2),
            "sens_gt117_pct": round(sh(s_gt117), 2),
            "real_lt_1423k_pct": round(sh(real_lt_1423k), 2),
            "real_lt_1423k_k": round(cnt(real_lt_1423k), 1),
            "real_1423k_1680k_pct": round(sh(real_1423k_1680k), 2),
            "real_ge_1680k_pct": round(sh(real_ge_1680k), 2),
            "real_median_inglabo": round(weighted_quantile(real_ing, w, 0.50), 0),
            "real_mean_inglabo": round(weighted_mean(real_ing, w), 0),
        })

    m_df = pd.DataFrame(monthly_rows)
    m_df.to_csv(OUT_TABLES / "02_ossa_monthly_bands.csv", index=False)

    p1_mask = (m_df["YEAR_MONTH"] >= "2024-09") & (m_df["YEAR_MONTH"] <= "2025-08")
    p2_mask = (m_df["YEAR_MONTH"] >= "2025-09") & (m_df["YEAR_MONTH"] <= "2026-08")
    c1_mask = (m_df["YEAR_MONTH"] >= "2025-01") & (m_df["YEAR_MONTH"] <= "2025-09")
    c2_mask = (m_df["YEAR_MONTH"] >= "2026-01") & (m_df["YEAR_MONTH"] <= "2026-09")

    summary_cols = [
        "w_pos_inglabo_k",
        "exact_lt_pct", "exact_eq_pct", "exact_gt_pct",
        "b5_lt_pct", "b5_eq_pct", "b5_gt_pct",
        "b10_lt_pct", "b10_eq_pct", "b10_gt_pct",
        "sens_90_94_net_pct", "sens_98_102_smmlv_pct", "sens_110_117_aux_pct",
        "real_lt_1423k_pct", "real_lt_1423k_k", "real_1423k_1680k_pct", "real_ge_1680k_pct",
        "real_median_inglabo", "real_mean_inglabo",
    ]
    pradatos_tbl = pd.DataFrame({
        "Sep24_Aug25_12m": m_df.loc[p1_mask, summary_cols].mean(),
        "Sep25_Aug26_12m": m_df.loc[p2_mask, summary_cols].mean(),
        "Diff_12m_Rolling": m_df.loc[p2_mask, summary_cols].mean() - m_df.loc[p1_mask, summary_cols].mean(),
        "JanSep25_9m": m_df.loc[c1_mask, summary_cols].mean(),
        "JanSep26_9m": m_df.loc[c2_mask, summary_cols].mean(),
        "Diff_JanSep_YoY": m_df.loc[c2_mask, summary_cols].mean() - m_df.loc[c1_mask, summary_cols].mean(),
    }).round(2)
    pradatos_tbl.to_csv(OUT_TABLES / "02_pradatos_vs_ossa_summary.csv")

    # -------------------------------------------------------------------------
    # PART 2: MECHANICAL VS. REAL-WAGE DECOMPOSITION & DEFLATOR CONSISTENCY
    # -------------------------------------------------------------------------
    g25 = pos[(pos["YEAR_MONTH"] >= "2025-01") & (pos["YEAR_MONTH"] <= "2025-09")]
    g26 = pos[(pos["YEAR_MONTH"] >= "2026-01") & (pos["YEAR_MONTH"] <= "2026-09")]

    w25 = g25["FEX_C18"].to_numpy(dtype=np.float64)
    w26 = g26["FEX_C18"].to_numpy(dtype=np.float64)
    r25 = g25["REAL_INGLABO"].to_numpy(dtype=np.float64)
    r26 = g26["REAL_INGLABO"].to_numpy(dtype=np.float64)

    t25 = float(np.average(g25["SMMLV"] / (g25["CPI_DEC2025"] / 100.0), weights=w25))
    t26 = float(np.average(g26["SMMLV"] / (g26["CPI_DEC2025"] / 100.0), weights=w26))

    f25_t25 = float(np.sum(w25[r25 < t25]) / np.sum(w25) * 100.0)
    f25_t26 = float(np.sum(w25[r25 < t26]) / np.sum(w25) * 100.0)
    f26_t25 = float(np.sum(w26[r26 < t25]) / np.sum(w26) * 100.0)
    f26_t26 = float(np.sum(w26[r26 < t26]) / np.sum(w26) * 100.0)

    total_change = f26_t26 - f25_t25
    mech_effect = 0.5 * ((f25_t26 - f25_t25) + (f26_t26 - f26_t25))
    real_wage_effect = 0.5 * ((f26_t25 - f25_t25) + (f26_t26 - f25_t26))

    decomp_df = pd.DataFrame([
        {"metric": "Mean Real SMMLV Jan-Sep 2025 (Dec 2025 COP)", "value": round(t25, 0)},
        {"metric": "Mean Real SMMLV Jan-Sep 2026 (Dec 2025 COP)", "value": round(t26, 0)},
        {"metric": "Real SMMLV increase (%)", "value": round((t26 / t25 - 1) * 100, 2)},
        {"metric": "F_2025(< T_2025) [% below 2025 SMMLV in 2025]", "value": round(f25_t25, 2)},
        {"metric": "F_2025(< T_2026) [2025 workers below 2026 real SMMLV]", "value": round(f25_t26, 2)},
        {"metric": "F_2026(< T_2025) [2026 workers below 2025 real SMMLV]", "value": round(f26_t25, 2)},
        {"metric": "F_2026(< T_2026) [% below 2026 SMMLV in 2026]", "value": round(f26_t26, 2)},
        {"metric": "Observed shift in <1 SMMLV (pp)", "value": round(total_change, 2)},
        {"metric": "Mechanical threshold shift component (pp)", "value": round(mech_effect, 2)},
        {"metric": "Real wage distribution shift component (pp)", "value": round(real_wage_effect, 2)},
    ])
    decomp_df.to_csv(OUT_TABLES / "02_mechanical_vs_real_decomposition.csv", index=False)

    cons_df = run_deflactor_and_smmlv_consistency(cpi, pos)
    print("\n--- Block 2.5: Deflator & Old-SMMLV Consistency Table ---")
    print(cons_df.to_string(index=False))

    # -------------------------------------------------------------------------
    # PART 3: UDEA / JAVERIANA WEIGHTING DIAGNOSTIC (WEIGHTED VS UNWEIGHTED)
    # -------------------------------------------------------------------------
    w_rows = []
    for ym, g in occ.groupby("YEAR_MONTH", sort=True):
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        p_cot = (g["PENSION_COTIZ"] == 1).to_numpy()
        f_dane = (g["FORMAL_DANE"] == 1).to_numpy()
        sal_priv = (g["P6430"] == 1).to_numpy()

        w_tot = np.sum(w)
        n_tot = len(g)

        w_rows.append({
            "YEAR_MONTH": ym,
            "n_occ": n_tot,
            "w_occ_k": round(w_tot / 1000.0, 2),
            "pension_formal_w_pct": round(float(np.sum(w[p_cot]) / w_tot * 100.0), 2),
            "pension_formal_unw_pct": round(float(np.mean(p_cot) * 100.0), 2),
            "pension_gap_w_minus_unw_pp": round(float((np.sum(w[p_cot]) / w_tot - np.mean(p_cot)) * 100.0), 2),
            "dane_formal_w_pct": round(float(np.sum(w[f_dane]) / w_tot * 100.0), 2),
            "dane_formal_unw_pct": round(float(np.mean(f_dane) * 100.0), 2),
            "pension_formal_w_k": round(float(np.sum(w[p_cot]) / 1000.0), 2),
            "pension_formal_unw_n": int(np.sum(p_cot)),
            "mean_fex_pension_formal": round(float(np.mean(w[p_cot])), 2),
            "mean_fex_pension_informal": round(float(np.mean(w[~p_cot])), 2),
            "fex_ratio_formal_to_informal": round(float(np.mean(w[p_cot]) / np.mean(w[~p_cot])), 4),
            "priv_sal_formal_w_k": round(float(np.sum(w[sal_priv & p_cot]) / 1000.0), 2),
            "priv_sal_formal_unw_n": int(np.sum(sal_priv & p_cot)),
        })

    w_df = pd.DataFrame(w_rows)
    w_df["pension_formal_w_yoy_pct"] = (w_df["pension_formal_w_k"] / w_df["pension_formal_w_k"].shift(12) - 1) * 100
    w_df["pension_formal_unw_yoy_pct"] = (w_df["pension_formal_unw_n"] / w_df["pension_formal_unw_n"].shift(12) - 1) * 100
    w_df["pension_rate_w_yoy_pp"] = w_df["pension_formal_w_pct"] - w_df["pension_formal_w_pct"].shift(12)
    w_df["pension_rate_unw_yoy_pp"] = w_df["pension_formal_unw_pct"] - w_df["pension_formal_unw_pct"].shift(12)
    w_df.to_csv(OUT_TABLES / "02_weighting_diagnostic.csv", index=False)

    # -------------------------------------------------------------------------
    # PART 4: INTENSIVE MARGIN MONTHLY SERIES + LEY 2101 SIM, DDD & HOURLY WAGE
    # -------------------------------------------------------------------------
    h_rows = []
    for ym, g in occ.groupby("YEAR_MONTH", sort=True):
        groups = {
            "all_occupied": g,
            "private_salaried": g[g["P6430"] == 1],
            "low_wage_sal_125smmlv": g[(g["P6430"] == 1) & (g["INGLABO"] > 0) & (g["INGLABO"] <= 1.25 * g["SMMLV"])],
            "low_wage_sal_real1800k": g[(g["P6430"] == 1) & (g["REAL_INGLABO"] > 0) & (g["REAL_INGLABO"] <= 1_800_000.0)],
        }
        row = {"YEAR_MONTH": ym}
        for gname, sub in groups.items():
            w = sub["FEX_C18"].to_numpy(dtype=np.float64)
            h_usual = sub["P6800"].to_numpy(dtype=np.float64)
            h_actual = sub["P6850"].to_numpy(dtype=np.float64)
            rw = sub["REAL_INGLABO"].to_numpy(dtype=np.float64)

            m_u = np.isfinite(h_usual) & (h_usual > 0)
            m_a = np.isfinite(h_actual) & (h_actual >= 0)
            m_hw = m_u & np.isfinite(rw) & (rw > 0)

            row[f"{gname}_mean_usual_h"] = round(weighted_mean(h_usual[m_u], w[m_u]), 2)
            row[f"{gname}_med_usual_h"] = round(weighted_quantile(h_usual[m_u], w[m_u], 0.50), 1)
            row[f"{gname}_lt30_usual_pct"] = round(float(np.sum(w[m_u & (h_usual < 30)]) / np.sum(w[m_u]) * 100.0), 2)
            row[f"{gname}_lt40_usual_pct"] = round(float(np.sum(w[m_u & (h_usual < 40)]) / np.sum(w[m_u]) * 100.0), 2)
            row[f"{gname}_mean_actual_h"] = round(weighted_mean(h_actual[m_a], w[m_a]), 2)
            row[f"{gname}_lt30_actual_pct"] = round(float(np.sum(w[m_a & (h_actual < 30)]) / np.sum(w[m_a]) * 100.0), 2)

            hw_vals = rw[m_hw] / (h_usual[m_hw] * 4.33)
            row[f"{gname}_mean_real_hourly_wage"] = round(weighted_mean(hw_vals, w[m_hw]), 1)
            row[f"{gname}_med_real_hourly_wage"] = round(weighted_quantile(hw_vals, w[m_hw], 0.50), 1)
        h_rows.append(row)

    h_df = pd.DataFrame(h_rows)
    h_df.to_csv(OUT_TABLES / "02_intensive_margin_hours.csv", index=False)

    sim_df, ddd_df, hw_df = run_ley2101_simulation_and_ddd(occ)

    print("\n--- Block 2.1: Ley 2101 Compliance Simulation ---")
    print(sim_df[[
        "window", "group", "n_pre", "n_post", "mean_obs_pre", "mean_sim_full_pre",
        "mech_cut_full", "mean_obs_post", "obs_diff", "residual_obs_minus_sim",
        "se_residual", "p_residual", "implied_compliance_pct",
    ]].to_string(index=False))

    print("\n--- Block 2.2 & 2.3: DDD & Placebo (Excl. CIUO GG1 & Top Decile) ---")
    print(ddd_df[[
        "spec", "comparison", "outcome", "n_total", "diff_low", "diff_mid",
        "est_raw", "se_raw", "p_raw", "est_fe_month_dpto", "se_fe_month_dpto", "p_fe_month_dpto",
    ]].to_string(index=False))

    print("\n--- Block 2.4: Part-Time Margin & Real Hourly Wage (2024-2026) ---")
    print(hw_df[[
        "group", "period", "n_obs", "mean_usual_h", "lt30_pct", "lt40_pct",
        "mean_real_hourly_wage", "se_real_hourly_wage", "median_real_hourly_wage",
        "yoy_hourly_mean_pct", "p_yoy_hourly_diff", "yoy_lt30_pp", "p_yoy_lt30", "yoy_lt40_pp", "p_yoy_lt40",
    ]].to_string(index=False))

    # -------------------------------------------------------------------------
    # CHARTS
    # -------------------------------------------------------------------------
    dates = pd.to_datetime(m_df["YEAR_MONTH"] + "-01")
    mw_shock = pd.Timestamp("2026-01-01")
    h44_cut = pd.Timestamp("2025-07-15")
    h42_cut = pd.Timestamp("2026-07-15")

    # Chart 1: Ossa Monthly Bands vs Sensitivity
    fig, axes = plt.subplots(2, 1, figsize=(11, 8.2), sharex=True)
    ax = axes[0]
    ax.plot(dates, m_df["b5_lt_pct"], label="< 95% SMMLV", color="#c0392b", lw=2)
    ax.plot(dates, m_df["b5_eq_pct"], label="95–105% SMMLV (±5% band)", color="#2980b9", lw=2)
    ax.plot(dates, m_df["b5_gt_pct"], label="> 105% SMMLV", color="#27ae60", lw=2)
    ax.plot(dates, m_df["b10_eq_pct"], label="90–110% SMMLV (±10% band)", color="#8e44ad", lw=1.6, ls="--")
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3, label="Jan 2026 (+23% SMMLV)")
    ax.set_ylabel("Share of Occupied (INGLABO > 0), %")
    ax.set_title("A. Monthly Wage Distribution Relative to Contemporaneous SMMLV (Ossa Bands)")
    ax.legend(ncol=3, fontsize=8.5, frameon=False)

    ax = axes[1]
    ax.plot(dates, m_df["sens_90_94_net_pct"], label="90–94% SMMLV (92% net after 8% payroll)", color="#e67e22", lw=2)
    ax.plot(dates, m_df["sens_98_102_smmlv_pct"], label="98–102% SMMLV (exact 1 SMMLV)", color="#2980b9", lw=2)
    ax.plot(dates, m_df["sens_110_117_aux_pct"], label="110–117% SMMLV (114.2% SMMLV + transport)", color="#16a085", lw=2)
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3)
    ax.set_ylabel("Share of Occupied (INGLABO > 0), %")
    ax.set_title("B. Sensitivity Around 1 SMMLV: Net-of-Payroll (92%) vs. Exact (100%) vs. +Transport (114.2%)")
    ax.legend(ncol=2, fontsize=8.5, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "02_ossa_bands_and_sensitivity.png")
    plt.close(fig)

    # Chart 2: Nominal SMMLV Multiples vs. CPI-Deflated Real Labor Income
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    ax = axes[0]
    ax.plot(dates, m_df["b5_lt_pct"], label="< 95% Nominal SMMLV", color="#c0392b", lw=2)
    ax.plot(dates, m_df["real_lt_1423k_pct"], label="< COP $1,423.5k (Fixed Dec 2025 Bar)", color="#2c3e50", lw=2.2)
    ax.plot(dates, m_df["real_lt_1423k_pct"] + m_df["real_1423k_1680k_pct"],
            label="< COP $1,680k (Constant Dec 2025 ≈ 2026 SMMLV)", color="#7f8c8d", lw=1.6, ls="--")
    ax.axvline(mw_shock, color="black", ls=":", lw=1.2)
    ax.set_title("A. Share Below Threshold: Nominal SMMLV vs. Fixed Real COP")
    ax.set_ylabel("Share of Occupied (INGLABO > 0), %")
    ax.legend(fontsize=8, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    for tick in ax.get_xticklabels():
        tick.set_rotation(45)

    ax = axes[1]
    ax.plot(dates, m_df["real_median_inglabo"] / 1e6, label="Real Median INGLABO (Dec 2025 M COP)", color="#2980b9", lw=2.2)
    ax.plot(dates, m_df["real_mean_inglabo"] / 1e6, label="Real Mean INGLABO (Dec 2025 M COP)", color="#27ae60", lw=2.0, ls="--")
    ax.plot(dates, m_df["REAL_SMMLV_DEC2025"] / 1e6, label="Real SMMLV (Dec 2025 M COP)", color="#c0392b", lw=1.8, ls=":")
    ax.axvline(mw_shock, color="black", ls=":", lw=1.2)
    ax.set_title("B. CPI-Deflated Real Labor Income & Real SMMLV (Constant Dec 2025 COP)")
    ax.set_ylabel("Millions of Constant Dec 2025 COP")
    ax.legend(fontsize=8, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    for tick in ax.get_xticklabels():
        tick.set_rotation(45)

    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "02_mechanical_vs_real_income.png")
    plt.close(fig)

    # Chart 3: Weighting Diagnostic
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.6), sharex=True)
    ax = axes[0]
    ax.plot(dates, w_df["pension_formal_w_pct"], label="Pension Formal Rate — Weighted (FEX_C18)", color="#2980b9", lw=2.2)
    ax.plot(dates, w_df["pension_formal_unw_pct"], label="Pension Formal Rate — Unweighted (Raw Sample)", color="#e67e22", lw=2.2, ls="--")
    ax.axvline(mw_shock, color="black", ls=":", lw=1.2)
    ax.set_ylabel("Pension Contributors (% of Occupied)")
    ax.set_title("A. UdeA / Javeriana Weighting Diagnostic: Weighted vs. Unweighted Pension Formality Rate")
    ax.legend(frameon=False)

    ax = axes[1]
    ax.plot(dates, w_df["fex_ratio_formal_to_informal"], color="#8e44ad", lw=2.2, label="Mean FEX_C18 (Formal) / Mean FEX_C18 (Informal)")
    ax.axhline(1.0, color="gray", ls="--", lw=1)
    ax.axvline(mw_shock, color="black", ls=":", lw=1.2)
    ax.set_ylabel("Relative Expansion Factor Ratio")
    ax.set_title("B. Relative Expansion Factor Weight of Formal vs. Informal Workers")
    ax.legend(frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "02_weighting_diagnostic.png")
    plt.close(fig)

    # Chart 4: Intensive Margin (Weekly Hours with both July 2025 44h & July 2026 42h markers)
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.9))
    ax = axes[0]
    ax.plot(dates, h_df["all_occupied_mean_usual_h"], label="All Occupied", color="#2c3e50", lw=2)
    ax.plot(dates, h_df["private_salaried_mean_usual_h"], label="Private Salaried", color="#2980b9", lw=2)
    ax.plot(dates, h_df["low_wage_sal_real1800k_mean_usual_h"], label="Low-Wage Priv. Sal. (≤$1.8M real)", color="#c0392b", lw=2)
    ax.axvline(h44_cut, color="#8e44ad", ls="-.", lw=1.2, label="Jul 2025 (44h Ley 2101)")
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3, label="Jan 2026 (+23% MW)")
    ax.axvline(h42_cut, color="#16a085", ls="--", lw=1.2, label="Jul 2026 (42h Ley 2101)")
    ax.set_ylabel("Usual Weekly Hours (P6800)")
    ax.set_title("A. Mean Usual Weekly Hours Worked")
    ax.legend(fontsize=7.8, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    for tick in ax.get_xticklabels():
        tick.set_rotation(45)

    ax = axes[1]
    ax.plot(dates, h_df["private_salaried_lt30_usual_pct"], label="Priv. Salaried (<30h)", color="#2980b9", lw=2)
    ax.plot(dates, h_df["private_salaried_lt40_usual_pct"], label="Priv. Salaried (<40h)", color="#7f8c8d", lw=1.8, ls="--")
    ax.plot(dates, h_df["low_wage_sal_real1800k_lt30_usual_pct"], label="Low-Wage Priv. Sal. (<30h)", color="#c0392b", lw=2)
    ax.plot(dates, h_df["low_wage_sal_real1800k_lt40_usual_pct"], label="Low-Wage Priv. Sal. (<40h)", color="#e67e22", lw=1.8, ls="--")
    ax.axvline(h44_cut, color="#8e44ad", ls="-.", lw=1.2)
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3)
    ax.axvline(h42_cut, color="#16a085", ls="--", lw=1.2)
    ax.set_ylabel("Share of Workers (%)")
    ax.set_title("B. Part-Time & Reduced-Hours Shares (<30h and <40h Usual)")
    ax.legend(fontsize=7.8, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    for tick in ax.get_xticklabels():
        tick.set_rotation(45)

    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "02_intensive_margin_hours.png")
    plt.close(fig)

    # Chart 5 (New): DDD vs. Placebo & Real Hourly Wage Evolution
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.0))
    ax = axes[0]
    ddd_sub = ddd_df[
        (ddd_df["spec"] == "excl_ciuo_gg1")
        & ddd_df["comparison"].isin(["Placebo_S1_2025_vs_2024", "S1_2026_vs_2025", "T3_2026_vs_2025"])
    ]
    comp_order = ["Placebo_S1_2025_vs_2024", "S1_2026_vs_2025", "T3_2026_vs_2025"]
    comp_labels = ["Placebo S1\n2025 vs 2024\n(47→46h, +9.5% MW)", "S1 2026 vs 2025\n(46→44h, +23% MW)", "T3 2026 vs 2025\n(44→42h, +23% MW)"]
    x = np.arange(len(comp_order))
    width = 0.25
    for idx_o, (out_name, out_lbl, col_c) in enumerate([
        ("mean_usual_hours", "Δ Usual Hours (h)", "#2c3e50"),
        ("lt30_pct", "Δ Share <30h (pp)", "#c0392b"),
        ("lt40_pct", "Δ Share <40h (pp)", "#e67e22"),
    ]):
        vals = [float(ddd_sub[(ddd_sub["comparison"] == c) & (ddd_sub["outcome"] == out_name)]["est_fe_month_dpto"].iloc[0]) for c in comp_order]
        ses = [float(ddd_sub[(ddd_sub["comparison"] == c) & (ddd_sub["outcome"] == out_name)]["se_fe_month_dpto"].iloc[0]) for c in comp_order]
        ax.bar(x + (idx_o - 1) * width, vals, width, yerr=1.96 * np.array(ses), capsize=3, label=out_lbl, color=col_c, alpha=0.85)
    ax.axhline(0, color="black", lw=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(comp_labels, fontsize=8.5)
    ax.set_ylabel("Net Effect: Low-Wage (≤$1.8M) minus Mid-Wage ($2.2M–$4.0M)")
    ax.set_title("A. DiD Net of Ley 2101 (Excl. CIUO GG1, Month+Dept FE, 95% CI)")
    ax.legend(fontsize=8, frameon=False)

    ax = axes[1]
    ax.plot(dates, h_df["private_salaried_mean_real_hourly_wage"] / 1000.0, label="Total Priv. Salaried — Mean Hourly Wage", color="#2980b9", lw=2.1)
    ax.plot(dates, h_df["low_wage_sal_real1800k_mean_real_hourly_wage"] / 1000.0, label="Low-Wage (≤$1.8M) — Mean Hourly Wage", color="#c0392b", lw=2.1)
    ax.plot(dates, h_df["low_wage_sal_real1800k_med_real_hourly_wage"] / 1000.0, label="Low-Wage (≤$1.8M) — Median Hourly Wage", color="#e67e22", lw=1.8, ls="--")
    ax.axvline(h44_cut, color="#8e44ad", ls="-.", lw=1.1, label="Jul 2025 (44h)")
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3, label="Jan 2026 (+23% MW)")
    ax.axvline(h42_cut, color="#16a085", ls="--", lw=1.1, label="Jul 2026 (42h)")
    ax.set_ylabel("Thousands of Constant Dec 2025 COP / Hour")
    ax.set_title("B. Real Hourly Labor Income: INGLABO_real / (P6800 × 4.33)")
    ax.legend(fontsize=7.8, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    for tick in ax.get_xticklabels():
        tick.set_rotation(45)

    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "02_ley2101_ddd_and_hourly_wage.png")
    plt.close(fig)

    print("\nStep 2 complete. Saved all updated & new tables and 5 charts.")


if __name__ == "__main__":
    main()
