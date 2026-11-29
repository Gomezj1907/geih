"""
Step 5 (Part A): Causal Identification of Intensive-Margin Hours & Part-Time Effects
Using Predetermined Demographic-Sector-Domain Cells (2024Q1–2026Q3).

Eliminates the current-income composition bias of individual income-band DDD by assigning
all private salaried workers aged 18+ (P6430 == 1, OCI == 1, P6040 >= 18, NO income filter)
to predetermined cells defined by (Education x Age x CIIU-14 Sector x Geographic Domain),
fused deterministically so every cell has n_2025 >= 200.

Key components:
1. Deterministic 4-stage sequential cell fusion (Domain -> Adjacent Age -> 6 Macro-Sectors ->
   Adjacent Education residual, retaining 100% of observations).
2. Predetermined SMMLV exposure weighted by FEX_C18:
   - Bite_2025 (main): 2025 share with nominal INGLABO in [0.95*SMMLV_2025, SMMLV_2026).
   - Bite_2024 (rob. a): 2024 share with nominal INGLABO in [0.95*SMMLV_2024, 1.23*SMMLV_2024).
   - Bite_2025_band (rob. b): 2025 share in [0.95, 1.05]*SMMLV_2025.
   - LeyExp_c (mandatory control): 2025 (and 2024 for placebo) share with P6800 > 44.
3. Cell x Quarter panel (2024Q1–2026Q3) for 7 outcomes:
   (1) Mean usual hours (P6800), (2) % <30h (pp), (3) % <40h (pp),
   (4) Ley 2101 residual hours (observed minus cell-specific S1-2025 simulated cap mean),
   (5) Real hourly wage (COP Dec 2025, plus log), (6) Log expanded employment,
   (7) Pension formality (% PENSION_COTIZ == 1, pp).
4. TWFE weighted by 2025 expanded cell population (Post = S1-2026, T3-2026, 2026 total)
   with SEs clustered by cell (primary), geographic domain, and sector x domain;
   Quarterly Event Study (base 2025Q4) with joint pre-trend F-tests (2024Q1–2025Q3 = 0);
   2024 vs. 2025 Placebo; and cell-size composition stability diagnostic.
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

MIN_N_2025 = 200

CITIES_23 = {
    5, 8, 11, 13, 15, 17, 18, 19, 20, 23, 27, 41,
    44, 47, 50, 52, 54, 63, 66, 68, 70, 73, 76,
}

# 14 CIIU Rev. 4 A.C. broad sections -> 6 macro-sectors
CIIU14_SPEC = [
    ("A_Agro", "Agriculture", 1, 3),
    ("B_Minas", "Mining_Util_Constr", 5, 9),
    ("C_Manuf", "Manufacturing", 10, 33),
    ("DE_Util", "Mining_Util_Constr", 35, 39),
    ("F_Constr", "Mining_Util_Constr", 41, 43),
    ("G_Comercio", "Retail_Wholesale", 45, 47),
    ("H_Transp", "Services", 49, 53),
    ("I_AlojCom", "Accommodation_Food", 55, 56),
    ("J_InfoCom", "Services", 58, 63),
    ("K_Finan", "Services", 64, 66),
    ("L_Inmob", "Services", 68, 68),
    ("MN_ProfAdm", "Services", 69, 82),
    ("OQ_PubEdSal", "Services", 84, 88),
    ("RU_ArtOtr", "Services", 90, 99),
]
RAMA14_TO_MACRO = {code: macro for code, macro, _, _ in CIIU14_SPEC}
EDU_ORDER = ["primaria", "bachillerato", "tecnica", "universitaria"]

# Policy brief visual palette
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
    # Note: 1 observation with P3042 == 99 (agriculture) defaults to "primaria" so 0 obs are dropped.
    return out


def map_age4(p6040: pd.Series) -> pd.Series:
    out = pd.Series("60+", index=p6040.index, dtype="object")
    out.loc[(p6040 >= 18) & (p6040 <= 28)] = "18-28"
    out.loc[(p6040 >= 29) & (p6040 <= 44)] = "29-44"
    out.loc[(p6040 >= 45) & (p6040 <= 59)] = "45-59"
    out.loc[p6040 >= 60] = "60+"
    return out


def map_ciiu14(rama2d: pd.Series) -> pd.Series:
    r = pd.to_numeric(rama2d, errors="coerce").fillna(0).astype(int)
    # 18 observations with RAMA2D_R4 == "00" (No informa) are assigned to RU_ArtOtr (Services) so 0 obs are dropped.
    out = pd.Series("RU_ArtOtr", index=r.index, dtype="object")
    for code, _, lo, hi in CIIU14_SPEC:
        out.loc[(r >= lo) & (r <= hi)] = code
    return out


def map_domain3(area: pd.Series, clase: pd.Series) -> pd.Series:
    out = pd.Series("resto_urbano", index=area.index, dtype="object")
    out.loc[clase == 2] = "rural"
    out.loc[area.isin(CITIES_23)] = "23_ciudades"
    return out


def build_fused_cells(df: pd.DataFrame, min_n: int = MIN_N_2025) -> tuple[pd.DataFrame, dict[str, int]]:
    """
    Deterministic 4-stage sequential cell fusion ensuring every final cell has n_2025 >= min_n
    without discarding any observation.
    """
    work = df[["PER", "edu0", "age0", "rama0", "dom0"]].copy()
    work["edu"] = work["edu0"]
    work["age"] = work["age0"]
    work["rama"] = work["rama0"]
    work["dom"] = work["dom0"]
    work["macro"] = work["rama0"].map(RAMA14_TO_MACRO)
    work["fusion_stage"] = "0_Sin_fusion"

    def make_key(d: pd.DataFrame) -> pd.Series:
        return d["edu"] + "|" + d["age"] + "|" + d["rama"] + "|" + d["dom"]

    def count_2025(d: pd.DataFrame) -> pd.Series:
        keys = make_key(d)
        c25 = keys[d["PER"] == 2025].value_counts()
        return keys.map(c25).fillna(0).astype(int)

    stats_log: dict[str, int] = {}
    k0 = make_key(work)
    stats_log["initial_cells_total"] = int(k0.nunique())
    stats_log["initial_cells_n2025_ge_200"] = int((k0[work["PER"] == 2025].value_counts() >= min_n).sum())
    stats_log["initial_cells_n2025_lt_200"] = stats_log["initial_cells_total"] - stats_log["initial_cells_n2025_ge_200"]

    # --- Stage 1a: Domain fusion (resto_urbano + rural -> resto_pais) ---
    n25 = count_2025(work)
    ear_key = work["edu"] + "|" + work["age"] + "|" + work["rama"]
    small_non23 = (n25 < min_n) & (work["dom"].isin(["resto_urbano", "rural"]))
    ear_1a = set(ear_key.loc[small_non23].unique())
    mask_1a = ear_key.isin(ear_1a) & work["dom"].isin(["resto_urbano", "rural"])
    work.loc[mask_1a, "dom"] = "resto_pais"
    work.loc[mask_1a, "fusion_stage"] = "1a_Dom_resto_pais"
    stats_log["after_1a_cells"] = int(make_key(work).nunique())

    # --- Stage 1b: Domain fusion (all domains -> nacional) ---
    n25 = count_2025(work)
    small_1b = n25 < min_n
    ear_1b = set(ear_key.loc[small_1b].unique())
    mask_1b = ear_key.isin(ear_1b)
    work.loc[mask_1b, "dom"] = "nacional"
    work.loc[mask_1b, "fusion_stage"] = "1b_Dom_nacional"
    stats_log["after_1b_cells"] = int(make_key(work).nunique())

    # --- Stage 2a: Adjacent age fusion (60+ + 45-59 -> 45+) ---
    n25 = count_2025(work)
    er_key = work["edu"] + "|" + work["rama"]
    small_2a = (n25 < min_n) & (work["age"].isin(["60+", "45-59"]))
    er_2a = set(er_key.loc[small_2a].unique())
    mask_2a_base = er_key.isin(er_2a) & work["age"].isin(["45-59", "60+"])
    for er_v in er_2a:
        m = (er_key == er_v) & (work["age"].isin(["45-59", "60+"]))
        doms_present = set(work.loc[m, "dom"].unique())
        if "nacional" in doms_present:
            work.loc[m, "dom"] = "nacional"
        elif "resto_pais" in doms_present and ("resto_urbano" in doms_present or "rural" in doms_present):
            work.loc[m & work["dom"].isin(["resto_urbano", "rural"]), "dom"] = "resto_pais"
    work.loc[mask_2a_base, "age"] = "45+"
    work.loc[mask_2a_base, "fusion_stage"] = "2a_Edad_45+"
    stats_log["after_2a_cells"] = int(make_key(work).nunique())

    # --- Stage 2b: Adjacent age fusion (18-28 + 29-44 -> 18-44) ---
    n25 = count_2025(work)
    small_2b = (n25 < min_n) & (work["age"].isin(["18-28", "29-44"]))
    er_2b = set(er_key.loc[small_2b].unique())
    mask_2b_base = er_key.isin(er_2b) & work["age"].isin(["18-28", "29-44"])
    for er_v in er_2b:
        m = (er_key == er_v) & (work["age"].isin(["18-28", "29-44"]))
        doms_present = set(work.loc[m, "dom"].unique())
        if "nacional" in doms_present:
            work.loc[m, "dom"] = "nacional"
        elif "resto_pais" in doms_present and ("resto_urbano" in doms_present or "rural" in doms_present):
            work.loc[m & work["dom"].isin(["resto_urbano", "rural"]), "dom"] = "resto_pais"
    work.loc[mask_2b_base, "age"] = "18-44"
    work.loc[mask_2b_base, "fusion_stage"] = "2b_Edad_18-44"
    stats_log["after_2b_cells"] = int(make_key(work).nunique())

    # --- Stage 3: Branch fusion into 6 macro-sectors within same education level ---
    n25 = count_2025(work)
    small_3 = n25 < min_n
    if small_3.any():
        # First collapse small branches within (edu, macro) to macro-sector
        em_small = set(zip(work.loc[small_3, "edu"], work.loc[small_3, "macro"]))
        for edu_v, macro_v in em_small:
            # Find which (age, dom) cells in this (edu, macro) are < min_n
            m_em = (work["edu"] == edu_v) & (work["macro"] == macro_v)
            n25_local = count_2025(work.loc[m_em])
            small_branches = set(work.loc[m_em].loc[n25_local < min_n, "rama"].unique())
            # Pool all small branches in this (edu, macro) into macro-sector label
            m_sb = m_em & work["rama"].isin(small_branches)
            work.loc[m_sb, "rama"] = f"MACRO_{macro_v}"
            work.loc[m_sb, "fusion_stage"] = "3_Rama_macrosector"

        # If any MACRO_ cell is still < min_n, pool ALL branches of that (edu, macro) for that age/dom
        n25 = count_2025(work)
        still_3 = n25 < min_n
        if still_3.any():
            ema_small = set(zip(work.loc[still_3, "edu"], work.loc[still_3, "macro"], work.loc[still_3, "age"]))
            for edu_v, macro_v, age_v in ema_small:
                m = (work["edu"] == edu_v) & (work["macro"] == macro_v) & (work["age"] == age_v)
                work.loc[m, "rama"] = f"MACRO_{macro_v}"
                work.loc[m, "dom"] = "nacional"
                work.loc[m, "fusion_stage"] = "3_Rama_macrosector"
    stats_log["after_3_cells"] = int(make_key(work).nunique())

    # --- Stage 4: Residual absorption into adjacent education category within same macro-sector ---
    # Iteratively absorb any remaining cell with n_2025 < min_n into an adjacent education group
    # within the same macro-sector (matching age if possible, else pooling age inside macro-sector).
    edu_rank = {e: i for i, e in enumerate(EDU_ORDER)}

    def edu_adj_candidates(edu_str: str) -> list[str]:
        parts = edu_str.split("+")
        ranks = [edu_rank[p] for p in parts if p in edu_rank]
        lo, hi = min(ranks), max(ranks)
        cands = []
        # Prefer moving toward middle (bachillerato / tecnica) first
        if lo == 0 and hi < 3:
            cands.append(EDU_ORDER[hi + 1])
        elif hi == 3 and lo > 0:
            cands.append(EDU_ORDER[lo - 1])
        else:
            if lo > 0:
                cands.append(EDU_ORDER[lo - 1])
            if hi < 3:
                cands.append(EDU_ORDER[hi + 1])
        return cands

    for _ in range(15):
        n25 = count_2025(work)
        if (n25 >= min_n).all():
            break
        keys = make_key(work)
        c25_map = keys[work["PER"] == 2025].value_counts()
        small_keys = sorted(
            [k for k in keys.unique() if c25_map.get(k, 0) < min_n],
            key=lambda k: c25_map.get(k, 0),
        )
        k_target = small_keys[0]
        m_src = keys == k_target
        src_edu = work.loc[m_src, "edu"].iloc[0]
        src_age = work.loc[m_src, "age"].iloc[0]
        src_macro = work.loc[m_src, "macro"].iloc[0]

        # Find adjacent education cells in the same macro-sector
        adj_base_edus = edu_adj_candidates(src_edu)
        m_same_macro = (work["macro"] == src_macro) & (~m_src)

        # Match any cell whose edu contains one of adj_base_edus
        def is_adj_edu(e_val: str) -> bool:
            e_parts = set(e_val.split("+"))
            return any(a in e_parts for a in adj_base_edus)

        m_adj = m_same_macro & work["edu"].apply(is_adj_edu)
        if not m_adj.any():
            # Fallback: any other cell in same macro-sector
            m_adj = m_same_macro

        # Prefer same age group if available
        m_adj_same_age = m_adj & (work["age"] == src_age)
        pool_mask = m_adj_same_age if m_adj_same_age.any() else m_adj

        # Pick the target cell in pool_mask with smallest n_2025 >= min_n (or largest if all < min_n)
        pool_keys = make_key(work.loc[pool_mask]).unique()
        best_key = sorted(
            pool_keys,
            key=lambda k: (0 if c25_map.get(k, 0) >= min_n else 1, c25_map.get(k, 0)),
        )[0]
        m_dst = keys == best_key

        dst_edu = work.loc[m_dst, "edu"].iloc[0]
        dst_age = work.loc[m_dst, "age"].iloc[0]
        dst_dom = work.loc[m_dst, "dom"].iloc[0]

        merged_edus = sorted(
            set(src_edu.split("+")) | set(dst_edu.split("+")),
            key=lambda x: edu_rank.get(x, 99),
        )
        new_edu = "+".join(merged_edus)
        new_age = dst_age if src_age == dst_age else "18+"
        new_rama = f"MACRO_{src_macro}"
        new_dom = dst_dom if work.loc[m_src, "dom"].iloc[0] == dst_dom else "nacional"

        m_both = m_src | m_dst
        work.loc[m_both, "edu"] = new_edu
        work.loc[m_both, "age"] = new_age
        work.loc[m_both, "rama"] = new_rama
        work.loc[m_both, "dom"] = new_dom
        work.loc[m_both, "fusion_stage"] = "4_Residual_edu_adyacente"

    final_keys = make_key(work)
    c25_final = final_keys[work["PER"] == 2025].value_counts()
    assert (c25_final >= min_n).all(), f"Found cells with n_2025 < {min_n}: {c25_final[c25_final < min_n]}"

    stats_log["final_cells"] = int(final_keys.nunique())
    stats_log["min_n_2025"] = int(c25_final.min())
    stats_log["median_n_2025"] = int(c25_final.median())
    stats_log["max_n_2025"] = int(c25_final.max())

    work["cell_id"] = final_keys
    return work[["cell_id", "edu", "age", "rama", "macro", "dom", "fusion_stage"]], stats_log


def expected_ley2101_qtr_mean(mu_s1: dict[int, float], qtr: str) -> float:
    """
    Simulated cell mean weekly hours in quarter `qtr` under mechanical Ley 2101 statutory caps
    evaluated on the cell's own S1-2025 P6800 distribution:
      - 2024Q1, 2024Q2: 47h cap
      - 2024Q3: Jul 2024 (14/31 at 47h, 17/31 at 46h) + Aug-Sep 2024 (46h)
      - 2024Q4, 2025Q1, 2025Q2: 46h cap
      - 2025Q3: Jul 2025 (14/31 at 46h, 17/31 at 44h) + Aug-Sep 2025 (44h)
      - 2025Q4, 2026Q1, 2026Q2 (S1-2026): 44h cap (46 -> 44h cut)
      - 2026Q3 (T3-2026): Jul 2026 (14/31 at 44h, 17/31 at 42h) + Aug-Sep 2026 (42h) (44 -> 42h cut)
    """
    if qtr in ("2024Q1", "2024Q2"):
        return mu_s1[47]
    if qtr == "2024Q3":
        return ((14.0 / 31.0) * mu_s1[47] + (17.0 / 31.0) * mu_s1[46] + 2.0 * mu_s1[46]) / 3.0
    if qtr in ("2024Q4", "2025Q1", "2025Q2"):
        return mu_s1[46]
    if qtr == "2025Q3":
        return ((14.0 / 31.0) * mu_s1[46] + (17.0 / 31.0) * mu_s1[44] + 2.0 * mu_s1[44]) / 3.0
    if qtr in ("2025Q4", "2026Q1", "2026Q2"):
        return mu_s1[44]
    if qtr == "2026Q3":
        return ((14.0 / 31.0) * mu_s1[44] + (17.0 / 31.0) * mu_s1[42] + 2.0 * mu_s1[42]) / 3.0
    raise ValueError(f"Unexpected quarter: {qtr}")


def fit_wls_clustered(
    formula: str,
    data: pd.DataFrame,
    weight_col: str,
    cluster_col: str,
):
    return smf.wls(formula, data=data, weights=data[weight_col]).fit(
        cov_type="cluster", cov_kwds={"groups": data[cluster_col]}
    )


def run_analysis() -> None:
    print("=" * 90)
    print("STEP 5 (PART A): PREDETERMINED EXPOSURE CELLS — CAUSAL HOURS & PART-TIME ANALYSIS")
    print("=" * 90)

    cpi = pd.read_csv(CPI_CSV)
    cpi_map = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    cols = [
        "YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "DPTO", "FEX_C18",
        "OCI", "P6430", "P6040", "P3042", "RAMA2D_R4", "P6800", "INGLABO", "PENSION_COTIZ",
    ]
    raw = pd.read_parquet(PANEL_PATH, columns=cols)

    # Strict sample: private salaried (P6430 == 1, OCI == 1), age >= 18, NO income filter
    df = raw[(raw["OCI"] == 1) & (raw["P6430"] == 1) & (raw["P6040"] >= 18)].copy()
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

    # Initial 4 dimensions
    df["edu0"] = map_edu4(df["P3042"])
    df["age0"] = map_age4(df["P6040"])
    df["rama0"] = map_ciiu14(df["RAMA2D_R4"])
    df["dom0"] = map_domain3(df["AREA"], df["CLASE"])

    print(f"Total sample (P6430==1, OCI==1, age>=18, no income filter): {len(df):,} obs")
    print(f"  2024: {(df['PER']==2024).sum():,} | 2025: {(df['PER']==2025).sum():,} | 2026 (Jan-Sep): {(df['PER']==2026).sum():,}")

    # 1. Deterministic cell fusion
    fused, fuse_log = build_fused_cells(df, min_n=MIN_N_2025)
    for col in fused.columns:
        df[col] = fused[col].values

    print("\n--- Cell Fusion Summary ---")
    for k, v in fuse_log.items():
        print(f"  {k}: {v}")
    stage_counts = df.groupby("cell_id")["fusion_stage"].first().value_counts()
    print("\nFinal cells by fusion stage:")
    print(stage_counts.to_string())

    # 2. Compute cell-level predetermined exposure (Bite_c), Ley 2101 control (LeyExp_c),
    #    S1-2025 baseline hours distribution, and cell balance diagnostics
    cell_meta_rows = []
    cell_mu_s1: dict[str, dict[int, float]] = {}

    # Pre-compute total expanded monthly employment in Jan-Sep 2025 and Jan-Sep 2026 for share checks
    tot_emp_25_js = float(df[(df["PER"] == 2025) & (df["MES"] <= 9)]["FEX_C18"].sum()) / 9.0
    tot_emp_26_js = float(df[(df["PER"] == 2026) & (df["MES"] <= 9)]["FEX_C18"].sum()) / 9.0

    for cid, g in df.groupby("cell_id", sort=True):
        # 2025 full year
        g25 = g[g["PER"] == 2025]
        w25 = g25["FEX_C18"].to_numpy(dtype=np.float64)
        w25_sum = float(np.sum(w25))
        emp_2025_mo = w25_sum / 12.0

        # Bite_2025 & Bite_2025_band on valid positive nominal INGLABO in 2025
        m25_ing = g25["INGLABO"].notna() & (g25["INGLABO"] > 0)
        ing25 = g25.loc[m25_ing, "INGLABO"].to_numpy(dtype=np.float64)
        w25_ing = g25.loc[m25_ing, "FEX_C18"].to_numpy(dtype=np.float64)
        w25_ing_sum = float(np.sum(w25_ing))

        bite_2025 = float(
            np.sum(w25_ing[(ing25 >= 0.95 * SMMLV_2025) & (ing25 < SMMLV_2026)]) / w25_ing_sum
        )
        bite_2025_band = float(
            np.sum(w25_ing[(ing25 >= 0.95 * SMMLV_2025) & (ing25 <= 1.05 * SMMLV_2025)]) / w25_ing_sum
        )
        ley_exp_2025 = float(np.sum(w25[g25["P6800"].to_numpy(dtype=np.float64) > 44.0]) / w25_sum)

        # 2024 full year
        g24 = g[g["PER"] == 2024]
        w24 = g24["FEX_C18"].to_numpy(dtype=np.float64)
        w24_sum = float(np.sum(w24))
        emp_2024_mo = w24_sum / 12.0

        m24_ing = g24["INGLABO"].notna() & (g24["INGLABO"] > 0)
        ing24 = g24.loc[m24_ing, "INGLABO"].to_numpy(dtype=np.float64)
        w24_ing = g24.loc[m24_ing, "FEX_C18"].to_numpy(dtype=np.float64)
        w24_ing_sum = float(np.sum(w24_ing))

        # Bite_2024: exact same relative [0.95, 1.23) x SMMLV_2024 structure measured in 2024
        bite_2024 = float(
            np.sum(w24_ing[(ing24 >= 0.95 * SMMLV_2024) & (ing24 < SMMLV_JUMP_RATIO * SMMLV_2024)]) / w24_ing_sum
        )
        ley_exp_2024 = float(np.sum(w24[g24["P6800"].to_numpy(dtype=np.float64) > 44.0]) / w24_sum)

        # S1-2025 baseline P6800 distribution for Ley 2101 simulation
        g_s1_25 = g[(g["PER"] == 2025) & (g["MES"] <= 6)]
        h_s1 = g_s1_25["P6800"].to_numpy(dtype=np.float64)
        w_s1 = g_s1_25["FEX_C18"].to_numpy(dtype=np.float64)
        cell_mu_s1[cid] = {
            cap: float(np.average(np.minimum(h_s1, float(cap)), weights=w_s1))
            for cap in (47, 46, 44, 42)
        }

        # Balance / composition stability: Jan-Sep 2025 vs Jan-Sep 2026 (identical 9-month seasonality)
        g25_js = g[(g["PER"] == 2025) & (g["MES"] <= 9)]
        g26_js = g[(g["PER"] == 2026) & (g["MES"] <= 9)]
        n25_js = len(g25_js)
        n26_js = len(g26_js)
        emp25_js = float(g25_js["FEX_C18"].sum()) / 9.0
        emp26_js = float(g26_js["FEX_C18"].sum()) / 9.0
        share25_js = emp25_js / tot_emp_25_js * 100.0
        share26_js = emp26_js / tot_emp_26_js * 100.0

        first_row = g.iloc[0]
        cell_meta_rows.append({
            "cell_id": cid,
            "edu": first_row["edu"],
            "age": first_row["age"],
            "rama": first_row["rama"],
            "macro": first_row["macro"],
            "dom": first_row["dom"],
            "rama_dom_cluster": f"{first_row['rama']}|{first_row['dom']}",
            "fusion_stage": first_row["fusion_stage"],
            "n_2024": len(g24),
            "n_2025": len(g25),
            "n_2025_jansep": n25_js,
            "n_2026_jansep": n26_js,
            "pct_chg_n_jansep": (n26_js / n25_js - 1.0) * 100.0 if n25_js > 0 else np.nan,
            "emp_2024_mo": emp_2024_mo,
            "emp_2025_mo": emp_2025_mo,
            "emp_2025_jansep_mo": emp25_js,
            "emp_2026_jansep_mo": emp26_js,
            "dlog_emp_jansep": np.log(emp26_js / emp25_js) if (emp25_js > 0 and emp26_js > 0) else np.nan,
            "pct_chg_emp_jansep": (emp26_js / emp25_js - 1.0) * 100.0 if emp25_js > 0 else np.nan,
            "share_2025_jansep_pct": share25_js,
            "share_2026_jansep_pct": share26_js,
            "d_share_jansep_pp": share26_js - share25_js,
            "bite_2025": bite_2025,
            "bite_2024": bite_2024,
            "bite_2025_band": bite_2025_band,
            "ley_exp_2025": ley_exp_2025,
            "ley_exp_2024": ley_exp_2024,
            "mu_s1_2025_cap46": cell_mu_s1[cid][46],
            "mu_s1_2025_cap44": cell_mu_s1[cid][44],
            "mu_s1_2025_cap42": cell_mu_s1[cid][42],
            "ley_cut_46_to_44": cell_mu_s1[cid][44] - cell_mu_s1[cid][46],
            "ley_cut_46_to_42": cell_mu_s1[cid][42] - cell_mu_s1[cid][46],
        })

    cells_df = pd.DataFrame(cell_meta_rows).sort_values("bite_2025", ascending=False).reset_index(drop=True)
    cells_df.to_csv(OUT_TABLES / "05_cells_summary_and_balance.csv", index=False)

    print(f"\nPredetermined exposure summary across {len(cells_df)} cells (weighted by emp_2025_mo):")
    w_c = cells_df["emp_2025_mo"].to_numpy()
    for col in ["bite_2025", "bite_2024", "bite_2025_band", "ley_exp_2025", "ley_exp_2024"]:
        v = cells_df[col].to_numpy()
        wmean = float(np.average(v, weights=w_c))
        wsd = float(np.sqrt(np.average((v - wmean) ** 2, weights=w_c)))
        print(f"  {col:16s}: wmean={wmean:.4f}, wsd={wsd:.4f}, min={v.min():.4f}, p25={np.percentile(v,25):.4f}, p75={np.percentile(v,75):.4f}, max={v.max():.4f}")

    # Correlation between Bite_2025 and LeyExp_2025
    r_bite_ley = np.corrcoef(cells_df["bite_2025"], cells_df["ley_exp_2025"])[0, 1]
    r_bite25_24 = np.corrcoef(cells_df["bite_2025"], cells_df["bite_2024"])[0, 1]
    print(f"  Corr(Bite_2025, LeyExp_2025) = {r_bite_ley:.4f} | Corr(Bite_2025, Bite_2024) = {r_bite25_24:.4f}")

    # Composition stability diagnostic
    print("\n--- Composition Stability Diagnostic (Jan-Sep 2026 vs Jan-Sep 2025) ---")
    bal_rows = []
    for xcol in ["bite_2025", "bite_2024", "bite_2025_band"]:
        for ycol, ylbl in [
            ("dlog_emp_jansep", "Delta log(Expanded Emp)"),
            ("pct_chg_n_jansep", "% Change Unweighted n"),
            ("d_share_jansep_pp", "Delta Emp Share (pp)"),
        ]:
            mod_w = smf.wls(f"{ycol} ~ {xcol}", data=cells_df, weights=cells_df["emp_2025_mo"]).fit(cov_type="HC1")
            mod_u = smf.ols(f"{ycol} ~ {xcol}", data=cells_df).fit(cov_type="HC1")
            r_unw, p_unw = stats.pearsonr(cells_df[xcol], cells_df[ycol])
            bal_rows.append({
                "exposure": xcol,
                "balance_metric": ylbl,
                "wls_slope": round(float(mod_w.params[xcol]), 4),
                "wls_se": round(float(mod_w.bse[xcol]), 4),
                "wls_p": round(float(mod_w.pvalues[xcol]), 4),
                "ols_slope": round(float(mod_u.params[xcol]), 4),
                "ols_se": round(float(mod_u.bse[xcol]), 4),
                "ols_p": round(float(mod_u.pvalues[xcol]), 4),
                "pearson_r": round(float(r_unw), 4),
            })
    bal_df = pd.DataFrame(bal_rows)
    print(bal_df.to_string(index=False))

    # 3. Build balanced cell x quarter panel (2024Q1-2026Q3)
    panel_rows = []
    for (cid, qtr), g in df.groupby(["cell_id", "QTR"], sort=True):
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        w_sum = float(np.sum(w))
        hrs = g["P6800"].to_numpy(dtype=np.float64)
        mean_h = float(np.sum(hrs * w) / w_sum)
        lt30 = float(np.sum(w[hrs < 30.0]) / w_sum * 100.0)
        lt40 = float(np.sum(w[hrs < 40.0]) / w_sum * 100.0)

        mu_sim = expected_ley2101_qtr_mean(cell_mu_s1[cid], qtr)
        resid_h = mean_h - mu_sim

        hw = g["REAL_HOURLY_WAGE"].to_numpy(dtype=np.float64)
        m_hw = np.isfinite(hw) & (hw > 0)
        mean_hw = float(np.sum(hw[m_hw] * w[m_hw]) / np.sum(w[m_hw])) if np.any(m_hw) else np.nan
        log_hw = float(np.log(mean_hw)) if np.isfinite(mean_hw) and mean_hw > 0 else np.nan

        emp_mo = w_sum / 3.0
        log_emp = float(np.log(emp_mo))
        form_pct = float(np.sum(w[g["PENSION_COTIZ"].to_numpy() == 1]) / w_sum * 100.0)

        panel_rows.append({
            "cell_id": cid,
            "QTR": qtr,
            "PER": int(qtr[:4]),
            "n_unw": len(g),
            "emp_mo": emp_mo,
            "mean_hours": mean_h,
            "lt30_pct": lt30,
            "lt40_pct": lt40,
            "sim_hours_ley2101": mu_sim,
            "resid_hours_ley2101": resid_h,
            "real_hourly_wage": mean_hw,
            "log_real_hourly_wage": log_hw,
            "log_emp": log_emp,
            "formality_pct": form_pct,
        })

    panel = pd.DataFrame(panel_rows).merge(
        cells_df[[
            "cell_id", "edu", "age", "rama", "macro", "dom", "rama_dom_cluster",
            "emp_2025_mo", "emp_2024_mo",
            "bite_2025", "bite_2024", "bite_2025_band",
            "ley_exp_2025", "ley_exp_2024",
        ]],
        on="cell_id",
        how="left",
    )

    n_cells = panel["cell_id"].nunique()
    n_qtrs = panel["QTR"].nunique()
    print(f"\nCell x Quarter panel: {len(panel):,} rows ({n_cells} cells x {n_qtrs} quarters; balanced={len(panel) == n_cells * n_qtrs})")
    print(f"  Min cell-quarter n_unw = {panel['n_unw'].min()}, p5 = {int(np.percentile(panel['n_unw'], 5))}, median = {int(panel['n_unw'].median())}")

    # Post indicators
    panel["post_s1_26"] = panel["QTR"].isin(["2026Q1", "2026Q2"]).astype(float)
    panel["post_t3_26"] = (panel["QTR"] == "2026Q3").astype(float)
    panel["post_26_all"] = (panel["PER"] == 2026).astype(float)

    outcomes = [
        ("mean_hours", "Horas habituales medias (P6800)"),
        ("lt30_pct", "Proporción <30h (pp)"),
        ("lt40_pct", "Proporción <40h (pp)"),
        ("resid_hours_ley2101", "Residuo horas neto Ley 2101 (h)"),
        ("real_hourly_wage", "Salario real por hora (COP dic. 2025)"),
        ("log_real_hourly_wage", "Log salario real por hora"),
        ("log_emp", "Log empleo expandido de la celda"),
        ("formality_pct", "Formalidad pensión (pp)"),
    ]

    # 4. Main TWFE & Robustness (Bite_2025, Bite_2024, Bite_2025_band) x 3 clustering levels
    # Always controlling for LeyExp_2025 x Post_t!
    twfe_records = []
    panel["ley_s1"] = panel["ley_exp_2025"] * panel["post_s1_26"]
    panel["ley_t3"] = panel["ley_exp_2025"] * panel["post_t3_26"]
    panel["ley_all"] = panel["ley_exp_2025"] * panel["post_26_all"]

    for bite_col, spec_lbl in [
        ("bite_2025", "Principal: Bite_2025 [0.95*SM25, SM26)"),
        ("bite_2024", "Robustez (a): Bite_2024 [0.95, 1.23)*SM24"),
        ("bite_2025_band", "Robustez (b): Bite_2025_band [0.95, 1.05]*SM25"),
    ]:
        panel["tr_s1"] = panel[bite_col] * panel["post_s1_26"]
        panel["tr_t3"] = panel[bite_col] * panel["post_t3_26"]
        panel["tr_all"] = panel[bite_col] * panel["post_26_all"]

        for y_col, y_lbl in outcomes:
            f_split = f"{y_col} ~ tr_s1 + tr_t3 + ley_s1 + ley_t3 + C(cell_id) + C(QTR)"
            f_pool = f"{y_col} ~ tr_all + ley_all + C(cell_id) + C(QTR)"

            m_cell = fit_wls_clustered(f_split, panel, "emp_2025_mo", "cell_id")
            m_cell_p = fit_wls_clustered(f_pool, panel, "emp_2025_mo", "cell_id")

            m_dom = fit_wls_clustered(f_split, panel, "emp_2025_mo", "dom")
            m_dom_p = fit_wls_clustered(f_pool, panel, "emp_2025_mo", "dom")

            m_rd = fit_wls_clustered(f_split, panel, "emp_2025_mo", "rama_dom_cluster")
            m_rd_p = fit_wls_clustered(f_pool, panel, "emp_2025_mo", "rama_dom_cluster")

            twfe_records.append({
                "exposure": bite_col,
                "spec_label": spec_lbl,
                "outcome": y_col,
                "outcome_label": y_lbl,
                "n_obs": int(m_cell.nobs),
                "n_cells": int(panel["cell_id"].nunique()),
                "n_dom_clusters": int(panel["dom"].nunique()),
                "n_rama_dom_clusters": int(panel["rama_dom_cluster"].nunique()),
                # S1-2026
                "beta_S1_2026": round(float(m_cell.params["tr_s1"]), 4),
                "se_cell_S1": round(float(m_cell.bse["tr_s1"]), 4),
                "p_cell_S1": round(float(m_cell.pvalues["tr_s1"]), 4),
                "se_dom_S1": round(float(m_dom.bse["tr_s1"]), 4),
                "p_dom_S1": round(float(m_dom.pvalues["tr_s1"]), 4),
                "se_ramadom_S1": round(float(m_rd.bse["tr_s1"]), 4),
                "p_ramadom_S1": round(float(m_rd.pvalues["tr_s1"]), 4),
                "gamma_ley_S1": round(float(m_cell.params["ley_s1"]), 4),
                "p_ley_S1": round(float(m_cell.pvalues["ley_s1"]), 4),
                # T3-2026
                "beta_T3_2026": round(float(m_cell.params["tr_t3"]), 4),
                "se_cell_T3": round(float(m_cell.bse["tr_t3"]), 4),
                "p_cell_T3": round(float(m_cell.pvalues["tr_t3"]), 4),
                "se_dom_T3": round(float(m_dom.bse["tr_t3"]), 4),
                "p_dom_T3": round(float(m_dom.pvalues["tr_t3"]), 4),
                "se_ramadom_T3": round(float(m_rd.bse["tr_t3"]), 4),
                "p_ramadom_T3": round(float(m_rd.pvalues["tr_t3"]), 4),
                "gamma_ley_T3": round(float(m_cell.params["ley_t3"]), 4),
                "p_ley_T3": round(float(m_cell.pvalues["ley_t3"]), 4),
                # 2026 Total
                "beta_2026_total": round(float(m_cell_p.params["tr_all"]), 4),
                "se_cell_2026": round(float(m_cell_p.bse["tr_all"]), 4),
                "p_cell_2026": round(float(m_cell_p.pvalues["tr_all"]), 4),
                "se_dom_2026": round(float(m_dom_p.bse["tr_all"]), 4),
                "p_dom_2026": round(float(m_dom_p.pvalues["tr_all"]), 4),
                "se_ramadom_2026": round(float(m_rd_p.bse["tr_all"]), 4),
                "p_ramadom_2026": round(float(m_rd_p.pvalues["tr_all"]), 4),
                "gamma_ley_2026": round(float(m_cell_p.params["ley_all"]), 4),
                "p_ley_2026": round(float(m_cell_p.pvalues["ley_all"]), 4),
                "r2_split": round(float(m_cell.rsquared), 4),
            })

    twfe_df = pd.DataFrame(twfe_records)
    twfe_df.to_csv(OUT_TABLES / "05_ddd_cells_main_and_robustness.csv", index=False)

    print("\n--- MAIN TWFE RESULTS (Bite_2025, Weighted by 2025 Pop, Controlling for LeyExp_2025 x Post) ---")
    main_show = twfe_df[twfe_df["exposure"] == "bite_2025"][[
        "outcome", "beta_S1_2026", "se_cell_S1", "p_cell_S1",
        "beta_T3_2026", "se_cell_T3", "p_cell_T3",
        "beta_2026_total", "se_cell_2026", "p_cell_2026", "p_ramadom_2026",
    ]]
    print(main_show.to_string(index=False))

    # 5. Quarterly Event Study (2024Q1-2026Q3, ref = 2025Q4, controlling for LeyExp_2025 x QTR)
    qtrs = sorted(panel["QTR"].unique())
    ref_q = "2025Q4"
    es_qtrs = [q for q in qtrs if q != ref_q]
    pre_qtrs = [q for q in es_qtrs if q < "2026Q1"]

    ley_terms = []
    for q in es_qtrs:
        lcol = f"ley_q_{q}"
        panel[lcol] = panel["ley_exp_2025"] * (panel["QTR"] == q).astype(float)
        ley_terms.append(lcol)

    es_records = []
    for bite_col in ["bite_2025", "bite_2024", "bite_2025_band"]:
        tr_terms = []
        for q in es_qtrs:
            tcol = f"es_q_{q}"
            panel[tcol] = panel[bite_col] * (panel["QTR"] == q).astype(float)
            tr_terms.append(tcol)
        rhs = " + ".join(tr_terms + ley_terms) + " + C(cell_id) + C(QTR)"

        for y_col, y_lbl in outcomes:
            mod = fit_wls_clustered(f"{y_col} ~ {rhs}", panel, "emp_2025_mo", "cell_id")
            r_hyp = ", ".join([f"es_q_{q} = 0" for q in pre_qtrs])
            ftest = mod.f_test(r_hyp)
            f_val = float(ftest.fvalue)
            p_pre = float(ftest.pvalue)

            for q in qtrs:
                if q == ref_q:
                    es_records.append({
                        "exposure": bite_col, "outcome": y_col, "outcome_label": y_lbl,
                        "QTR": q, "coef": 0.0, "se": 0.0, "p_val": np.nan,
                        "ci_lo": 0.0, "ci_hi": 0.0,
                        "pretrend_F": round(f_val, 3), "pretrend_p": round(p_pre, 4),
                        "n_obs": int(mod.nobs), "n_cells": int(n_cells),
                    })
                else:
                    c = float(mod.params[f"es_q_{q}"])
                    se = float(mod.bse[f"es_q_{q}"])
                    pv = float(mod.pvalues[f"es_q_{q}"])
                    es_records.append({
                        "exposure": bite_col, "outcome": y_col, "outcome_label": y_lbl,
                        "QTR": q, "coef": round(c, 4), "se": round(se, 4), "p_val": round(pv, 4),
                        "ci_lo": round(c - 1.96 * se, 4), "ci_hi": round(c + 1.96 * se, 4),
                        "pretrend_F": round(f_val, 3), "pretrend_p": round(p_pre, 4),
                        "n_obs": int(mod.nobs), "n_cells": int(n_cells),
                    })

    es_df = pd.DataFrame(es_records)
    es_df.to_csv(OUT_TABLES / "05_ddd_cells_event_study.csv", index=False)

    print("\n--- EVENT STUDY PRE-TREND JOINT F-TESTS (Bite_2025, 2024Q1–2025Q3 = 0) ---")
    pt_show = es_df[(es_df["exposure"] == "bite_2025") & (es_df["QTR"] == "2025Q4")][[
        "outcome", "pretrend_F", "pretrend_p", "n_obs", "n_cells"
    ]]
    print(pt_show.to_string(index=False))

    # 6. Placebo 2024 vs. 2025 (2024Q1-2025Q4, Post = 2025, Bite_2024 & LeyExp_2024)
    p2425 = panel[panel["PER"].isin([2024, 2025])].copy()
    p2425["post_2025"] = (p2425["PER"] == 2025).astype(float)
    p2425["post_s1_25"] = p2425["QTR"].isin(["2025Q1", "2025Q2"]).astype(float)
    p2425["post_s2_25"] = p2425["QTR"].isin(["2025Q3", "2025Q4"]).astype(float)

    p2425["tr_p25"] = p2425["bite_2024"] * p2425["post_2025"]
    p2425["ley_p25"] = p2425["ley_exp_2024"] * p2425["post_2025"]
    p2425["tr_ps1"] = p2425["bite_2024"] * p2425["post_s1_25"]
    p2425["tr_ps2"] = p2425["bite_2024"] * p2425["post_s2_25"]
    p2425["ley_ps1"] = p2425["ley_exp_2024"] * p2425["post_s1_25"]
    p2425["ley_ps2"] = p2425["ley_exp_2024"] * p2425["post_s2_25"]

    placebo_rows = []
    for y_col, y_lbl in outcomes:
        f_p = f"{y_col} ~ tr_p25 + ley_p25 + C(cell_id) + C(QTR)"
        f_ps = f"{y_col} ~ tr_ps1 + tr_ps2 + ley_ps1 + ley_ps2 + C(cell_id) + C(QTR)"

        mp_cell = fit_wls_clustered(f_p, p2425, "emp_2024_mo", "cell_id")
        mp_dom = fit_wls_clustered(f_p, p2425, "emp_2024_mo", "dom")
        mp_rd = fit_wls_clustered(f_p, p2425, "emp_2024_mo", "rama_dom_cluster")
        mp_split = fit_wls_clustered(f_ps, p2425, "emp_2024_mo", "cell_id")

        placebo_rows.append({
            "outcome": y_col,
            "outcome_label": y_lbl,
            "n_obs": int(mp_cell.nobs),
            "n_cells": int(p2425["cell_id"].nunique()),
            "beta_placebo_2025": round(float(mp_cell.params["tr_p25"]), 4),
            "se_cell_2025": round(float(mp_cell.bse["tr_p25"]), 4),
            "p_cell_2025": round(float(mp_cell.pvalues["tr_p25"]), 4),
            "se_dom_2025": round(float(mp_dom.bse["tr_p25"]), 4),
            "p_dom_2025": round(float(mp_dom.pvalues["tr_p25"]), 4),
            "se_ramadom_2025": round(float(mp_rd.bse["tr_p25"]), 4),
            "p_ramadom_2025": round(float(mp_rd.pvalues["tr_p25"]), 4),
            "gamma_ley24_2025": round(float(mp_cell.params["ley_p25"]), 4),
            "p_ley24_2025": round(float(mp_cell.pvalues["ley_p25"]), 4),
            "beta_placebo_S1_2025": round(float(mp_split.params["tr_ps1"]), 4),
            "se_cell_S1_2025": round(float(mp_split.bse["tr_ps1"]), 4),
            "p_cell_S1_2025": round(float(mp_split.pvalues["tr_ps1"]), 4),
            "beta_placebo_S2_2025": round(float(mp_split.params["tr_ps2"]), 4),
            "se_cell_S2_2025": round(float(mp_split.bse["tr_ps2"]), 4),
            "p_cell_S2_2025": round(float(mp_split.pvalues["tr_ps2"]), 4),
        })

    plac_df = pd.DataFrame(placebo_rows)
    plac_df.to_csv(OUT_TABLES / "05_ddd_cells_placebo_2024_2025.csv", index=False)

    print("\n--- PLACEBO 2024 vs. 2025 (Bite_2024 & LeyExp_2024, Weighted by 2024 Pop) ---")
    print(plac_df[[
        "outcome", "beta_placebo_2025", "se_cell_2025", "p_cell_2025",
        "beta_placebo_S1_2025", "p_cell_S1_2025", "beta_placebo_S2_2025", "p_cell_S2_2025",
    ]].to_string(index=False))

    # 7. Charts (matching policy brief visual palette)
    generate_charts(panel, cells_df, es_df, bal_df, qtrs)
    print("\nStep 5 (Part A) complete. Tables and charts saved in outputs/.")


def generate_charts(
    panel: pd.DataFrame,
    cells_df: pd.DataFrame,
    es_df: pd.DataFrame,
    bal_df: pd.DataFrame,
    qtrs: list[str],
) -> None:
    x_idx = np.arange(len(qtrs))

    # Chart 1: 05_event_study_hours_parttime_cells.png (2x2 Event Study)
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.4), sharex=True)
    panels_es = [
        ("mean_hours", "A. Horas habituales medias (P6800)", PALETTE["navy"]),
        ("resid_hours_ley2101", "B. Residuo de horas neto de Ley 2101 (h)", PALETTE["red"]),
        ("lt30_pct", "C. Proporción medio tiempo <30h (pp)", PALETTE["blue"]),
        ("lt40_pct", "D. Proporción jornada parcial <40h (pp)", PALETTE["teal"]),
    ]

    for ax, (y_col, title, col_hex) in zip(axes.flatten(), panels_es):
        sub = es_df[(es_df["exposure"] == "bite_2025") & (es_df["outcome"] == y_col)].copy()
        sub = sub.set_index("QTR").loc[qtrs].reset_index()
        f_val = float(sub["pretrend_F"].iloc[0])
        p_val = float(sub["pretrend_p"].iloc[0])

        ax.axvspan(qtrs.index("2025Q4") + 0.5, len(qtrs) - 0.5, color="#f8f9fa", alpha=0.9, zorder=0)
        ax.axhline(0.0, color="#2c3e50", lw=0.9, zorder=1)
        ax.axvline(qtrs.index("2025Q2") + 0.5, color=PALETTE["purple"], ls="-.", lw=1.1, label="Jul 2025 (44h Ley 2101)")
        ax.axvline(qtrs.index("2025Q4") + 0.5, color=PALETTE["red"], ls=":", lw=1.5, label="Ene 2026 (+23% SMMLV)")
        ax.axvline(qtrs.index("2026Q2") + 0.5, color=PALETTE["teal"], ls="--", lw=1.2, label="Jul 2026 (42h Ley 2101)")

        ax.errorbar(
            x_idx, sub["coef"], yerr=1.96 * sub["se"],
            fmt="o-", color=col_hex, ecolor=PALETTE["gray"],
            capsize=3.2, lw=2.0, ms=5.2, zorder=3,
        )
        ax.set_title(f"{title}\n(Pre-tendencias 2024Q1–2025Q3: F = {f_val:.2f}, p = {p_val:.3f})", fontsize=9.8, fontweight="bold", color="#1b365d")
        ax.set_xticks(x_idx)
        ax.set_xticklabels(qtrs, rotation=45, fontsize=8.5)

    axes[0, 0].set_ylabel("Efecto por 100 pp de Bite_2025 (horas)")
    axes[1, 0].set_ylabel("Efecto por 100 pp de Bite_2025 (pp)")
    axes[0, 0].legend(fontsize=7.8, frameon=True, facecolor="white", framealpha=0.85, loc="lower left")

    fig.suptitle(
        f"Estudio de Eventos por Celdas Predeterminadas (N = {cells_df['cell_id'].nunique()} celdas, Ref = 2025Q4)\n"
        "Exposición = Bite_2025, controlando por LeyExp_2025 × Trimestre (IC 95 % agrupado por celda)",
        fontsize=11.2, fontweight="bold", color="#1b365d",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_CHARTS / "05_event_study_hours_parttime_cells.png")
    plt.close(fig)

    # Chart 2: 05_cells_dose_response_and_balance.png (2x2 Dose-Response & Composition Balance)
    # Compute Jan-Sep 2026 vs Jan-Sep 2025 cell changes
    p25 = panel[(panel["PER"] == 2025) & (panel["QTR"].isin(["2025Q1", "2025Q2", "2025Q3"]))].groupby("cell_id")[[
        "mean_hours", "resid_hours_ley2101", "lt30_pct", "lt40_pct"
    ]].mean()
    p26 = panel[(panel["PER"] == 2026) & (panel["QTR"].isin(["2026Q1", "2026Q2", "2026Q3"]))].groupby("cell_id")[[
        "mean_hours", "resid_hours_ley2101", "lt30_pct", "lt40_pct"
    ]].mean()
    delta = (p26 - p25).reset_index().merge(cells_df, on="cell_id", how="left")

    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.6))
    w_sizes = np.clip(delta["emp_2025_mo"] / delta["emp_2025_mo"].median() * 35.0, 14.0, 260.0)
    x = delta["bite_2025"].to_numpy() * 100.0
    x_grid = np.linspace(x.min(), x.max(), 100)

    scatter_specs = [
        (axes[0, 0], "resid_hours_ley2101", "A. Δ Residuo horas neto Ley 2101 (ene.–sep. 26 vs. 25)", "Δ Horas residuales (h)", PALETTE["red"]),
        (axes[0, 1], "lt30_pct", "B. Δ Proporción <30h (ene.–sep. 26 vs. 25)", "Δ Medio tiempo <30h (pp)", PALETTE["blue"]),
        (axes[1, 0], "lt40_pct", "C. Δ Proporción <40h (ene.–sep. 26 vs. 25)", "Δ Jornada parcial <40h (pp)", PALETTE["teal"]),
        (axes[1, 1], "dlog_emp_jansep", "D. Balance de composición: Δ log(Empleo expandido)", "Δ log(Ocupados celda)", PALETTE["navy"]),
    ]

    for ax, ycol, title, ylabel, col_hex in scatter_specs:
        y = delta[ycol].to_numpy()
        ax.scatter(x, y, s=w_sizes, color=col_hex, alpha=0.45, edgecolors="white", linewidth=0.5)
        ax.axhline(0.0, color="#2c3e50", lw=0.9, ls="--")

        # Weighted linear fit
        w_fit = delta["emp_2025_mo"].to_numpy()
        mod_w = smf.wls(f"{ycol} ~ bite_2025", data=delta, weights=w_fit).fit(cov_type="HC1")
        b0 = float(mod_w.params["Intercept"])
        b1 = float(mod_w.params["bite_2025"])
        se1 = float(mod_w.bse["bite_2025"])
        p1 = float(mod_w.pvalues["bite_2025"])
        y_hat = b0 + b1 * (x_grid / 100.0)
        ax.plot(x_grid, y_hat, color="#1b365d", lw=2.1, label=f"WLS: β = {b1:+.2f} (EE = {se1:.2f}, p = {p1:.3f})")

        ax.set_title(title, fontsize=9.8, fontweight="bold", color="#1b365d")
        ax.set_xlabel("Exposición predeterminada Bite_2025 (%)")
        ax.set_ylabel(ylabel)
        ax.legend(fontsize=8.2, frameon=True, facecolor="white", framealpha=0.88, loc="best")

    fig.suptitle(
        f"Dosis-Respuesta y Diagnóstico de Estabilidad de Composición por Celda (N = {len(delta)} celdas)\n"
        "Tamaño de burbuja proporcional a población expandida de la celda en 2025 (línea = regresión WLS)",
        fontsize=11.2, fontweight="bold", color="#1b365d",
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_CHARTS / "05_cells_dose_response_and_balance.png")
    plt.close(fig)


if __name__ == "__main__":
    run_analysis()
