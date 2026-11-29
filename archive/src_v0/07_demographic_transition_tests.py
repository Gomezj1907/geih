"""
Step 7: Demographic Transition vs. Survey Artifact Tests (2022-01 to 2026-09).

Investigates whether the negative Delta log(PET 18+) = -0.204 (p = 0.028) per unit of
Bite_2025_emp in Step 6 reflects:
  1. Secular demographic transition (Test 1: 2022Q1-2026Q3 panel with/without cell trends
     and event-study jump test in 2026Q1),
  2. Cohort educational upgrading vs. within-cohort survey shifts (Test 2a: pseudo-cohorts
     for adults 30+ vs. youth 18-28 in 2022; Test 2b: exact decomposition into demographic
     stratum growth vs. conditional education share), or
  3. Expansion-factor (FEX_C18) projection/re-weighting jumps (Test 2c: 57 monthly series).
Also computes Jan-Sep 2022-2026 descriptive rates and the exact decomposition of the
-75.4k drop in occupied workers with <= high school (2025->2026) into population vs. rate effects.

Does NOT modify src/01-06, geih_panel.parquet, or any 01_*-06_* outputs or HTML/PDF files.
"""

from __future__ import annotations

import argparse
import pathlib
import warnings
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")

ROOT = pathlib.Path(__file__).resolve().parents[1]
INTERIM_GEIH_DIR = ROOT / "data" / "interim" / "GEIH"
EXTERNAL_DANE_XLSX = ROOT / "data" / "external" / "anex-GEIHEISS-jul-sep2026.xlsx"
OUT_PROCESSED = ROOT / "outputs" / "processed"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"

PANEL_2426_PATH = OUT_PROCESSED / "geih_panel.parquet"
PANEL_2223_PATH = OUT_PROCESSED / "geih_panel_2022_2023_demo.parquet"
CELLS_06_CSV = OUT_TABLES / "06_demo_cells_summary.csv"

for d in (OUT_PROCESSED, OUT_TABLES, OUT_CHARTS):
    d.mkdir(parents=True, exist_ok=True)

MERGE_KEYS = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]

CARACTER_COLS_2223 = [
    "PERIODO", "MES", "PER", "DIRECTORIO", "SECUENCIA_P", "ORDEN",
    "AREA", "CLASE", "FEX_C18", "P3271", "P6040", "P3042",
]
OCUPADOS_COLS_2223 = ["DIRECTORIO", "SECUENCIA_P", "ORDEN", "OCI", "P6430"]
NO_OCUPADOS_COLS_2223 = ["DIRECTORIO", "SECUENCIA_P", "ORDEN", "DSI", "FFT"]

SMMLV_2025 = 1_423_500.0
SMMLV_2026 = 1_750_905.0
MINUS = "\u2212"

CITIES_23 = {
    5, 8, 11, 13, 15, 17, 18, 19, 20, 23, 27, 41,
    44, 47, 50, 52, 54, 63, 66, 68, 70, 73, 76,
}

# Editorial palette matching src/make_editorial_charts.py
PALETTE = {
    "CREAM": "#F4F1EA",
    "NAVY": "#1E5A96",
    "PALE": "#5E9BD6",
    "SLATE": "#6E7B8B",
    "TEXT": "#1B2733",
    "SUB": "#55606B",
    "MUTED": "#8A9099",
    "GRID": "#E0DACE",
    "SHADE": "#E6E1D6",
    "RED": "#C0392B",
    "TEAL": "#16A085",
    "AMBER": "#D35400",
}

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.facecolor": PALETTE["CREAM"],
    "figure.facecolor": PALETTE["CREAM"],
    "savefig.facecolor": PALETTE["CREAM"],
    "text.color": PALETTE["TEXT"],
    "axes.edgecolor": PALETTE["GRID"],
    "text.parse_math": False,
})


# =============================================================================
# 1. Build & Validate 2022-2023 Panel (CNPV 2018 frame)
# =============================================================================

def detect_encoding_and_delim(csv_path: pathlib.Path) -> tuple[str, str, list[str]]:
    raw = csv_path.read_bytes()[:32768]
    used_enc = "latin-1"
    txt = ""
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            txt = raw.decode(enc)
            used_enc = enc
            break
        except UnicodeDecodeError:
            continue
    first_line = txt.splitlines()[0] if txt else ""
    delim = ";" if first_line.count(";") >= first_line.count(",") else ","
    cols = [c.strip().strip('"').strip("\ufeff") for c in first_line.split(delim)]
    return used_enc, delim, cols


def find_module_file(month_dir: pathlib.Path, module: str) -> pathlib.Path | None:
    csvs = sorted(month_dir.rglob("*.[cC][sS][vV]"))
    for f in csvs:
        low = f.name.lower()
        if module == "caracter" and "caracter" in low:
            return f
        if module == "ocupados" and "ocupado" in low and "no ocupado" not in low and "no_ocupado" not in low:
            return f
        if module == "no_ocupados" and ("no ocupado" in low or "no_ocupado" in low):
            return f
    return None


def read_geih_csv(csv_path: pathlib.Path, keep_cols: list[str]) -> pd.DataFrame:
    enc, delim, header_cols = detect_encoding_and_delim(csv_path)
    header_map = {c.strip(): c for c in header_cols}
    present = [header_map[c] for c in keep_cols if c in header_map]
    missing = [c for c in keep_cols if c not in header_map]
    if missing:
        raise KeyError(f"Missing columns {missing} in {csv_path}")

    try:
        df = pd.read_csv(csv_path, sep=delim, encoding=enc, usecols=present, low_memory=False)
    except UnicodeDecodeError:
        df = pd.read_csv(csv_path, sep=delim, encoding="cp1252", usecols=present, low_memory=False)

    df.columns = [c.strip().strip('"').strip("\ufeff") for c in df.columns]
    for c in df.columns:
        if df[c].dtype == object or str(df[c].dtype) == "str":
            s = df[c].astype(str).str.strip().str.replace(",", ".", regex=False)
            df[c] = pd.to_numeric(s, errors="coerce")
        else:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def build_2022_2023_panel(force: bool = False) -> pd.DataFrame:
    """
    Replicates src/01_build_panel.py merge logic for 2022-01 to 2023-12 (CNPV 2018 frame)
    and saves outputs/processed/geih_panel_2022_2023_demo.parquet separately.
    """
    if PANEL_2223_PATH.exists() and not force:
        print(f"Using cached 2022-2023 panel: {PANEL_2223_PATH}")
        return pd.read_parquet(PANEL_2223_PATH)

    months = sorted(
        p.name for p in INTERIM_GEIH_DIR.iterdir()
        if p.is_dir() and p.name[:4] in ("2022", "2023")
    )
    assert len(months) == 24, f"Expected 24 months in 2022-2023, found {len(months)}"

    frames: list[pd.DataFrame] = []
    for ym in months:
        mdir = INTERIM_GEIH_DIR / ym
        f_car = find_module_file(mdir, "caracter")
        f_ocu = find_module_file(mdir, "ocupados")
        f_noc = find_module_file(mdir, "no_ocupados")
        if f_car is None or f_ocu is None or f_noc is None:
            raise FileNotFoundError(f"Missing module in {ym}: car={f_car}, ocu={f_ocu}, noc={f_noc}")

        df_car = read_geih_csv(f_car, CARACTER_COLS_2223)
        df_ocu = read_geih_csv(f_ocu, OCUPADOS_COLS_2223)
        df_noc = read_geih_csv(f_noc, NO_OCUPADOS_COLS_2223)

        assert int(df_car.duplicated(MERGE_KEYS).sum()) == 0, f"Dup keys in caracter {ym}"
        assert int(df_ocu.duplicated(MERGE_KEYS).sum()) == 0, f"Dup keys in ocupados {ym}"
        assert int(df_noc.duplicated(MERGE_KEYS).sum()) == 0, f"Dup keys in no_ocupados {ym}"

        df = df_car.merge(df_ocu, on=MERGE_KEYS, how="left", validate="one_to_one")
        matched_ocu = int((df["OCI"] == 1).sum())
        assert matched_ocu == len(df_ocu), f"{ym}: matched OCI={matched_ocu} != ocu rows={len(df_ocu)}"

        df = df.merge(df_noc, on=MERGE_KEYS, how="left", validate="one_to_one")
        df["YEAR_MONTH"] = ym
        yr, mo = int(ym[:4]), int(ym[5:7])
        df["PER"] = df["PER"].fillna(yr).astype("int16")
        df["MES"] = df["MES"].fillna(mo).astype("int8")

        for c in df.columns:
            if c in ("FEX_C18", "YEAR_MONTH", "PER", "MES"):
                continue
            if df[c].dtype == "float64":
                df[c] = df[c].astype("float32")
        frames.append(df)

    panel = pd.concat(frames, ignore_index=True)
    panel.to_parquet(PANEL_2223_PATH, index=False, compression="snappy")
    print(f"Saved 2022-2023 panel: {PANEL_2223_PATH} ({len(panel):,} rows, {panel.shape[1]} cols)")
    return panel


def _read_dane_official_rolling_occ() -> dict[str, float]:
    wb = openpyxl.load_workbook(EXTERNAL_DANE_XLSX, read_only=True, data_only=True)
    ws = wb["Total nacional"]
    rows = list(ws.iter_rows(min_row=12, max_row=14, values_only=True))
    r_occ = rows[2]
    ym_seq = [
        "2022-03", "2022-04", "2022-05", "2022-06", "2022-07", "2022-08",
        "2022-09", "2022-10", "2022-11", "2022-12", "2023-01", "2023-02",
        "2023-03", "2023-04", "2023-05", "2023-06", "2023-07", "2023-08",
        "2023-09", "2023-10", "2023-11", "2023-12",
    ]
    return {ym_end: float(r_occ[13 + idx]) for idx, ym_end in enumerate(ym_seq)}


def validate_2022_2023_against_dane(panel_2223: pd.DataFrame) -> pd.DataFrame:
    """Validates monthly occupied, rolling-quarter occupied, and annual TD/TO/TGP vs. DANE."""
    months = sorted(panel_2223["YEAR_MONTH"].unique())
    rows: list[dict[str, Any]] = []
    for ym in months:
        sub = panel_2223[panel_2223["YEAR_MONTH"] == ym]
        w_pet15 = float(sub.loc[sub["P6040"] >= 15, "FEX_C18"].sum())
        w_pet18 = float(sub.loc[sub["P6040"] >= 18, "FEX_C18"].sum())
        w_oci = float(sub.loc[sub["OCI"] == 1, "FEX_C18"].sum())
        w_dsi = float(sub.loc[sub["DSI"] == 1, "FEX_C18"].sum())
        w_fft = float(sub.loc[sub["FFT"] == 1, "FEX_C18"].sum())
        w_ft = w_oci + w_dsi
        rows.append({
            "YEAR_MONTH": ym,
            "PER": int(ym[:4]),
            "MES": int(ym[5:7]),
            "n_total": int(len(sub)),
            "n_pet18": int((sub["P6040"] >= 18).sum()),
            "n_oci": int((sub["OCI"] == 1).sum()),
            "w_pet15_k": w_pet15 / 1000.0,
            "w_pet18_k": w_pet18 / 1000.0,
            "w_oci_k": w_oci / 1000.0,
            "w_dsi_k": w_dsi / 1000.0,
            "w_fft_k": w_fft / 1000.0,
            "td_pct": w_dsi / w_ft * 100.0,
            "to_pet15_pct": w_oci / w_pet15 * 100.0,
            "tgp_pet15_pct": w_ft / w_pet15 * 100.0,
        })

    val = pd.DataFrame(rows)
    val["occ_rolling3m_k"] = val["w_oci_k"].rolling(3).mean()
    dane_occ = _read_dane_official_rolling_occ()
    val["dane_occ_rolling3m_k"] = val["YEAR_MONTH"].map(dane_occ)
    val["diff_occ_rolling3m_k"] = val["occ_rolling3m_k"] - val["dane_occ_rolling3m_k"]
    val["diff_occ_rolling3m_pct"] = (val["diff_occ_rolling3m_k"] / val["dane_occ_rolling3m_k"]) * 100.0

    valid_rq = val["dane_occ_rolling3m_k"].notna()
    max_abs_diff_k = float(val.loc[valid_rq, "diff_occ_rolling3m_k"].abs().max())
    assert max_abs_diff_k < 0.05, f"Rolling-quarter occupied differs from DANE by {max_abs_diff_k:.4f}k!"

    for yr, target_td, target_to, target_tgp in [(2022, 11.2, 56.5, 63.6), (2023, 10.2, 57.6, 64.1)]:
        s_yr = val[val["PER"] == yr]
        td_yr = float(s_yr["w_dsi_k"].sum() / (s_yr["w_oci_k"].sum() + s_yr["w_dsi_k"].sum()) * 100.0)
        to_yr = float(s_yr["w_oci_k"].sum() / s_yr["w_pet15_k"].sum() * 100.0)
        tgp_yr = float((s_yr["w_oci_k"].sum() + s_yr["w_dsi_k"].sum()) / s_yr["w_pet15_k"].sum() * 100.0)
        print(
            f"DANE Annual Validation {yr}: TD={td_yr:.2f}% (DANE {target_td:.1f}%), "
            f"TO={to_yr:.2f}% (DANE {target_to:.1f}%), TGP={tgp_yr:.2f}% (DANE {target_tgp:.1f}%)"
        )
        assert abs(td_yr - target_td) < 0.15, f"{yr} TD mismatch: {td_yr:.2f} vs {target_td}"

    print(f"Max abs rolling-quarter occupied diff vs. DANE Excel (2022-03..2023-12): {max_abs_diff_k:.6f}k")
    val.to_csv(OUT_TABLES / "07_validation_2022_2023.csv", index=False)
    return val


# =============================================================================
# 2. Demographic Mappings, Unified Loader & Shared Econometric Helpers
# =============================================================================

def map_edu4(p3042: pd.Series) -> pd.Series:
    out = pd.Series("primaria", index=p3042.index, dtype="object")
    out.loc[p3042.isin([1, 2, 3])] = "primaria"
    out.loc[p3042.isin([4, 5, 6])] = "bachillerato"
    out.loc[p3042.isin([7, 8, 9])] = "tecnica"
    out.loc[p3042.isin([10, 11, 12, 13])] = "universitaria"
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


def load_unified_panel_2022_2026(min_age: int = 18) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Loads 2022-01..2026-09 for P6040 >= min_age and maps the exact 93 cells of src/06."""
    cols = [
        "YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "FEX_C18",
        "P3271", "P6040", "P3042", "OCI", "DSI", "FFT", "P6430",
    ]
    p2223 = pd.read_parquet(PANEL_2223_PATH, columns=cols)
    p2426 = pd.read_parquet(PANEL_2426_PATH, columns=cols)
    df = pd.concat([p2223, p2426], ignore_index=True)
    df = df[df["P6040"] >= min_age].copy()
    df["QTR"] = df["PER"].astype(str) + "Q" + (((df["MES"] - 1) // 3) + 1).astype(str)

    p3042_vals = set(df["P3042"].dropna().astype(int).unique())
    assert not (p3042_vals - (set(range(1, 14)) | {99})), f"Unexpected P3042: {p3042_vals}"

    df["edu0"] = map_edu4(df["P3042"])
    df["age0"] = map_age4(df["P6040"])
    df["sex0"] = map_sex2(df["P3271"])
    df["dom0"] = map_domain3(df["AREA"], df["CLASE"])

    df["dom_cell"] = df["dom0"]
    fuse_mask = (
        (df["edu0"] == "tecnica")
        & df["dom0"].isin(["resto_urbano", "rural"])
        & (
            ((df["age0"] == "45-59") & (df["sex0"] == "H"))
            | ((df["age0"] == "60+") & (df["sex0"].isin(["H", "M"])))
        )
    )
    df.loc[fuse_mask, "dom_cell"] = "resto_pais"
    df["cell_id"] = df["edu0"] + "|" + df["age0"] + "|" + df["sex0"] + "|" + df["dom_cell"]

    cells_06 = pd.read_csv(CELLS_06_CSV)
    cells_06 = cells_06[cells_06["grid"] == "base_dom3"].copy()
    assert len(cells_06) == 93, f"Expected 93 cells, got {len(cells_06)}"

    if min_age >= 18:
        assert set(df["cell_id"].unique()) == set(cells_06["cell_id"].unique()), "93-cell mismatch!"

    return df, cells_06


class FWLResult:
    """Exact WLS + Cell FE (+ optional cell linear trend) with cluster-robust SEs."""

    def __init__(
        self,
        params: pd.Series,
        bse: pd.Series,
        pvalues: pd.Series,
        vcov: pd.DataFrame,
        nobs: int,
        n_cells: int,
        n_clusters: int,
        rsquared: float,
    ):
        self.params = params
        self.bse = bse
        self.pvalues = pvalues
        self.vcov = vcov
        self.nobs = nobs
        self.n_cells = n_cells
        self.n_clusters = n_clusters
        self.rsquared = rsquared

    def f_test_zero(self, cols: list[str]) -> tuple[float, float]:
        b = self.params.loc[cols].to_numpy(dtype=np.float64)
        v = self.vcov.loc[cols, cols].to_numpy(dtype=np.float64)
        q = len(cols)
        wald = float(b.T @ np.linalg.solve(v, b))
        f_val = wald / q
        p_val = float(stats.f.sf(f_val, q, self.n_clusters - 1))
        return f_val, p_val


def _detrend_within_cells(
    arr: np.ndarray,
    cell_codes: np.ndarray,
    n_cells: int,
    t_vals: np.ndarray,
    include_trends: bool,
) -> np.ndarray:
    """Exact within-cell projection onto [1] or [1, t] (valid for constant within-cell weights)."""
    if not include_trends:
        counts = np.bincount(cell_codes, minlength=n_cells).astype(np.float64)
        if arr.ndim == 1:
            means = np.bincount(cell_codes, weights=arr, minlength=n_cells) / counts
            return arr - means[cell_codes]
        out = np.empty_like(arr)
        for j in range(arr.shape[1]):
            means = np.bincount(cell_codes, weights=arr[:, j], minlength=n_cells) / counts
            out[:, j] = arr[:, j] - means[cell_codes]
        return out

    is_1d = arr.ndim == 1
    mat = arr[:, None] if is_1d else arr
    out = np.empty_like(mat)
    for c in range(n_cells):
        mask = cell_codes == c
        tc = t_vals[mask]
        tc_c = tc - np.mean(tc)
        denom = float(np.sum(tc_c ** 2))
        sub = mat[mask, :]
        sub_c = sub - np.mean(sub, axis=0, keepdims=True)
        if denom > 1e-12:
            slope = (tc_c[:, None].T @ sub_c) / denom
            out[mask, :] = sub_c - tc_c[:, None] * slope
        else:
            out[mask, :] = sub_c
    return out[:, 0] if is_1d else out


def fit_twfe_fwl(
    data: pd.DataFrame,
    y_col: str,
    x_cols: list[str],
    weight_col: str = "pet_2025_mo",
    cluster_col: str = "cell_id",
    cell_col: str = "cell_id",
    time_col: str = "QTR",
    t_col: str = "t",
    include_trends: bool = False,
) -> FWLResult:
    """Exact WLS with cell FE, time FE, optional cell linear trends, and cluster SEs."""
    n = len(data)
    y = data[y_col].to_numpy(dtype=np.float64)
    w = data[weight_col].to_numpy(dtype=np.float64)
    t_vals = data[t_col].to_numpy(dtype=np.float64) if include_trends else np.zeros(n, dtype=np.float64)

    q_dummies = pd.get_dummies(data[time_col], drop_first=False, dtype=np.float64)
    q_cols = sorted(q_dummies.columns.tolist())
    drop_n = 2 if include_trends else 1
    keep_q = q_cols[drop_n:]
    q_mat = q_dummies[keep_q].to_numpy(dtype=np.float64)

    z_names = list(x_cols) + [f"Q_{c}" for c in keep_q]
    Z = np.column_stack([data[x_cols].to_numpy(dtype=np.float64), q_mat]) if x_cols else q_mat

    cell_codes, cell_uniques = pd.factorize(data[cell_col], sort=False)
    n_cells = len(cell_uniques)

    y_dm = _detrend_within_cells(y, cell_codes, n_cells, t_vals, include_trends)
    Z_dm = _detrend_within_cells(Z, cell_codes, n_cells, t_vals, include_trends)

    sw = np.sqrt(w)
    Zw = Z_dm * sw[:, None]
    yw = y_dm * sw
    ZtWZ = Zw.T @ Zw
    ZtWy = Zw.T @ yw
    beta = np.linalg.solve(ZtWZ, ZtWy)
    resid = y_dm - Z_dm @ beta

    y_wmean = float(np.sum(w * y) / np.sum(w))
    sst = float(np.sum(w * (y - y_wmean) ** 2))
    ssr = float(np.sum(w * resid ** 2))
    r2 = 1.0 - ssr / sst if sst > 0 else np.nan

    cl_codes, cl_uniques = pd.factorize(data[cluster_col], sort=False)
    G = len(cl_uniques)
    scores = Z_dm * (w * resid)[:, None]
    k = Z.shape[1]
    S_g = np.zeros((G, k), dtype=np.float64)
    np.add.at(S_g, cl_codes, scores)
    meat = S_g.T @ S_g
    bread = np.linalg.inv(ZtWZ)

    k_fe = (2 * n_cells) if include_trends else n_cells
    k_full = k + k_fe
    scale = (G / (G - 1.0)) * ((n - 1.0) / (n - k_full))
    V = scale * (bread @ meat @ bread)

    se = np.sqrt(np.maximum(np.diag(V), 0.0))
    z_stat = beta / se
    pvals = 2.0 * stats.norm.sf(np.abs(z_stat))

    return FWLResult(
        params=pd.Series(beta, index=z_names),
        bse=pd.Series(se, index=z_names),
        pvalues=pd.Series(pvals, index=z_names),
        vcov=pd.DataFrame(V, index=z_names, columns=z_names),
        nobs=n,
        n_cells=n_cells,
        n_clusters=G,
        rsquared=r2,
    )


def fit_wls_hc1(df: pd.DataFrame, y_col: str, x_cols: list[str], weight_col: str | None = None) -> dict:
    """OLS/WLS with intercept and HC1 robust SEs via statsmodels."""
    X = sm.add_constant(df[x_cols].astype(np.float64), has_constant="add")
    y = df[y_col].astype(np.float64)
    if weight_col is not None:
        mod = sm.WLS(y, X, weights=df[weight_col].astype(np.float64)).fit(cov_type="HC1")
    else:
        mod = sm.OLS(y, X).fit(cov_type="HC1")
    return {"params": mod.params, "bse": mod.bse, "pvalues": mod.pvalues, "nobs": int(mod.nobs), "r2": float(mod.rsquared)}


def style_editorial_ax(ax: plt.Axes, zero_line: bool = False) -> None:
    ax.set_facecolor(PALETTE["CREAM"])
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(PALETTE["GRID"])
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="x", colors=PALETTE["SUB"], labelsize=9, length=0, pad=6)
    ax.tick_params(axis="y", colors=PALETTE["SUB"], labelsize=9, length=0, pad=6)
    ax.xaxis.grid(False)
    ax.yaxis.grid(True, color=PALETTE["GRID"], linewidth=0.7, linestyle="-")
    ax.set_axisbelow(True)
    if zero_line:
        ax.axhline(0.0, color=PALETTE["SLATE"], linewidth=0.9, zorder=2)


# =============================================================================
# 3. Test 1: Trend vs. Break (2022Q1-2026Q3)
# =============================================================================

def build_cell_quarter_panel(df18: pd.DataFrame, cells_06: pd.DataFrame) -> pd.DataFrame:
    d = df18.copy()
    d["w_pet"] = d["FEX_C18"].to_numpy(dtype=np.float64)
    is_oci = (d["OCI"] == 1).to_numpy()
    is_asal = is_oci & (d["P6430"] == 1).to_numpy()
    d["w_oci"] = np.where(is_oci, d["w_pet"], 0.0)
    d["w_asal"] = np.where(is_asal, d["w_pet"], 0.0)

    q_agg = (
        d.groupby(["cell_id", "QTR"], as_index=False)[["w_pet", "w_oci", "w_asal"]]
        .sum()
        .sort_values(["cell_id", "QTR"])
        .reset_index(drop=True)
    )
    q_agg["PER"] = q_agg["QTR"].str.slice(0, 4).astype(int)
    q_agg["pet_mo"] = q_agg["w_pet"] / 3.0
    q_agg["oci_mo"] = q_agg["w_oci"] / 3.0
    q_agg["asal_priv_mo"] = q_agg["w_asal"] / 3.0
    q_agg["log_pet"] = np.log(q_agg["pet_mo"])
    q_agg["log_asal_priv"] = np.log(
        q_agg["asal_priv_mo"].to_numpy(dtype=np.float64),
        out=np.full(len(q_agg), np.nan, dtype=np.float64),
        where=q_agg["asal_priv_mo"].to_numpy(dtype=np.float64) > 0,
    )
    q_agg["asal_priv_pet_pp"] = 100.0 * q_agg["w_asal"] / q_agg["w_pet"]

    qtrs = sorted(q_agg["QTR"].unique())
    assert len(qtrs) == 19 and qtrs[0] == "2022Q1" and qtrs[-1] == "2026Q3", f"Unexpected quarters: {qtrs}"
    q_map = {q: i for i, q in enumerate(qtrs)}
    q_agg["t"] = q_agg["QTR"].map(q_map).astype(float)
    q_agg["t_c"] = q_agg["t"] - 15.0  # 2025Q4 = 0

    panel = q_agg.merge(
        cells_06[["cell_id", "edu", "age", "sex", "dom", "bite_2025_emp", "ley_exp_2025", "pet_2025_mo"]],
        on="cell_id",
        how="left",
    )
    assert len(panel) == 93 * 19, f"Expected 1767 rows, got {len(panel)}"
    assert panel["bite_2025_emp"].notna().all() and panel["pet_2025_mo"].notna().all()
    return panel


def verify_fwl_vs_statsmodels(panel: pd.DataFrame) -> None:
    p = panel.copy()
    p["post_2026"] = (p["PER"] == 2026).astype(float)
    p["tr"] = p["bite_2025_emp"] * p["post_2026"]
    p["ley"] = p["ley_exp_2025"] * p["post_2026"]

    qtrs_sorted = sorted(p["QTR"].unique())
    q_dummies_str = " + ".join([f"I(QTR == '{q}')" for q in qtrs_sorted[2:]])

    for include_trends, formula_tail in [
        (False, "C(cell_id) + C(QTR)"),
        (True, f"C(cell_id) + {q_dummies_str} + C(cell_id):t"),
    ]:
        m_sm = smf.wls(
            f"log_pet ~ tr + ley + {formula_tail}", data=p, weights=p["pet_2025_mo"]
        ).fit(cov_type="cluster", cov_kwds={"groups": p["cell_id"]})
        m_fwl = fit_twfe_fwl(p, "log_pet", ["tr", "ley"], include_trends=include_trends)
        assert abs(float(m_sm.params["tr"]) - float(m_fwl.params["tr"])) < 1e-8
        assert abs(float(m_sm.bse["tr"]) - float(m_fwl.bse["tr"])) < 1e-8
        assert abs(float(m_sm.pvalues["tr"]) - float(m_fwl.pvalues["tr"])) < 1e-7
        assert abs(float(m_sm.rsquared) - float(m_fwl.rsquared)) < 1e-8
    print("  [Verified] FWL within-cell WLS (with/without cell linear trends) matches smf.wls to < 1e-8.")


def run_test1_twfe(panel: pd.DataFrame) -> pd.DataFrame:
    outcomes = ["log_pet", "log_asal_priv", "asal_priv_pet_pp"]
    rows: list[dict[str, Any]] = []

    def _fit_spec(
        sub_df: pd.DataFrame, block: str, window_lbl: str, n_qtrs: int,
        outcome: str, has_ley: bool, trends: bool,
    ) -> dict[str, Any]:
        sub = sub_df.dropna(subset=[outcome]).copy()
        sub["post"] = (sub["PER"] == 2026).astype(float)
        sub["tr"] = sub["bite_2025_emp"] * sub["post"]
        sub["ley"] = sub["ley_exp_2025"] * sub["post"]
        x_cols = ["tr", "ley"] if has_ley else ["tr"]
        res = fit_twfe_fwl(sub, outcome, x_cols, include_trends=trends)
        beta = float(res.params["tr"])
        se = float(res.bse["tr"])
        return {
            "block": block,
            "sample_window": window_lbl,
            "n_quarters": n_qtrs,
            "outcome": outcome,
            "has_ley_ctrl": has_ley,
            "cell_trends": trends,
            "beta": beta,
            "se": se,
            "pval": float(res.pvalues["tr"]),
            "ci_lo": beta - 1.96 * se,
            "ci_hi": beta + 1.96 * se,
            "n_obs": res.nobs,
            "n_cells": int(sub["cell_id"].nunique()),
            "r2": res.rsquared,
            "ley_beta": float(res.params["ley"]) if has_ley else np.nan,
            "ley_pval": float(res.pvalues["ley"]) if has_ley else np.nan,
            "beta_no_trend_ref": np.nan,
            "delta_beta_trend": np.nan,
            "pct_change_vs_notrend": np.nan,
        }

    p2426 = panel[panel["PER"] >= 2024].copy()
    for y in outcomes:
        for has_ley in (True, False):
            rows.append(_fit_spec(p2426, "verify_2024_2026", "2024Q1-2026Q3", 11, y, has_ley, False))

    for y in outcomes:
        for has_ley in (True, False):
            r_no = _fit_spec(panel, "full_2022_2026", "2022Q1-2026Q3", 19, y, has_ley, False)
            r_tr = _fit_spec(panel, "full_2022_2026", "2022Q1-2026Q3", 19, y, has_ley, True)
            r_no["beta_no_trend_ref"] = r_no["beta"]
            r_no["delta_beta_trend"] = 0.0
            r_no["pct_change_vs_notrend"] = 0.0
            r_tr["beta_no_trend_ref"] = r_no["beta"]
            r_tr["delta_beta_trend"] = r_tr["beta"] - r_no["beta"]
            r_tr["pct_change_vs_notrend"] = (r_tr["beta"] - r_no["beta"]) / abs(r_no["beta"]) * 100.0
            rows.extend([r_no, r_tr])

    df_out = pd.DataFrame(rows)
    v_row = df_out[
        (df_out["block"] == "verify_2024_2026") & (df_out["outcome"] == "log_pet") & (df_out["has_ley_ctrl"])
    ].iloc[0]
    assert abs(v_row["beta"] - (-0.204155)) < 1e-4, f"Unexpected 2024-2026 log_pet beta: {v_row['beta']}"
    assert abs(v_row["pval"] - 0.027727) < 1e-3, f"Unexpected 2024-2026 log_pet pval: {v_row['pval']}"
    print(f"  [Verified] 2024Q1-2026Q3 log(PET): beta={v_row['beta']:.4f}, se={v_row['se']:.4f}, p={v_row['pval']:.4f}")
    df_out.to_csv(OUT_TABLES / "07_test1_twfe_trends.csv", index=False)
    return df_out


def run_test1_event_study(panel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    qtrs = sorted(panel["QTR"].unique())
    ref_q = "2025Q4"
    es_qtrs = [q for q in qtrs if q != ref_q]
    pre_qtrs = [q for q in es_qtrs if q < "2026Q1"]
    post_qtrs = ["2026Q1", "2026Q2", "2026Q3"]
    q_to_t = {q: float(i) for i, q in enumerate(qtrs)}

    es_rows: list[dict[str, Any]] = []
    jump_rows: list[dict[str, Any]] = []

    for y in ["log_pet", "log_asal_priv", "asal_priv_pet_pp"]:
        sub = panel.dropna(subset=[y]).copy()
        for q in es_qtrs:
            ind = (sub["QTR"] == q).astype(float)
            sub[f"es_{q}"] = sub["bite_2025_emp"] * ind
            sub[f"ley_{q}"] = sub["ley_exp_2025"] * ind
        sub["b_tc"] = sub["bite_2025_emp"] * sub["t_c"]
        sub["l_tc"] = sub["ley_exp_2025"] * sub["t_c"]

        for has_ley in (True, False):
            es_cols = [f"es_{q}" for q in es_qtrs]
            x_es = es_cols + ([f"ley_{q}" for q in es_qtrs] if has_ley else [])
            m_es = fit_twfe_fwl(sub, y, x_es, include_trends=False)
            pre_f, pre_p = m_es.f_test_zero([f"es_{q}" for q in pre_qtrs])

            jump_cols = [f"es_{q}" for q in post_qtrs]
            x_jmp = ["b_tc"] + jump_cols + (["l_tc"] + [f"ley_{q}" for q in post_qtrs] if has_ley else [])
            m_jmp = fit_twfe_fwl(sub, y, x_jmp, include_trends=False)

            slope = float(m_jmp.params["b_tc"])
            slope_se = float(m_jmp.bse["b_tc"])
            slope_p = float(m_jmp.pvalues["b_tc"])
            j_f, j_p = m_jmp.f_test_zero(jump_cols)

            w_avg = np.array([1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0])
            b_j = m_jmp.params.loc[jump_cols].to_numpy(dtype=np.float64)
            v_j = m_jmp.vcov.loc[jump_cols, jump_cols].to_numpy(dtype=np.float64)
            j_avg = float(w_avg @ b_j)
            j_avg_se = float(np.sqrt(w_avg @ v_j @ w_avg))
            j_avg_p = float(2.0 * stats.norm.sf(abs(j_avg / j_avg_se)))

            nonlin_pre_q = [q for q in pre_qtrs if q != "2022Q1"]
            nonlin_cols = [f"es_{q}" for q in nonlin_pre_q]
            x_nl = ["b_tc"] + nonlin_cols + jump_cols
            if has_ley:
                x_nl += ["l_tc"] + [f"ley_{q}" for q in nonlin_pre_q] + [f"ley_{q}" for q in post_qtrs]
            m_nl = fit_twfe_fwl(sub, y, x_nl, include_trends=False)
            nl_f, nl_p = m_nl.f_test_zero(nonlin_cols)

            offset_25q4 = float(np.mean([
                float(m_es.params[f"es_{q}"]) - float(m_jmp.params[f"es_{q}"]) - slope * (q_to_t[q] - 15.0)
                for q in post_qtrs
            ]))

            j_rec = {
                "outcome": y,
                "has_ley_ctrl": has_ley,
                "pre_slope_qtr": slope,
                "pre_slope_se": slope_se,
                "pre_slope_pval": slope_p,
                "pre_slope_ann": 4.0 * slope,
                "trend_offset_at_2025Q4": offset_25q4,
                "jump_2026Q1": float(m_jmp.params["es_2026Q1"]),
                "jump_2026Q1_se": float(m_jmp.bse["es_2026Q1"]),
                "jump_2026Q1_pval": float(m_jmp.pvalues["es_2026Q1"]),
                "jump_2026Q2": float(m_jmp.params["es_2026Q2"]),
                "jump_2026Q2_se": float(m_jmp.bse["es_2026Q2"]),
                "jump_2026Q2_pval": float(m_jmp.pvalues["es_2026Q2"]),
                "jump_2026Q3": float(m_jmp.params["es_2026Q3"]),
                "jump_2026Q3_se": float(m_jmp.bse["es_2026Q3"]),
                "jump_2026Q3_pval": float(m_jmp.pvalues["es_2026Q3"]),
                "jump_2026_avg": j_avg,
                "jump_2026_avg_se": j_avg_se,
                "jump_2026_avg_pval": j_avg_p,
                "joint_jump_2026_F": j_f,
                "joint_jump_2026_pval": j_p,
                "pretrend_nonlin_F": nl_f,
                "pretrend_nonlin_pval": nl_p,
                "pretrend_zero_F": pre_f,
                "pretrend_zero_pval": pre_p,
                "n_obs": m_es.nobs,
                "n_cells": int(sub["cell_id"].nunique()),
            }
            jump_rows.append(j_rec)

            for q in qtrs:
                t_val = q_to_t[q]
                tc_val = t_val - 15.0
                if q == ref_q:
                    c, se, pv = 0.0, 0.0, np.nan
                else:
                    c = float(m_es.params[f"es_{q}"])
                    se = float(m_es.bse[f"es_{q}"])
                    pv = float(m_es.pvalues[f"es_{q}"])
                es_rows.append({
                    "outcome": y, "has_ley_ctrl": has_ley, "QTR": q,
                    "t": int(t_val), "t_c": int(tc_val), "is_ref": q == ref_q,
                    "coef": c, "se": se, "ci_low": c - 1.96 * se, "ci_high": c + 1.96 * se, "pval": pv,
                    "pre_trend_line": offset_25q4 + slope * tc_val,
                    **{k: j_rec[k] for k in (
                        "pre_slope_qtr", "pre_slope_se", "pre_slope_pval", "pre_slope_ann",
                        "jump_2026Q1", "jump_2026Q1_se", "jump_2026Q1_pval",
                        "jump_2026Q2", "jump_2026Q2_se", "jump_2026Q2_pval",
                        "jump_2026Q3", "jump_2026Q3_se", "jump_2026Q3_pval",
                        "jump_2026_avg", "jump_2026_avg_se", "jump_2026_avg_pval",
                        "joint_jump_2026_F", "joint_jump_2026_pval",
                        "pretrend_nonlin_F", "pretrend_nonlin_pval",
                        "pretrend_zero_F", "pretrend_zero_pval", "n_obs", "n_cells",
                    )},
                    "r2": m_es.rsquared,
                })

    es_df = pd.DataFrame(es_rows)
    jump_df = pd.DataFrame(jump_rows)
    es_df.to_csv(OUT_TABLES / "07_test1_event_study.csv", index=False)
    return es_df, jump_df


def generate_test1_chart(es_df: pd.DataFrame, twfe_df: pd.DataFrame, jump_df: pd.DataFrame) -> None:
    es_ley = es_df[es_df["has_ley_ctrl"]].copy()
    qtrs = sorted(es_ley["QTR"].unique())
    x = np.arange(len(qtrs))
    idx_25q4 = qtrs.index("2025Q4")

    fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.6))
    panels = [
        ("log_pet", "A. Log(PET 18+) por celda: tendencia secular pre-2026", "Efecto por 100 pp de Bite_2025 (log puntos)", PALETTE["NAVY"]),
        ("asal_priv_pet_pp", "B. Asalariados privados / PET 18+ (pp): efecto neto", "Efecto por 100 pp de Bite_2025 (pp sobre PET)", PALETTE["TEAL"]),
    ]

    def _fmt(v: float, dec: int = 4) -> str:
        return f"{v:+.{dec}f}".replace("-", MINUS)

    for ax, (y_col, title, ylabel, col_hex) in zip(axes, panels):
        style_editorial_ax(ax, zero_line=True)
        s = es_ley[es_ley["outcome"] == y_col].sort_values("t").reset_index(drop=True)
        j = jump_df[(jump_df["outcome"] == y_col) & (jump_df["has_ley_ctrl"])].iloc[0]
        t_no = twfe_df[(twfe_df["block"] == "full_2022_2026") & (twfe_df["outcome"] == y_col) & (twfe_df["has_ley_ctrl"]) & (~twfe_df["cell_trends"])].iloc[0]
        t_tr = twfe_df[(twfe_df["block"] == "full_2022_2026") & (twfe_df["outcome"] == y_col) & (twfe_df["has_ley_ctrl"]) & (twfe_df["cell_trends"])].iloc[0]

        ax.axvspan(idx_25q4 + 0.5, len(qtrs) - 0.5, color=PALETTE["SHADE"], alpha=0.65, zorder=0)
        ax.axvline(idx_25q4 + 0.5, color=PALETTE["RED"], ls=":", lw=1.6, zorder=2, label="Ene 2026 (+23% SMMLV)")

        ax.plot(x[:idx_25q4 + 1], s["pre_trend_line"].iloc[:idx_25q4 + 1], color=PALETTE["RED"], ls="-", lw=1.4, alpha=0.85, zorder=2, label="Tendencia lineal pre-2026 (2022Q1–2025Q4)")
        ax.plot(x[idx_25q4:], s["pre_trend_line"].iloc[idx_25q4:], color=PALETTE["RED"], ls="--", lw=1.6, alpha=0.95, zorder=2, label="Extrapolación lineal a 2026")
        ax.errorbar(x, s["coef"], yerr=1.96 * s["se"], fmt="o-", color=col_hex, ecolor=PALETTE["SLATE"], capsize=2.8, lw=1.9, ms=4.8, zorder=4, label="Estudio de eventos (IC 95%)")

        if y_col == "log_pet":
            box_txt = (
                f"Pendiente pre-2026: {_fmt(j['pre_slope_qtr'], 4)}/trim ({_fmt(j['pre_slope_ann'], 4)}/año, p={j['pre_slope_pval']:.3f})\n"
                f"Salto 2026Q1 s/ tendencia: {_fmt(j['jump_2026Q1'], 4)} (p={j['jump_2026Q1_pval']:.3f})\n"
                f"F conjunto saltos 2026Q1–Q3: F={j['joint_jump_2026_F']:.2f} (p={j['joint_jump_2026_pval']:.3f})\n"
                f"TWFE 2022–26: {_fmt(t_no['beta'], 4)} (sin tend.) → {_fmt(t_tr['beta'], 4)} (con tend.)"
            )
            loc_y, va = 0.04, "bottom"
        else:
            box_txt = (
                f"Pendiente pre-2026: {_fmt(j['pre_slope_qtr'], 2)} pp/trim ({_fmt(j['pre_slope_ann'], 2)}/año, p={j['pre_slope_pval']:.3f})\n"
                f"Salto 2026Q1 s/ tendencia: {_fmt(j['jump_2026Q1'], 2)} pp (p={j['jump_2026Q1_pval']:.3f})\n"
                f"F conjunto saltos 2026Q1–Q3: F={j['joint_jump_2026_F']:.2f} (p={j['joint_jump_2026_pval']:.3f})\n"
                f"TWFE 2022–26: {_fmt(t_no['beta'], 2)} pp (sin tend.) → {_fmt(t_tr['beta'], 2)} pp (con tend.)"
            )
            loc_y, va = 0.96, "top"
            ax.set_ylim(-31, 18)

        ax.text(0.03, loc_y, box_txt, transform=ax.transAxes, fontsize=8.0, va=va, ha="left",
                bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor=PALETTE["GRID"], alpha=0.92), zorder=5)
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8)
        ax.set_ylabel(ylabel, fontsize=9.2)
        ax.set_xticks(x)
        ax.set_xticklabels(qtrs, rotation=45, ha="right", fontsize=8.0)
        ax.legend(fontsize=7.6, frameon=True, facecolor="white", edgecolor=PALETTE["GRID"],
                  loc="upper right" if y_col == "log_pet" else "lower right")

    fig.suptitle(
        "Test 1 — ¿Tendencia secular o quiebre en 2026? Estudio de eventos 2022Q1–2026Q3 (93 celdas demográficas, Ref = 2025Q4)",
        fontsize=11.6, fontweight="bold", y=0.98,
    )
    fig.text(0.5, 0.01, "Fuente: GEIH 2022–2026 (PET 18+). Ponderado por PET_2025; SE agrupados por celda; controla por LeyExp_2025 × Trimestre (base Paso 6).",
             ha="center", fontsize=8.0, color=PALETTE["SUB"])
    fig.tight_layout(rect=[0, 0.035, 1, 0.93])
    fig.savefig(OUT_CHARTS / "07_test1_event_study_pet.png")
    plt.close(fig)


# =============================================================================
# 4. Descriptive Rates (2022-2026) & Exact -75.4k Decomposition
# =============================================================================

def run_descriptive_rates_and_decomp(df15: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    js = df15[df15["MES"].between(1, 9) & df15["PER"].between(2022, 2026)].copy()
    js["is_oci"] = js["OCI"] == 1
    js["is_asal"] = (js["OCI"] == 1) & (js["P6430"] == 1)

    group_specs = [
        ("Total", lambda d: pd.Series(True, index=d.index)),
        ("primaria", lambda d: d["P3042"].isin([1, 2, 3])),
        ("bachillerato", lambda d: d["P3042"].isin([4, 5, 6])),
        ("tecnica", lambda d: d["P3042"].isin([7, 8, 9])),
        ("universitaria", lambda d: d["P3042"].isin([10, 11, 12, 13])),
        ("<= bachillerato (P3042 1-6)", lambda d: d["P3042"].isin([1, 2, 3, 4, 5, 6])),
        ("Superior (P3042 7-13)", lambda d: d["P3042"].isin([7, 8, 9, 10, 11, 12, 13])),
        ("No informa (P3042 99)", lambda d: d["P3042"] == 99),
        ("Jovenes 18-28", lambda d: d["P6040"].between(18, 28)),
    ]

    rate_rows: list[dict[str, Any]] = []
    for univ_name, min_age in [("PET_15_plus", 15), ("PET_18_plus", 18)]:
        du = js[js["P6040"] >= min_age]
        for grp_name, mask_fn in group_specs:
            dg = du[mask_fn(du)]
            for yr in [2022, 2023, 2024, 2025, 2026]:
                dy = dg[dg["PER"] == yr]
                w_pet = float(dy["FEX_C18"].sum())
                w_oci = float(dy.loc[dy["is_oci"], "FEX_C18"].sum())
                w_asal = float(dy.loc[dy["is_asal"], "FEX_C18"].sum())
                rate_rows.append({
                    "universe": univ_name, "group": grp_name, "year": yr, "n_obs_jansep": int(len(dy)),
                    "PET_k": w_pet / 9.0 / 1000.0, "OCI_k": w_oci / 9.0 / 1000.0, "AsalPriv_k": w_asal / 9.0 / 1000.0,
                    "OCI_PET_pct": (100.0 * w_oci / w_pet) if w_pet > 0 else np.nan,
                    "AsalPriv_PET_pct": (100.0 * w_asal / w_pet) if w_pet > 0 else np.nan,
                })

    rates_df = pd.DataFrame(rate_rows).sort_values(["universe", "group", "year"]).reset_index(drop=True)
    for col in ["PET_k", "OCI_k", "AsalPriv_k"]:
        rates_df[f"d1_{col}"] = rates_df.groupby(["universe", "group"])[col].diff()
        rates_df[f"yoy_pct_{col}"] = rates_df.groupby(["universe", "group"])[col].pct_change() * 100.0
    for col in ["OCI_PET_pct", "AsalPriv_PET_pct"]:
        rates_df[f"d1_{col}_pp"] = rates_df.groupby(["universe", "group"])[col].diff()
    rates_df.to_csv(OUT_TABLES / "07_descriptivo_tasas_2022_2026.csv", index=False)

    decomp_rows: list[dict[str, Any]] = []
    for univ_name in ["PET_15_plus", "PET_18_plus"]:
        for grp_name in ["<= bachillerato (P3042 1-6)", "primaria", "bachillerato", "Superior (P3042 7-13)", "Jovenes 18-28", "Total"]:
            r25 = rates_df[(rates_df["universe"] == univ_name) & (rates_df["group"] == grp_name) & (rates_df["year"] == 2025)].iloc[0]
            r26 = rates_df[(rates_df["universe"] == univ_name) & (rates_df["group"] == grp_name) & (rates_df["year"] == 2026)].iloc[0]
            pet25, pet26 = float(r25["PET_k"]), float(r26["PET_k"])
            oci25, oci26 = float(r25["OCI_k"]), float(r26["OCI_k"])
            to25, to26 = oci25 / pet25, oci26 / pet26
            d_pet, d_oci, d_to = pet26 - pet25, oci26 - oci25, to26 - to25
            eff_pob, eff_tasa = d_pet * to25, d_to * pet26
            assert abs((eff_pob + eff_tasa) - d_oci) < 1e-6

            alt_eff_pob, alt_eff_tasa = d_pet * to26, d_to * pet25
            asal25, asal26 = float(r25["AsalPriv_k"]), float(r26["AsalPriv_k"])
            ar25, ar26 = asal25 / pet25, asal26 / pet26
            d_asal = asal26 - asal25
            asal_eff_pob, asal_eff_tasa = d_pet * ar25, (ar26 - ar25) * pet26
            assert abs((asal_eff_pob + asal_eff_tasa) - d_asal) < 1e-6

            decomp_rows.append({
                "universe": univ_name, "group": grp_name,
                "PET_2025_k": pet25, "PET_2026_k": pet26, "Delta_PET_k": d_pet, "Delta_PET_pct": d_pet / pet25 * 100.0,
                "OCI_2025_k": oci25, "OCI_2026_k": oci26, "Delta_OCI_k": d_oci, "Delta_OCI_pct": d_oci / oci25 * 100.0,
                "TO_2025_pct": to25 * 100.0, "TO_2026_pct": to26 * 100.0, "Delta_TO_pp": d_to * 100.0,
                "Eff_Poblacion_k": eff_pob, "Eff_Tasa_k": eff_tasa,
                "Share_Poblacion_pct": (eff_pob / d_oci * 100.0) if abs(d_oci) > 1e-9 else np.nan,
                "Share_Tasa_pct": (eff_tasa / d_oci * 100.0) if abs(d_oci) > 1e-9 else np.nan,
                "Alt_Eff_Poblacion_k": alt_eff_pob, "Alt_Eff_Tasa_k": alt_eff_tasa,
                "Shapley_Eff_Poblacion_k": 0.5 * (eff_pob + alt_eff_pob),
                "Shapley_Eff_Tasa_k": 0.5 * (eff_tasa + alt_eff_tasa),
                "AsalPriv_2025_k": asal25, "AsalPriv_2026_k": asal26, "Delta_AsalPriv_k": d_asal,
                "AsalPriv_PET_2025_pct": ar25 * 100.0, "AsalPriv_PET_2026_pct": ar26 * 100.0,
                "Delta_AsalPriv_PET_pp": (ar26 - ar25) * 100.0,
                "Asal_Eff_Poblacion_k": asal_eff_pob, "Asal_Eff_Tasa_k": asal_eff_tasa,
            })

    decomp_df = pd.DataFrame(decomp_rows)
    r_03 = pd.read_csv(OUT_TABLES / "03_disagg_jansep_2025_vs_2026.csv")
    low_03 = r_03[(r_03["dimension"] == "education") & (r_03["group"] == "Low Edu (<=HS)")].iloc[0]
    low_15 = decomp_df[(decomp_df["universe"] == "PET_15_plus") & (decomp_df["group"] == "<= bachillerato (P3042 1-6)")].iloc[0]
    assert abs(low_15["Delta_OCI_k"] - float(low_03["emp_diff_k"])) < 0.05
    print(f"  [Verified] -75.4k exact match: Delta_OCI={low_15['Delta_OCI_k']:.2f}k | Eff_Pob={low_15['Eff_Poblacion_k']:.2f}k, Eff_Tasa={low_15['Eff_Tasa_k']:.2f}k")
    decomp_df.to_csv(OUT_TABLES / "07_descomposicion_75k.csv", index=False)
    return rates_df, decomp_df


# =============================================================================
# 5. Test 2a: Pseudo-cohorts (Jan-Sep 2022-2026)
# =============================================================================

ADULT_BANDS = [
    ("<=1947", -9999, 1947), ("1948-1950", 1948, 1950), ("1951-1953", 1951, 1953), ("1954-1956", 1954, 1956),
    ("1957-1959", 1957, 1959), ("1960-1962", 1960, 1962), ("1963-1965", 1963, 1965), ("1966-1968", 1966, 1968),
    ("1969-1971", 1969, 1971), ("1972-1974", 1972, 1974), ("1975-1977", 1975, 1977), ("1978-1980", 1978, 1980),
    ("1981-1983", 1981, 1983), ("1984-1986", 1984, 1986), ("1987-1989", 1987, 1989), ("1990-1992", 1990, 1992),
]
YOUTH_BANDS = [
    ("1994-1996", 1994, 1996), ("1997-1999", 1997, 1999), ("2000-2002", 2000, 2002), ("2003-2004", 2003, 2004),
]


def _assign_birth_band(birth_yr: pd.Series) -> tuple[pd.Series, pd.Series]:
    group = pd.Series(pd.NA, index=birth_yr.index, dtype="object")
    band = pd.Series(pd.NA, index=birth_yr.index, dtype="object")
    for lbl, lo, hi in ADULT_BANDS:
        m = (birth_yr >= lo) & (birth_yr <= hi)
        group.loc[m], band.loc[m] = "adultos_30plus", lbl
    for lbl, lo, hi in YOUTH_BANDS:
        m = (birth_yr >= lo) & (birth_yr <= hi)
        group.loc[m], band.loc[m] = "jovenes_18_28", lbl
    return group, band


def _merge_band_label(b1: str, b2: str) -> str:
    def bounds(b: str) -> tuple[int | None, int]:
        if b.startswith("<="):
            return (None, int(b[2:]))
        lo, hi = b.split("-")
        return (int(lo), int(hi))

    lo1, hi1 = bounds(b1)
    lo2, hi2 = bounds(b2)
    return f"<={max(hi1, hi2)}" if (lo1 is None or lo2 is None) else f"{min(lo1, lo2)}-{max(hi1, hi2)}"


def run_test_2a(df18: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    sub = df18[df18["MES"].between(1, 9)].copy()
    sub["PER"] = sub["PER"].astype(int)
    sub["birth_yr"] = sub["PER"] - sub["P6040"].astype(int)
    sub["cohort_group"], sub["band0"] = _assign_birth_band(sub["birth_yr"])
    sub = sub[sub["cohort_group"].notna()].copy()
    sub["sex0"] = map_sex2(sub["P3271"])
    sub["dom0"] = map_domain3(sub["AREA"], sub["CLASE"])
    sub["is_hs_or_less"] = sub["P3042"].isin([1, 2, 3, 4, 5, 6]).astype(np.float64)

    years = [2022, 2023, 2024, 2025, 2026]
    cnt = (
        sub.groupby(["cohort_group", "band0", "sex0", "dom0", "PER"], sort=False)
        .size().unstack("PER", fill_value=0).reindex(columns=years, fill_value=0).reset_index()
    )
    cnt["band"], cnt["sex"], cnt["dom"], cnt["fusion_stage"] = cnt["band0"], cnt["sex0"], cnt["dom0"], "0_Sin_fusion"
    band_order = {lbl: idx for idx, (lbl, _, _) in enumerate(ADULT_BANDS + YOUTH_BANDS)}
    cnt["band_ord"] = cnt["band0"].map(band_order)

    def make_key(d: pd.DataFrame) -> pd.Series:
        return d["cohort_group"] + "|" + d["band"] + "|" + d["sex"] + "|" + d["dom"]

    def min_n_series(d: pd.DataFrame) -> pd.Series:
        keys = make_key(d)
        return keys.map(d.groupby(keys)[years].sum().min(axis=1)).astype(int)

    min_n_thresh = 250
    fuse_log: dict[str, int] = {}
    k0 = make_key(cnt)
    m0 = cnt.groupby(k0)[years].sum().min(axis=1)
    fuse_log["initial_cells"] = int(k0.nunique())
    fuse_log["initial_cells_ge_250"] = int((m0 >= min_n_thresh).sum())

    # Stage 1: resto_urbano + rural -> resto_pais
    mn = min_n_series(cnt)
    gbs_key = cnt["cohort_group"] + "|" + cnt["band"] + "|" + cnt["sex"]
    small_1 = (mn < min_n_thresh) & cnt["dom"].isin(["resto_urbano", "rural"])
    if small_1.any():
        mask_1 = gbs_key.isin(set(gbs_key.loc[small_1].unique())) & cnt["dom"].isin(["resto_urbano", "rural"])
        cnt.loc[mask_1, "dom"] = "resto_pais"
        cnt.loc[mask_1, "fusion_stage"] = "1_Dom_resto_pais"
    fuse_log["after_stage1_cells"] = int(make_key(cnt).nunique())

    # Stage 2: H + M -> HM
    mn = min_n_series(cnt)
    gbd_key = cnt["cohort_group"] + "|" + cnt["band"] + "|" + cnt["dom"]
    small_2 = mn < min_n_thresh
    if small_2.any():
        mask_2 = gbd_key.isin(set(gbd_key.loc[small_2].unique()))
        cnt.loc[mask_2, "sex"] = "HM"
        cnt.loc[mask_2, "fusion_stage"] = "2_Sexo_HM"
    fuse_log["after_stage2_cells"] = int(make_key(cnt).nunique())

    # Stage 3: merge adjacent birth bands if still < 250
    while True:
        mn = min_n_series(cnt)
        small_3 = mn < min_n_thresh
        if not small_3.any():
            break
        yr_sums = cnt.groupby(make_key(cnt))[years].sum().min(axis=1)
        worst_key = yr_sums.loc[make_key(cnt.loc[small_3]).unique()].idxmin()
        cg, bd, sx, dm = worst_key.split("|")
        pool_mask = (cnt["cohort_group"] == cg) & (cnt["sex"] == sx) & (cnt["dom"] == dm)
        bands_in_pool = cnt.loc[pool_mask].groupby("band", as_index=False)["band_ord"].min().sort_values("band_ord").reset_index(drop=True)
        pos = int(bands_in_pool.index[bands_in_pool["band"] == bd][0])
        nb_bd = bands_in_pool.loc[pos + 1, "band"] if pos == 0 else bands_in_pool.loc[pos - 1, "band"]
        cnt.loc[pool_mask & cnt["band"].isin([bd, nb_bd]), "band"] = _merge_band_label(bd, nb_bd)
        cnt.loc[pool_mask & cnt["band"].isin([bd, nb_bd]), "fusion_stage"] = "3_Band_adj"

    cnt["cohort_id"] = make_key(cnt)
    fuse_log["after_stage3_final_cohorts"] = int(cnt["cohort_id"].nunique())
    final_yr_min = cnt.groupby("cohort_id")[years].sum().min(axis=1)
    assert (final_yr_min >= min_n_thresh).all()
    print(f"  [Test 2a] Cohorts: init={fuse_log['initial_cells']}, final={fuse_log['after_stage3_final_cohorts']}, min_n={int(final_yr_min.min())}")

    sub = sub.merge(
        cnt[["cohort_group", "band0", "sex0", "dom0", "cohort_id", "band", "sex", "dom", "fusion_stage"]],
        on=["cohort_group", "band0", "sex0", "dom0"], how="left",
    )
    sub["w_pet"] = sub["FEX_C18"].astype(np.float64)
    sub["w_hs"] = sub["w_pet"] * sub["is_hs_or_less"]

    panel = (
        sub.groupby(["cohort_id", "cohort_group", "band", "sex", "dom", "fusion_stage", "PER"], as_index=False)
        .agg(n_unw=("w_pet", "size"), w_pet_sum=("w_pet", "sum"), w_hs_sum=("w_hs", "sum"))
    )
    panel["w_pet_mo"] = panel["w_pet_sum"] / 9.0
    panel["s_gt"] = 100.0 * panel["w_hs_sum"] / panel["w_pet_sum"]
    panel["t_rel"] = panel["PER"] - 2022
    panel["is_2026"] = (panel["PER"] == 2026).astype(np.float64)
    w22 = panel[panel["PER"] == 2022].set_index("cohort_id")["w_pet_mo"].rename("w_2022")
    panel = panel.merge(w22, on="cohort_id", how="left")
    assert (panel["n_unw"] >= min_n_thresh).all()

    def band_bounds(b: str) -> tuple[int, int]:
        if b.startswith("<="):
            return (1900, int(b[2:]))
        lo, hi = b.split("-")
        return (int(lo), int(hi))

    b_lo_hi = panel["band"].apply(band_bounds)
    panel["band_birth_lo"] = [x[0] for x in b_lo_hi]
    panel["band_birth_hi"] = [x[1] for x in b_lo_hi]

    reg_rows = []
    subsets = [
        ("adultos_30plus", "Adultos 30+ en 2022 (birth_yr <= 1992)", panel[panel["cohort_group"] == "adultos_30plus"].copy()),
        ("jovenes_18_28", "Jovenes 18-28 en 2022 (1994 <= birth_yr <= 2004)", panel[panel["cohort_group"] == "jovenes_18_28"].copy()),
        ("adultos_30_65", "Subgrupo adultos 30-65 en 2022 (1957 <= band <= 1992)",
         panel[(panel["cohort_group"] == "adultos_30plus") & (panel["band_birth_lo"] >= 1957)].copy()),
        ("adultos_66plus", "Subgrupo adultos 66+ en 2022 (band <= 1956)",
         panel[(panel["cohort_group"] == "adultos_30plus") & (panel["band_birth_hi"] <= 1956)].copy()),
    ]
    for sub_id, sub_lbl, df_sub in subsets:
        for wt_mode, w_arg in [("weighted_w2022", df_sub["w_2022"]), ("unweighted_OLS", None)]:
            if w_arg is not None:
                mod = smf.wls("s_gt ~ t_rel + is_2026 + C(cohort_id)", data=df_sub, weights=w_arg).fit(
                    cov_type="cluster", cov_kwds={"groups": df_sub["cohort_id"]}
                )
            else:
                mod = smf.ols("s_gt ~ t_rel + is_2026 + C(cohort_id)", data=df_sub).fit(
                    cov_type="cluster", cov_kwds={"groups": df_sub["cohort_id"]}
                )
            means = {
                yr: float(np.average(df_sub.loc[df_sub["PER"] == yr, "s_gt"], weights=df_sub.loc[df_sub["PER"] == yr, "w_2022"]))
                if w_arg is not None else float(df_sub.loc[df_sub["PER"] == yr, "s_gt"].mean())
                for yr in years
            }
            reg_rows.append({
                "subset": sub_id, "subset_label": sub_lbl, "weighting": wt_mode,
                "n_obs": int(mod.nobs), "n_cohorts": int(df_sub["cohort_id"].nunique()),
                "theta_trend_pp_yr": float(mod.params["t_rel"]), "se_theta": float(mod.bse["t_rel"]), "p_theta": float(mod.pvalues["t_rel"]),
                "beta_jump_2026_pp": float(mod.params["is_2026"]), "se_beta_2026": float(mod.bse["is_2026"]), "p_beta_2026": float(mod.pvalues["is_2026"]),
                "r2_full": float(mod.rsquared),
                "mean_s_2022_pct": means[2022], "mean_s_2023_pct": means[2023], "mean_s_2024_pct": means[2024],
                "mean_s_2025_pct": means[2025], "mean_s_2026_pct": means[2026],
                "diff_2026_minus_2025_pp": means[2026] - means[2025],
                "initial_cells_total": fuse_log["initial_cells"],
                "after_stage1_cells": fuse_log["after_stage1_cells"],
                "after_stage2_cells": fuse_log["after_stage2_cells"],
                "after_stage3_final_cohorts": fuse_log["after_stage3_final_cohorts"],
                "min_n_unw": int(df_sub["n_unw"].min()),
            })

    reg_df = pd.DataFrame(reg_rows)
    panel.to_csv(OUT_TABLES / "07_test2a_pseudocohorts.csv", index=False)
    reg_df.to_csv(OUT_TABLES / "07_test2a_pseudocohorts_reg.csv", index=False)
    _plot_test2a(panel, reg_df)
    return panel, reg_df


def _plot_test2a(panel: pd.DataFrame, reg_df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.4), sharey=False)
    plt.subplots_adjust(left=0.075, right=0.97, top=0.79, bottom=0.16, wspace=0.18)

    configs = [
        ("adultos_30plus", "Adultos (30+ años en 2022; coh. nac. <= 1992)", PALETTE["NAVY"], PALETTE["PALE"]),
        ("jovenes_18_28", "Jóvenes (18–28 años en 2022; coh. nac. 1994–2004)", PALETTE["RED"], PALETTE["AMBER"]),
    ]
    for ax, (sub_id, p_title, main_col, light_col) in zip(axes, configs):
        style_editorial_ax(ax, zero_line=False)
        sub = panel[panel["cohort_group"] == sub_id].copy()
        w22_mean_2022 = float(np.average(sub.loc[sub["PER"] == 2022, "s_gt"], weights=sub.loc[sub["PER"] == 2022, "w_2022"]))
        sub["s_centered"] = sub["s_gt"] - sub.groupby("cohort_id")["s_gt"].transform("mean") + w22_mean_2022
        mean_22_c = float(np.average(sub.loc[sub["PER"] == 2022, "s_centered"], weights=sub.loc[sub["PER"] == 2022, "w_2022"]))
        sub["s_centered"] = sub["s_centered"] - mean_22_c + w22_mean_2022

        for _, cdf in sub.groupby("cohort_id"):
            cdf = cdf.sort_values("PER")
            ax.plot(cdf["PER"], cdf["s_centered"], color=light_col, alpha=0.22, linewidth=0.9, zorder=2)

        yr_centered = sub.groupby("PER").apply(lambda g: float(np.average(g["s_centered"], weights=g["w_2022"])), include_groups=False).sort_index()
        ax.plot(yr_centered.index, yr_centered.values, color=main_col, linewidth=2.6, marker="o", markersize=6.0,
                markerfacecolor=PALETTE["CREAM"], markeredgewidth=2.0, zorder=5, label="Media ponderada intra-cohorte")

        r_row = reg_df[(reg_df["subset"] == sub_id) & (reg_df["weighting"] == "weighted_w2022")].iloc[0]
        theta, se_th, p_th = r_row["theta_trend_pp_yr"], r_row["se_theta"], r_row["p_theta"]
        beta, se_b, p_b = r_row["beta_jump_2026_pp"], r_row["se_beta_2026"], r_row["p_beta_2026"]

        yrs_pre = np.array([2022, 2023, 2024, 2025], dtype=float)
        a0 = float(np.mean(yr_centered.loc[yrs_pre].values - theta * (yrs_pre - 2022.0)))
        yrs_all = np.array([2022, 2023, 2024, 2025, 2026], dtype=float)
        ax.plot(yrs_all, a0 + theta * (yrs_all - 2022.0), color=PALETTE["SLATE"], linestyle="--", linewidth=1.4, zorder=4, label="Tendencia lineal 2022–2025")

        ax.axvline(2025.5, color=PALETTE["RED"], linestyle=":", linewidth=1.2, alpha=0.85, zorder=3)
        ax.axvspan(2025.5, 2026.25, color=PALETTE["SHADE"], alpha=0.45, zorder=1)
        ax.set_xlim(2021.8, 2026.25)
        ax.set_xticks([2022, 2023, 2024, 2025, 2026])
        ax.set_title(p_title, fontsize=10.5, fontweight="bold", loc="left", pad=8)
        ax.set_ylabel("% PET 18+ con <= bachillerato (centrado intra-cohorte)", fontsize=8.8, color=PALETTE["SUB"])

        for yr_i, val_i in yr_centered.items():
            ax.annotate(f"{val_i:.1f}%", xy=(yr_i, val_i), xytext=(0, 8), textcoords="offset points",
                        ha="center", fontsize=7.8, fontweight="bold" if yr_i == 2026 else "normal", color=main_col)

        p_th_str = "p < 0.001" if p_th < 0.001 else f"p = {p_th:.3f}"
        p_b_str = "p < 0.001" if p_b < 0.001 else f"p = {p_b:.3f}"
        box_txt = (
            f"Cohortes (n >= 250): {int(r_row['n_cohorts'])}\n"
            f"Tendencia (theta): {theta:+.3f} pp/año (EE {se_th:.3f}, {p_th_str})\n"
            f"Salto 2026 (beta): {beta:+.3f} pp (EE {se_b:.3f}, {p_b_str})"
        )
        ax.text(0.03, 0.05, box_txt, transform=ax.transAxes, fontsize=8.0, va="bottom", ha="left",
                bbox=dict(boxstyle="round,pad=0.38", facecolor=PALETTE["CREAM"], edgecolor=PALETTE["GRID"], alpha=0.92))
        ax.legend(loc="upper right", frameon=False, fontsize=8.0)

    fig.text(0.075, 0.945, "TEST 2A · PSEUDO-COHORTES DE NACIMIENTO (ENE.–SEP. 2022–2026)", fontsize=8.5, fontweight="bold", color=PALETTE["NAVY"])
    fig.text(0.075, 0.895, "Composición educativa intra-cohorte: tendencia secular vs. quiebre en 2026", fontsize=13.5, fontweight="bold")
    fig.text(0.075, 0.855, "Participación (%) con educación <= bachillerato (P3042 in 1..6) dentro de cohortes fijas de nacimiento (bandas de 3 años × sexo × dominio).", fontsize=9.2, color=PALETTE["SUB"])
    fig.text(0.075, 0.035, "Nota: Excluye nacidos en 1993 (29 años en 2022) y >2004 (<18 años en 2022). Bandas fusionadas secuencialmente hasta min n >= 250 en cada año. EE agrupados por cohorte.", fontsize=7.8, color=PALETTE["MUTED"])
    fig.savefig(OUT_CHARTS / "07_test2a_pseudocohorts.png", dpi=200)
    plt.close(fig)


# =============================================================================
# 6. Test 2b: Exact Decomposition Delta log(PET_c)
# =============================================================================

def run_test_2b(df18: pd.DataFrame, cells_06: pd.DataFrame) -> pd.DataFrame:
    df = df18.copy()
    df["w_pet"] = df["FEX_C18"].astype(np.float64)

    def compute_period_decomp(sub_df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
        cell_sum = sub_df.groupby(group_cols + ["cell_id", "age0", "sex0", "dom_cell", "edu0"], as_index=False).agg(pet_c=("w_pet", "sum"))
        asd_raw = sub_df.groupby(group_cols + ["age0", "sex0", "dom0"], as_index=False).agg(pet_asd_raw=("w_pet", "sum"))
        asd_norm = asd_raw.rename(columns={"dom0": "dom_cell", "pet_asd_raw": "pet_asd"})
        asd_rp = asd_raw[asd_raw["dom0"].isin(["resto_urbano", "rural"])].groupby(group_cols + ["age0", "sex0"], as_index=False).agg(pet_asd=("pet_asd_raw", "sum"))
        asd_rp["dom_cell"] = "resto_pais"
        asd_all = pd.concat([asd_norm, asd_rp], ignore_index=True)

        merged = cell_sum.merge(asd_all, on=group_cols + ["age0", "sex0", "dom_cell"], how="left")
        assert merged["pet_asd"].notna().all()
        merged["s_educ"] = merged["pet_c"] / merged["pet_asd"]
        merged["log_pet_c"] = np.log(merged["pet_c"])
        merged["log_pet_asd"] = np.log(merged["pet_asd"])
        merged["log_s_educ"] = np.log(merged["s_educ"])
        assert np.abs(merged["log_pet_c"] - (merged["log_pet_asd"] + merged["log_s_educ"])).max() < 1e-12
        return merged

    meta = cells_06[["cell_id", "edu", "age", "sex", "dom", "pet_2025_mo", "bite_2025_emp", "ley_exp_2025"]].copy()
    rows: list[dict[str, Any]] = []

    df_js = df[(df["PER"].isin([2025, 2026])) & (df["MES"].between(1, 9))]
    cs_js = compute_period_decomp(df_js, ["PER"])
    p25_js, p26_js = cs_js[cs_js["PER"] == 2025].set_index("cell_id"), cs_js[cs_js["PER"] == 2026].set_index("cell_id")
    d_js = meta.copy().set_index("cell_id")
    for k, src in [("dlog_pet_c", "log_pet_c"), ("dlog_pet_asd", "log_pet_asd"), ("dlog_s_educ", "log_s_educ")]:
        d_js[k] = p26_js[src] - p25_js[src]
    d_js = d_js.reset_index()

    df_fy = df[(df["PER"] == 2025) | ((df["PER"] == 2026) & (df["MES"].between(1, 9)))]
    cs_fy = compute_period_decomp(df_fy, ["PER"])
    cs_fy["n_mo"] = np.where(cs_fy["PER"] == 2025, 12.0, 9.0)
    cs_fy["log_pet_c_mo"] = np.log(cs_fy["pet_c"] / cs_fy["n_mo"])
    cs_fy["log_pet_asd_mo"] = np.log(cs_fy["pet_asd"] / cs_fy["n_mo"])
    p25_fy, p26_fy = cs_fy[cs_fy["PER"] == 2025].set_index("cell_id"), cs_fy[cs_fy["PER"] == 2026].set_index("cell_id")
    d_fy = meta.copy().set_index("cell_id")
    d_fy["dlog_pet_c"] = p26_fy["log_pet_c_mo"] - p25_fy["log_pet_c_mo"]
    d_fy["dlog_pet_asd"] = p26_fy["log_pet_asd_mo"] - p25_fy["log_pet_asd_mo"]
    d_fy["dlog_s_educ"] = p26_fy["log_s_educ"] - p25_fy["log_s_educ"]
    d_fy = d_fy.reset_index()

    for cs_label, cs_df in [("CS_JanSep2025_vs_JanSep2026", d_js), ("CS_Full2025_vs_JanSep2026", d_fy)]:
        for ctrl_label, x_cols in [("Bite_only", ["bite_2025_emp"]), ("With_LeyExp2025", ["bite_2025_emp", "ley_exp_2025"])]:
            r_tot = fit_wls_hc1(cs_df, "dlog_pet_c", x_cols, "pet_2025_mo")
            r_dem = fit_wls_hc1(cs_df, "dlog_pet_asd", x_cols, "pet_2025_mo")
            r_edu = fit_wls_hc1(cs_df, "dlog_s_educ", x_cols, "pet_2025_mo")
            b_tot, b_dem, b_edu = float(r_tot["params"]["bite_2025_emp"]), float(r_dem["params"]["bite_2025_emp"]), float(r_edu["params"]["bite_2025_emp"])
            assert abs(b_tot - (b_dem + b_edu)) < 1e-10
            rows.append({
                "section": "regression", "sample": cs_label, "specification": ctrl_label,
                "n_obs": r_tot["nobs"], "n_cells": len(cs_df),
                "beta_total": b_tot, "se_total": float(r_tot["bse"]["bite_2025_emp"]), "p_total": float(r_tot["pvalues"]["bite_2025_emp"]),
                "beta_demo_asd": b_dem, "se_demo_asd": float(r_dem["bse"]["bite_2025_emp"]), "p_demo_asd": float(r_dem["pvalues"]["bite_2025_emp"]),
                "beta_educ_share": b_edu, "se_educ_share": float(r_edu["bse"]["bite_2025_emp"]), "p_educ_share": float(r_edu["pvalues"]["bite_2025_emp"]),
                "share_demo_pct": b_dem / b_tot * 100.0, "share_educ_pct": b_edu / b_tot * 100.0,
                "additivity_diff": abs(b_tot - (b_dem + b_edu)),
                "dim_type": "", "dim_value": "",
                "mean_dlog_pet_c": float(np.average(cs_df["dlog_pet_c"], weights=cs_df["pet_2025_mo"])),
                "mean_dlog_pet_asd": float(np.average(cs_df["dlog_pet_asd"], weights=cs_df["pet_2025_mo"])),
                "mean_dlog_s_educ": float(np.average(cs_df["dlog_s_educ"], weights=cs_df["pet_2025_mo"])),
                "mean_bite_2025": float(np.average(cs_df["bite_2025_emp"], weights=cs_df["pet_2025_mo"])),
            })

    q_panel_full = compute_period_decomp(df, ["QTR"])
    q_panel_full["PER"] = q_panel_full["QTR"].str.slice(0, 4).astype(int)
    q_panel_full = q_panel_full.merge(meta[["cell_id", "pet_2025_mo", "bite_2025_emp", "ley_exp_2025"]], on="cell_id", how="left")

    for win_label, min_yr in [("TWFE_2024Q1_2026Q3", 2024), ("TWFE_2022Q1_2026Q3", 2022)]:
        pw = q_panel_full[q_panel_full["PER"] >= min_yr].copy()
        qtrs_sorted = sorted(pw["QTR"].unique())
        pw["t_qtr"] = pw["QTR"].map({q: float(i) for i, q in enumerate(qtrs_sorted)})
        pw["post_2026"] = (pw["PER"] == 2026).astype(np.float64)
        pw["tr_bite"] = pw["bite_2025_emp"] * pw["post_2026"]
        pw["tr_ley"] = pw["ley_exp_2025"] * pw["post_2026"]

        for add_trends, tr_lbl in [(False, "No_cell_trends"), (True, "With_cell_trends")]:
            for use_ley, ley_lbl in [(True, "With_LeyExp2025"), (False, "No_LeyExp2025")]:
                x_cols = ["tr_bite", "tr_ley"] if use_ley else ["tr_bite"]
                r_tot = fit_twfe_fwl(pw, "log_pet_c", x_cols, t_col="t_qtr", include_trends=add_trends)
                r_dem = fit_twfe_fwl(pw, "log_pet_asd", x_cols, t_col="t_qtr", include_trends=add_trends)
                r_edu = fit_twfe_fwl(pw, "log_s_educ", x_cols, t_col="t_qtr", include_trends=add_trends)

                b_tot, b_dem, b_edu = float(r_tot.params["tr_bite"]), float(r_dem.params["tr_bite"]), float(r_edu.params["tr_bite"])
                diff_add = abs(b_tot - (b_dem + b_edu))
                assert diff_add < 1e-10
                s_dem, s_edu = b_dem / b_tot * 100.0, b_edu / b_tot * 100.0
                assert abs((s_dem + s_edu) - 100.0) < 1e-9

                rows.append({
                    "section": "regression", "sample": win_label, "specification": f"{ley_lbl}__{tr_lbl}",
                    "n_obs": r_tot.nobs, "n_cells": r_tot.n_cells,
                    "beta_total": b_tot, "se_total": float(r_tot.bse["tr_bite"]), "p_total": float(r_tot.pvalues["tr_bite"]),
                    "beta_demo_asd": b_dem, "se_demo_asd": float(r_dem.bse["tr_bite"]), "p_demo_asd": float(r_dem.pvalues["tr_bite"]),
                    "beta_educ_share": b_edu, "se_educ_share": float(r_edu.bse["tr_bite"]), "p_educ_share": float(r_edu.pvalues["tr_bite"]),
                    "share_demo_pct": s_dem, "share_educ_pct": s_edu, "additivity_diff": diff_add,
                    "dim_type": "", "dim_value": "",
                    "mean_dlog_pet_c": np.nan, "mean_dlog_pet_asd": np.nan, "mean_dlog_s_educ": np.nan, "mean_bite_2025": np.nan,
                })

    for dim_col in ["edu", "age", "sex", "dom"]:
        for val, gdf in d_js.groupby(dim_col):
            w = gdf["pet_2025_mo"].to_numpy()
            rows.append({
                "section": "dimension_summary_JanSep25_26", "sample": "CS_JanSep2025_vs_JanSep2026",
                "specification": "Weighted_mean_by_dim", "n_obs": len(gdf), "n_cells": len(gdf),
                "beta_total": np.nan, "se_total": np.nan, "p_total": np.nan,
                "beta_demo_asd": np.nan, "se_demo_asd": np.nan, "p_demo_asd": np.nan,
                "beta_educ_share": np.nan, "se_educ_share": np.nan, "p_educ_share": np.nan,
                "share_demo_pct": np.nan, "share_educ_pct": np.nan, "additivity_diff": np.nan,
                "dim_type": dim_col, "dim_value": str(val),
                "mean_dlog_pet_c": float(np.average(gdf["dlog_pet_c"], weights=w)),
                "mean_dlog_pet_asd": float(np.average(gdf["dlog_pet_asd"], weights=w)),
                "mean_dlog_s_educ": float(np.average(gdf["dlog_s_educ"], weights=w)),
                "mean_bite_2025": float(np.average(gdf["bite_2025_emp"], weights=w)),
            })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_TABLES / "07_test2b_decomposition.csv", index=False)
    return out_df


# =============================================================================
# 7. Test 2c: Monthly FEX_C18 series 2022-01..2026-09 & January jumps
# =============================================================================

def _analyze_fex_series(s_df: pd.DataFrame, group_name: str, series_type: str, group_meta: dict) -> dict:
    s = s_df.sort_values("YEAR_MONTH").reset_index(drop=True)
    assert len(s) == 57
    s["t_m"] = np.arange(len(s), dtype=np.float64)
    s["log_fex"] = np.log(s["fex_sum"].to_numpy(dtype=np.float64))
    s["mom_pct"] = s["fex_sum"].pct_change() * 100.0
    s["PER"] = s["YEAR_MONTH"].str.slice(0, 4).astype(int)
    s["MES"] = s["YEAR_MONTH"].str.slice(5, 7).astype(int)

    t_jan26 = float(s.index[s["YEAR_MONTH"] == "2026-01"][0])
    s["post_jan26"] = (s["t_m"] >= t_jan26).astype(np.float64)
    s["slope_post_jan26"] = np.where(s["t_m"] >= t_jan26, s["t_m"] - t_jan26, 0.0)

    row: dict[str, Any] = {
        "record_type": "series_jump_test", "series_type": series_type, "series_name": group_name,
        "age": group_meta.get("age", "ALL"), "sex": group_meta.get("sex", "ALL"), "dom": group_meta.get("dom", "ALL"),
        "bite_2025_emp": group_meta.get("bite_2025_emp", np.nan), "pet_2025_mo": group_meta.get("pet_2025_mo", np.nan),
        "fex_2022_01_m": float(s.loc[0, "fex_sum"] / 1e6),
        "fex_2025_12_m": float(s.loc[s["YEAR_MONTH"] == "2025-12", "fex_sum"].iloc[0] / 1e6),
        "fex_2026_01_m": float(s.loc[s["YEAR_MONTH"] == "2026-01", "fex_sum"].iloc[0] / 1e6),
        "fex_2026_09_m": float(s.loc[s["YEAR_MONTH"] == "2026-09", "fex_sum"].iloc[0] / 1e6),
    }

    js25 = float(s.loc[(s["PER"] == 2025) & (s["MES"] <= 9), "fex_sum"].sum())
    js26 = float(s.loc[(s["PER"] == 2026) & (s["MES"] <= 9), "fex_sum"].sum())
    row["dlog_jansep_25_26"] = float(np.log(js26) - np.log(js25))

    for jan_ym in ["2023-01", "2024-01", "2025-01", "2026-01"]:
        yr = jan_ym[:4]
        idx = int(s.index[s["YEAR_MONTH"] == jan_ym][0])
        g_jan = float(s.loc[idx, "mom_pct"])
        prev_slice = s.loc[max(1, idx - 12):idx - 1, "mom_pct"].dropna()
        mean_prev, sd_prev = float(prev_slice.mean()), float(prev_slice.std(ddof=1))
        excess = g_jan - mean_prev
        prev_nonjan = s.loc[max(1, idx - 11):idx - 1, "mom_pct"].dropna()
        mean_nj, sd_nj = float(prev_nonjan.mean()), float(prev_nonjan.std(ddof=1))
        row[f"g_jan_{yr}_pct"] = g_jan
        row[f"mean_prev12_{yr}_pct"] = mean_prev
        row[f"sd_prev12_{yr}_pct"] = sd_prev
        row[f"excess_jump_{yr}_pp"] = excess
        row[f"z_score_{yr}"] = excess / sd_prev if sd_prev > 0 else np.nan
        row[f"excess_nonjan_{yr}_pp"] = g_jan - mean_nj
        row[f"z_nonjan_{yr}"] = (g_jan - mean_nj) / sd_nj if sd_nj > 0 else np.nan

    m_step = fit_wls_hc1(s, "log_fex", ["t_m", "post_jan26"])
    m_step_slope = fit_wls_hc1(s, "log_fex", ["t_m", "post_jan26", "slope_post_jan26"])
    mes_dummies = pd.get_dummies(s["MES"], prefix="m", drop_first=True, dtype=np.float64)
    m_seas = fit_wls_hc1(pd.concat([s, mes_dummies], axis=1), "log_fex", ["t_m", "post_jan26", "slope_post_jan26"] + list(mes_dummies.columns))

    row["m1_trend_monthly_pct"] = float(m_step["params"]["t_m"]) * 100.0
    row["m1_step_jan26_log"] = float(m_step["params"]["post_jan26"])
    row["m1_step_jan26_se"] = float(m_step["bse"]["post_jan26"])
    row["m1_step_jan26_p"] = float(m_step["pvalues"]["post_jan26"])
    row["m2_step_jan26_log"] = float(m_step_slope["params"]["post_jan26"])
    row["m2_step_jan26_p"] = float(m_step_slope["pvalues"]["post_jan26"])
    row["m2_slope_brk_jan26_log"] = float(m_step_slope["params"]["slope_post_jan26"])
    row["m2_slope_brk_jan26_p"] = float(m_step_slope["pvalues"]["slope_post_jan26"])
    row["m3_seas_step_jan26_log"] = float(m_seas["params"]["post_jan26"])
    row["m3_seas_step_jan26_se"] = float(m_seas["bse"]["post_jan26"])
    row["m3_seas_step_jan26_p"] = float(m_seas["pvalues"]["post_jan26"])
    row["m3_seas_slope_brk_log"] = float(m_seas["params"]["slope_post_jan26"])
    row["m3_seas_slope_brk_p"] = float(m_seas["pvalues"]["slope_post_jan26"])
    return row


def run_test_2c() -> pd.DataFrame:
    cols_2223 = ["YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "FEX_C18", "P3271", "P6040"]
    cols_2426 = cols_2223 + ["OCI", "INGLABO"]
    p2223 = pd.read_parquet(PANEL_2223_PATH, columns=cols_2223)
    p2426 = pd.read_parquet(PANEL_2426_PATH, columns=cols_2426)

    pt_all = pd.concat([
        p2223.groupby("YEAR_MONTH", as_index=False).agg(fex_sum=("FEX_C18", "sum")),
        p2426.groupby("YEAR_MONTH", as_index=False).agg(fex_sum=("FEX_C18", "sum")),
    ], ignore_index=True).sort_values("YEAR_MONTH")

    pet_all = pd.concat([
        p2223.loc[p2223["P6040"] >= 18, cols_2223],
        p2426.loc[p2426["P6040"] >= 18, cols_2223],
    ], ignore_index=True)
    pet_all["age4"] = map_age4(pet_all["P6040"])
    pet_all["sex2"] = map_sex2(pet_all["P3271"])
    pet_all["dom3"] = map_domain3(pet_all["AREA"], pet_all["CLASE"])
    pet_all["w_pet"] = pet_all["FEX_C18"].astype(np.float64)

    p25 = p2426[(p2426["PER"] == 2025) & (p2426["P6040"] >= 18)].copy()
    p25["age4"], p25["sex2"], p25["dom3"] = map_age4(p25["P6040"]), map_sex2(p25["P3271"]), map_domain3(p25["AREA"], p25["CLASE"])
    w25, ing25 = p25["FEX_C18"].to_numpy(dtype=np.float64), p25["INGLABO"].to_numpy(dtype=np.float64)
    m_pos25 = (p25["OCI"] == 1).to_numpy() & np.isfinite(ing25) & (ing25 > 0)
    in_bite25 = (ing25 >= 0.95 * SMMLV_2025) & (ing25 < SMMLV_2026)
    p25["w_pet"] = w25
    p25["w_oci_ing"] = np.where(m_pos25, w25, 0.0)
    p25["w_bite25"] = np.where(m_pos25 & in_bite25, w25, 0.0)

    def get_meta(df_m: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
        if not keys:
            return pd.DataFrame([{"pet_2025_mo": float(df_m["w_pet"].sum() / 12.0), "bite_2025_emp": float(df_m["w_bite25"].sum() / df_m["w_oci_ing"].sum())}])
        ag = df_m.groupby(keys, as_index=False).agg(w_pet=("w_pet", "sum"), w_oci_ing=("w_oci_ing", "sum"), w_bite25=("w_bite25", "sum"))
        ag["pet_2025_mo"] = ag["w_pet"] / 12.0
        ag["bite_2025_emp"] = ag["w_bite25"] / ag["w_oci_ing"]
        return ag

    meta_total = get_meta(p25, []).iloc[0].to_dict()
    meta_age = get_meta(p25, ["age4"]).set_index("age4").to_dict("index")
    meta_dom = get_meta(p25, ["dom3"]).set_index("dom3").to_dict("index")
    meta_sex = get_meta(p25, ["sex2"]).set_index("sex2").to_dict("index")
    meta_str = get_meta(p25, ["age4", "sex2", "dom3"]).set_index(["age4", "sex2", "dom3"]).to_dict("index")

    rows = [_analyze_fex_series(pt_all, "PT_Total_Poblacion", "total_pop", {})]
    pet_tot_m = pet_all.groupby("YEAR_MONTH", as_index=False).agg(fex_sum=("w_pet", "sum"))
    rows.append(_analyze_fex_series(pet_tot_m, "PET_18plus_Total", "pet_total", meta_total))

    age_m = pet_all.groupby(["age4", "YEAR_MONTH"], as_index=False).agg(fex_sum=("w_pet", "sum"))
    for a_val in ["18-28", "29-44", "45-59", "60+"]:
        rows.append(_analyze_fex_series(age_m[age_m["age4"] == a_val][["YEAR_MONTH", "fex_sum"]], f"PET_age_{a_val}", "age4", {"age": a_val, **meta_age[a_val]}))

    dom_m = pet_all.groupby(["dom3", "YEAR_MONTH"], as_index=False).agg(fex_sum=("w_pet", "sum"))
    for d_val in ["23_ciudades", "resto_urbano", "rural"]:
        rows.append(_analyze_fex_series(dom_m[dom_m["dom3"] == d_val][["YEAR_MONTH", "fex_sum"]], f"PET_dom_{d_val}", "dom3", {"dom": d_val, **meta_dom[d_val]}))

    sex_m = pet_all.groupby(["sex2", "YEAR_MONTH"], as_index=False).agg(fex_sum=("w_pet", "sum"))
    for s_val in ["H", "M"]:
        rows.append(_analyze_fex_series(sex_m[sex_m["sex2"] == s_val][["YEAR_MONTH", "fex_sum"]], f"PET_sex_{s_val}", "sex2", {"sex": s_val, **meta_sex[s_val]}))

    str_m = pet_all.groupby(["age4", "sex2", "dom3", "YEAR_MONTH"], as_index=False).agg(fex_sum=("w_pet", "sum"))
    for (a_val, s_val, d_val), sub_st in str_m.groupby(["age4", "sex2", "dom3"]):
        rows.append(_analyze_fex_series(sub_st[["YEAR_MONTH", "fex_sum"]], f"{a_val}|{s_val}|{d_val}", "stratum_24", {"age": a_val, "sex": s_val, "dom": d_val, **meta_str[(a_val, s_val, d_val)]}))

    res_df = pd.DataFrame(rows)
    st24 = res_df[res_df["series_type"] == "stratum_24"].copy()
    assert len(st24) == 24

    corr_rows = []
    for y_var, y_lbl in [
        ("excess_jump_2026_pp", "Jan-2026 excess MoM jump (pp)"),
        ("g_jan_2026_pct", "Jan-2026 raw MoM % change"),
        ("m1_step_jan26_log", "Jan-2026 log step break (Model 1: linear trend + step)"),
        ("m3_seas_step_jan26_log", "Jan-2026 log step break (Model 3: seasonal FEs + trend + step)"),
        ("dlog_jansep_25_26", "Jan-Sep 2025 to Jan-Sep 2026 Delta log(FEX_sum)"),
    ]:
        r_p, p_p = stats.pearsonr(st24["bite_2025_emp"], st24[y_var])
        r_s, p_s = stats.spearmanr(st24["bite_2025_emp"], st24[y_var])
        w, x, y = st24["pet_2025_mo"].to_numpy(), st24["bite_2025_emp"].to_numpy(), st24[y_var].to_numpy()
        xm, ym = np.average(x, weights=w), np.average(y, weights=w)
        r_w = float(np.sum(w * (x - xm) * (y - ym)) / np.sqrt(np.sum(w * (x - xm) ** 2) * np.sum(w * (y - ym) ** 2)))
        wls = fit_wls_hc1(st24, y_var, ["bite_2025_emp"], "pet_2025_mo")
        ols = fit_wls_hc1(st24, y_var, ["bite_2025_emp"], None)
        corr_rows.append({
            "record_type": "cross_stratum_24_bite_test", "series_type": "24_strata_corr", "series_name": y_var,
            "age": y_lbl, "sex": "", "dom": "",
            "pearson_r_unw": float(r_p), "pearson_p_unw": float(p_p),
            "spearman_rho": float(r_s), "spearman_p": float(p_s), "pearson_r_w_pet25": r_w,
            "wls_slope_bite": float(wls["params"]["bite_2025_emp"]), "wls_se_hc1": float(wls["bse"]["bite_2025_emp"]), "wls_p_hc1": float(wls["pvalues"]["bite_2025_emp"]),
            "ols_slope_bite": float(ols["params"]["bite_2025_emp"]), "ols_se_hc1": float(ols["bse"]["bite_2025_emp"]), "ols_p_hc1": float(ols["pvalues"]["bite_2025_emp"]),
        })

    out_2c = pd.concat([res_df, pd.DataFrame(corr_rows)], ignore_index=True)
    out_2c.to_csv(OUT_TABLES / "07_test2c_fex_jumps.csv", index=False)
    _plot_test2c(pet_tot_m, age_m, res_df)
    return out_2c


def _plot_test2c(pet_tot_m: pd.DataFrame, age_m: pd.DataFrame, res_df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(11.2, 7.6), sharex=True)
    plt.subplots_adjust(left=0.075, right=0.96, top=0.83, bottom=0.11, hspace=0.28)
    jan_dates = pd.to_datetime(["2023-01-01", "2024-01-01", "2025-01-01", "2026-01-01"])

    axA = axes[0]
    style_editorial_ax(axA, zero_line=False)
    tot_s = pet_tot_m.sort_values("YEAR_MONTH").copy()
    tot_s["dt"] = pd.to_datetime(tot_s["YEAR_MONTH"] + "-01")
    tot_s["idx"] = 100.0 * tot_s["fex_sum"] / tot_s["fex_sum"].iloc[0]

    for a_val, a_lbl, col, lw in [("60+", "60+ años", PALETTE["RED"], 2.3), ("45-59", "45–59 años", PALETTE["AMBER"], 1.8), ("29-44", "29–44 años", PALETTE["TEAL"], 1.8), ("18-28", "18–28 años", PALETTE["PALE"], 2.1)]:
        sa = age_m[age_m["age4"] == a_val].sort_values("YEAR_MONTH").copy()
        sa["dt"] = pd.to_datetime(sa["YEAR_MONTH"] + "-01")
        sa["idx"] = 100.0 * sa["fex_sum"] / sa["fex_sum"].iloc[0]
        axA.plot(sa["dt"], sa["idx"], color=col, linewidth=lw, label=f"{a_lbl} ({sa['idx'].iloc[-1]:.1f})", zorder=4)
    axA.plot(tot_s["dt"], tot_s["idx"], color=PALETTE["NAVY"], linewidth=2.4, linestyle="--", label=f"Total PET 18+ ({tot_s['idx'].iloc[-1]:.1f})", zorder=5)
    for jd in jan_dates:
        axA.axvline(jd, color=PALETTE["MUTED"], linestyle=":", linewidth=1.0, zorder=2)
    axA.set_title("A. Trayectoria mensual de FEX_C18 en PET 18+ por grupo de edad (Índice 2022-01 = 100)", fontsize=10.5, fontweight="bold", loc="left", pad=8)
    axA.set_ylabel("Índice (2022-01 = 100)", fontsize=9, color=PALETTE["SUB"])
    axA.legend(loc="upper left", frameon=False, fontsize=8.3, ncol=3)

    axB = axes[1]
    style_editorial_ax(axB, zero_line=True)
    tot_s["mom_pct"] = tot_s["fex_sum"].pct_change() * 100.0
    axB.plot(tot_s["dt"], tot_s["mom_pct"], color=PALETTE["NAVY"], linewidth=2.0, label="Total PET 18+", zorder=4)
    for a_val, a_lbl, col in [("18-28", "18–28 años", PALETTE["PALE"]), ("60+", "60+ años", PALETTE["RED"])]:
        sa = age_m[age_m["age4"] == a_val].sort_values("YEAR_MONTH").copy()
        sa["dt"] = pd.to_datetime(sa["YEAR_MONTH"] + "-01")
        sa["mom_pct"] = sa["fex_sum"].pct_change() * 100.0
        axB.plot(sa["dt"], sa["mom_pct"], color=col, linewidth=1.35, alpha=0.88, label=a_lbl, zorder=3)
    for jd in jan_dates:
        axB.axvline(jd, color=PALETTE["MUTED"], linestyle=":", linewidth=1.0, zorder=2)
        val_jan = float(tot_s.loc[tot_s["dt"] == jd, "mom_pct"].iloc[0])
        axB.scatter([jd], [val_jan], color=PALETTE["NAVY"], s=34, zorder=6)
        axB.annotate(f"{jd.strftime('%Y-%m')}\n{val_jan:+.2f}%", xy=(jd, val_jan), xytext=(6, 9 if val_jan >= 0 else -18),
                     textcoords="offset points", fontsize=7.8, fontweight="bold" if jd.year == 2026 else "normal",
                     bbox=dict(boxstyle="round,pad=0.15", facecolor=PALETTE["CREAM"], edgecolor="none", alpha=0.82), zorder=7)
    axB.set_ylim(-5.4, 6.4)
    axB.set_title("B. Variación mensual (MoM %) de FEX_C18 en PET 18+ y saltos de enero (2023–2026)", fontsize=10.5, fontweight="bold", loc="left", pad=8)
    axB.set_ylabel("Cambio mensual (%)", fontsize=9, color=PALETTE["SUB"])
    axB.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    axB.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    axB.legend(loc="upper right", frameon=False, fontsize=8.3, ncol=3)

    st24 = res_df[res_df["series_type"] == "stratum_24"]
    r_ex = float(stats.pearsonr(st24["bite_2025_emp"], st24["excess_jump_2026_pp"])[0])
    r_dl = float(stats.pearsonr(st24["bite_2025_emp"], st24["dlog_jansep_25_26"])[0])
    axB.text(0.015, 0.04, f"24 estratos (edad×sexo×dominio) vs. Bite_2025: r(salto ene-2026) = {r_ex:+.3f} | r(Delta log FEX 25→26) = {r_dl:+.3f}",
             transform=axB.transAxes, fontsize=8.0, bbox=dict(boxstyle="round,pad=0.32", facecolor=PALETTE["CREAM"], edgecolor=PALETTE["GRID"], alpha=0.95), zorder=8)

    fig.text(0.075, 0.955, "TEST 2C · FACTORES DE EXPANSIÓN MENSUALES (FEX_C18, 2022-01 A 2026-09)", fontsize=8.5, fontweight="bold", color=PALETTE["NAVY"])
    fig.text(0.075, 0.915, "Crecimiento demográfico continuo de 60+ vs. ausencia de quiebre discreto en enero de 2026", fontsize=13.5, fontweight="bold")
    fig.text(0.075, 0.880, "Suma mensual de FEX_C18 en PET 18+ (57 meses, marco CNPV 2018) y variaciones intermensuales alrededor de los cambios de año.", fontsize=9.2, color=PALETTE["SUB"])
    fig.text(0.075, 0.025, "Fuente: GEIH DANE (2022-01 a 2026-09). Líneas punteadas verticales marcan enero de cada año (2023-01 a 2026-01).", fontsize=7.8, color=PALETTE["MUTED"])
    fig.savefig(OUT_CHARTS / "07_test2c_fex_series.png", dpi=200)
    plt.close(fig)


# =============================================================================
# 8. Main Entry Point
# =============================================================================

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", choices=["build2223", "all"], default="all")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()

    print("=" * 90)
    print("STEP 7: DEMOGRAPHIC TRANSITION VS. SURVEY ARTIFACT TESTS (2022-01 TO 2026-09)")
    print("=" * 90)

    p2223 = build_2022_2023_panel(force=args.rebuild)
    validate_2022_2023_against_dane(p2223)

    df18, cells_06 = load_unified_panel_2022_2026(min_age=18)
    print(f"Unified 2022-01..2026-09 PET 18+ loaded: {len(df18):,} obs | {df18['YEAR_MONTH'].nunique()} months | {df18['cell_id'].nunique()} cells.")
    if args.step == "build2223":
        return

    # Test 1
    print("\n--- TEST 1: TREND VS. BREAK (2022Q1-2026Q3) ---")
    panel = build_cell_quarter_panel(df18, cells_06)
    verify_fwl_vs_statsmodels(panel)
    twfe_df = run_test1_twfe(panel)
    es_df, jump_df = run_test1_event_study(panel)
    generate_test1_chart(es_df, twfe_df, jump_df)

    # Descriptive & -75.4k Decomposition
    print("\n--- DESCRIPTIVE RATES & -75.4k DECOMPOSITION ---")
    df15, _ = load_unified_panel_2022_2026(min_age=15)
    run_descriptive_rates_and_decomp(df15)

    # Test 2a, 2b, 2c
    print("\n--- TEST 2A, 2B, 2C ---")
    run_test_2a(df18)
    run_test_2b(df18, cells_06)
    run_test_2c()

    print("\nStep 7 complete: all CSV tables (07_*.csv) and charts (07_*.png) verified and saved.")


if __name__ == "__main__":
    main()
