"""
Step 6: Causal Closing Test with Strictly Demographic Cells (2024Q1-2026Q3).

Distinguishes whether the relative contraction of private salaried employment in
more SMMLV-exposed groups (Step 5) reflects:
  (a) a net employment loss (drop in total employment-to-PET rate),
  (b) reallocation into self-employment / informal independent work ("rebusque"), or
  (c) dissipation once economic sector (rama) is removed from cell definitions.

Design:
  1. Strictly demographic cells (NO sector / rama, NO occupational position, NO income filter):
     Full working-age population 18+ (P6040 >= 18): occupied (OCI==1), unemployed (DSI==1),
     and inactive / out of labor force (FFT==1).
     4 fixed dimensions:
       - Education (P3042): primaria, bachillerato, tecnica, universitaria
       - Age (P6040): 18-28, 29-44, 45-59, 60+
       - Sex (P3271): H (1), M (2)
       - Geographic domain:
           * Base specification: 23_ciudades, resto_urbano, rural (3 domains)
           * Robustness specification: 23 individual cities + resto_urbano + rural (25 domains)
     Deterministic sequential fusion ensuring n_2025 >= 250 in PET 18+ with 0 dropped obs.
  2. Predetermined exposure (weighted by FEX_C18):
       - Bite_2025_emp (main): share of occupied (OCI==1, INGLABO > 0) in 2025 with
         nominal INGLABO in [0.95 * 1,423,500 ; 1,750,905).
       - Bite_2025_asal (robustness): same share among private salaried workers (P6430==1).
       - Bite_2024_emp (robustness & placebo): same relative band [0.95, 1.23) * SMMLV_2024 in 2024.
       - LeyExp_2025 / LeyExp_2024 (control): share of occupied working P6800 > 44h.
  3. Cell x Quarter panel (2024Q1-2026Q3) with all labor-status outcomes expressed in
     percentage points of cell PET 18+ so accounting identities hold identically:
       occ_pet_pp + desoc_pet_pp + inact_pet_pp == 100
       asal_priv_pet_pp + indep_pet_pp + otros_oci_pet_pp == occ_pet_pp
       indep_inf_pet_pp + indep_form_pet_pp == indep_pet_pp
     Plus log(private salaried), first-stage log(real hourly wage), and mean hours (P6800).
  4. TWFE (S1-2026, T3-2026, 2026 total), implied elasticities (beta_emp / beta_wage),
     p75 vs. p25 IQR effects, quarterly Event Study (ref 2025Q4) with joint pre-trend F-tests,
     2024 vs. 2025 Placebo, and strict accounting assertions.

Outputs (strictly new 06_* files; does not modify 01-05):
  - outputs/tables/06_demo_cells_summary.csv
  - outputs/tables/06_demo_cells_twfe_main.csv
  - outputs/tables/06_demo_cells_event_study.csv
  - outputs/tables/06_demo_cells_placebo_2024_2025.csv
  - outputs/charts/06_demo_cells_event_study.png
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

SMMLV_2024 = 1_300_000.0
SMMLV_2025 = 1_423_500.0
SMMLV_2026 = 1_750_905.0
SMMLV_JUMP_RATIO = SMMLV_2026 / SMMLV_2025  # 1.23

MIN_N_2025 = 250

CITIES_23 = {
    5, 8, 11, 13, 15, 17, 18, 19, 20, 23, 27, 41,
    44, 47, 50, 52, 54, 63, 66, 68, 70, 73, 76,
}

EDU_ORDER = ["primaria", "bachillerato", "tecnica", "universitaria"]

PALETTE = {
    "navy": "#1b365d",
    "blue": "#2980b9",
    "red": "#c0392b",
    "teal": "#16a085",
    "purple": "#8e44ad",
    "amber": "#d35400",
    "gray": "#7f8c8d",
    "light_gray": "#bdc3c7",
}

plt.rcParams.update({
    "figure.dpi": 150,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 9.5,
})


def map_edu4(p3042: pd.Series) -> pd.Series:
    out = pd.Series("primaria", index=p3042.index, dtype="object")
    out.loc[p3042.isin([1, 2, 3])] = "primaria"
    out.loc[p3042.isin([4, 5, 6])] = "bachillerato"
    out.loc[p3042.isin([7, 8, 9])] = "tecnica"
    out.loc[p3042.isin([10, 11, 12, 13])] = "universitaria"
    # P3042 == 99 (24 obs in 18+) defaults to primaria so 0 observations are dropped.
    return out


def map_age4(p6040: pd.Series) -> pd.Series:
    out = pd.Series("60+", index=p6040.index, dtype="object")
    out.loc[(p6040 >= 18) & (p6040 <= 28)] = "18-28"
    out.loc[(p6040 >= 29) & (p6040 <= 44)] = "29-44"
    out.loc[(p6040 >= 45) & (p6040 <= 59)] = "45-59"
    out.loc[p6040 >= 60] = "60+"
    return out


def map_sex2(p3271: pd.Series) -> pd.Series:
    out = p3271.map({1: "H", 2: "M"})
    assert out.notna().all(), "Unexpected missing values in P3271"
    return out


def map_domain3(area: pd.Series, clase: pd.Series) -> pd.Series:
    out = pd.Series("resto_urbano", index=area.index, dtype="object")
    out.loc[clase == 2] = "rural"
    out.loc[area.isin(CITIES_23)] = "23_ciudades"
    return out


def map_domain25(area: pd.Series, clase: pd.Series) -> pd.Series:
    out = map_domain3(area, clase)
    m23 = area.isin(CITIES_23)
    out.loc[m23] = "C_" + area.loc[m23].astype(int).astype(str).str.zfill(2)
    return out


def weighted_quantile(values: np.ndarray, quantiles: list[float], sample_weight: np.ndarray) -> np.ndarray:
    sorter = np.argsort(values)
    v = values[sorter]
    w = sample_weight[sorter]
    cdf = np.cumsum(w) - 0.5 * w
    cdf /= np.sum(w)
    return np.interp(quantiles, cdf, v)


def build_fused_demo_cells(
    df: pd.DataFrame,
    dom_col: str,
    min_n: int = MIN_N_2025,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """
    Deterministic sequential fusion for strictly demographic cells (edu x age x sex x dom)
    ensuring every final cell has n_2025 >= min_n in PET 18+ without discarding any obs.
    Runs on the compact lookup table of unique (edu0, age0, sex0, dom_col) combinations
    and maps the resulting cell_id back to every observation.

    Fusion hierarchy:
      Stage 1: resto_urbano + rural -> resto_pais (for small non-23-city cells)
      Stage 2: adjacent age 60+ + 45-59 -> 45+ (within edu x sex x dom)
      Stage 3 (only if needed, e.g. 23-city grid): adjacent age 18-28 + 29-44 -> 18-44
      Stage 4 (only if needed): pool sex H + M -> HM (within edu x age x dom)
      Stage 5 (only if needed): pool all ages -> 18+ (within edu x sex x dom)
      Stage 6 (only if needed): pool remaining small city cells into 23_ciudades_resto
    """
    # Compact table of all unique initial cells (<= 800 rows) with their 2025 PET counts
    c25_init = (
        df.loc[df["PER"] == 2025]
        .groupby(["edu0", "age0", "sex0", dom_col], sort=False)
        .size()
        .rename("n25_init")
    )
    tbl = (
        df[["edu0", "age0", "sex0", dom_col]]
        .drop_duplicates()
        .reset_index(drop=True)
        .merge(c25_init, on=["edu0", "age0", "sex0", dom_col], how="left")
    )
    tbl["n25_init"] = tbl["n25_init"].fillna(0).astype(int)
    tbl["edu"] = tbl["edu0"]
    tbl["age"] = tbl["age0"]
    tbl["sex"] = tbl["sex0"]
    tbl["dom"] = tbl[dom_col]
    tbl["fusion_stage"] = "0_Sin_fusion"

    def make_key(d: pd.DataFrame) -> pd.Series:
        return d["edu"] + "|" + d["age"] + "|" + d["sex"] + "|" + d["dom"]

    def count_2025(d: pd.DataFrame) -> pd.Series:
        keys = make_key(d)
        c25 = d.groupby(keys)["n25_init"].sum()
        return keys.map(c25).astype(int)

    stats_log: dict[str, int] = {}
    k0 = make_key(tbl)
    c0 = tbl.groupby(k0)["n25_init"].sum()
    stats_log["initial_cells_total"] = int(k0.nunique())
    stats_log["initial_cells_ge_min"] = int((c0 >= min_n).sum())
    stats_log["initial_cells_lt_min"] = int(k0.nunique() - (c0 >= min_n).sum())

    # Stage 1: resto_urbano + rural -> resto_pais
    n25 = count_2025(tbl)
    eas_key = tbl["edu"] + "|" + tbl["age"] + "|" + tbl["sex"]
    small_1 = (n25 < min_n) & tbl["dom"].isin(["resto_urbano", "rural"])
    if small_1.any():
        eas_1 = set(eas_key.loc[small_1].unique())
        mask_1 = eas_key.isin(eas_1) & tbl["dom"].isin(["resto_urbano", "rural"])
        tbl.loc[mask_1, "dom"] = "resto_pais"
        tbl.loc[mask_1, "fusion_stage"] = "1_Dom_resto_pais"
    stats_log["after_stage1_cells"] = int(make_key(tbl).nunique())

    # Stage 2: adjacent age 60+ + 45-59 -> 45+ within (edu, sex, dom)
    n25 = count_2025(tbl)
    esd_key = tbl["edu"] + "|" + tbl["sex"] + "|" + tbl["dom"]
    small_2 = (n25 < min_n) & tbl["age"].isin(["60+", "45-59"])
    if small_2.any():
        esd_2 = set(esd_key.loc[small_2].unique())
        mask_2 = esd_key.isin(esd_2) & tbl["age"].isin(["45-59", "60+"])
        tbl.loc[mask_2, "age"] = "45+"
        tbl.loc[mask_2, "fusion_stage"] = "2_Edad_45+"
    stats_log["after_stage2_cells"] = int(make_key(tbl).nunique())

    # Stage 3: adjacent age 18-28 + 29-44 -> 18-44 within (edu, sex, dom)
    n25 = count_2025(tbl)
    esd_key = tbl["edu"] + "|" + tbl["sex"] + "|" + tbl["dom"]
    small_3 = (n25 < min_n) & tbl["age"].isin(["18-28", "29-44"])
    if small_3.any():
        esd_3 = set(esd_key.loc[small_3].unique())
        mask_3 = esd_key.isin(esd_3) & tbl["age"].isin(["18-28", "29-44"])
        tbl.loc[mask_3, "age"] = "18-44"
        tbl.loc[mask_3, "fusion_stage"] = "3_Edad_18-44"
    stats_log["after_stage3_cells"] = int(make_key(tbl).nunique())

    # Stage 4: pool sex H + M -> HM within (edu, age, dom)
    n25 = count_2025(tbl)
    ead_key = tbl["edu"] + "|" + tbl["age"] + "|" + tbl["dom"]
    small_4 = n25 < min_n
    if small_4.any():
        ead_4 = set(ead_key.loc[small_4].unique())
        mask_4 = ead_key.isin(ead_4)
        tbl.loc[mask_4, "sex"] = "HM"
        tbl.loc[mask_4, "fusion_stage"] = "4_Sexo_HM"
    stats_log["after_stage4_cells"] = int(make_key(tbl).nunique())

    # Stage 5: pool all ages -> 18+ within (edu, sex, dom)
    n25 = count_2025(tbl)
    esd_key = tbl["edu"] + "|" + tbl["sex"] + "|" + tbl["dom"]
    small_5 = n25 < min_n
    if small_5.any():
        esd_5 = set(esd_key.loc[small_5].unique())
        mask_5 = esd_key.isin(esd_5)
        tbl.loc[mask_5, "age"] = "18+"
        tbl.loc[mask_5, "fusion_stage"] = "5_Edad_18+"
    stats_log["after_stage5_cells"] = int(make_key(tbl).nunique())

    # Stage 6: residual small cells -> pool domain into 23_ciudades_resto (for cities) or nacional
    n25 = count_2025(tbl)
    small_6 = n25 < min_n
    if small_6.any():
        is_city = tbl["dom"].str.startswith("C_")
        tbl.loc[small_6 & is_city, "dom"] = "23_ciudades_resto"
        tbl.loc[small_6 & (~is_city), "dom"] = "nacional"
        tbl.loc[small_6, "fusion_stage"] = "6_Dom_residual"

        n25 = count_2025(tbl)
        small_6b = n25 < min_n
        if small_6b.any():
            edus_6b = set(tbl.loc[small_6b, "edu"].unique())
            m6b = small_6b | (tbl["dom"].isin(["23_ciudades_resto", "nacional"]) & tbl["edu"].isin(edus_6b))
            tbl.loc[m6b, "dom"] = "nacional"
            tbl.loc[m6b, "age"] = "18+"
            tbl.loc[m6b, "sex"] = "HM"
            tbl.loc[m6b, "fusion_stage"] = "6_Dom_residual"
    stats_log["after_stage6_cells"] = int(make_key(tbl).nunique())

    tbl["cell_id"] = make_key(tbl)
    c25_final = tbl.groupby("cell_id")["n25_init"].sum()
    assert (c25_final >= min_n).all(), f"Found cells with n_2025 < {min_n}: {c25_final[c25_final < min_n]}"

    stats_log["final_cells"] = int(tbl["cell_id"].nunique())
    stats_log["min_n_2025"] = int(c25_final.min())
    stats_log["p25_n_2025"] = int(np.percentile(c25_final, 25))
    stats_log["median_n_2025"] = int(c25_final.median())
    stats_log["p75_n_2025"] = int(np.percentile(c25_final, 75))
    stats_log["max_n_2025"] = int(c25_final.max())

    # Fast map back to full 1.68M DataFrame
    mapped = df[["edu0", "age0", "sex0", dom_col]].merge(
        tbl[["edu0", "age0", "sex0", dom_col, "cell_id", "edu", "age", "sex", "dom", "fusion_stage"]],
        on=["edu0", "age0", "sex0", dom_col],
        how="left",
    )
    assert len(mapped) == len(df) and mapped["cell_id"].notna().all(), "Mapping failed or dropped obs!"
    return mapped[["cell_id", "edu", "age", "sex", "dom", "fusion_stage"]], stats_log


class FWLClusterResult:
    """Exact WLS + Cell FE (FWL within-transformation) with cluster-robust SEs matching statsmodels."""

    def __init__(
        self,
        params: pd.Series,
        bse: pd.Series,
        pvalues: pd.Series,
        vcov: pd.DataFrame,
        nobs: int,
        n_clusters: int,
        rsquared: float,
    ):
        self.params = params
        self.bse = bse
        self.pvalues = pvalues
        self.vcov = vcov
        self.nobs = nobs
        self.n_clusters = n_clusters
        self.rsquared = rsquared

    def f_test_zero(self, cols: list[str]) -> tuple[float, float]:
        b = self.params.loc[cols].to_numpy(dtype=np.float64)
        V = self.vcov.loc[cols, cols].to_numpy(dtype=np.float64)
        q = len(cols)
        wald = float(b.T @ np.linalg.solve(V, b))
        f_val = wald / q
        p_val = float(stats.f.sf(f_val, q, self.n_clusters - 1))
        return f_val, p_val


def fit_twfe_fwl(
    data: pd.DataFrame,
    y_col: str,
    x_cols: list[str],
    weight_col: str,
    cluster_col: str,
    cell_col: str = "cell_id",
    time_col: str = "QTR",
) -> FWLClusterResult:
    """
    Exact WLS with cell_id + QTR fixed effects and cluster-robust SEs (when weight_col is
    constant within cell_id and cluster_col is coarser than or equal to cell_id).
    """
    n = len(data)
    y = data[y_col].to_numpy(dtype=np.float64)
    w = data[weight_col].to_numpy(dtype=np.float64)

    # Quarter dummies (drop first to avoid collinearity with cell FE)
    q_dummies = pd.get_dummies(data[time_col], drop_first=True, dtype=np.float64)
    z_names = list(x_cols) + [f"Q_{c}" for c in q_dummies.columns]
    Z = np.column_stack([data[x_cols].to_numpy(dtype=np.float64), q_dummies.to_numpy(dtype=np.float64)])

    # Exact within-cell demeaning
    cell_codes, cell_uniques = pd.factorize(data[cell_col], sort=False)
    n_cells = len(cell_uniques)
    cell_counts = np.bincount(cell_codes, minlength=n_cells).astype(np.float64)

    y_cmean = np.bincount(cell_codes, weights=y, minlength=n_cells) / cell_counts
    y_dm = y - y_cmean[cell_codes]

    Z_dm = np.empty_like(Z)
    for j in range(Z.shape[1]):
        z_cmean = np.bincount(cell_codes, weights=Z[:, j], minlength=n_cells) / cell_counts
        Z_dm[:, j] = Z[:, j] - z_cmean[cell_codes]

    # WLS on demeaned data
    sw = np.sqrt(w)
    Zw = Z_dm * sw[:, None]
    yw = y_dm * sw
    ZtWZ = Zw.T @ Zw
    ZtWy = Zw.T @ yw
    beta = np.linalg.solve(ZtWZ, ZtWy)
    resid = y_dm - Z_dm @ beta

    # Full-model R^2 (matching statsmodels WLS R^2 with intercept/FE)
    y_wmean = float(np.sum(w * y) / np.sum(w))
    sst = float(np.sum(w * (y - y_wmean) ** 2))
    ssr = float(np.sum(w * resid ** 2))
    r2 = 1.0 - ssr / sst if sst > 0 else np.nan

    # Cluster-robust sandwich covariance matching statsmodels cov_type="cluster"
    cl_codes, cl_uniques = pd.factorize(data[cluster_col], sort=False)
    G = len(cl_uniques)
    scores = Z_dm * (w * resid)[:, None]  # n x k
    k = Z.shape[1]
    S_g = np.zeros((G, k), dtype=np.float64)
    np.add.at(S_g, cl_codes, scores)
    meat = S_g.T @ S_g
    bread = np.linalg.inv(ZtWZ)

    k_full = k + n_cells
    scale = (G / (G - 1.0)) * ((n - 1.0) / (n - k_full))
    V = scale * (bread @ meat @ bread)

    se = np.sqrt(np.diag(V))
    # Statsmodels WLS(..., cov_type="cluster") uses z-distribution (use_t=False) by default
    z_stat = beta / se
    pvals = 2.0 * stats.norm.sf(np.abs(z_stat))

    return FWLClusterResult(
        params=pd.Series(beta, index=z_names),
        bse=pd.Series(se, index=z_names),
        pvalues=pd.Series(pvals, index=z_names),
        vcov=pd.DataFrame(V, index=z_names, columns=z_names),
        nobs=n,
        n_clusters=G,
        rsquared=r2,
    )


def verify_fwl_matches_statsmodels(panel: pd.DataFrame) -> None:
    """Assert exact numerical equivalence between fit_twfe_fwl and smf.wls(..., cov_type='cluster')."""
    p = panel.copy()
    p["post_all"] = (p["PER"] == 2026).astype(float)
    p["tr_all"] = p["bite_2025_emp"] * p["post_all"]
    p["ley_all"] = p["ley_exp_2025"] * p["post_all"]
    m_sm = smf.wls("occ_pet_pp ~ tr_all + ley_all + C(cell_id) + C(QTR)", data=p, weights=p["pet_2025_mo"]).fit(
        cov_type="cluster", cov_kwds={"groups": p["cell_id"]}
    )
    m_fwl = fit_twfe_fwl(p, "occ_pet_pp", ["tr_all", "ley_all"], "pet_2025_mo", "cell_id")
    assert abs(float(m_sm.params["tr_all"]) - float(m_fwl.params["tr_all"])) < 1e-8, "FWL beta mismatch!"
    assert abs(float(m_sm.bse["tr_all"]) - float(m_fwl.bse["tr_all"])) < 1e-8, "FWL SE mismatch!"
    assert abs(float(m_sm.pvalues["tr_all"]) - float(m_fwl.pvalues["tr_all"])) < 1e-7, "FWL p-value mismatch!"
    print("  [Verified] FWL within-cell WLS matches statsmodels WLS+cluster to < 1e-8.")


def build_grid_panel_and_cells(
    df: pd.DataFrame,
    grid_name: str,
    dom_col: str,
    min_n: int = MIN_N_2025,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """
    Constructs fused cells, cell-level predetermined exposure metadata, and balanced
    cell x quarter panel (2024Q1-2026Q3) for a given geographic grid.
    """
    fused, fuse_log = build_fused_demo_cells(df, dom_col=dom_col, min_n=min_n)
    g_df = df.copy()
    for col in fused.columns:
        g_df[col] = fused[col].values

    # Pre-compute boolean flags as float/int for fast vectorized aggregation
    is_oci = (g_df["OCI"] == 1).to_numpy()
    is_dsi = (g_df["DSI"] == 1).to_numpy()
    is_ini = (g_df["FFT"] == 1).to_numpy()
    assert np.all((is_oci.astype(int) + is_dsi.astype(int) + is_ini.astype(int)) == 1), (
        "OCI + DSI + FFT != 1 for PET 18+"
    )

    p6430 = g_df["P6430"].to_numpy()
    pens = g_df["PENSION_COTIZ"].fillna(0).to_numpy()

    g_df["w_pet"] = g_df["FEX_C18"].to_numpy(dtype=np.float64)
    w = g_df["w_pet"].to_numpy()

    g_df["w_oci"] = np.where(is_oci, w, 0.0)
    g_df["w_dsi"] = np.where(is_dsi, w, 0.0)
    g_df["w_ini"] = np.where(is_ini, w, 0.0)

    is_asal = is_oci & (p6430 == 1)
    is_asal_form = is_asal & (pens == 1)
    is_asal_inf = is_asal & (pens == 0)
    is_indep = is_oci & np.isin(p6430, [4, 5])
    is_indep_inf = is_indep & (pens == 0)
    is_indep_form = is_indep & (pens == 1)
    is_otros_oci = is_oci & (~is_asal) & (~is_indep)

    g_df["w_asal"] = np.where(is_asal, w, 0.0)
    g_df["w_asal_form"] = np.where(is_asal_form, w, 0.0)
    g_df["w_asal_inf"] = np.where(is_asal_inf, w, 0.0)
    g_df["w_indep"] = np.where(is_indep, w, 0.0)
    g_df["w_indep_inf"] = np.where(is_indep_inf, w, 0.0)
    g_df["w_indep_form"] = np.where(is_indep_form, w, 0.0)
    g_df["w_otros_oci"] = np.where(is_otros_oci, w, 0.0)

    # First-stage & intensive margin weighted numerators/denominators
    hw = g_df["REAL_HOURLY_WAGE"].to_numpy(dtype=np.float64)
    hrs = g_df["P6800"].to_numpy(dtype=np.float64)
    m_hw_oci = is_oci & np.isfinite(hw) & (hw > 0)
    m_hw_asal = is_asal & np.isfinite(hw) & (hw > 0)
    m_hrs_oci = is_oci & np.isfinite(hrs) & (hrs > 0)
    m_hrs_asal = is_asal & np.isfinite(hrs) & (hrs > 0)

    g_df["whw_oci_num"] = np.where(m_hw_oci, w * hw, 0.0)
    g_df["whw_oci_den"] = np.where(m_hw_oci, w, 0.0)
    g_df["whw_asal_num"] = np.where(m_hw_asal, w * hw, 0.0)
    g_df["whw_asal_den"] = np.where(m_hw_asal, w, 0.0)

    g_df["whrs_oci_num"] = np.where(m_hrs_oci, w * hrs, 0.0)
    g_df["whrs_oci_den"] = np.where(m_hrs_oci, w, 0.0)
    g_df["whrs_asal_num"] = np.where(m_hrs_asal, w * hrs, 0.0)
    g_df["whrs_asal_den"] = np.where(m_hrs_asal, w, 0.0)

    # 1. Cell-level predetermined exposure (2025 & 2024)
    ing = g_df["INGLABO"].to_numpy(dtype=np.float64)
    m_ing_pos = np.isfinite(ing) & (ing > 0)

    g_df["w_oci_ing"] = np.where(is_oci & m_ing_pos, w, 0.0)
    g_df["w_asal_ing"] = np.where(is_asal & m_ing_pos, w, 0.0)

    in_bite25 = (ing >= 0.95 * SMMLV_2025) & (ing < SMMLV_2026)
    in_bite24 = (ing >= 0.95 * SMMLV_2024) & (ing < SMMLV_JUMP_RATIO * SMMLV_2024)
    gt44 = np.isfinite(hrs) & (hrs > 44.0)

    g_df["w_bite25_emp"] = np.where(is_oci & m_ing_pos & in_bite25, w, 0.0)
    g_df["w_bite25_asal"] = np.where(is_asal & m_ing_pos & in_bite25, w, 0.0)
    g_df["w_bite24_emp"] = np.where(is_oci & m_ing_pos & in_bite24, w, 0.0)
    g_df["w_bite24_asal"] = np.where(is_asal & m_ing_pos & in_bite24, w, 0.0)
    g_df["w_ley_emp"] = np.where(is_oci & gt44, w, 0.0)

    # Aggregate 2025 & 2024 cell metadata
    def agg_year(sub: pd.DataFrame, yr_tag: str) -> pd.DataFrame:
        ag = sub.groupby("cell_id", sort=True).agg(
            n_pet=("w_pet", "size"),
            w_pet=("w_pet", "sum"),
            w_oci=("w_oci", "sum"),
            w_asal=("w_asal", "sum"),
            w_indep=("w_indep", "sum"),
            w_indep_inf=("w_indep_inf", "sum"),
            w_dsi=("w_dsi", "sum"),
            w_ini=("w_ini", "sum"),
            w_oci_ing=("w_oci_ing", "sum"),
            w_asal_ing=("w_asal_ing", "sum"),
            w_bite25_emp=("w_bite25_emp", "sum"),
            w_bite25_asal=("w_bite25_asal", "sum"),
            w_bite24_emp=("w_bite24_emp", "sum"),
            w_bite24_asal=("w_bite24_asal", "sum"),
            w_ley_emp=("w_ley_emp", "sum"),
        )
        out = pd.DataFrame(index=ag.index)
        out[f"n_{yr_tag}"] = ag["n_pet"].astype(int)
        out[f"pet_{yr_tag}_mo"] = ag["w_pet"] / 12.0
        out[f"oci_{yr_tag}_mo"] = ag["w_oci"] / 12.0
        out[f"asal_{yr_tag}_mo"] = ag["w_asal"] / 12.0
        out[f"occ_pet_{yr_tag}_pp"] = ag["w_oci"] / ag["w_pet"] * 100.0
        out[f"asal_pet_{yr_tag}_pp"] = ag["w_asal"] / ag["w_pet"] * 100.0
        out[f"indep_pet_{yr_tag}_pp"] = ag["w_indep"] / ag["w_pet"] * 100.0
        out[f"indep_inf_pet_{yr_tag}_pp"] = ag["w_indep_inf"] / ag["w_pet"] * 100.0
        out[f"desoc_pet_{yr_tag}_pp"] = ag["w_dsi"] / ag["w_pet"] * 100.0
        out[f"inact_pet_{yr_tag}_pp"] = ag["w_ini"] / ag["w_pet"] * 100.0
        if yr_tag == "2025":
            out["bite_2025_emp"] = ag["w_bite25_emp"] / ag["w_oci_ing"]
            out["bite_2025_asal"] = np.where(ag["w_asal_ing"] > 0, ag["w_bite25_asal"] / ag["w_asal_ing"], np.nan)
            out["ley_exp_2025"] = ag["w_ley_emp"] / ag["w_oci"]
        else:
            out["bite_2024_emp"] = ag["w_bite24_emp"] / ag["w_oci_ing"]
            out["bite_2024_asal"] = np.where(ag["w_asal_ing"] > 0, ag["w_bite24_asal"] / ag["w_asal_ing"], np.nan)
            out["ley_exp_2024"] = ag["w_ley_emp"] / ag["w_oci"]
        return out

    meta_static = g_df.groupby("cell_id", sort=True)[["edu", "age", "sex", "dom", "fusion_stage"]].first()
    meta_25 = agg_year(g_df[g_df["PER"] == 2025], "2025")
    meta_24 = agg_year(g_df[g_df["PER"] == 2024], "2024")

    # 2026 Jan-Sep counts for completeness
    n_26 = g_df[g_df["PER"] == 2026].groupby("cell_id")["w_pet"].size().rename("n_2026_jansep")

    cells_df = (
        meta_static.join(meta_24).join(meta_25).join(n_26)
        .reset_index()
        .sort_values("bite_2025_emp", ascending=False)
        .reset_index(drop=True)
    )
    cells_df.insert(0, "grid", grid_name)

    # 2. Balanced Cell x Quarter panel (2024Q1-2026Q3)
    q_agg = g_df.groupby(["cell_id", "QTR"], sort=True).agg(
        n_unw=("w_pet", "size"),
        w_pet=("w_pet", "sum"),
        w_oci=("w_oci", "sum"),
        w_dsi=("w_dsi", "sum"),
        w_ini=("w_ini", "sum"),
        w_asal=("w_asal", "sum"),
        w_asal_form=("w_asal_form", "sum"),
        w_asal_inf=("w_asal_inf", "sum"),
        w_indep=("w_indep", "sum"),
        w_indep_inf=("w_indep_inf", "sum"),
        w_indep_form=("w_indep_form", "sum"),
        w_otros_oci=("w_otros_oci", "sum"),
        whw_oci_num=("whw_oci_num", "sum"),
        whw_oci_den=("whw_oci_den", "sum"),
        whw_asal_num=("whw_asal_num", "sum"),
        whw_asal_den=("whw_asal_den", "sum"),
        whrs_oci_num=("whrs_oci_num", "sum"),
        whrs_oci_den=("whrs_oci_den", "sum"),
        whrs_asal_num=("whrs_asal_num", "sum"),
        whrs_asal_den=("whrs_asal_den", "sum"),
    ).reset_index()

    q_agg["PER"] = q_agg["QTR"].str.slice(0, 4).astype(int)
    q_agg["pet_mo"] = q_agg["w_pet"] / 3.0
    q_agg["asal_priv_mo"] = q_agg["w_asal"] / 3.0

    # All rates in percentage points of cell PET 18+
    q_agg["occ_pet_pp"] = q_agg["w_oci"] / q_agg["w_pet"] * 100.0
    q_agg["desoc_pet_pp"] = q_agg["w_dsi"] / q_agg["w_pet"] * 100.0
    q_agg["inact_pet_pp"] = q_agg["w_ini"] / q_agg["w_pet"] * 100.0

    q_agg["asal_priv_pet_pp"] = q_agg["w_asal"] / q_agg["w_pet"] * 100.0
    q_agg["asal_priv_form_pet_pp"] = q_agg["w_asal_form"] / q_agg["w_pet"] * 100.0
    q_agg["asal_priv_inf_pet_pp"] = q_agg["w_asal_inf"] / q_agg["w_pet"] * 100.0

    q_agg["indep_pet_pp"] = q_agg["w_indep"] / q_agg["w_pet"] * 100.0
    q_agg["indep_inf_pet_pp"] = q_agg["w_indep_inf"] / q_agg["w_pet"] * 100.0
    q_agg["indep_form_pet_pp"] = q_agg["w_indep_form"] / q_agg["w_pet"] * 100.0
    q_agg["otros_oci_pet_pp"] = q_agg["w_otros_oci"] / q_agg["w_pet"] * 100.0

    q_agg["log_asal_priv"] = np.where(q_agg["asal_priv_mo"] > 0, np.log(q_agg["asal_priv_mo"]), np.nan)

    # First-stage wages and intensive-margin hours
    hw_oci = np.where(q_agg["whw_oci_den"] > 0, q_agg["whw_oci_num"] / q_agg["whw_oci_den"], np.nan)
    hw_asal = np.where(q_agg["whw_asal_den"] > 0, q_agg["whw_asal_num"] / q_agg["whw_asal_den"], np.nan)
    q_agg["log_real_hw_oci"] = np.where(hw_oci > 0, np.log(hw_oci), np.nan)
    q_agg["log_real_hw_asal"] = np.where(hw_asal > 0, np.log(hw_asal), np.nan)
    q_agg["mean_hours_oci"] = np.where(q_agg["whrs_oci_den"] > 0, q_agg["whrs_oci_num"] / q_agg["whrs_oci_den"], np.nan)
    q_agg["mean_hours_asal"] = np.where(q_agg["whrs_asal_den"] > 0, q_agg["whrs_asal_num"] / q_agg["whrs_asal_den"], np.nan)

    # Strict level accounting assertions on every cell-quarter
    tot_pet_check = q_agg["occ_pet_pp"] + q_agg["desoc_pet_pp"] + q_agg["inact_pet_pp"]
    assert np.allclose(tot_pet_check, 100.0, atol=1e-9), "PET decomposition does not sum to 100!"
    oci_decomp_check = q_agg["asal_priv_pet_pp"] + q_agg["indep_pet_pp"] + q_agg["otros_oci_pet_pp"]
    assert np.allclose(oci_decomp_check, q_agg["occ_pet_pp"], atol=1e-9), "OCI decomposition does not sum to occ_pet_pp!"
    indep_decomp_check = q_agg["indep_inf_pet_pp"] + q_agg["indep_form_pet_pp"]
    assert np.allclose(indep_decomp_check, q_agg["indep_pet_pp"], atol=1e-9), "Indep decomposition does not sum to indep_pet_pp!"
    asal_decomp_check = q_agg["asal_priv_form_pet_pp"] + q_agg["asal_priv_inf_pet_pp"]
    assert np.allclose(asal_decomp_check, q_agg["asal_priv_pet_pp"], atol=1e-9), "Asal decomposition does not sum to asal_priv_pet_pp!"

    panel = q_agg.merge(
        cells_df[[
            "cell_id", "edu", "age", "sex", "dom", "fusion_stage",
            "pet_2025_mo", "pet_2024_mo",
            "bite_2025_emp", "bite_2025_asal", "bite_2024_emp", "bite_2024_asal",
            "ley_exp_2025", "ley_exp_2024",
        ]],
        on="cell_id",
        how="left",
    )

    n_cells = panel["cell_id"].nunique()
    n_qtrs = panel["QTR"].nunique()
    assert len(panel) == n_cells * n_qtrs, f"Unbalanced panel for {grid_name}: {len(panel)} vs {n_cells}*{n_qtrs}"

    return cells_df, panel, fuse_log


OUTCOMES = [
    ("occ_pet_pp", "Tasa de ocupación total (OCI/PET, pp)"),
    ("asal_priv_pet_pp", "Asalariados privados / PET (pp)"),
    ("log_asal_priv", "Log(asalariados privados)"),
    ("asal_priv_form_pet_pp", "Asalariados privados formales / PET (pp)"),
    ("asal_priv_inf_pet_pp", "Asalariados privados informales / PET (pp)"),
    ("indep_pet_pp", "Cuentapropistas e independientes / PET (pp)"),
    ("indep_inf_pet_pp", "Cuentapropistas informales / PET (pp)"),
    ("indep_form_pet_pp", "Cuentapropistas cotizantes / PET (pp)"),
    ("otros_oci_pet_pp", "Otros ocupados (público/domést./fam.) / PET (pp)"),
    ("desoc_pet_pp", "Desocupación / PET (pp)"),
    ("inact_pet_pp", "Inactividad / PET (pp)"),
    ("log_real_hw_oci", "Log salario real por hora (ocupados)"),
    ("log_real_hw_asal", "Log salario real por hora (asalariados priv.)"),
    ("mean_hours_oci", "Horas habituales medias P6800 (ocupados)"),
    ("mean_hours_asal", "Horas habituales medias P6800 (asalariados priv.)"),
]


def summarize_exposure(cells_df: pd.DataFrame, col: str, weight_col: str = "pet_2025_mo") -> dict[str, float]:
    sub = cells_df[[col, weight_col]].dropna()
    v = sub[col].to_numpy(dtype=np.float64)
    w = sub[weight_col].to_numpy(dtype=np.float64)
    wmean = float(np.average(v, weights=w))
    wsd = float(np.sqrt(np.average((v - wmean) ** 2, weights=w)))
    wp25, wp50, wp75 = weighted_quantile(v, [0.25, 0.50, 0.75], w)
    p25_u, p75_u = float(np.percentile(v, 25)), float(np.percentile(v, 75))
    return {
        "wmean": wmean,
        "wsd": wsd,
        "wp25": float(wp25),
        "wp50": float(wp50),
        "wp75": float(wp75),
        "wiqr": float(wp75 - wp25),
        "unw_p25": p25_u,
        "unw_p75": p75_u,
        "unw_iqr": p75_u - p25_u,
        "min": float(v.min()),
        "max": float(v.max()),
    }


def run_twfe_block(
    panel: pd.DataFrame,
    cells_df: pd.DataFrame,
    grid_name: str,
    bite_col: str,
    ley_col: str,
    spec_label: str,
    alt_cluster_col: str,
    alt_cluster_label: str,
) -> list[dict]:
    p = panel.copy()
    p["post_s1_26"] = p["QTR"].isin(["2026Q1", "2026Q2"]).astype(float)
    p["post_t3_26"] = (p["QTR"] == "2026Q3").astype(float)
    p["post_26_all"] = (p["PER"] == 2026).astype(float)

    p["tr_s1"] = p[bite_col] * p["post_s1_26"]
    p["tr_t3"] = p[bite_col] * p["post_t3_26"]
    p["tr_all"] = p[bite_col] * p["post_26_all"]

    p["ley_s1"] = p[ley_col] * p["post_s1_26"]
    p["ley_t3"] = p[ley_col] * p["post_t3_26"]
    p["ley_all"] = p[ley_col] * p["post_26_all"]

    exp_stats = summarize_exposure(cells_df, bite_col, "pet_2025_mo")
    iqr_w = exp_stats["wiqr"]

    # First pass: estimate all outcomes to get wage first-stage betas for implied elasticities
    temp_rows = []
    betas_by_outcome: dict[str, dict[str, float]] = {}
    base_means_2025: dict[str, float] = {}

    p25_sub = p[p["PER"] == 2025]
    for y_col, _ in OUTCOMES:
        m_valid = p25_sub[y_col].notna()
        base_means_2025[y_col] = float(
            np.average(p25_sub.loc[m_valid, y_col], weights=p25_sub.loc[m_valid, "pet_2025_mo"])
        )

    for y_col, y_lbl in OUTCOMES:
        sub = p.dropna(subset=[y_col, bite_col, ley_col, "pet_2025_mo"]).copy()
        x_split = ["tr_s1", "tr_t3", "ley_s1", "ley_t3"]
        x_pool = ["tr_all", "ley_all"]

        m_cell = fit_twfe_fwl(sub, y_col, x_split, "pet_2025_mo", "cell_id")
        m_cell_p = fit_twfe_fwl(sub, y_col, x_pool, "pet_2025_mo", "cell_id")

        m_alt = fit_twfe_fwl(sub, y_col, x_split, "pet_2025_mo", alt_cluster_col)
        m_alt_p = fit_twfe_fwl(sub, y_col, x_pool, "pet_2025_mo", alt_cluster_col)

        b_s1 = float(m_cell.params["tr_s1"])
        b_t3 = float(m_cell.params["tr_t3"])
        b_all = float(m_cell_p.params["tr_all"])
        betas_by_outcome[y_col] = {"S1": b_s1, "T3": b_t3, "ALL": b_all}

        temp_rows.append({
            "grid": grid_name,
            "exposure": bite_col,
            "spec_label": spec_label,
            "alt_cluster_type": alt_cluster_label,
            "outcome": y_col,
            "outcome_label": y_lbl,
            "base_mean_2025": round(base_means_2025[y_col], 4),
            "bite_w_iqr": round(iqr_w, 4),
            "n_obs": int(m_cell.nobs),
            "n_cells": int(sub["cell_id"].nunique()),
            "n_alt_clusters": int(sub[alt_cluster_col].nunique()),
            # S1-2026
            "beta_S1_2026": b_s1,
            "se_cell_S1": float(m_cell.bse["tr_s1"]),
            "p_cell_S1": float(m_cell.pvalues["tr_s1"]),
            "se_alt_S1": float(m_alt.bse["tr_s1"]),
            "p_alt_S1": float(m_alt.pvalues["tr_s1"]),
            "iqr_eff_S1": b_s1 * iqr_w,
            "gamma_ley_S1": float(m_cell.params["ley_s1"]),
            "p_ley_S1": float(m_cell.pvalues["ley_s1"]),
            # T3-2026
            "beta_T3_2026": b_t3,
            "se_cell_T3": float(m_cell.bse["tr_t3"]),
            "p_cell_T3": float(m_cell.pvalues["tr_t3"]),
            "se_alt_T3": float(m_alt.bse["tr_t3"]),
            "p_alt_T3": float(m_alt.pvalues["tr_t3"]),
            "iqr_eff_T3": b_t3 * iqr_w,
            "gamma_ley_T3": float(m_cell.params["ley_t3"]),
            "p_ley_T3": float(m_cell.pvalues["ley_t3"]),
            # 2026 Total
            "beta_2026_total": b_all,
            "se_cell_2026": float(m_cell_p.bse["tr_all"]),
            "p_cell_2026": float(m_cell_p.pvalues["tr_all"]),
            "se_alt_2026": float(m_alt_p.bse["tr_all"]),
            "p_alt_2026": float(m_alt_p.pvalues["tr_all"]),
            "iqr_eff_2026": b_all * iqr_w,
            "gamma_ley_2026": float(m_cell_p.params["ley_all"]),
            "p_ley_2026": float(m_cell_p.pvalues["ley_all"]),
            "r2_split": float(m_cell.rsquared),
        })

    # Strict accounting identity assertions on TWFE betas
    for per_k in ("S1", "T3", "ALL"):
        s_pet = (
            betas_by_outcome["occ_pet_pp"][per_k]
            + betas_by_outcome["desoc_pet_pp"][per_k]
            + betas_by_outcome["inact_pet_pp"][per_k]
        )
        assert abs(s_pet) < 1e-6, (
            f"TWFE accounting violation ({grid_name}/{bite_col}/{per_k}): "
            f"occ+desoc+inact = {s_pet}"
        )
        s_oci = (
            betas_by_outcome["asal_priv_pet_pp"][per_k]
            + betas_by_outcome["indep_pet_pp"][per_k]
            + betas_by_outcome["otros_oci_pet_pp"][per_k]
            - betas_by_outcome["occ_pet_pp"][per_k]
        )
        assert abs(s_oci) < 1e-6, f"TWFE OCI decomp violation: {s_oci}"
        s_ind = (
            betas_by_outcome["indep_inf_pet_pp"][per_k]
            + betas_by_outcome["indep_form_pet_pp"][per_k]
            - betas_by_outcome["indep_pet_pp"][per_k]
        )
        assert abs(s_ind) < 1e-6, f"TWFE Indep decomp violation: {s_ind}"

    # Attach implied elasticities (beta_emp / beta_wage)
    bw_oci = betas_by_outcome["log_real_hw_oci"]
    bw_asal = betas_by_outcome["log_real_hw_asal"]

    for row in temp_rows:
        yc = row["outcome"]
        bm = base_means_2025[yc]
        for per_k, b_col, e_col in [
            ("S1", "beta_S1_2026", "implied_elast_S1"),
            ("T3", "beta_T3_2026", "implied_elast_T3"),
            ("ALL", "beta_2026_total", "implied_elast_2026"),
        ]:
            if yc == "log_asal_priv":
                val = row[b_col] / bw_asal[per_k] if abs(bw_asal[per_k]) > 1e-6 else np.nan
            elif yc in ("asal_priv_pet_pp", "asal_priv_form_pet_pp", "asal_priv_inf_pet_pp"):
                # Proportional employment change (beta_pp / base_mean_pp) divided by beta_log_wage_asal
                val = (row[b_col] / bm) / bw_asal[per_k] if (abs(bw_asal[per_k]) > 1e-6 and bm > 0) else np.nan
            elif yc in ("occ_pet_pp", "indep_pet_pp", "indep_inf_pet_pp", "indep_form_pet_pp"):
                val = (row[b_col] / bm) / bw_oci[per_k] if (abs(bw_oci[per_k]) > 1e-6 and bm > 0) else np.nan
            else:
                val = np.nan
            row[e_col] = round(val, 4) if np.isfinite(val) else np.nan

        # Round float fields cleanly for CSV export
        for k, v in list(row.items()):
            if isinstance(v, float) and np.isfinite(v) and k not in ("bite_w_iqr", "base_mean_2025"):
                row[k] = round(v, 4)

    return temp_rows


def run_event_study(
    panel: pd.DataFrame,
    grid_name: str,
    bite_col: str,
    ley_col: str,
) -> list[dict]:
    p = panel.copy()
    qtrs = sorted(p["QTR"].unique())
    ref_q = "2025Q4"
    es_qtrs = [q for q in qtrs if q != ref_q]
    pre_qtrs = [q for q in es_qtrs if q < "2026Q1"]

    tr_terms = []
    ley_terms = []
    for q in es_qtrs:
        tcol = f"es_q_{q}"
        lcol = f"ley_q_{q}"
        ind = (p["QTR"] == q).astype(float)
        p[tcol] = p[bite_col] * ind
        p[lcol] = p[ley_col] * ind
        tr_terms.append(tcol)
        ley_terms.append(lcol)

    x_all = tr_terms + ley_terms
    pre_cols = [f"es_q_{q}" for q in pre_qtrs]

    records = []
    es_coefs: dict[str, dict[str, float]] = {}

    for y_col, y_lbl in OUTCOMES:
        sub = p.dropna(subset=[y_col, bite_col, ley_col, "pet_2025_mo"]).copy()
        mod = fit_twfe_fwl(sub, y_col, x_all, "pet_2025_mo", "cell_id")
        f_val, p_pre = mod.f_test_zero(pre_cols)

        es_coefs[y_col] = {}
        n_cells = int(sub["cell_id"].nunique())

        for q in qtrs:
            if q == ref_q:
                c, se, pv = 0.0, 0.0, np.nan
            else:
                c = float(mod.params[f"es_q_{q}"])
                se = float(mod.bse[f"es_q_{q}"])
                pv = float(mod.pvalues[f"es_q_{q}"])
            es_coefs[y_col][q] = c
            records.append({
                "grid": grid_name,
                "exposure": bite_col,
                "outcome": y_col,
                "outcome_label": y_lbl,
                "QTR": q,
                "coef": round(c, 4),
                "se": round(se, 4),
                "p_val": round(pv, 4) if np.isfinite(pv) else np.nan,
                "ci_lo": round(c - 1.96 * se, 4),
                "ci_hi": round(c + 1.96 * se, 4),
                "pretrend_F": round(f_val, 3),
                "pretrend_p": round(p_pre, 4),
                "n_obs": int(mod.nobs),
                "n_cells": n_cells,
            })

    # Accounting identity check on every quarter of the event study
    for q in qtrs:
        s_pet = es_coefs["occ_pet_pp"][q] + es_coefs["desoc_pet_pp"][q] + es_coefs["inact_pet_pp"][q]
        assert abs(s_pet) < 1e-6, f"ES accounting violation ({grid_name}/{bite_col}/{q}): {s_pet}"

    return records


def run_placebo_2024_2025(
    panel: pd.DataFrame,
    grid_name: str,
    bite_col: str,
    ley_col: str,
    alt_cluster_col: str,
    alt_cluster_label: str,
) -> list[dict]:
    p2425 = panel[panel["PER"].isin([2024, 2025])].copy()
    p2425["post_2025"] = (p2425["PER"] == 2025).astype(float)
    p2425["post_s1_25"] = p2425["QTR"].isin(["2025Q1", "2025Q2"]).astype(float)
    p2425["post_s2_25"] = p2425["QTR"].isin(["2025Q3", "2025Q4"]).astype(float)

    p2425["tr_p25"] = p2425[bite_col] * p2425["post_2025"]
    p2425["ley_p25"] = p2425[ley_col] * p2425["post_2025"]
    p2425["tr_ps1"] = p2425[bite_col] * p2425["post_s1_25"]
    p2425["tr_ps2"] = p2425[bite_col] * p2425["post_s2_25"]
    p2425["ley_ps1"] = p2425[ley_col] * p2425["post_s1_25"]
    p2425["ley_ps2"] = p2425[ley_col] * p2425["post_s2_25"]

    rows = []
    b_check: dict[str, float] = {}
    for y_col, y_lbl in OUTCOMES:
        sub = p2425.dropna(subset=[y_col, bite_col, ley_col, "pet_2024_mo"]).copy()
        mp_cell = fit_twfe_fwl(sub, y_col, ["tr_p25", "ley_p25"], "pet_2024_mo", "cell_id")
        mp_alt = fit_twfe_fwl(sub, y_col, ["tr_p25", "ley_p25"], "pet_2024_mo", alt_cluster_col)
        mp_split = fit_twfe_fwl(sub, y_col, ["tr_ps1", "tr_ps2", "ley_ps1", "ley_ps2"], "pet_2024_mo", "cell_id")

        b25 = float(mp_cell.params["tr_p25"])
        b_check[y_col] = b25

        rows.append({
            "grid": grid_name,
            "exposure": bite_col,
            "alt_cluster_type": alt_cluster_label,
            "outcome": y_col,
            "outcome_label": y_lbl,
            "n_obs": int(mp_cell.nobs),
            "n_cells": int(sub["cell_id"].nunique()),
            "beta_placebo_2025": round(b25, 4),
            "se_cell_2025": round(float(mp_cell.bse["tr_p25"]), 4),
            "p_cell_2025": round(float(mp_cell.pvalues["tr_p25"]), 4),
            "se_alt_2025": round(float(mp_alt.bse["tr_p25"]), 4),
            "p_alt_2025": round(float(mp_alt.pvalues["tr_p25"]), 4),
            "gamma_ley24_2025": round(float(mp_cell.params["ley_p25"]), 4),
            "p_ley24_2025": round(float(mp_cell.pvalues["ley_p25"]), 4),
            "beta_placebo_S1_2025": round(float(mp_split.params["tr_ps1"]), 4),
            "se_cell_S1_2025": round(float(mp_split.bse["tr_ps1"]), 4),
            "p_cell_S1_2025": round(float(mp_split.pvalues["tr_ps1"]), 4),
            "beta_placebo_S2_2025": round(float(mp_split.params["tr_ps2"]), 4),
            "se_cell_S2_2025": round(float(mp_split.bse["tr_ps2"]), 4),
            "p_cell_S2_2025": round(float(mp_split.pvalues["tr_ps2"]), 4),
        })

    s_pet = b_check["occ_pet_pp"] + b_check["desoc_pet_pp"] + b_check["inact_pet_pp"]
    assert abs(s_pet) < 1e-6, f"Placebo accounting violation ({grid_name}/{bite_col}): {s_pet}"
    return rows


def generate_event_study_chart(es_df: pd.DataFrame, n_cells_base: int) -> None:
    sub_base = es_df[(es_df["grid"] == "base_dom3") & (es_df["exposure"] == "bite_2025_emp")].copy()
    qtrs = sorted(sub_base["QTR"].unique())
    x_idx = np.arange(len(qtrs))

    fig, axes = plt.subplots(2, 2, figsize=(13.6, 8.8), sharex=True)

    single_panels = [
        (axes[0, 0], "occ_pet_pp", "A. Tasa de ocupación total (OCI / PET, pp)", PALETTE["navy"]),
        (axes[0, 1], "asal_priv_pet_pp", "B. Asalariados privados sobre PET (pp)", PALETTE["red"]),
        (axes[1, 0], "indep_inf_pet_pp", "C. Cuentapropistas informales sobre PET (pp)", PALETTE["amber"]),
    ]

    for ax, y_col, title, col_hex in single_panels:
        s = sub_base[sub_base["outcome"] == y_col].set_index("QTR").loc[qtrs].reset_index()
        f_val = float(s["pretrend_F"].iloc[0])
        p_val = float(s["pretrend_p"].iloc[0])

        ax.axvspan(qtrs.index("2025Q4") + 0.5, len(qtrs) - 0.5, color="#f8f9fa", alpha=0.95, zorder=0)
        ax.axhline(0.0, color="#2c3e50", lw=0.9, zorder=1)
        ax.axvline(qtrs.index("2025Q4") + 0.5, color=PALETTE["red"], ls=":", lw=1.5, label="Ene 2026 (+23% SMMLV)")
        ax.axvline(qtrs.index("2026Q2") + 0.5, color=PALETTE["teal"], ls="--", lw=1.1, label="Jul 2026 (42h Ley 2101)")

        ax.errorbar(
            x_idx, s["coef"], yerr=1.96 * s["se"],
            fmt="o-", color=col_hex, ecolor=PALETTE["gray"],
            capsize=3.2, lw=2.0, ms=5.2, zorder=3,
        )
        ax.set_title(
            f"{title}\n(Pre-tendencias 2024Q1–2025Q3: F = {f_val:.2f}, p = {p_val:.3f})",
            fontsize=9.8, fontweight="bold", color="#1b365d",
        )
        ax.set_xticks(x_idx)
        ax.set_xticklabels(qtrs, rotation=45, fontsize=8.5)

    # Panel D: Desocupación / PET and Inactividad / PET overlaid with slight x-offset
    ax_d = axes[1, 1]
    s_des = sub_base[sub_base["outcome"] == "desoc_pet_pp"].set_index("QTR").loc[qtrs].reset_index()
    s_ina = sub_base[sub_base["outcome"] == "inact_pet_pp"].set_index("QTR").loc[qtrs].reset_index()

    ax_d.axvspan(qtrs.index("2025Q4") + 0.5, len(qtrs) - 0.5, color="#f8f9fa", alpha=0.95, zorder=0)
    ax_d.axhline(0.0, color="#2c3e50", lw=0.9, zorder=1)
    ax_d.axvline(qtrs.index("2025Q4") + 0.5, color=PALETTE["red"], ls=":", lw=1.5)
    ax_d.axvline(qtrs.index("2026Q2") + 0.5, color=PALETTE["teal"], ls="--", lw=1.1)

    ax_d.errorbar(
        x_idx - 0.10, s_des["coef"], yerr=1.96 * s_des["se"],
        fmt="s-", color=PALETTE["purple"], ecolor=PALETTE["purple"], alpha=0.88,
        capsize=3.0, lw=1.8, ms=4.8, zorder=3,
        label=f"Desocupación / PET (pre F={s_des['pretrend_F'].iloc[0]:.2f}, p={s_des['pretrend_p'].iloc[0]:.3f})",
    )
    ax_d.errorbar(
        x_idx + 0.10, s_ina["coef"], yerr=1.96 * s_ina["se"],
        fmt="D-", color=PALETTE["teal"], ecolor=PALETTE["teal"], alpha=0.88,
        capsize=3.0, lw=1.8, ms=4.8, zorder=3,
        label=f"Inactividad / PET (pre F={s_ina['pretrend_F'].iloc[0]:.2f}, p={s_ina['pretrend_p'].iloc[0]:.3f})",
    )
    ax_d.set_title(
        "D. Desocupación e inactividad sobre PET (pp)\n(Identidad contable: ΔOCI/PET + ΔDSI/PET + ΔINI/PET = 0)",
        fontsize=9.8, fontweight="bold", color="#1b365d",
    )
    ax_d.set_xticks(x_idx)
    ax_d.set_xticklabels(qtrs, rotation=45, fontsize=8.5)
    ax_d.legend(fontsize=8.0, frameon=True, facecolor="white", framealpha=0.9, loc="best")

    axes[0, 0].set_ylabel("Efecto por 100 pp de Bite_2025 (pp sobre PET)")
    axes[1, 0].set_ylabel("Efecto por 100 pp de Bite_2025 (pp sobre PET)")
    axes[0, 0].legend(fontsize=8.0, frameon=True, facecolor="white", framealpha=0.9, loc="best")

    fig.suptitle(
        f"Estudio de Eventos en Celdas Estrictamente Demográficas (PET 18+, N = {n_cells_base} celdas, Ref = 2025Q4)\n"
        "Sin rama ni posición ocupacional | Exposición = Bite_2025_emp, controlando por LeyExp_2025 × Trimestre (IC 95 % por celda)",
        fontsize=11.0, fontweight="bold", color="#1b365d",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(OUT_CHARTS / "06_demo_cells_event_study.png")
    plt.close(fig)


def run_analysis() -> None:
    print("=" * 95)
    print("STEP 6: STRICTLY DEMOGRAPHIC CELLS — NET EMPLOYMENT LOSS VS. SELF-EMPLOYMENT REALLOCATION")
    print("=" * 95)

    cpi = pd.read_csv(CPI_CSV)
    cpi_map = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    cols = [
        "YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "DPTO", "FEX_C18",
        "OCI", "DSI", "FFT", "P6430", "P6040", "P3271", "P3042",
        "P6800", "INGLABO", "PENSION_COTIZ",
    ]
    raw = pd.read_parquet(PANEL_PATH, columns=cols)

    # Full working-age population 18+ (occupied + unemployed + inactive), NO sector/position/income filter
    df = raw[raw["P6040"] >= 18].copy()
    df["CPI_DEC2025"] = df["YEAR_MONTH"].map(cpi_map)
    df["REAL_INGLABO"] = np.where(
        df["INGLABO"].notna() & (df["INGLABO"] > 0),
        df["INGLABO"] / (df["CPI_DEC2025"] / 100.0),
        np.nan,
    )
    df["REAL_HOURLY_WAGE"] = np.where(
        df["REAL_INGLABO"].notna() & (df["P6800"] > 0),
        df["REAL_INGLABO"] / (df["P6800"] * 4.33),
        np.nan,
    )
    df["QTR"] = df["PER"].astype(str) + "Q" + (((df["MES"] - 1) // 3) + 1).astype(str)

    # Fixed demographic dimensions
    df["edu0"] = map_edu4(df["P3042"])
    df["age0"] = map_age4(df["P6040"])
    df["sex0"] = map_sex2(df["P3271"])
    df["dom3"] = map_domain3(df["AREA"], df["CLASE"])
    df["dom25"] = map_domain25(df["AREA"], df["CLASE"])

    print(f"Total PET 18+ sample (no filters): {len(df):,} obs")
    print(f"  2024: {(df['PER']==2024).sum():,} | 2025: {(df['PER']==2025).sum():,} | 2026 (Jan-Sep): {(df['PER']==2026).sum():,}")
    print(f"  OCI==1: {(df['OCI']==1).sum():,} | DSI==1: {(df['DSI']==1).sum():,} | FFT==1: {(df['FFT']==1).sum():,}")

    # 1. Build both grids: Base (3 domains) & Robustness (23 individual cities + resto urbano + rural)
    cells_base, panel_base, log_base = build_grid_panel_and_cells(df, "base_dom3", "dom3", MIN_N_2025)
    cells_23c, panel_23c, log_23c = build_grid_panel_and_cells(df, "rob_23cities", "dom25", MIN_N_2025)
    verify_fwl_matches_statsmodels(panel_base)

    print("\n--- CELL FUSION SUMMARY (n_2025 >= 250 in PET 18+, 0 obs dropped) ---")
    print("Base (3 domains):", log_base)
    print("Robustness (23 cities + resto urbano + rural):", log_23c)

    # Save combined cell summary
    cells_all = pd.concat([cells_base, cells_23c], ignore_index=True)
    cells_all.to_csv(OUT_TABLES / "06_demo_cells_summary.csv", index=False)

    print("\n--- PREDETERMINED EXPOSURE SUMMARY (Base 3-domain, weighted by PET 18+ 2025) ---")
    for col in ["bite_2025_emp", "bite_2025_asal", "bite_2024_emp", "ley_exp_2025", "ley_exp_2024"]:
        st = summarize_exposure(cells_base, col, "pet_2025_mo")
        print(
            f"  {col:16s}: wmean={st['wmean']:.4f}, wsd={st['wsd']:.4f}, "
            f"wp25={st['wp25']:.4f}, wp75={st['wp75']:.4f}, wIQR={st['wiqr']:.4f} "
            f"(unw p25={st['unw_p25']:.4f}, p75={st['unw_p75']:.4f}, IQR={st['unw_iqr']:.4f})"
        )

    print("\n--- PREDETERMINED EXPOSURE SUMMARY (23-city grid, weighted by PET 18+ 2025) ---")
    for col in ["bite_2025_emp", "bite_2025_asal", "bite_2024_emp", "ley_exp_2025"]:
        st = summarize_exposure(cells_23c, col, "pet_2025_mo")
        print(
            f"  {col:16s}: wmean={st['wmean']:.4f}, wsd={st['wsd']:.4f}, "
            f"wp25={st['wp25']:.4f}, wp75={st['wp75']:.4f}, wIQR={st['wiqr']:.4f}"
        )

    r_base = np.corrcoef(cells_base["bite_2025_emp"], cells_base["ley_exp_2025"])[0, 1]
    r_b25_b24 = np.corrcoef(cells_base["bite_2025_emp"], cells_base["bite_2024_emp"])[0, 1]
    r_emp_asal = np.corrcoef(cells_base["bite_2025_emp"], cells_base["bite_2025_asal"])[0, 1]
    print(f"  Correlations (base): r(Bite25_emp, Ley25)={r_base:.4f}, r(Bite25_emp, Bite24_emp)={r_b25_b24:.4f}, r(Bite25_emp, Bite25_asal)={r_emp_asal:.4f}")

    # 2. Main TWFE & Robustness specifications
    twfe_rows = []
    twfe_rows.extend(run_twfe_block(
        panel_base, cells_base, "base_dom3", "bite_2025_emp", "ley_exp_2025",
        "Principal: Base 3 dominios, Bite_2025 (ocupados)", "dom", "domain",
    ))
    twfe_rows.extend(run_twfe_block(
        panel_base, cells_base, "base_dom3", "bite_2025_asal", "ley_exp_2025",
        "Robustez (a): Base 3 dominios, Bite_2025 (asalariados privados)", "dom", "domain",
    ))
    twfe_rows.extend(run_twfe_block(
        panel_base, cells_base, "base_dom3", "bite_2024_emp", "ley_exp_2025",
        "Robustez (b): Base 3 dominios, Bite_2024 (ocupados)", "dom", "domain",
    ))
    twfe_rows.extend(run_twfe_block(
        panel_23c, cells_23c, "rob_23cities", "bite_2025_emp", "ley_exp_2025",
        "Robustez (c): 23 ciudades individuales, Bite_2025 (ocupados)", "dom", "city_domain",
    ))
    twfe_rows.extend(run_twfe_block(
        panel_23c, cells_23c, "rob_23cities", "bite_2025_asal", "ley_exp_2025",
        "Robustez (d): 23 ciudades individuales, Bite_2025 (asalariados privados)", "dom", "city_domain",
    ))

    twfe_df = pd.DataFrame(twfe_rows)
    twfe_df.to_csv(OUT_TABLES / "06_demo_cells_twfe_main.csv", index=False)

    print("\n--- MAIN TWFE RESULTS (Base 3-domain, Bite_2025_emp, PET-weighted, LeyExp_2025 x Post) ---")
    show_cols = [
        "outcome", "base_mean_2025",
        "beta_S1_2026", "p_cell_S1",
        "beta_T3_2026", "p_cell_T3",
        "beta_2026_total", "se_cell_2026", "p_cell_2026", "p_alt_2026",
        "iqr_eff_2026", "implied_elast_2026",
    ]
    print(twfe_df[(twfe_df["grid"] == "base_dom3") & (twfe_df["exposure"] == "bite_2025_emp")][show_cols].to_string(index=False))

    print("\n--- ROBUSTNESS TWFE (23 cities individual, Bite_2025_emp, SE by cell and city/domain) ---")
    print(twfe_df[(twfe_df["grid"] == "rob_23cities") & (twfe_df["exposure"] == "bite_2025_emp")][show_cols].to_string(index=False))

    print("\n--- ROBUSTNESS TWFE (Base 3-domain, Bite_2025_asal) ---")
    print(twfe_df[(twfe_df["grid"] == "base_dom3") & (twfe_df["exposure"] == "bite_2025_asal")][show_cols].to_string(index=False))

    # 3. Quarterly Event Study (ref 2025Q4)
    es_rows = []
    es_rows.extend(run_event_study(panel_base, "base_dom3", "bite_2025_emp", "ley_exp_2025"))
    es_rows.extend(run_event_study(panel_base, "base_dom3", "bite_2025_asal", "ley_exp_2025"))
    es_rows.extend(run_event_study(panel_23c, "rob_23cities", "bite_2025_emp", "ley_exp_2025"))
    es_df = pd.DataFrame(es_rows)
    es_df.to_csv(OUT_TABLES / "06_demo_cells_event_study.csv", index=False)

    print("\n--- EVENT STUDY PRE-TREND JOINT F-TESTS (2024Q1-2025Q3 = 0, Base 3-domain Bite_2025_emp) ---")
    pt_base = es_df[(es_df["grid"] == "base_dom3") & (es_df["exposure"] == "bite_2025_emp") & (es_df["QTR"] == "2025Q4")]
    print(pt_base[["outcome", "pretrend_F", "pretrend_p", "n_obs", "n_cells"]].to_string(index=False))

    print("\n--- EVENT STUDY PRE-TREND JOINT F-TESTS (23-city grid Bite_2025_emp) ---")
    pt_23c = es_df[(es_df["grid"] == "rob_23cities") & (es_df["exposure"] == "bite_2025_emp") & (es_df["QTR"] == "2025Q4")]
    print(pt_23c[["outcome", "pretrend_F", "pretrend_p", "n_obs", "n_cells"]].to_string(index=False))

    # 4. Placebo 2024 vs. 2025
    plac_rows = []
    plac_rows.extend(run_placebo_2024_2025(panel_base, "base_dom3", "bite_2024_emp", "ley_exp_2024", "dom", "domain"))
    plac_rows.extend(run_placebo_2024_2025(panel_23c, "rob_23cities", "bite_2024_emp", "ley_exp_2024", "dom", "city_domain"))
    plac_df = pd.DataFrame(plac_rows)
    plac_df.to_csv(OUT_TABLES / "06_demo_cells_placebo_2024_2025.csv", index=False)

    print("\n--- PLACEBO 2024 vs. 2025 (Base 3-domain, Bite_2024_emp & LeyExp_2024, PET 2024 weights) ---")
    print(plac_df[plac_df["grid"] == "base_dom3"][[
        "outcome", "beta_placebo_2025", "se_cell_2025", "p_cell_2025",
        "beta_placebo_S1_2025", "p_cell_S1_2025", "beta_placebo_S2_2025", "p_cell_S2_2025",
    ]].to_string(index=False))

    # 5. Event Study Chart
    generate_event_study_chart(es_df, n_cells_base=int(cells_base["cell_id"].nunique()))

    print("\nALL ACCOUNTING ASSERTIONS PASSED (ΔOCI/PET + ΔDSI/PET + ΔINI/PET == 0 within 1e-6).")
    print("Step 6 complete. Saved 4 CSV tables and 1 PNG chart under outputs/.")


if __name__ == "__main__":
    run_analysis()
