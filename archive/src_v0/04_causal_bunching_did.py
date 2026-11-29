"""
Step 4: Causal Identification — Cengiz et al. (2019) Bunching Sensitivity
(Total & Low-Education <= High School) & Ley 2101-Adjusted 23-City DiD / Event Study.

1. Fine-bin real-wage bunching sensitivity (Mar-Jun 2025 vs. Mar-Jun 2026):
   - Fixed missing-mass exit window [$1.25M, $1.65M) in constant Dec 2025 COP ($50k bins).
   - Four upper excess-mass cutoffs: $2.15M, $2.30M, $2.50M, and $2.80M, plus placebo [$3.0M, $4.5M).
   - Estimated for formal (pension-contributing), informal, and all occupied workers, with exact
     stratified PSU-clustered standard errors and p-values:
       (a) Full occupied sample -> 04_bunching_sensitivity.csv
       (b) Restricted to education <= high school (P3042 in 1..6) -> 04_bunching_low_edu.csv
2. 23-city Kaitz/Bite Difference-in-Differences & Event Study with Ley 2101 Hours Residual:
   - Subtracts from observed city-month private salaried hours the expected mechanical Ley 2101
     reduction computed on each city's 2025 baseline P6800 distribution (both pre-44h S1-2025
     baseline and full-year 2025 baseline).
   - Estimates TWFE DiD and quarterly Event Study (with pre-trend joint F-tests) using Bite_2025
     (and Kaitz_2025) on: (i) Ley 2101 hours residual, (ii) % <30h, and (iii) % <40h, alongside
     formal employment, informality, and real wages.
"""

from __future__ import annotations

import pathlib
import warnings
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

ROOT = pathlib.Path(__file__).resolve().parents[1]
PANEL_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
CPI_CSV = ROOT / "outputs" / "tables" / "02_cpi_monthly_2003_2026.csv"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"
OUT_TABLES.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

SMMLV_2025 = 1_423_500.0
SMMLV_2026 = 1_750_905.0

CITIES_23 = {
    5: "Medellin", 8: "Barranquilla", 11: "Bogota", 13: "Cartagena",
    15: "Tunja", 17: "Manizales", 18: "Florencia", 19: "Popayan",
    20: "Valledupar", 23: "Monteria", 27: "Quibdo", 41: "Neiva",
    44: "Riohacha", 47: "Santa Marta", 50: "Villavicencio", 52: "Pasto",
    54: "Cucuta", 63: "Armenia", 66: "Pereira", 68: "Bucaramanga",
    70: "Sincelejo", 73: "Ibague", 76: "Cali",
}

plt.rcParams.update({
    "figure.dpi": 150,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 9.5,
})


def weighted_median(values: np.ndarray, weights: np.ndarray) -> float:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not np.any(mask):
        return np.nan
    v, w = values[mask], weights[mask]
    idx = np.argsort(v)
    v, w = v[idx], w[idx]
    cw = np.cumsum(w)
    return float(v[np.searchsorted(cw, 0.5 * cw[-1])])


def fast_wls_two_period(
    y: np.ndarray, post: np.ndarray, w: np.ndarray, cl_ids: np.ndarray
) -> tuple[float, float, float]:
    """Exact WLS coefficient on 'post' with PSU-clustered SE and p-value."""
    X = np.column_stack([np.ones(len(y)), post])
    sw = np.sqrt(w)
    Xw = X * sw[:, None]
    yw = y * sw
    XtX_inv = np.linalg.inv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw)
    resid = y - X @ beta
    U = X * (w * resid)[:, None]
    codes, uniques = pd.factorize(cl_ids, sort=False)
    G = len(uniques)
    N, K = X.shape
    U_cl = np.column_stack([np.bincount(codes, weights=U[:, j], minlength=G) for j in range(K)])
    meat = U_cl.T @ U_cl
    scale = (G / (G - 1.0)) * ((N - 1.0) / (N - K))
    V = scale * (XtX_inv @ meat @ XtX_inv)
    se = float(np.sqrt(max(V[1, 1], 0.0)))
    b1 = float(beta[1])
    tstat = b1 / se if se > 0 else 0.0
    pval = float(2.0 * stats.t.sf(abs(tstat), df=max(G - 1, 1)))
    return b1, se, pval


def psu_window_delta_k_se(
    wap_df: pd.DataFrame, hit_mask: np.ndarray, n_months_per_period: float = 4.0
) -> tuple[float, float, float]:
    """
    Stratified-by-month PSU (DIRECTORIO) standard error and p-value for the change in
    average monthly headcount Δk = post_k - pre_k inside a wage-bin window.
    """
    tmp = wap_df[["YEAR_MONTH", "PERIOD_GRP", "DIRECTORIO", "FEX_C18"]].copy()
    tmp["w_hit"] = np.where(hit_mask, tmp["FEX_C18"], 0.0)
    psu = (
        tmp.groupby(["PERIOD_GRP", "YEAR_MONTH", "DIRECTORIO"], as_index=False)["w_hit"]
        .sum()
    )
    psu["s_k"] = psu["w_hit"] / n_months_per_period / 1000.0

    totals = {}
    variances = {}
    g_counts = {}
    for p_grp in ("pre", "post"):
        sp = psu[psu["PERIOD_GRP"] == p_grp]
        totals[p_grp] = float(sp["s_k"].sum())
        g_counts[p_grp] = len(sp)
        v_sum = 0.0
        for _, gm in sp.groupby("YEAR_MONTH"):
            m_g = len(gm)
            if m_g > 1:
                arr = gm["s_k"].to_numpy(dtype=np.float64)
                v_sum += (m_g / (m_g - 1.0)) * float(np.sum((arr - np.mean(arr)) ** 2))
        variances[p_grp] = v_sum

    dk = totals["post"] - totals["pre"]
    se = float(np.sqrt(max(variances["pre"] + variances["post"], 0.0)))
    tstat = dk / se if se > 0 else 0.0
    pval = float(2.0 * stats.t.sf(abs(tstat), df=max(g_counts["pre"] + g_counts["post"] - 2, 1)))
    return dk, se, pval


def compute_bunching_table_for_sample(
    sub_sample: pd.DataFrame,
    nat_wap_pre: float,
    nat_wap_post: float,
    sample_tag: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Computes $50k real-bin distributions and the 4-cutoff bunching sensitivity table
    ([$2.15M, $2.30M, $2.50M, $2.80M], exit [$1.25M, $1.65M), placebo [$3.0M, $4.5M))
    with exact PSU-clustered SEs and p-values.
    """
    wap_df = sub_sample[sub_sample["P6040"] >= 15].copy()
    wap_df["CL_KEY"] = (
        wap_df["PER"].astype("int64") * 100_000_000_000
        + wap_df["MES"].astype("int64") * 1_000_000_000
        + wap_df["DIRECTORIO"].astype("int64")
    )
    wap_by_p = wap_df.groupby("PERIOD_GRP")["FEX_C18"].sum() / 4.0
    wap_pre, wap_post = float(wap_by_p["pre"]), float(wap_by_p["post"])

    bin_width = 50_000.0
    edges = np.arange(0.0, 5_000_000.0 + bin_width, bin_width)
    bin_lo = edges[:-1]
    bin_mids = bin_lo + bin_width / 2.0

    is_pos_occ = (wap_df["OCI"] == 1) & wap_df["INGLABO"].notna() & (wap_df["INGLABO"] > 0)
    wap_df["REAL_INGLABO"] = np.where(
        is_pos_occ, wap_df["INGLABO"] / (wap_df["CPI_DEC2025"] / 100.0), np.nan
    )
    # Assign bin lower edge to each positive-income occupied person so [lo, hi) matches 50k bins identically
    bin_idx_arr = np.where(
        is_pos_occ,
        np.clip(np.floor(wap_df["REAL_INGLABO"] / bin_width), 0, len(bin_mids) - 1),
        -1,
    ).astype(int)
    wap_df["BIN_IDX"] = bin_idx_arr
    wap_df["BIN_LO_VAL"] = np.where(bin_idx_arr >= 0, bin_idx_arr * bin_width, -1.0)

    occ = wap_df[is_pos_occ].copy()

    seg_defs = [
        ("formal_pension", "Formales (cotizantes a pensión)", occ["PENSION_COTIZ"] == 1, is_pos_occ & (wap_df["PENSION_COTIZ"] == 1)),
        ("informal_pension", "Informales (no cotizantes a pensión)", occ["PENSION_COTIZ"] == 0, is_pos_occ & (wap_df["PENSION_COTIZ"] == 0)),
        ("all_occupied", "Total ocupados (INGLABO > 0)", pd.Series(True, index=occ.index), is_pos_occ),
    ]

    below_lo, below_hi = 1_250_000.0, 1_650_000.0
    above_lo = 1_650_000.0
    upper_caps = [2_150_000.0, 2_300_000.0, 2_500_000.0, 2_800_000.0]
    placebo_lo, placebo_hi = 3_000_000.0, 4_500_000.0

    post_vec_wap = (wap_df["PERIOD_GRP"] == "post").to_numpy(dtype=np.float64)
    w_wap = wap_df["FEX_C18"].to_numpy(dtype=np.float64)
    cl_wap = wap_df["CL_KEY"].to_numpy()
    bin_lo_person = wap_df["BIN_LO_VAL"].to_numpy(dtype=np.float64)

    bin_records = []
    sens_records = []

    for seg_code, seg_lbl, occ_mask, wap_seg_mask in seg_defs:
        seg_df = occ[occ_mask]
        n_pre_seg = int((seg_df["PERIOD_GRP"] == "pre").sum())
        n_post_seg = int((seg_df["PERIOD_GRP"] == "post").sum())

        pre_g = seg_df[seg_df["PERIOD_GRP"] == "pre"].groupby("BIN_IDX")["FEX_C18"].sum() / 4.0
        post_g = seg_df[seg_df["PERIOD_GRP"] == "post"].groupby("BIN_IDX")["FEX_C18"].sum() / 4.0

        pre_vec = np.array([float(pre_g.get(i, 0.0)) for i in range(len(bin_mids))])
        post_vec = np.array([float(post_g.get(i, 0.0)) for i in range(len(bin_mids))])

        diff_k = (post_vec - pre_vec) / 1000.0
        epop_pre = pre_vec / wap_pre * 100.0
        epop_post = post_vec / wap_post * 100.0
        diff_epop = epop_post - epop_pre

        epop_nat_pre = pre_vec / nat_wap_pre * 100.0
        epop_nat_post = post_vec / nat_wap_post * 100.0
        diff_epop_nat = epop_nat_post - epop_nat_pre

        for i in range(len(bin_mids)):
            bin_records.append({
                "sample": sample_tag,
                "segment": seg_code,
                "bin_lo": bin_lo[i],
                "bin_hi": edges[i + 1],
                "bin_mid": bin_mids[i],
                "pre_k": round(pre_vec[i] / 1000.0, 2),
                "post_k": round(post_vec[i] / 1000.0, 2),
                "diff_k": round(diff_k[i], 2),
                "epop_pre_pct": round(epop_pre[i], 4),
                "epop_post_pct": round(epop_post[i], 4),
                "diff_epop_pp": round(diff_epop[i], 4),
            })

        seg_arr = wap_seg_mask.to_numpy()
        hit_bel = seg_arr & (bin_lo_person >= below_lo) & (bin_lo_person < below_hi)
        hit_pla = seg_arr & (bin_lo_person >= placebo_lo) & (bin_lo_person < placebo_hi)

        dB_k, se_B_k, p_B_k = psu_window_delta_k_se(wap_df, hit_bel)
        dB_ep, se_B_ep, p_B_ep = fast_wls_two_period(hit_bel.astype(np.float64) * 100.0, post_vec_wap, w_wap, cl_wap)

        dP_k, se_P_k, p_P_k = psu_window_delta_k_se(wap_df, hit_pla)
        dP_ep, se_P_ep, p_P_ep = fast_wls_two_period(hit_pla.astype(np.float64) * 100.0, post_vec_wap, w_wap, cl_wap)

        m_bel_bin = (bin_lo >= below_lo) & (bin_lo < below_hi)
        m_pla_bin = (bin_lo >= placebo_lo) & (bin_lo < placebo_hi)
        dB_nat = float(np.sum(diff_epop_nat[m_bel_bin]))

        for hi_cap in upper_caps:
            hit_abv = seg_arr & (bin_lo_person >= above_lo) & (bin_lo_person < hi_cap)
            hit_net = seg_arr & (bin_lo_person >= below_lo) & (bin_lo_person < hi_cap)

            dA_k, se_A_k, p_A_k = psu_window_delta_k_se(wap_df, hit_abv)
            dN_k, se_N_k, p_N_k = psu_window_delta_k_se(wap_df, hit_net)

            dA_ep, se_A_ep, p_A_ep = fast_wls_two_period(hit_abv.astype(np.float64) * 100.0, post_vec_wap, w_wap, cl_wap)
            dN_ep, se_N_ep, p_N_ep = fast_wls_two_period(hit_net.astype(np.float64) * 100.0, post_vec_wap, w_wap, cl_wap)

            m_abv_bin = (bin_lo >= above_lo) & (bin_lo < hi_cap)
            dA_nat = float(np.sum(diff_epop_nat[m_abv_bin]))
            dN_nat = dA_nat + dB_nat

            ratio_k = -dA_k / dB_k if dB_k < 0 else np.nan
            ratio_ep = -dA_ep / dB_ep if dB_ep < 0 else np.nan

            sens_records.append({
                "sample": sample_tag,
                "segment": seg_code,
                "segment_label": seg_lbl,
                "upper_cap_cop": int(hi_cap),
                "missing_window": f"[${below_lo/1e6:.2f}M, ${below_hi/1e6:.2f}M)",
                "excess_window": f"[${above_lo/1e6:.2f}M, ${hi_cap/1e6:.2f}M)",
                "n_pre": n_pre_seg,
                "n_post": n_post_seg,
                "wap_pre_m": round(wap_pre / 1e6, 3),
                "wap_post_m": round(wap_post / 1e6, 3),
                "missing_mass_k": round(dB_k, 1),
                "se_missing_k": round(se_B_k, 1),
                "p_missing_k": round(p_B_k, 4),
                "excess_mass_k": round(dA_k, 1),
                "se_excess_k": round(se_A_k, 1),
                "p_excess_k": round(p_A_k, 4),
                "net_change_k": round(dN_k, 1),
                "se_net_k": round(se_N_k, 1),
                "p_net_k": round(p_N_k, 4),
                "excess_to_missing_ratio_k": round(ratio_k, 3) if np.isfinite(ratio_k) else np.nan,
                "missing_mass_epop_pp": round(dB_ep, 3),
                "excess_mass_epop_pp": round(dA_ep, 3),
                "net_change_epop_pp": round(dN_ep, 3),
                "se_net_epop_pp": round(se_N_ep, 3),
                "p_net_epop_pp": round(p_N_ep, 4),
                "excess_to_missing_ratio_epop": round(ratio_ep, 3) if np.isfinite(ratio_ep) else np.nan,
                "net_change_nat_pet_pp": round(dN_nat, 3),
                "placebo_3000k_4500k_k": round(dP_k, 1),
                "placebo_3000k_4500k_epop_pp": round(dP_ep, 3),
                "se_placebo_epop_pp": round(se_P_ep, 3),
                "p_placebo_epop_pp": round(p_P_ep, 4),
            })

    return pd.DataFrame(bin_records), pd.DataFrame(sens_records)


def run_bunching_analysis(df: pd.DataFrame, cpi_map: dict[str, float]) -> None:
    print("\n" + "=" * 85)
    print("PART 1: CENGIZ ET AL. (2019) BUNCHING SENSITIVITY (TOTAL & LOW EDUCATION <= HS)")
    print("=" * 85)

    pre_months = ["2025-03", "2025-04", "2025-05", "2025-06"]
    post_months = ["2026-03", "2026-04", "2026-05", "2026-06"]

    sub = df[df["YEAR_MONTH"].isin(pre_months + post_months)].copy()
    sub["CPI_DEC2025"] = sub["YEAR_MONTH"].map(cpi_map)
    sub["PERIOD_GRP"] = np.where(sub["YEAR_MONTH"].isin(pre_months), "pre", "post")

    wap_nat = sub[sub["P6040"] >= 15].groupby("PERIOD_GRP")["FEX_C18"].sum() / 4.0
    nat_wap_pre, nat_wap_post = float(wap_nat["pre"]), float(wap_nat["post"])

    cpi_pre = np.mean([cpi_map[m] for m in pre_months])
    cpi_post = np.mean([cpi_map[m] for m in post_months])
    mw25_real = SMMLV_2025 / (cpi_pre / 100.0)
    mw26_real = SMMLV_2026 / (cpi_post / 100.0)
    mw26_aux_real = (SMMLV_2026 + 249_095.0) / (cpi_post / 100.0)

    # 4.1 Full Sample Sensitivity
    bins_all, sens_all = compute_bunching_table_for_sample(sub, nat_wap_pre, nat_wap_post, "all_education")
    bins_all.drop(columns=["sample"]).to_csv(OUT_TABLES / "04_bunching_50k_bins.csv", index=False)
    sens_all.to_csv(OUT_TABLES / "04_bunching_sensitivity.csv", index=False)

    # Preserve baseline $2.15M summary in 04_bunching_summary.csv for backwards compatibility
    base_215 = sens_all[sens_all["upper_cap_cop"] == 2_150_000].copy()
    base_215.to_csv(OUT_TABLES / "04_bunching_summary.csv", index=False)

    # 4.2 Restricted to Education <= Bachillerato (P3042 in 1..6)
    sub_low_edu = sub[sub["P3042"].isin([1, 2, 3, 4, 5, 6])].copy()
    _, sens_low = compute_bunching_table_for_sample(sub_low_edu, nat_wap_pre, nat_wap_post, "low_edu_le_hs")
    sens_low.to_csv(OUT_TABLES / "04_bunching_low_edu.csv", index=False)

    print("\n--- Block 4.1: Bunching Sensitivity Across 4 Upper Caps (All Occupied) ---")
    cols_p = [
        "segment", "excess_window", "n_pre", "n_post",
        "missing_mass_k", "excess_mass_k", "net_change_k", "se_net_k", "p_net_k",
        "excess_to_missing_ratio_k", "net_change_epop_pp", "se_net_epop_pp", "p_net_epop_pp",
        "placebo_3000k_4500k_epop_pp",
    ]
    print(sens_all[cols_p].to_string(index=False))
    f_all = sens_all[sens_all["segment"] == "formal_pension"]
    print(
        f"  >> Formal Net Balance Range (Total): [{f_all['net_change_k'].min():.1f}k, {f_all['net_change_k'].max():.1f}k] "
        f"([{f_all['net_change_epop_pp'].min():.3f} pp, {f_all['net_change_epop_pp'].max():.3f} pp] of PET)"
    )

    print("\n--- Block 4.2: Bunching Sensitivity Restricted to Education <= Bachillerato ---")
    print(sens_low[cols_p].to_string(index=False))
    f_low = sens_low[sens_low["segment"] == "formal_pension"]
    print(
        f"  >> Formal Net Balance Range (Edu <= HS): [{f_low['net_change_k'].min():.1f}k, {f_low['net_change_k'].max():.1f}k] "
        f"([{f_low['net_change_epop_pp'].min():.3f} pp, {f_low['net_change_epop_pp'].max():.3f} pp] of Low-Edu PET; "
        f"[{f_low['net_change_nat_pet_pp'].min():.3f} pp, {f_low['net_change_nat_pet_pp'].max():.3f} pp] of National PET)"
    )

    # Chart 1: Cengiz-style bunching for Formal vs Informal (with upper-cap markers)
    fig, axes = plt.subplots(2, 1, figsize=(12, 8.2), sharex=True)
    for ax, seg_name, title, bar_col in [
        (axes[0], "formal_pension", "A. Formal Workers (Pension Contributors): Δ Employment by COP $50k Real Bin (Mar–Jun 2026 vs. Mar–Jun 2025)", "#2980b9"),
        (axes[1], "informal_pension", "B. Informal Workers (Non-Pension Contributors): Δ Employment by COP $50k Real Bin (Mar–Jun 2026 vs. Mar–Jun 2025)", "#e67e22"),
    ]:
        s = bins_all[(bins_all["segment"] == seg_name) & (bins_all["bin_lo"] < 3_500_000.0)].copy()
        x = s["bin_mid"].to_numpy() / 1e6
        y = s["diff_epop_pp"].to_numpy()
        cum_y = np.cumsum(y)

        ax.bar(x, y, width=0.042, color=bar_col, alpha=0.75, label="Δ Bin Share of Working-Age Pop (pp)")
        ax.plot(x, cum_y, color="#2c3e50", lw=2.0, label="Running Cumulative Δ EPOP (pp)")
        ax.axhline(0, color="black", lw=0.9)
        ax.axvline(mw25_real / 1e6, color="#7f8c8d", ls="--", lw=1.3, label=f"2025 Real SMMLV (${mw25_real/1e6:.2f}M)")
        ax.axvline(mw26_real / 1e6, color="#c0392b", ls="-", lw=1.6, label=f"2026 Real SMMLV (${mw26_real/1e6:.2f}M)")
        ax.axvline(mw26_aux_real / 1e6, color="#16a085", ls=":", lw=1.5, label=f"2026 SMMLV+Transp (${mw26_aux_real/1e6:.2f}M)")
        for cap_m in [2.15, 2.30, 2.50, 2.80]:
            ax.axvline(cap_m, color="#8e44ad", ls="-.", lw=0.9, alpha=0.55)
        ax.set_ylabel("Δ Share of 15+ Pop (pp)")
        ax.set_title(title)
        ax.legend(ncol=3, fontsize=8, frameon=False, loc="upper right")

    axes[1].set_xlabel("Monthly Real Labor Income (Millions of Constant Dec 2025 COP, $50k bins; purple lines = upper caps $2.15M–$2.80M)")
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "04_bunching_formal_vs_informal.png")
    plt.close(fig)

    # Chart 2 (New): Bunching Sensitivity Across Cutoffs (Total vs Low-Education Formal & Informal)
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0))
    caps_lbl = ["$2.15M", "$2.30M", "$2.50M", "$2.80M"]
    x_c = np.arange(len(caps_lbl))

    for ax, sdf, stitle in [
        (axes[0], sens_all, "A. Total Ocupados (Mar–Jun 2026 vs. 2025)"),
        (axes[1], sens_low, "B. Restringido a Educación ≤ Bachillerato"),
    ]:
        for seg_c, slbl, col_c, mk in [
            ("formal_pension", "Formal (Pensión)", "#2980b9", "o"),
            ("informal_pension", "Informal (Sin pensión)", "#e67e22", "s"),
            ("all_occupied", "Total ocupados", "#2c3e50", "^"),
        ]:
            g = sdf[sdf["segment"] == seg_c].sort_values("upper_cap_cop")
            ax.errorbar(
                x_c, g["net_change_k"], yerr=1.96 * g["se_net_k"],
                fmt=f"{mk}-", color=col_c, lw=2.0, capsize=3.5, label=slbl
            )
        ax.axhline(0, color="black", lw=0.9, ls="--")
        ax.set_xticks(x_c)
        ax.set_xticklabels(caps_lbl)
        ax.set_xlabel("Tope superior de acumulación (tramo de salida fijo [COP 1,25M, 1,65M))")
        ax.set_ylabel("Balance neto: Excedente + Faltante (miles, IC 95 %)")
        ax.set_title(stitle)
        ax.legend(fontsize=8.5, frameon=False)

    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "04_bunching_sensitivity_caps.png")
    plt.close(fig)


def expected_ley2101_step_cut(mu_dict: dict[int, float], ym: str) -> float:
    """
    Expected mechanical change in city mean private-salaried weekly hours relative to the
    46h statutory regime (Jul 15, 2024 - Jul 14, 2025), evaluated on the city's baseline
    2025 P6800 distribution:
      - Through Jun 2024: 47h cap
      - Jul 2024: 14/31 days at 47h, 17/31 days at 46h
      - Aug 2024 - Jun 2025: 46h cap (reference = 0)
      - Jul 2025: 14/31 days at 46h, 17/31 days at 44h
      - Aug 2025 - Jun 2026: 44h cap
      - Jul 2026: 14/31 days at 44h, 17/31 days at 42h
      - Aug 2026 - Sep 2026: 42h cap
    Note: Adding any city-constant baseline shift is absorbed identically by city FE C(AREA).
    """
    if ym <= "2024-06":
        return mu_dict[47] - mu_dict[46]
    if ym == "2024-07":
        return (14.0 / 31.0) * (mu_dict[47] - mu_dict[46])
    if ym <= "2025-06":
        return 0.0
    if ym == "2025-07":
        return (17.0 / 31.0) * (mu_dict[44] - mu_dict[46])
    if ym <= "2026-06":
        return mu_dict[44] - mu_dict[46]
    if ym == "2026-07":
        return (14.0 / 31.0) * (mu_dict[44] - mu_dict[46]) + (17.0 / 31.0) * (mu_dict[42] - mu_dict[46])
    return mu_dict[42] - mu_dict[46]


def run_did_and_event_study(df: pd.DataFrame, cpi_map: dict[str, float]) -> None:
    print("\n" + "=" * 85)
    print("PART 2: 23-CITY DiD & EVENT STUDY WITH LEY 2101 HOURS RESIDUAL (2024-2026)")
    print("=" * 85)

    occ = df[(df["OCI"] == 1) & (df["AREA"].isin(CITIES_23.keys()))].copy()
    occ["AREA"] = occ["AREA"].astype(int)
    occ["CITY"] = occ["AREA"].map(CITIES_23)
    occ["CPI_DEC2025"] = occ["YEAR_MONTH"].map(cpi_map)
    occ["REAL_INGLABO"] = occ["INGLABO"] / (occ["CPI_DEC2025"] / 100.0)

    # Step 2a: Compute 2025 city-level Bite and Kaitz ratio + Ley 2101 baseline distributions
    occ25 = occ[(occ["PER"] == 2025) & (occ["INGLABO"].notna()) & (occ["INGLABO"] > 0)].copy()

    # Pre-44h S1-2025 baseline (clean 46h regime) and Full-year 2025 baseline for P6800 on P6430 == 1
    priv_s1_25 = occ[(occ["YEAR_MONTH"] >= "2025-01") & (occ["YEAR_MONTH"] <= "2025-06") & (occ["P6430"] == 1) & (occ["P6800"] > 0)]
    priv_fy_25 = occ[(occ["PER"] == 2025) & (occ["P6430"] == 1) & (occ["P6800"] > 0)]

    city_mu_s1: dict[int, dict[int, float]] = {}
    city_mu_fy: dict[int, dict[int, float]] = {}
    for a, g in priv_s1_25.groupby("AREA"):
        h, w = g["P6800"].to_numpy(dtype=np.float64), g["FEX_C18"].to_numpy(dtype=np.float64)
        city_mu_s1[int(a)] = {cap: float(np.average(np.minimum(h, float(cap)), weights=w)) for cap in (47, 46, 44, 42)}
    for a, g in priv_fy_25.groupby("AREA"):
        h, w = g["P6800"].to_numpy(dtype=np.float64), g["FEX_C18"].to_numpy(dtype=np.float64)
        city_mu_fy[int(a)] = {cap: float(np.average(np.minimum(h, float(cap)), weights=w)) for cap in (47, 46, 44, 42)}

    city_exp_rows = []
    for area_code, g in occ25.groupby("AREA"):
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        ing = g["INGLABO"].to_numpy(dtype=np.float64)
        w_sum = float(np.sum(w))

        bite_all = float(np.sum(w[(ing >= SMMLV_2025) & (ing < SMMLV_2026)]) / w_sum)
        g_sal = g[g["P6430"] == 1]
        ws = g_sal["FEX_C18"].to_numpy(dtype=np.float64)
        ings = g_sal["INGLABO"].to_numpy(dtype=np.float64)
        bite_sal = float(np.sum(ws[(ings >= SMMLV_2025) & (ings < SMMLV_2026)]) / np.sum(ws))

        med_w = weighted_median(ing, w)
        kaitz = SMMLV_2025 / med_w

        city_exp_rows.append({
            "AREA": area_code,
            "CITY": CITIES_23[area_code],
            "n_2025_pos": len(g),
            "bite_2025": round(bite_all, 4),
            "bite_sal_2025": round(bite_sal, 4),
            "median_wage_2025": round(med_w, 0),
            "kaitz_2025": round(kaitz, 4),
            "ley2101_cut_46_to_44_s1base": round(city_mu_s1[area_code][44] - city_mu_s1[area_code][46], 3),
            "ley2101_cut_46_to_42_s1base": round(city_mu_s1[area_code][42] - city_mu_s1[area_code][46], 3),
            "ley2101_cut_46_to_44_fy25base": round(city_mu_fy[area_code][44] - city_mu_fy[area_code][46], 3),
            "ley2101_cut_46_to_42_fy25base": round(city_mu_fy[area_code][42] - city_mu_fy[area_code][46], 3),
        })

    exp_df = pd.DataFrame(city_exp_rows).sort_values("kaitz_2025", ascending=False).reset_index(drop=True)
    exp_df.to_csv(OUT_TABLES / "04_city_2025_bite_kaitz.csv", index=False)

    # Step 2b: Construct balanced 23-city x 33-month panel (N = 759)
    panel_rows = []
    for (area_code, ym), g in occ.groupby(["AREA", "YEAR_MONTH"], sort=True):
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        w_tot = float(np.sum(w))
        p_cot = (g["PENSION_COTIZ"] == 1).to_numpy()
        f_dane = (g["FORMAL_DANE"] == 1).to_numpy()
        sal_all = g["P6430"].isin([1, 2, 3]).to_numpy()
        sal_priv = (g["P6430"] == 1).to_numpy()

        formal_sal_emp = float(np.sum(w[sal_all & p_cot]))
        priv_formal_sal_emp = float(np.sum(w[sal_priv & p_cot]))

        inf_pens_pct = float(np.sum(w[~p_cot]) / w_tot * 100.0)
        inf_dane_pct = float(np.sum(w[~f_dane]) / w_tot * 100.0)

        hrs = g["P6800"].to_numpy(dtype=np.float64)
        mh = np.isfinite(hrs) & (hrs > 0)
        mean_h = float(np.sum(hrs[mh] * w[mh]) / np.sum(w[mh]))

        mh_priv = mh & sal_priv
        h_priv = hrs[mh_priv]
        w_priv = w[mh_priv]
        mean_h_priv = float(np.sum(h_priv * w_priv) / np.sum(w_priv))
        lt30_priv_pct = float(np.sum(w_priv[h_priv < 30.0]) / np.sum(w_priv) * 100.0)
        lt40_priv_pct = float(np.sum(w_priv[h_priv < 40.0]) / np.sum(w_priv) * 100.0)

        cut_s1 = expected_ley2101_step_cut(city_mu_s1[area_code], ym)
        cut_fy = expected_ley2101_step_cut(city_mu_fy[area_code], ym)

        rw = g["REAL_INGLABO"].to_numpy(dtype=np.float64)
        mr = np.isfinite(rw) & (rw > 0)
        mean_rw = float(np.sum(rw[mr] * w[mr]) / np.sum(w[mr]))
        med_rw = weighted_median(rw[mr], w[mr])

        yr, mo = int(ym[:4]), int(ym[5:7])
        qtr = f"{yr}Q{(mo - 1)//3 + 1}"

        panel_rows.append({
            "AREA": area_code,
            "CITY": CITIES_23[area_code],
            "YEAR_MONTH": ym,
            "PER": yr,
            "MES": mo,
            "QTR": qtr,
            "n_occ_unw": len(g),
            "n_priv_sal_unw": int(np.sum(mh_priv)),
            "total_emp": w_tot,
            "formal_sal_emp": formal_sal_emp,
            "log_formal_sal_emp": np.log(formal_sal_emp),
            "log_priv_formal_sal_emp": np.log(priv_formal_sal_emp),
            "informality_pension_pct": inf_pens_pct,
            "informality_dane_pct": inf_dane_pct,
            "mean_usual_hours": mean_h,
            "mean_usual_hours_priv": mean_h_priv,
            "ley2101_mech_cut_s1base": cut_s1,
            "resid_hours_priv_s1base": mean_h_priv - cut_s1,
            "ley2101_mech_cut_2025base": cut_fy,
            "resid_hours_priv_2025base": mean_h_priv - cut_fy,
            "lt30_priv_pct": lt30_priv_pct,
            "lt40_priv_pct": lt40_priv_pct,
            "log_real_mean_wage": np.log(mean_rw),
            "log_real_med_wage": np.log(med_rw),
        })

    cm = pd.DataFrame(panel_rows).merge(
        exp_df[["AREA", "bite_2025", "bite_sal_2025", "kaitz_2025"]], on="AREA", how="left"
    )
    cm["post_h1"] = ((cm["YEAR_MONTH"] >= "2026-01") & (cm["YEAR_MONTH"] <= "2026-06")).astype(int)
    cm["post_q3"] = ((cm["YEAR_MONTH"] >= "2026-07") & (cm["YEAR_MONTH"] <= "2026-09")).astype(int)
    cm["post_all"] = (cm["YEAR_MONTH"] >= "2026-01").astype(int)
    cm.to_csv(OUT_TABLES / "04_city_month_panel.csv", index=False)

    # Step 2c: Estimate TWFE DiD regressions (City FE + Month FE, SEs clustered by AREA, N=759, G=23)
    outcomes = [
        ("log_formal_sal_emp", "Log Formal Salaried Emp"),
        ("log_priv_formal_sal_emp", "Log Priv Formal Salaried Emp"),
        ("informality_pension_pct", "Pension Informality Rate (pp)"),
        ("informality_dane_pct", "DANE Informality Rate (pp)"),
        ("mean_usual_hours", "Mean Usual Weekly Hours (All)"),
        ("mean_usual_hours_priv", "Mean Usual Weekly Hours (Priv Sal, Observed)"),
        ("resid_hours_priv_s1base", "Residual Hours Priv Sal (Net of Ley 2101, S1-2025 Base)"),
        ("resid_hours_priv_2025base", "Residual Hours Priv Sal (Net of Ley 2101, Full-2025 Base)"),
        ("lt30_priv_pct", "Share <30h Priv Sal (pp)"),
        ("lt40_priv_pct", "Share <40h Priv Sal (pp)"),
        ("log_real_mean_wage", "Log Real Mean Wage"),
        ("log_real_med_wage", "Log Real Median Wage"),
    ]

    did_results = []
    for treat_var in ["bite_2025", "kaitz_2025"]:
        cm["tr_h1"] = cm[treat_var] * cm["post_h1"]
        cm["tr_q3"] = cm[treat_var] * cm["post_q3"]
        cm["tr_all"] = cm[treat_var] * cm["post_all"]

        for y_col, y_lbl in outcomes:
            mod = smf.ols(f"{y_col} ~ tr_h1 + tr_q3 + C(AREA) + C(YEAR_MONTH)", data=cm).fit(
                cov_type="cluster", cov_kwds={"groups": cm["AREA"]}
            )
            mod_p = smf.ols(f"{y_col} ~ tr_all + C(AREA) + C(YEAR_MONTH)", data=cm).fit(
                cov_type="cluster", cov_kwds={"groups": cm["AREA"]}
            )
            did_results.append({
                "treatment": treat_var,
                "outcome": y_col,
                "outcome_label": y_lbl,
                "n_obs": int(mod.nobs),
                "n_clusters": int(cm["AREA"].nunique()),
                "beta_H1_2026": round(float(mod.params["tr_h1"]), 4),
                "se_H1_2026": round(float(mod.bse["tr_h1"]), 4),
                "p_H1_2026": round(float(mod.pvalues["tr_h1"]), 4),
                "beta_Q3_2026": round(float(mod.params["tr_q3"]), 4),
                "se_Q3_2026": round(float(mod.bse["tr_q3"]), 4),
                "p_Q3_2026": round(float(mod.pvalues["tr_q3"]), 4),
                "beta_Post2026_all": round(float(mod_p.params["tr_all"]), 4),
                "se_Post2026_all": round(float(mod_p.bse["tr_all"]), 4),
                "p_Post2026_all": round(float(mod_p.pvalues["tr_all"]), 4),
                "r2": round(float(mod.rsquared), 4),
            })

    did_df = pd.DataFrame(did_results)
    did_df.to_csv(OUT_TABLES / "04_did_23city_results.csv", index=False)

    # Step 2d: Quarterly Event Study (2024Q1-2026Q3, ref = 2025Q4) + Pre-trend F-test
    qtrs = sorted(cm["QTR"].unique())
    ref_q = "2025Q4"
    es_qtrs = [q for q in qtrs if q != ref_q]
    pre_qtrs = [q for q in es_qtrs if q < "2026Q1"]

    es_outcomes = [
        ("log_formal_sal_emp", "Log Formal Salaried Emp"),
        ("informality_pension_pct", "Pension Informality Rate (pp)"),
        ("mean_usual_hours_priv", "Usual Hours (Priv Sal, Observed)"),
        ("resid_hours_priv_s1base", "Residual Hours (Priv Sal, S1-2025 Base)"),
        ("resid_hours_priv_2025base", "Residual Hours (Priv Sal, Full-2025 Base)"),
        ("lt30_priv_pct", "Share <30h (Priv Sal, pp)"),
        ("lt40_priv_pct", "Share <40h (Priv Sal, pp)"),
        ("log_real_med_wage", "Log Real Median Wage"),
    ]

    es_records = []
    pretrend_records = []

    for treat_var in ["bite_2025", "kaitz_2025"]:
        terms = []
        for q in es_qtrs:
            col_q = f"es_{q}"
            cm[col_q] = cm[treat_var] * (cm["QTR"] == q).astype(float)
            terms.append(col_q)
        formula_rhs = " + ".join(terms) + " + C(AREA) + C(YEAR_MONTH)"

        for y_col, y_lbl in es_outcomes:
            mod = smf.ols(f"{y_col} ~ {formula_rhs}", data=cm).fit(
                cov_type="cluster", cov_kwds={"groups": cm["AREA"]}
            )
            r_hyp = ", ".join([f"es_{q} = 0" for q in pre_qtrs])
            ftest = mod.f_test(r_hyp)
            pretrend_records.append({
                "treatment": treat_var,
                "outcome": y_col,
                "outcome_label": y_lbl,
                "n_obs": int(mod.nobs),
                "n_clusters": int(cm["AREA"].nunique()),
                "pretrend_F": round(float(ftest.fvalue), 3),
                "pretrend_p": round(float(ftest.pvalue), 4),
            })

            for q in qtrs:
                if q == ref_q:
                    es_records.append({
                        "treatment": treat_var, "outcome": y_col, "outcome_label": y_lbl,
                        "QTR": q, "coef": 0.0, "se": 0.0, "p_val": np.nan, "ci_lo": 0.0, "ci_hi": 0.0,
                    })
                else:
                    c = float(mod.params[f"es_{q}"])
                    se = float(mod.bse[f"es_{q}"])
                    pv = float(mod.pvalues[f"es_{q}"])
                    es_records.append({
                        "treatment": treat_var, "outcome": y_col, "outcome_label": y_lbl,
                        "QTR": q, "coef": round(c, 4), "se": round(se, 4), "p_val": round(pv, 4),
                        "ci_lo": round(c - 1.96 * se, 4), "ci_hi": round(c + 1.96 * se, 4),
                    })

    es_df = pd.DataFrame(es_records)
    pt_df = pd.DataFrame(pretrend_records)
    es_df.to_csv(OUT_TABLES / "04_event_study_quarterly.csv", index=False)
    pt_df.to_csv(OUT_TABLES / "04_event_study_pretrends.csv", index=False)

    print("\n--- 23-City TWFE DiD Results (Bite_2025, Clustered SEs by City, N=759, G=23) ---")
    print(did_df[did_df["treatment"] == "bite_2025"][[
        "outcome_label", "beta_H1_2026", "se_H1_2026", "p_H1_2026",
        "beta_Q3_2026", "se_Q3_2026", "p_Q3_2026", "beta_Post2026_all", "se_Post2026_all", "p_Post2026_all",
    ]].to_string(index=False))

    print("\n--- Event-Study Pre-Trend Joint F-Tests (2024Q1–2025Q3 == 0) ---")
    print(pt_df.to_string(index=False))

    # Refresh baseline 4-panel Event Study charts
    base_4 = [
        ("log_formal_sal_emp", "Log Formal Salaried Emp"),
        ("informality_pension_pct", "Pension Informality Rate (pp)"),
        ("mean_usual_hours_priv", "Usual Hours (Priv Sal, Observed)"),
        ("log_real_med_wage", "Log Real Median Wage"),
    ]
    x_idx = np.arange(len(qtrs))
    for treat_var, t_label, fname in [
        ("bite_2025", "2025 Bite (Share Earning 2025–2026 SMMLV)", "04_event_study_bite2025.png"),
        ("kaitz_2025", "2025 Kaitz Ratio (SMMLV / Median Wage)", "04_event_study_kaitz2025.png"),
    ]:
        fig, axes = plt.subplots(2, 2, figsize=(13, 8.2), sharex=True)
        axes_flat = axes.flatten()
        for ax, (y_col, y_lbl) in zip(axes_flat, base_4):
            sub_es = es_df[(es_df["treatment"] == treat_var) & (es_df["outcome"] == y_col)]
            p_val = float(pt_df[(pt_df["treatment"] == treat_var) & (pt_df["outcome"] == y_col)]["pretrend_p"].iloc[0])
            ax.errorbar(
                x_idx, sub_es["coef"], yerr=1.96 * sub_es["se"],
                fmt="o-", color="#2980b9", ecolor="#7f8c8d", capsize=3, lw=1.8, ms=5
            )
            ax.axhline(0, color="black", lw=0.9)
            ax.axvline(qtrs.index("2025Q4") + 0.5, color="#c0392b", ls=":", lw=1.4, label="Jan 2026 (+23% MW)")
            ax.axvline(qtrs.index("2026Q2") + 0.5, color="#16a085", ls="--", lw=1.2, label="Jul 2026 (42h cut)")
            ax.set_title(f"{y_lbl} (Pre-trend p = {p_val:.3f})")
            ax.set_xticks(x_idx)
            ax.set_xticklabels(qtrs, rotation=45, fontsize=8.5)
        axes_flat[0].legend(fontsize=8, frameon=False, loc="upper left")
        fig.suptitle(f"23-City Quarterly Event Study: Exposure = {t_label} (Ref = 2025Q4, 95% CI Clustered by City)", fontsize=11)
        fig.tight_layout(rect=[0, 0, 1, 0.96])
        fig.savefig(OUT_CHARTS / fname)
        plt.close(fig)

    # New Chart: 4-Panel Intensive-Margin Event Study with Bite_2025 (Observed vs Ley 2101 Residual vs <30h vs <40h)
    hours_4 = [
        ("mean_usual_hours_priv", "A. Horas privadas observadas"),
        ("resid_hours_priv_s1base", "B. Residuo horas (neto Ley 2101, S1-25)"),
        ("lt30_priv_pct", "C. Proporción <30h asal. privados (pp)"),
        ("lt40_priv_pct", "D. Proporción <40h asal. privados (pp)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.2), sharex=True)
    axes_flat = axes.flatten()
    for ax, (y_col, y_lbl) in zip(axes_flat, hours_4):
        sub_es = es_df[(es_df["treatment"] == "bite_2025") & (es_df["outcome"] == y_col)]
        p_val = float(pt_df[(pt_df["treatment"] == "bite_2025") & (pt_df["outcome"] == y_col)]["pretrend_p"].iloc[0])
        f_val = float(pt_df[(pt_df["treatment"] == "bite_2025") & (pt_df["outcome"] == y_col)]["pretrend_F"].iloc[0])
        ax.errorbar(
            x_idx, sub_es["coef"], yerr=1.96 * sub_es["se"],
            fmt="o-", color="#c0392b" if "resid" in y_col else "#2980b9",
            ecolor="#7f8c8d", capsize=3, lw=1.9, ms=5
        )
        ax.axhline(0, color="black", lw=0.9)
        ax.axvline(qtrs.index("2025Q2") + 0.5, color="#8e44ad", ls="-.", lw=1.1, label="Jul 2025 (44h Ley 2101)")
        ax.axvline(qtrs.index("2025Q4") + 0.5, color="#c0392b", ls=":", lw=1.4, label="Ene 2026 (+23% SMMLV)")
        ax.axvline(qtrs.index("2026Q2") + 0.5, color="#16a085", ls="--", lw=1.2, label="Jul 2026 (42h Ley 2101)")
        ax.set_title(f"{y_lbl} (Pre-F={f_val:.2f}, p={p_val:.3f})", fontsize=9.6)
        ax.set_xticks(x_idx)
        ax.set_xticklabels(qtrs, rotation=45, fontsize=8.5)
    axes_flat[0].legend(fontsize=7.8, frameon=False, loc="lower left")
    fig.suptitle("Estudio de Eventos 23 Ciudades (Exposición = Bite_2025, Ref = 2025Q4): Margen Intensivo y Ajuste Ley 2101", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(OUT_CHARTS / "04_event_study_hours_ley2101.png")
    plt.close(fig)


def main() -> None:
    cpi = pd.read_csv(CPI_CSV)
    cpi_map = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    cols = [
        "YEAR_MONTH", "PER", "MES", "AREA", "DIRECTORIO", "FEX_C18", "OCI",
        "P6040", "P3042", "INGLABO", "P6430", "P6800", "P6920", "FORMAL_DANE", "PENSION_COTIZ",
    ]
    df = pd.read_parquet(PANEL_PATH, columns=cols)

    run_bunching_analysis(df, cpi_map)
    run_did_and_event_study(df, cpi_map)
    print("\nStep 4 complete. Saved bunching sensitivity & Ley 2101 DiD/event-study tables and charts.")


if __name__ == "__main__":
    main()
