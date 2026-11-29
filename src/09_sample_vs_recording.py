"""
Step 9: Sample vs. Recording Audit of the 2026 GEIH Educational Jump (2022-01 to 2026-09).

Consolidates:
  - Parte 1: Long-run seasonality (2022-01 to 2026-09, 57 months, ages 35-60).
  - Parte 2a: Socioeconomic indicators independent of education (Vivienda/Hogar + P6100).
  - Parte 2b: Occupation shares in CIUO-08 major groups 1-3 (OFICIO_C8).
  - Parte 2c: Attained level (P3042) vs. diploma obtained (P3043) and semesters (P3042S1).
  - Parte 2d: Real labor income (Dec 2025 COP) by education level and relative ratios.
  - Parte 2e: Consolidated A (Recording) vs. B (Sample) verdict matrix.
  - Parte 3: Robustness reweighting (DFL-Edu 3 dom., DFL-Edu 25 dom., Raking Edu+Estrato)
             for the 6 core brief results and 200 demographic cells without education.

Strict isolation: does NOT modify src/01-08, parquets, any 00_*-08_* table/chart,
outputs/charts/editorial/, or any HTML/PDF files.
"""

from __future__ import annotations

import pathlib
import warnings
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")

ROOT = pathlib.Path(r"C:\dev\geih")
DEMO_2223_PATH = ROOT / "outputs" / "processed" / "geih_panel_2022_2023_demo.parquet"
PANEL_2426_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
INTERIM_GEIH_DIR = ROOT / "data" / "interim" / "GEIH"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"
OUT_TABLES.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

CITIES_23 = {5, 8, 11, 13, 15, 17, 18, 19, 20, 23, 27, 41, 44, 47, 50, 52, 54, 63, 66, 68, 70, 73, 76}

# Editorial palette
CREAM = "#F4F1EA"
NAVY = "#1E5A96"
PALE = "#5E9BD6"
SLATE = "#6E7B8B"
TEXT = "#1B2733"
SUB = "#55606B"
MUTED = "#8A9099"
GRID = "#E0DACE"
SHADE = "#E6E1D6"
RED = "#C0392B"
TEAL = "#16A085"
AMBER = "#D35400"
MINUS = "\u2212"


def pick_font() -> str:
    available = {f.name for f in fm.fontManager.ttflist}
    for candidate in ("Inter", "Roboto", "Liberation Sans", "DejaVu Sans"):
        if candidate in available:
            return candidate
    return "DejaVu Sans"


FONT = pick_font()
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "font.family": FONT,
    "font.size": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.facecolor": CREAM,
    "figure.facecolor": CREAM,
    "savefig.facecolor": CREAM,
    "text.color": TEXT,
    "axes.edgecolor": GRID,
    "text.parse_math": False,
})


def fmt_es(val: float, decimals: int = 2, sign: bool = False, suffix: str = "") -> str:
    if pd.isna(val):
        return "NA"
    if abs(val) < 10 ** (-(decimals + 2)):
        val = 0.0
    s = f"{abs(val):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if val < 0:
        prefix = MINUS
    elif sign and val > 0:
        prefix = "+"
    else:
        prefix = ""
    return f"{prefix}{s}{suffix}"


def clean_ax(ax: plt.Axes, zero_line: bool = False, y_grid: bool = True) -> None:
    ax.set_facecolor(CREAM)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="x", colors=SUB, labelsize=8.5, length=0, pad=5)
    ax.tick_params(axis="y", colors=SUB, labelsize=8.5, length=0, pad=5)
    ax.xaxis.grid(False)
    if y_grid:
        ax.yaxis.grid(True, color=GRID, linewidth=0.7, linestyle="-")
        ax.set_axisbelow(True)
    else:
        ax.yaxis.grid(False)
    if zero_line:
        ax.axhline(0.0, color=SLATE, linewidth=0.95, zorder=2)


def detect_encoding_and_delim(csv_path: pathlib.Path) -> tuple[str, str, list[str]]:
    raw = csv_path.read_bytes()[:65536]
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


def read_geih_csv_raw(csv_path: pathlib.Path, usecols: list[str] | None = None) -> pd.DataFrame:
    enc_guess, delim, header_cols = detect_encoding_and_delim(csv_path)
    if usecols is not None:
        avail = set(header_cols)
        req = {c for c in usecols if c in avail}
        use_arg = lambda col: col.strip().strip('"').strip("\ufeff") in req
    else:
        use_arg = None

    for enc_try in (enc_guess, "cp1252", "latin-1"):
        try:
            df = pd.read_csv(csv_path, sep=delim, encoding=enc_try, usecols=use_arg, low_memory=False)
            df.columns = [c.strip().strip('"').strip("\ufeff") for c in df.columns]
            return df
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Failed to decode {csv_path}")


def find_vivienda_csv(month_dir: pathlib.Path) -> pathlib.Path:
    matches = []
    for p in sorted(month_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() == ".csv":
            low = p.name.replace("\xa0", " ").lower()
            if "vivienda" in low:
                matches.append(p)
    if len(matches) != 1:
        raise RuntimeError(f"Expected 1 vivienda CSV in {month_dir}, found {matches}")
    return matches[0]


# =============================================================================
# PARTE 1: ESTACIONALIDAD 2022-01 .. 2026-09 (57 meses)
# =============================================================================

def run_parte_1() -> tuple[pd.DataFrame, pd.DataFrame]:
    print("=" * 90)
    print("PARTE 1: ESTACIONALIDAD 2022-01 A 2026-09 (ADULTOS 35-60, <= BACHILLERATO)")
    print("=" * 90)

    cols = ["YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "FEX_C18", "P6040", "P3042"]
    df2223 = pd.read_parquet(DEMO_2223_PATH, columns=cols)
    df2223["source"] = "demo_2022_2023"
    df2426 = pd.read_parquet(PANEL_2426_PATH, columns=cols)
    df2426["source"] = "panel_2024_2026"

    df = pd.concat([df2223, df2426], ignore_index=True)
    df = df[(df["P6040"] >= 35) & (df["P6040"] <= 60)].copy()
    df["hs"] = df["P3042"].isin([1, 2, 3, 4, 5, 6]).astype(np.float64)
    df["is_c23"] = (df["CLASE"] == 1) & (df["AREA"].isin(CITIES_23))

    months = sorted(df["YEAR_MONTH"].unique())
    assert len(months) == 57, f"Expected 57 months, got {len(months)}"
    assert months[0] == "2022-01" and months[-1] == "2026-09"

    rows = []
    for t_idx, ym in enumerate(months):
        sub = df[df["YEAR_MONTH"] == ym]
        sub_c23 = sub[sub["is_c23"]]
        w_nac = sub["FEX_C18"].to_numpy(dtype=np.float64)
        hs_nac = sub["hs"].to_numpy(dtype=np.float64)
        w_c23 = sub_c23["FEX_C18"].to_numpy(dtype=np.float64)
        hs_c23 = sub_c23["hs"].to_numpy(dtype=np.float64)

        rows.append({
            "YEAR_MONTH": ym,
            "PER": int(ym[:4]),
            "MES": int(ym[5:7]),
            "t": t_idx,
            "source": str(sub["source"].iloc[0]),
            "nac_n": int(len(sub)),
            "nac_fex_sum": float(w_nac.sum()),
            "nac_hs_w_pct": 100.0 * float((w_nac * hs_nac).sum()) / float(w_nac.sum()),
            "nac_hs_unw_pct": 100.0 * float(hs_nac.mean()),
            "c23_n": int(len(sub_c23)),
            "c23_fex_sum": float(w_c23.sum()),
            "c23_hs_w_pct": 100.0 * float((w_c23 * hs_c23).sum()) / float(w_c23.sum()),
            "c23_hs_unw_pct": 100.0 * float(hs_c23.mean()),
        })

    m_df = pd.DataFrame(rows).sort_values("t").reset_index(drop=True)
    series_cols = [
        ("nac_w", "Total Nacional", "weighted", "nac_hs_w_pct"),
        ("nac_unw", "Total Nacional", "unweighted", "nac_hs_unw_pct"),
        ("c23_w", "23 Ciudades", "weighted", "c23_hs_w_pct"),
        ("c23_unw", "23 Ciudades", "unweighted", "c23_hs_unw_pct"),
    ]
    for code, _, _, col in series_cols:
        m_df[f"{code}_delta_m_pp"] = m_df[col].diff(1)
        m_df[f"{code}_yoy_pp"] = m_df[col].diff(12)

    m_df.to_csv(OUT_TABLES / "09_p1_seasonality_2022_2026.csv", index=False, float_format="%.6f")

    summary_rows: list[dict[str, Any]] = []

    # Annual summary + 2022-2025 range check
    for code, geo, weight, col in series_cols:
        pre = m_df[m_df["PER"] <= 2025]
        pre_min = float(pre[col].min())
        pre_max = float(pre[col].max())
        s2026 = m_df[m_df["PER"] == 2026]
        any_inside = bool(((s2026[col] >= pre_min) & (s2026[col] <= pre_max)).any())
        gap_max26_min2225 = float(s2026[col].max() - pre_min)

        for yr in [2022, 2023, 2024, 2025, 2026]:
            sub_y = m_df[m_df["PER"] == yr]
            idx_min = sub_y[col].idxmin()
            idx_max = sub_y[col].idxmax()
            summary_rows.append({
                "section": "annual_summary",
                "series": code,
                "geo": geo,
                "weight": weight,
                "period": str(yr),
                "n_months": int(len(sub_y)),
                "mean_pct": float(sub_y[col].mean()),
                "min_pct": float(sub_y[col].min()),
                "min_month": str(m_df.loc[idx_min, "YEAR_MONTH"]),
                "max_pct": float(sub_y[col].max()),
                "max_month": str(m_df.loc[idx_max, "YEAR_MONTH"]),
                "range_pp": float(sub_y[col].max() - sub_y[col].min()),
                "any_2026_inside_22_25_range": any_inside if yr == 2026 else np.nan,
                "gap_2026_max_minus_22_25_min_pp": gap_max26_min2225 if yr == 2026 else np.nan,
                "dec_pct": np.nan, "jan_pct": np.nan, "jump_pp": np.nan,
                "mean_delta_m_22_25_pp": np.nan, "sd_delta_m_22_25_pp": np.nan,
                "z_score_vs_mean": np.nan, "z_score_zero_mean": np.nan,
            })

        idx_pmin = pre[col].idxmin()
        idx_pmax = pre[col].idxmax()
        summary_rows.append({
            "section": "annual_summary",
            "series": code,
            "geo": geo,
            "weight": weight,
            "period": "2022-2025",
            "n_months": int(len(pre)),
            "mean_pct": float(pre[col].mean()),
            "min_pct": pre_min,
            "min_month": str(m_df.loc[idx_pmin, "YEAR_MONTH"]),
            "max_pct": pre_max,
            "max_month": str(m_df.loc[idx_pmax, "YEAR_MONTH"]),
            "range_pp": pre_max - pre_min,
            "any_2026_inside_22_25_range": any_inside,
            "gap_2026_max_minus_22_25_min_pp": gap_max26_min2225,
            "dec_pct": np.nan, "jan_pct": np.nan, "jump_pp": np.nan,
            "mean_delta_m_22_25_pp": np.nan, "sd_delta_m_22_25_pp": np.nan,
            "z_score_vs_mean": np.nan, "z_score_zero_mean": np.nan,
        })

    # Dec -> Jan jumps & z-scores
    transitions = [
        ("2022-12", "2023-01"),
        ("2023-12", "2024-01"),
        ("2024-12", "2025-01"),
        ("2025-12", "2026-01"),
    ]
    for code, geo, weight, col in series_cols:
        dcol = f"{code}_delta_m_pp"
        pre_deltas = m_df.loc[(m_df["PER"] <= 2025) & m_df[dcol].notna(), dcol]
        assert len(pre_deltas) == 47, f"Expected 47 monthly deltas in 2022-01..2025-12, got {len(pre_deltas)}"
        mean_dm = float(pre_deltas.mean())
        sd_dm = float(pre_deltas.std(ddof=1))

        for dec_ym, jan_ym in transitions:
            dec_val = float(m_df.loc[m_df["YEAR_MONTH"] == dec_ym, col].iloc[0])
            jan_val = float(m_df.loc[m_df["YEAR_MONTH"] == jan_ym, col].iloc[0])
            jump = jan_val - dec_val
            summary_rows.append({
                "section": "dec_jan_jumps",
                "series": code,
                "geo": geo,
                "weight": weight,
                "period": f"{dec_ym}->{jan_ym}",
                "n_months": 47,
                "mean_pct": np.nan, "min_pct": np.nan, "min_month": "",
                "max_pct": np.nan, "max_month": "", "range_pp": np.nan,
                "any_2026_inside_22_25_range": np.nan,
                "gap_2026_max_minus_22_25_min_pp": np.nan,
                "dec_pct": dec_val,
                "jan_pct": jan_val,
                "jump_pp": jump,
                "mean_delta_m_22_25_pp": mean_dm,
                "sd_delta_m_22_25_pp": sd_dm,
                "z_score_vs_mean": (jump - mean_dm) / sd_dm,
                "z_score_zero_mean": jump / sd_dm,
            })

    sum_df = pd.DataFrame(summary_rows)
    sum_df.to_csv(OUT_TABLES / "09_p1_annual_summary_dec_jan.csv", index=False, float_format="%.6f")

    print("\n--- Annual Summary (% <= bachillerato, adults 35-60) ---")
    ann = sum_df[sum_df["section"] == "annual_summary"][[
        "series", "period", "n_months", "mean_pct", "min_pct", "min_month", "max_pct", "max_month",
        "range_pp", "any_2026_inside_22_25_range", "gap_2026_max_minus_22_25_min_pp"
    ]]
    print(ann.to_string(index=False))

    print("\n--- Dec -> Jan Jumps & Z-scores (vs 2022-02..2025-12 Delta_m, N=47) ---")
    dj = sum_df[sum_df["section"] == "dec_jan_jumps"][[
        "series", "period", "dec_pct", "jan_pct", "jump_pp",
        "mean_delta_m_22_25_pp", "sd_delta_m_22_25_pp", "z_score_vs_mean", "z_score_zero_mean"
    ]]
    print(dj.to_string(index=False))

    _plot_parte_1(m_df, sum_df)
    return m_df, sum_df


def _plot_parte_1(m_df: pd.DataFrame, sum_df: pd.DataFrame) -> None:
    dates = pd.to_datetime(m_df["YEAR_MONTH"] + "-01")
    break_dt = pd.to_datetime("2026-01-01")

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(13.6, 5.7), facecolor=CREAM,
        gridspec_kw={"width_ratios": [1.55, 1.0], "wspace": 0.22},
    )
    fig.subplots_adjust(left=0.06, right=0.97, top=0.77, bottom=0.14)

    fig.text(0.06, 0.94, "PARTE 1 · ESTACIONALIDAD DE LARGO PLAZO (2022–2026)", fontsize=8.5, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.06, 0.905, "Adultos de 35–60 años con ≤ bachillerato: fuera del rango 2022–2025 en Nacional y en 8/9 meses en 23 ciudades", fontsize=12.1, fontweight="bold", color=TEXT, ha="left", va="top")
    fig.text(0.06, 0.858, "Porcentaje ponderado (FEX_C18) en 57 meses (ene-2022 a sep-2026) y saltos intermensuales diciembre → enero (pp).", fontsize=9.2, color=SUB, ha="left", va="top")

    # Panel A: 57-month series + 2022-2025 min-max bands
    clean_ax(ax1, zero_line=False, y_grid=True)
    nac_pre_min = float(m_df.loc[m_df["PER"] <= 2025, "nac_hs_w_pct"].min())
    nac_pre_max = float(m_df.loc[m_df["PER"] <= 2025, "nac_hs_w_pct"].max())
    c23_pre_min = float(m_df.loc[m_df["PER"] <= 2025, "c23_hs_w_pct"].min())
    c23_pre_max = float(m_df.loc[m_df["PER"] <= 2025, "c23_hs_w_pct"].max())

    ax1.axhspan(nac_pre_min, nac_pre_max, color=NAVY, alpha=0.09, zorder=1, label="Rango 2022–2025 (Nacional)")
    ax1.axhspan(c23_pre_min, c23_pre_max, color=TEAL, alpha=0.10, zorder=1, label="Rango 2022–2025 (23 ciudades)")
    ax1.axhline(nac_pre_min, color=NAVY, linestyle=":", linewidth=1.0, alpha=0.7, zorder=2)
    ax1.axhline(c23_pre_min, color=TEAL, linestyle=":", linewidth=1.0, alpha=0.7, zorder=2)

    ax1.axvspan(break_dt - pd.Timedelta(days=15), dates.iloc[-1] + pd.Timedelta(days=15), color=SHADE, alpha=0.55, zorder=1)
    ax1.axvline(break_dt - pd.Timedelta(days=15), color=RED, linestyle="--", linewidth=1.3, zorder=2)

    ax1.plot(dates, m_df["nac_hs_w_pct"], color=NAVY, lw=2.0, label="Total Nacional (pond.)", zorder=4)
    ax1.plot(dates, m_df["c23_hs_w_pct"], color=TEAL, lw=2.0, label="23 Ciudades (pond.)", zorder=4)
    ax1.plot(dates, m_df["nac_hs_unw_pct"], color=NAVY, lw=1.0, ls="--", alpha=0.55, label="Total Nacional (sin pond.)", zorder=3)
    ax1.plot(dates, m_df["c23_hs_unw_pct"], color=TEAL, lw=1.0, ls="--", alpha=0.55, label="23 Ciudades (sin pond.)", zorder=3)

    # Highlight 2025-12 and 2026-01
    for col, ccol in [("nac_hs_w_pct", NAVY), ("c23_hs_w_pct", TEAL)]:
        v_dec = float(m_df.loc[m_df["YEAR_MONTH"] == "2025-12", col].iloc[0])
        v_jan = float(m_df.loc[m_df["YEAR_MONTH"] == "2026-01", col].iloc[0])
        ax1.scatter([pd.to_datetime("2025-12-01"), break_dt], [v_dec, v_jan], color=[ccol, RED], s=26, zorder=5)

    nac_max26 = float(m_df.loc[m_df["PER"] == 2026, "nac_hs_w_pct"].max())
    c23_max26 = float(m_df.loc[m_df["PER"] == 2026, "c23_hs_w_pct"].max())
    ax1.annotate(
        f"Nacional: máx. 2026 ({fmt_es(nac_max26, 2)}%) < mín. 22–25 ({fmt_es(nac_pre_min, 2)}%)",
        xy=(pd.to_datetime("2026-06-01"), nac_max26),
        xytext=(pd.to_datetime("2022-03-01"), 66.8),
        fontsize=7.5, color=NAVY, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.25", facecolor=CREAM, edgecolor=GRID, lw=0.7, alpha=0.94),
        arrowprops=dict(arrowstyle="->", color=NAVY, lw=0.9),
        zorder=6,
    )
    ax1.annotate(
        f"23 ciudades: 8/9 meses < mín. 22–25 ({fmt_es(c23_pre_min, 2)}%); ene-26 = {fmt_es(c23_max26, 2)}%",
        xy=(pd.to_datetime("2026-02-01"), float(m_df.loc[m_df["YEAR_MONTH"] == "2026-02", "c23_hs_w_pct"].iloc[0])),
        xytext=(pd.to_datetime("2022-03-01"), 52.3),
        fontsize=7.5, color=TEAL, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.25", facecolor=CREAM, edgecolor=GRID, lw=0.7, alpha=0.94),
        arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.9),
        zorder=6,
    )

    ax1.set_title("A. Serie mensual (2022–2026) y bandas mín–máx 2022–2025", fontsize=10.0, fontweight="bold", loc="left", pad=8, color=TEXT)
    ax1.set_ylabel("% con ≤ bachillerato", fontsize=8.8, color=SUB)
    ax1.set_ylim(51.0, 77.8)
    ax1.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax1.tick_params(axis="x", rotation=30)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax1.legend(loc="upper right", frameon=True, facecolor=CREAM, edgecolor=GRID, fontsize=7.3, ncol=2)

    # Panel B: Dec -> Jan jumps
    clean_ax(ax2, zero_line=True, y_grid=True)
    dj = sum_df[sum_df["section"] == "dec_jan_jumps"].copy()
    trans_order = ["2022-12->2023-01", "2023-12->2024-01", "2024-12->2025-01", "2025-12->2026-01"]
    trans_labels = ["2022→23", "2023→24", "2024→25", "2025→26"]
    x = np.arange(len(trans_order))
    w = 0.34

    nac_jumps = [float(dj.loc[(dj["series"] == "nac_w") & (dj["period"] == tr), "jump_pp"].iloc[0]) for tr in trans_order]
    c23_jumps = [float(dj.loc[(dj["series"] == "c23_w") & (dj["period"] == tr), "jump_pp"].iloc[0]) for tr in trans_order]

    nac_colors = [PALE, PALE, PALE, RED]
    c23_colors = [TEAL, TEAL, TEAL, AMBER]
    bars1 = ax2.bar(x - w / 2, nac_jumps, width=w, color=nac_colors, alpha=0.9, label="Total Nacional (pond.)", zorder=3)
    bars2 = ax2.bar(x + w / 2, c23_jumps, width=w, color=c23_colors, alpha=0.9, label="23 Ciudades (pond.)", zorder=3)

    for b, val in list(zip(bars1, nac_jumps)) + list(zip(bars2, c23_jumps)):
        va = "top" if val < 0 else "bottom"
        dy = -0.10 if val < 0 else 0.08
        ax2.text(b.get_x() + b.get_width() / 2, val + dy, fmt_es(val, 2, sign=True),
                 ha="center", va=va, fontsize=7.8, fontweight="bold" if val < -2.0 else "normal", color=TEXT)

    z_nac = float(dj.loc[(dj["series"] == "nac_w") & (dj["period"] == "2025-12->2026-01"), "z_score_vs_mean"].iloc[0])
    z_c23 = float(dj.loc[(dj["series"] == "c23_w") & (dj["period"] == "2025-12->2026-01"), "z_score_vs_mean"].iloc[0])
    ax2.text(
        0.04, 0.10,
        f"Z-score 2025→26 vs Δm (2022–25):\n• Nacional: z = {fmt_es(z_nac, 2)}\n• 23 Ciudades: z = {fmt_es(z_c23, 2)}",
        transform=ax2.transAxes, fontsize=7.8, color=TEXT,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=CREAM, edgecolor=GRID, lw=0.8),
    )

    ax2.set_title("B. Saltos estacionales diciembre → enero (pp)", fontsize=10.0, fontweight="bold", loc="left", pad=8, color=TEXT)
    ax2.set_ylabel("Cambio mensual (pp)", fontsize=8.8, color=SUB)
    ax2.set_xticks(x)
    ax2.set_xticklabels(trans_labels)
    ax2.set_ylim(-4.8, 2.15)
    ax2.legend(loc="upper right", frameon=True, facecolor=CREAM, edgecolor=GRID, fontsize=7.8)

    fig.text(0.06, 0.025, "Fuente: DANE GEIH (geih_panel_2022_2023_demo.parquet y geih_panel.parquet). Adultos 35–60 años (N = 1.291.761 en 57 meses). Bandas punteadas: mínimo 2022–2025.", fontsize=7.6, color=MUTED)
    fig.savefig(OUT_CHARTS / "09_p1_seasonality_2022_2026.png", dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)


# =============================================================================
# PARTE 2a: INDICADORES SOCIOECONÓMICOS INDEPENDIENTES DE EDUCACIÓN (2024-01..2026-09)
# =============================================================================

def _weighted_stat(vals: np.ndarray, w: np.ndarray, valid_mask: np.ndarray, is_pct: bool) -> float:
    m = valid_mask & np.isfinite(vals) & np.isfinite(w)
    if m.sum() == 0 or w[m].sum() <= 0:
        return np.nan
    res = float(np.sum(w[m] * vals[m]) / np.sum(w[m]))
    return 100.0 * res if is_pct else res


def _unweighted_stat(vals: np.ndarray, valid_mask: np.ndarray, is_pct: bool) -> float:
    m = valid_mask & np.isfinite(vals)
    if m.sum() == 0:
        return np.nan
    res = float(np.mean(vals[m]))
    return 100.0 * res if is_pct else res


def _scan_break_series(d_in: pd.DataFrame) -> dict[str, Any]:
    """Exact src/08 Model A structural break scan: y_t = a + b*t + d*I(t >= t_star)."""
    d = d_in.sort_values("t").reset_index(drop=True).copy()
    m_lin = smf.ols("value ~ t", data=d).fit()

    # Exact test at 2026-01 (t_star = 24)
    t_2601 = int(d.loc[d["YEAR_MONTH"] == "2026-01", "t"].iloc[0])
    d["step"] = (d["t"] >= t_2601).astype(float)
    m_2601 = smf.ols("value ~ t + step", data=d).fit()
    f_2601, _, _ = m_2601.compare_f_test(m_lin)

    # sup-Wald scan across 2024-07 .. 2026-06
    cand_ts = d[(d["YEAR_MONTH"] >= "2024-07") & (d["YEAR_MONTH"] <= "2026-06")]["t"].tolist()
    best_row = None
    best_F = -1.0
    for t_star in cand_ts:
        ym_star = str(d.loc[d["t"] == t_star, "YEAR_MONTH"].iloc[0])
        d["step"] = (d["t"] >= t_star).astype(float)
        mA = smf.ols("value ~ t + step", data=d).fit()
        f_stepA, _, _ = mA.compare_f_test(m_lin)
        if float(f_stepA) > best_F:
            best_F = float(f_stepA)
            best_row = {
                "supwald_break_month": ym_star,
                "supwald_d": float(mA.params["step"]),
                "supwald_se": float(mA.bse["step"]),
                "supwald_t": float(mA.tvalues["step"]),
                "supwald_p": float(mA.pvalues["step"]),
                "supwald_F": float(f_stepA),
                "supwald_R2": float(mA.rsquared),
            }

    assert best_row is not None
    return {
        "d_2026_01": float(m_2601.params["step"]),
        "se_2026_01": float(m_2601.bse["step"]),
        "t_2026_01": float(m_2601.tvalues["step"]),
        "p_2026_01": float(m_2601.pvalues["step"]),
        "F_2026_01": float(f_2601),
        "R2_2026_01": float(m_2601.rsquared),
        "slope_2026_01": float(m_2601.params["t"]),
        **best_row,
        "is_break_2026_01": bool(best_row["supwald_break_month"] == "2026-01"),
    }


def run_parte_2a() -> tuple[pd.DataFrame, pd.DataFrame]:
    print("\n" + "=" * 90)
    print("PARTE 2a: INDICADORES SOCIOECONÓMICOS INDEPENDIENTES DE EDUCACIÓN (2024-01 A 2026-09)")
    print("=" * 90)

    p_cols = ["YEAR_MONTH", "PER", "MES", "DIRECTORIO", "SECUENCIA_P", "AREA", "CLASE", "FEX_C18", "P6040", "P6100"]
    panel = pd.read_parquet(PANEL_2426_PATH, columns=p_cols)
    panel = panel[(panel["P6040"] >= 35) & (panel["P6040"] <= 60)].copy()
    panel["is_c23"] = (panel["CLASE"] == 1) & (panel["AREA"].isin(CITIES_23))

    months = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 10 if y == 2026 else 13)]
    viv_cols = [
        "DIRECTORIO", "SECUENCIA_P",
        "P4000", "P4005", "P4030S1A1", "P4010", "P4020", "P5000", "P5090",
        "P4030S1", "P4030S2", "P4030S3", "P4030S4", "P4030S5",
        "P5222S1", "P5222S2", "P5222S3", "P5222S4", "P5222S5",
        "P5222S6", "P5222S7", "P5222S8", "P5222S9",
    ]

    # Indicator definitions: (code, label, group, unit, coding_note, is_pct, fn)
    indicators = [
        ("estrato_mean", "Estrato medio (1–6)", "Estrato", "estrato (1-6)", "Stable 2024-2026 (valid 1..6)", False,
         lambda d: (d["P4030S1A1"].to_numpy(dtype=np.float64), d["P4030S1A1"].isin([1, 2, 3, 4, 5, 6]).to_numpy())),
        ("estrato_1_2_pct", "Estrato 1–2 (%, entre válidos 1–6)", "Estrato", "%", "Stable 2024-2026 (valid 1..6)", True,
         lambda d: (d["P4030S1A1"].isin([1, 2]).to_numpy(dtype=np.float64), d["P4030S1A1"].isin([1, 2, 3, 4, 5, 6]).to_numpy())),
        ("estrato_3_pct", "Estrato 3 (%, entre válidos 1–6)", "Estrato", "%", "Stable 2024-2026 (valid 1..6)", True,
         lambda d: ((d["P4030S1A1"] == 3).to_numpy(dtype=np.float64), d["P4030S1A1"].isin([1, 2, 3, 4, 5, 6]).to_numpy())),
        ("estrato_4_6_pct", "Estrato 4–6 (%, entre válidos 1–6)", "Estrato", "%", "Stable 2024-2026 (valid 1..6)", True,
         lambda d: (d["P4030S1A1"].isin([4, 5, 6]).to_numpy(dtype=np.float64), d["P4030S1A1"].isin([1, 2, 3, 4, 5, 6]).to_numpy())),
        ("estrato_09na_pct", "Estrato 0 / 9 / NA (% total adultos)", "Estrato", "%", "Stable 2024-2026 (0/9/NA)", True,
         lambda d: ((~d["P4030S1A1"].isin([1, 2, 3, 4, 5, 6])).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),

        ("viv_apartamento_pct", "Vivienda: Apartamento (%)", "Vivienda", "%", "Stable P4000(2024)->P4005(2025-26)=2", True,
         lambda d: ((d["P400X"] == 2).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("viv_casa_pct", "Vivienda: Casa (%)", "Vivienda", "%", "Stable P4000(2024)->P4005(2025-26)=1", True,
         lambda d: ((d["P400X"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("paredes_bloque_pct", "Paredes: Bloque/ladrillo/piedra (%)", "Vivienda", "%", "Stable 2024-2026 (P4010=1)", True,
         lambda d: ((d["P4010"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("pisos_baldosa_pct", "Pisos: Baldosa/vinilo/mármol/madera pulida (%)", "Vivienda", "%", "Stable 2024-2026 (P4020 in {4,5,6})", True,
         lambda d: (d["P4020"].isin([4, 5, 6]).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("cuartos_mean", "Número promedio de cuartos", "Vivienda", "cuartos", "Stable 2024-2026 (P5000)", False,
         lambda d: (d["P5000"].to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("cuartos_4plus_pct", "Vivienda con >= 4 cuartos (%)", "Vivienda", "%", "Stable 2024-2026 (P5000>=4)", True,
         lambda d: ((d["P5000"] >= 4).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("tenencia_propia_pct", "Tenencia: Propia (pagada o pagando) (%)", "Tenencia", "%", "Stable 2024-2026 (P5090 in {1,2})", True,
         lambda d: (d["P5090"].isin([1, 2]).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("tenencia_arriendo_pct", "Tenencia: Arriendo / subarriendo (%)", "Tenencia", "%", "Stable 2024-2026 (P5090=3)", True,
         lambda d: ((d["P5090"] == 3).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),

        ("salud_contributivo_pct", "Salud: Régimen contributivo (%)", "Salud", "%", "Stable 2024-2026 (P6100=1)", True,
         lambda d: ((d["P6100"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("salud_especial_pct", "Salud: Régimen especial (%)", "Salud", "%", "Stable 2024-2026 (P6100=2)", True,
         lambda d: ((d["P6100"] == 2).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("salud_subsidiado_pct", "Salud: Régimen subsidiado (%)", "Salud", "%", "Stable 2024-2026 (P6100=3)", True,
         lambda d: ((d["P6100"] == 3).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),

        ("serv_energia_pct", "Servicio: Energía eléctrica (%)", "Servicios públicos", "%", "Stable 2024-2026 (P4030S1=1)", True,
         lambda d: ((d["P4030S1"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("serv_gas_pct", "Servicio: Gas natural (%)", "Servicios públicos", "%", "Stable 2024-2026 (P4030S2=1)", True,
         lambda d: ((d["P4030S2"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("serv_alcantarillado_pct", "Servicio: Alcantarillado (%)", "Servicios públicos", "%", "Stable 2024-2026 (P4030S3=1)", True,
         lambda d: ((d["P4030S3"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("serv_basuras_pct", "Servicio: Recolección de basuras (%)", "Servicios públicos", "%", "Stable 2024-2026 (P4030S4=1)", True,
         lambda d: ((d["P4030S4"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("serv_acueducto_pct", "Servicio: Acueducto (%)", "Servicios públicos", "%", "Stable 2024-2026 (P4030S5=1)", True,
         lambda d: ((d["P4030S5"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),

        ("fin_s1_cta_corriente_pct", "Financiero: Cuenta corriente (P5222S1=1, %)", "Financiero", "%", "Stable 2024-2026", True,
         lambda d: ((d["P5222S1"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s3_cdt_pct", "Financiero: CDT (P5222S3=1, %)", "Financiero", "%", "Stable 2024-2026", True,
         lambda d: ((d["P5222S3"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s4_cred_vivienda_pct", "Financiero: Crédito vivienda (P5222S4=1, %)", "Financiero", "%", "Stable 2024-2026", True,
         lambda d: ((d["P5222S4"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s5_cred_vehiculo_pct", "Financiero: Crédito vehículo (P5222S5=1, %)", "Financiero", "%", "Stable 2024-2026", True,
         lambda d: ((d["P5222S5"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s6_tarjeta_cred_pct", "Financiero: Tarjeta de crédito (P5222S6=1, %)", "Financiero", "%", "Stable 2024-2026", True,
         lambda d: ((d["P5222S6"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s7_cred_consumo_pct", "Financiero: Crédito consumo/otro (P5222S7=1, %)", "Financiero", "%", "Stable 2024-2026", True,
         lambda d: ((d["P5222S7"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s2_cta_ahorros_pct", "Financiero: Cuenta ahorros (P5222S2=1, %)", "Financiero", "%", "2025-01 shift when S11 added; 2025-26 stable", True,
         lambda d: ((d["P5222S2"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s8_otro_prod_pct", "Financiero: Otro prod. P5222S8=1 (%)", "Financiero", "%", "2025-01 break (2.4%->0.08%); 2025-26 stable", True,
         lambda d: ((d["P5222S8"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
        ("fin_s9_ninguno_pct", "Financiero: Ningún producto P5222S9=1 (%)", "Financiero", "%", "2025-01 shift when S11 added; 2025-26 stable", True,
         lambda d: ((d["P5222S9"] == 1).to_numpy(dtype=np.float64), np.ones(len(d), dtype=bool))),
    ]

    monthly_rows = []
    js_parts = []  # store Jan-Sep 2025 and Jan-Sep 2026 person-level data for exact pooled Jan-Sep comparison

    for t_idx, ym in enumerate(months):
        f_viv = find_vivienda_csv(INTERIM_GEIH_DIR / ym)
        df_v = read_geih_csv_raw(f_viv, usecols=viv_cols)
        dups = int(df_v.duplicated(subset=["DIRECTORIO", "SECUENCIA_P"]).sum())
        assert dups == 0, f"Duplicate keys in {ym}: {dups}"

        p_sub = panel[panel["YEAR_MONTH"] == ym].copy()
        m = p_sub.merge(df_v, on=["DIRECTORIO", "SECUENCIA_P"], how="left", indicator=True)
        match_rate = float((m["_merge"] == "both").mean())
        assert match_rate == 1.0, f"Match rate != 1.0 in {ym}: {match_rate}"
        m.drop(columns=["_merge"], inplace=True)

        # Harmonize P4000 (2024) and P4005 (2025-2026) into P400X
        if "P4005" in m.columns:
            m["P400X"] = pd.to_numeric(m["P4005"], errors="coerce")
        else:
            m["P400X"] = pd.to_numeric(m["P4000"], errors="coerce")

        per_val, mes_val = int(ym[:4]), int(ym[5:7])
        if (per_val in (2025, 2026)) and (mes_val <= 9):
            keep_cols = ["PER", "MES", "is_c23", "FEX_C18", "P400X", "P4030S1A1", "P4010", "P4020", "P5000", "P5090",
                         "P6100", "P4030S1", "P4030S2", "P4030S3", "P4030S4", "P4030S5",
                         "P5222S1", "P5222S2", "P5222S3", "P5222S4", "P5222S5", "P5222S6", "P5222S7", "P5222S8", "P5222S9"]
            js_parts.append(m[keep_cols])

        for geo, sub in [("Nacional", m), ("23_ciudades", m[m["is_c23"]])]:
            w = sub["FEX_C18"].to_numpy(dtype=np.float64)
            n_obs = int(len(sub))
            fex_sum = float(w.sum())
            for ind_code, ind_label, group, unit, coding_note, is_pct, fn in indicators:
                vals, vmask = fn(sub)
                val_w = _weighted_stat(vals, w, vmask, is_pct)
                val_u = _unweighted_stat(vals, vmask, is_pct)
                for wt, val in [("weighted", val_w), ("unweighted", val_u)]:
                    monthly_rows.append({
                        "YEAR_MONTH": ym, "PER": per_val, "MES": mes_val, "t": t_idx,
                        "geo": geo, "weight": wt,
                        "n_adults_35_60": n_obs, "fex_sum": fex_sum,
                        "indicator": ind_code, "indicator_label": ind_label,
                        "group": group, "unit": unit, "coding_note": coding_note,
                        "value": val,
                    })

    monthly_df = pd.DataFrame(monthly_rows)
    monthly_df.to_csv(OUT_TABLES / "09_p2a_socioecon_monthly.csv", index=False, float_format="%.6f")
    print(f"Verified 100% merge rate across all {len(months)} months! Monthly rows: {len(monthly_df)}")

    # Compute pooled Jan-Sep 2025 vs Jan-Sep 2026 + structural break tests
    js_all = pd.concat(js_parts, ignore_index=True)
    js25_all = js_all[js_all["PER"] == 2025]
    js26_all = js_all[js_all["PER"] == 2026]

    break_rows = []
    for ind_code, ind_label, group, unit, coding_note, is_pct, fn in indicators:
        for geo in ("Nacional", "23_ciudades"):
            sub25 = js25_all if geo == "Nacional" else js25_all[js25_all["is_c23"]]
            sub26 = js26_all if geo == "Nacional" else js26_all[js26_all["is_c23"]]
            v25, m25 = fn(sub25)
            v26, m26 = fn(sub26)
            w25 = sub25["FEX_C18"].to_numpy(dtype=np.float64)
            w26 = sub26["FEX_C18"].to_numpy(dtype=np.float64)

            for wt in ("weighted", "unweighted"):
                if wt == "weighted":
                    l25 = _weighted_stat(v25, w25, m25, is_pct)
                    l26 = _weighted_stat(v26, w26, m26, is_pct)
                else:
                    l25 = _unweighted_stat(v25, m25, is_pct)
                    l26 = _unweighted_stat(v26, m26, is_pct)

                ser = monthly_df[
                    (monthly_df["indicator"] == ind_code)
                    & (monthly_df["geo"] == geo)
                    & (monthly_df["weight"] == wt)
                ]
                brk = _scan_break_series(ser)
                break_rows.append({
                    "indicator": ind_code,
                    "indicator_label": ind_label,
                    "group": group,
                    "unit": unit,
                    "coding_note": coding_note,
                    "geo": geo,
                    "weight": wt,
                    "jansep_2025": l25,
                    "jansep_2026": l26,
                    "delta_25_26": l26 - l25,
                    **brk,
                })

    breaks_df = pd.DataFrame(break_rows)
    breaks_df.to_csv(OUT_TABLES / "09_p2a_socioecon_breaks.csv", index=False, float_format="%.6f")

    print("\n--- 23 Ciudades (Weighted): Jan-Sep 2025 vs 2026 & Structural Break at 2026-01 ---")
    c23_w = breaks_df[(breaks_df["geo"] == "23_ciudades") & (breaks_df["weight"] == "weighted")][[
        "indicator", "jansep_2025", "jansep_2026", "delta_25_26",
        "d_2026_01", "se_2026_01", "t_2026_01", "p_2026_01", "R2_2026_01",
        "supwald_break_month", "supwald_t"
    ]]
    print(c23_w.round(4).to_string(index=False))

    print("\n--- Total Nacional (Weighted): Jan-Sep 2025 vs 2026 & Structural Break at 2026-01 ---")
    nac_w = breaks_df[(breaks_df["geo"] == "Nacional") & (breaks_df["weight"] == "weighted")][[
        "indicator", "jansep_2025", "jansep_2026", "delta_25_26",
        "d_2026_01", "se_2026_01", "t_2026_01", "p_2026_01", "R2_2026_01",
        "supwald_break_month", "supwald_t"
    ]]
    print(nac_w.round(4).to_string(index=False))

    _plot_parte_2a(monthly_df, breaks_df)
    return monthly_df, breaks_df


def _plot_parte_2a(monthly_df: pd.DataFrame, breaks_df: pd.DataFrame) -> None:
    panels = [
        ("estrato_4_6_pct", "A. Estrato 4–6 (%, válidos 1–6)", "%"),
        ("salud_contributivo_pct", "B. Régimen contributivo de salud (%)", "%"),
        ("viv_apartamento_pct", "C. Vivienda tipo apartamento (%)", "%"),
        ("pisos_baldosa_pct", "D. Pisos baldosa/vinilo/madera (%)", "%"),
        ("cuartos_4plus_pct", "E. Vivienda con ≥ 4 cuartos (%)", "%"),
        ("serv_alcantarillado_pct", "F. Alcantarillado (P4030S3, %)", "%"),
        ("fin_s4_cred_vivienda_pct", "G. Crédito de vivienda (P5222S4, %)", "%"),
        ("fin_s6_tarjeta_cred_pct", "H. Tarjeta de crédito (P5222S6, %)", "%"),
    ]

    fig, axes = plt.subplots(2, 4, figsize=(16.2, 8.2), facecolor=CREAM)
    fig.subplots_adjust(left=0.048, right=0.98, top=0.80, bottom=0.10, hspace=0.38, wspace=0.22)

    fig.text(0.048, 0.955, "PARTE 2a · INDICADORES SOCIOECONÓMICOS INDEPENDIENTES DE EDUCACIÓN (23 CIUDADES, 2024–2026)", fontsize=8.5, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.048, 0.922, "El salto muestral de enero 2026 en las 23 ciudades se replica en variables ajenas al módulo de educación", fontsize=12.6, fontweight="bold", color=TEXT, ha="left", va="top")
    fig.text(0.048, 0.878, "Adultos de 35–60 años en 23 ciudades principales (ene-2024 a sep-2026). Línea sólida: ponderado (FEX_C18); punteada: sin ponderar. Escalón MCO en 2026-01.", fontsize=9.0, color=SUB, ha="left", va="top")

    break_dt = pd.to_datetime("2026-01-01")
    for ax, (ind_code, title, unit) in zip(axes.flat, panels):
        clean_ax(ax, zero_line=False, y_grid=True)
        dw = monthly_df[(monthly_df["indicator"] == ind_code) & (monthly_df["geo"] == "23_ciudades") & (monthly_df["weight"] == "weighted")].sort_values("t")
        du = monthly_df[(monthly_df["indicator"] == ind_code) & (monthly_df["geo"] == "23_ciudades") & (monthly_df["weight"] == "unweighted")].sort_values("t")
        bw = breaks_df[(breaks_df["indicator"] == ind_code) & (breaks_df["geo"] == "23_ciudades") & (breaks_df["weight"] == "weighted")].iloc[0]

        dates = pd.to_datetime(dw["YEAR_MONTH"] + "-01")
        ax.axvspan(break_dt - pd.Timedelta(days=15), dates.iloc[-1] + pd.Timedelta(days=15), color=SHADE, alpha=0.60, zorder=1)
        ax.axvline(break_dt - pd.Timedelta(days=15), color=RED, linestyle="--", linewidth=1.2, zorder=2)

        ax.plot(dates, dw["value"], color=NAVY, lw=1.9, label="Ponderado (FEX_C18)", zorder=4)
        ax.plot(dates, du["value"], color=PALE, lw=1.3, ls="--", label="Sin ponderar", zorder=3)

        # Fitted trend + step at 2026-01
        d_fit = dw[["t", "value"]].copy()
        t_26 = int(dw.loc[dw["YEAR_MONTH"] == "2026-01", "t"].iloc[0])
        d_fit["step"] = (d_fit["t"] >= t_26).astype(float)
        mod = smf.ols("value ~ t + step", data=d_fit).fit()
        yhat = mod.predict(d_fit)
        idx_26 = int(np.where(dw["t"].to_numpy() == t_26)[0][0])
        ax.plot(dates.iloc[:idx_26], yhat.iloc[:idx_26], color=SLATE, lw=1.15, ls="-.", alpha=0.85, zorder=3)
        ax.plot(dates.iloc[idx_26:], yhat.iloc[idx_26:], color=SLATE, lw=1.15, ls="-.", alpha=0.85, zorder=3)

        dec = 3 if unit == "cuartos" else 2
        suf = " pp" if unit == "%" else ""
        ann_txt = (
            f"d(2026-01) = {fmt_es(bw['d_2026_01'], dec, sign=True)}{suf} (t={fmt_es(bw['t_2026_01'], 2)})\n"
            f"Δ Ene–Sep 25→26: {fmt_es(bw['delta_25_26'], dec, sign=True)}{suf} · sup-Wald: {bw['supwald_break_month']}"
        )
        ax.text(
            0.03, 0.96, ann_txt, transform=ax.transAxes, va="top", ha="left",
            fontsize=6.9, color=TEXT,
            bbox=dict(boxstyle="round,pad=0.25", facecolor=CREAM, edgecolor=GRID, lw=0.75, alpha=0.92),
        )

        # Pad ylim slightly upward for annotation box
        ymin, ymax = min(dw["value"].min(), du["value"].min()), max(dw["value"].max(), du["value"].max())
        span = ymax - ymin if ymax > ymin else 1.0
        ax.set_ylim(ymin - 0.14 * span, ymax + 0.36 * span)

        ax.set_title(title, fontsize=9.2, fontweight="bold", loc="left", pad=6, color=TEXT)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.tick_params(axis="x", rotation=28, labelsize=7.5)
        if unit == "%":
            ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.1f}%"))
        else:
            ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.2f}"))

    axes.flat[0].legend(loc="lower left", frameon=True, facecolor=CREAM, edgecolor=GRID, fontsize=7.2)
    fig.text(0.048, 0.022, "Fuente: DANE GEIH — Datos del hogar y la vivienda (CSV crudos) empatados 1:1 por (DIRECTORIO, SECUENCIA_P) sobre geih_panel.parquet (adultos 35–60 años, 23 ciudades).", fontsize=7.6, color=MUTED)
    fig.savefig(OUT_CHARTS / "09_p2a_socioecon_23cities.png", dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)

# =============================================================================
# PARTES 2b, 2c, 2d
# =============================================================================
import pathlib
import warnings
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")

ROOT = pathlib.Path(r"c:\dev\geih")
PANEL_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
CPI_PATH = ROOT / "outputs" / "tables" / "02_cpi_monthly_2003_2026.csv"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"
OUT_TABLES.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

CITIES_23 = {5, 8, 11, 13, 15, 17, 18, 19, 20, 23, 27, 41, 44, 47, 50, 52, 54, 63, 66, 68, 70, 73, 76}

# Editorial chart palette
CREAM = "#F4F1EA"
NAVY = "#1E5A96"
PALE = "#5E9BD6"
SLATE = "#6E7B8B"
TEXT = "#1B2733"
SUB = "#55606B"
MUTED = "#8A9099"
GRID = "#E0DACE"
SHADE = "#E6E1D6"
RED = "#C0392B"
TEAL = "#16A085"
AMBER = "#D35400"
MINUS = "\u2212"


def pick_font() -> str:
    available = {f.name for f in fm.fontManager.ttflist}
    for candidate in ("Inter", "Roboto", "Liberation Sans", "DejaVu Sans"):
        if candidate in available:
            return candidate
    return "DejaVu Sans"


FONT = pick_font()
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "font.family": FONT,
    "font.size": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.facecolor": CREAM,
    "figure.facecolor": CREAM,
    "savefig.facecolor": CREAM,
    "text.color": TEXT,
    "axes.edgecolor": GRID,
    "text.parse_math": False,
})


def fmt_es(val: float, decimals: int = 2, sign: bool = False, suffix: str = "") -> str:
    if not np.isfinite(val):
        return "NA"
    if abs(val) < 10 ** (-(decimals + 2)):
        val = 0.0
    s = f"{abs(val):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if val < 0:
        prefix = MINUS
    elif sign and val > 0:
        prefix = "+"
    else:
        prefix = ""
    return f"{prefix}{s}{suffix}"


def clean_ax(ax: plt.Axes, zero_line: bool = False, y_grid: bool = True) -> None:
    ax.set_facecolor(CREAM)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="x", colors=SUB, labelsize=8.5, length=0, pad=5)
    ax.tick_params(axis="y", colors=SUB, labelsize=8.5, length=0, pad=5)
    ax.xaxis.grid(False)
    if y_grid:
        ax.yaxis.grid(True, color=GRID, linewidth=0.7, linestyle="-")
        ax.set_axisbelow(True)
    else:
        ax.yaxis.grid(False)
    if zero_line:
        ax.axhline(0.0, color=SLATE, linewidth=0.95, zorder=2)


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
    pos = min(int(np.searchsorted(cum_w, cutoff)), len(v) - 1)
    return float(v[pos])


def weighted_mean(values: np.ndarray, weights: np.ndarray) -> float:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not np.any(mask):
        return np.nan
    return float(np.sum(values[mask] * weights[mask]) / np.sum(weights[mask]))


def run_break_tests(df_m: pd.DataFrame, col: str) -> dict[str, Any]:
    """
    Runs src/08 structural break test:
      y_t = a + b*t + d*I(t >= 2026-01)
    AND sup-Wald argmax break month across 2024-07..2026-06.
    """
    d = df_m[["YEAR_MONTH", "t", col]].dropna().sort_values("t").reset_index(drop=True).copy()
    d = d.rename(columns={col: "y"})
    t_jan26 = int(d.loc[d["YEAR_MONTH"] == "2026-01", "t"].iloc[0])
    d["step"] = (d["t"] >= t_jan26).astype(float)
    m26 = smf.ols("y ~ t + step", data=d).fit()

    scan_rows = []
    cand = d[(d["YEAR_MONTH"] >= "2024-07") & (d["YEAR_MONTH"] <= "2026-06")]
    for t_star, ym_star in zip(cand["t"].tolist(), cand["YEAR_MONTH"].tolist()):
        d["step_s"] = (d["t"] >= t_star).astype(float)
        ms = smf.ols("y ~ t + step_s", data=d).fit()
        tval = float(ms.tvalues["step_s"])
        scan_rows.append({
            "break_month": ym_star,
            "t_star": int(t_star),
            "d": float(ms.params["step_s"]),
            "se": float(ms.bse["step_s"]),
            "t": tval,
            "F": tval ** 2,
            "p": float(ms.pvalues["step_s"]),
            "r2": float(ms.rsquared),
        })
    scan_df = pd.DataFrame(scan_rows)
    best = scan_df.loc[scan_df["F"].idxmax()]

    return {
        "d_2026_01": float(m26.params["step"]),
        "se_2026_01": float(m26.bse["step"]),
        "t_2026_01": float(m26.tvalues["step"]),
        "p_2026_01": float(m26.pvalues["step"]),
        "r2_2026_01": float(m26.rsquared),
        "slope_2026_01": float(m26.params["t"]),
        "intercept_2026_01": float(m26.params["Intercept"]),
        "supwald_month": str(best["break_month"]),
        "supwald_t_star": int(best["t_star"]),
        "supwald_d": float(best["d"]),
        "supwald_se": float(best["se"]),
        "supwald_t": float(best["t"]),
        "supwald_F": float(best["F"]),
        "supwald_p": float(best["p"]),
        "supwald_r2": float(best["r2"]),
    }


def add_geo_flags(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["is_23c"] = (df["CLASE"] == 1) & (df["AREA"].isin(CITIES_23))
    return df


def iter_geos_weights(df: pd.DataFrame):
    for geo_name, mask_geo in [("Total_Nacional", pd.Series(True, index=df.index)), ("23_ciudades", df["is_23c"])]:
        sub_g = df[mask_geo]
        for wt_name in ("FEX_C18", "unw"):
            yield geo_name, wt_name, sub_g


def get_weights(df: pd.DataFrame, wt_name: str) -> np.ndarray:
    if wt_name == "FEX_C18":
        return df["FEX_C18"].to_numpy(dtype=np.float64)
    return np.ones(len(df), dtype=np.float64)


# =============================================================================
# PARTE 2b: OCUPACIÓN (CIUO-08 Grandes Grupos 1-3, Solo Ocupados 35-60)
# =============================================================================

def run_parte_2b(ad: pd.DataFrame, ym_to_t: dict[str, int]) -> pd.DataFrame:
    print("\n" + "=" * 90)
    print("PARTE 2b: OCUPACIÓN CIUO-08 (OCUPADOS 35-60, OCI == 1)")
    print("=" * 90)

    occ = ad[ad["OCI"] == 1].copy()
    s_of = occ["OFICIO_C8"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip().str.zfill(4)
    occ["ciuo_gg"] = s_of.str[0]
    occ["is_gg1_3"] = occ["ciuo_gg"].isin(["1", "2", "3"])
    occ["is_gg1"] = occ["ciuo_gg"] == "1"
    occ["is_gg2"] = occ["ciuo_gg"] == "2"
    occ["is_gg3"] = occ["ciuo_gg"] == "3"
    occ["is_gg4_9"] = occ["ciuo_gg"].isin(["4", "5", "6", "7", "8", "9"])
    occ["is_gg0"] = occ["ciuo_gg"] == "0"

    indicators = ["gg1_3_pct", "gg1_pct", "gg2_pct", "gg3_pct", "gg4_9_pct", "gg0_pct"]

    def _calc_occ(sub: pd.DataFrame, wt_name: str) -> dict[str, Any]:
        w = get_weights(sub, wt_name)
        tot = float(w.sum())
        return {
            "n_unw": int(len(sub)),
            "fex_sum": float(sub["FEX_C18"].sum()),
            "gg1_3_pct": 100.0 * float(w[sub["is_gg1_3"].to_numpy()].sum()) / tot,
            "gg1_pct": 100.0 * float(w[sub["is_gg1"].to_numpy()].sum()) / tot,
            "gg2_pct": 100.0 * float(w[sub["is_gg2"].to_numpy()].sum()) / tot,
            "gg3_pct": 100.0 * float(w[sub["is_gg3"].to_numpy()].sum()) / tot,
            "gg4_9_pct": 100.0 * float(w[sub["is_gg4_9"].to_numpy()].sum()) / tot,
            "gg0_pct": 100.0 * float(w[sub["is_gg0"].to_numpy()].sum()) / tot,
        }

    rows: list[dict[str, Any]] = []
    periods = {
        "JanSep_2024": ("2024-01", "2024-09"),
        "JanSep_2025": ("2025-01", "2025-09"),
        "JanSep_2026": ("2026-01", "2026-09"),
    }

    for geo_name, wt_name, sub_g in iter_geos_weights(occ):
        # Monthly
        m_rows = []
        for ym, g in sub_g.groupby("YEAR_MONTH", sort=True):
            st = _calc_occ(g, wt_name)
            row = {
                "record_type": "monthly",
                "geo": geo_name,
                "weighting": wt_name,
                "period": ym,
                "YEAR_MONTH": ym,
                "PER": int(ym[:4]),
                "MES": int(ym[5:7]),
                "t": ym_to_t[ym],
                "indicator": "all",
                **st,
            }
            m_rows.append(row)
        m_df = pd.DataFrame(m_rows).sort_values("t").reset_index(drop=True)
        rows.extend(m_df.to_dict("records"))

        # Period summaries & diffs
        p_stats = {}
        for pname, (y0, y1) in periods.items():
            sub_p = sub_g[sub_g["YEAR_MONTH"].between(y0, y1)]
            st = _calc_occ(sub_p, wt_name)
            p_stats[pname] = st
            rows.append({
                "record_type": "period_summary",
                "geo": geo_name,
                "weighting": wt_name,
                "period": pname,
                "YEAR_MONTH": f"{y0}..{y1}",
                "indicator": "all",
                **st,
            })

        diff_row = {
            "record_type": "period_diff_25_to_26_pp",
            "geo": geo_name,
            "weighting": wt_name,
            "period": "JanSep_2026_minus_JanSep_2025",
            "indicator": "all",
        }
        for ind in indicators:
            diff_row[ind] = p_stats["JanSep_2026"][ind] - p_stats["JanSep_2025"][ind]
        rows.append(diff_row)

        # Break tests
        print(f"\n--- {geo_name} | {wt_name} ---")
        print(f"  Jan-Sep 2024 GG1-3: {p_stats['JanSep_2024']['gg1_3_pct']:.4f}% | Jan-Sep 2025: {p_stats['JanSep_2025']['gg1_3_pct']:.4f}% | Jan-Sep 2026: {p_stats['JanSep_2026']['gg1_3_pct']:.4f}% | Diff 25->26: {diff_row['gg1_3_pct']:+.4f} pp")
        for ind in indicators:
            bt = run_break_tests(m_df, ind)
            rows.append({
                "record_type": "break_test",
                "geo": geo_name,
                "weighting": wt_name,
                "period": "2024-01..2026-09",
                "indicator": ind,
                "val_2024_JanSep": p_stats["JanSep_2024"][ind],
                "val_2025_JanSep": p_stats["JanSep_2025"][ind],
                "val_2026_JanSep": p_stats["JanSep_2026"][ind],
                "diff_25_to_26_pp": p_stats["JanSep_2026"][ind] - p_stats["JanSep_2025"][ind],
                **bt,
            })
            print(
                f"  {ind:10s}: 25={p_stats['JanSep_2025'][ind]:6.3f}%  26={p_stats['JanSep_2026'][ind]:6.3f}%  "
                f"diff={p_stats['JanSep_2026'][ind]-p_stats['JanSep_2025'][ind]:+6.3f} pp | "
                f"2026-01 d={bt['d_2026_01']:+6.3f} (SE={bt['se_2026_01']:.3f}, t={bt['t_2026_01']:+5.2f}, p={bt['p_2026_01']:.4f}, R2={bt['r2_2026_01']:.3f}) | "
                f"supWald={bt['supwald_month']} (d={bt['supwald_d']:+6.3f}, t={bt['supwald_t']:+5.2f}, F={bt['supwald_F']:.2f}, p={bt['supwald_p']:.4f})"
            )

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_TABLES / "09_p2b_occupation_ciuo.csv", index=False, float_format="%.6f")
    return out_df


# =============================================================================
# PARTE 2c: TÍTULO OBTENIDO VS. NIVEL ALCANZADO (P3042 vs P3043 y P3042S1)
# =============================================================================

def run_parte_2c(ad: pd.DataFrame, ym_to_t: dict[str, int]) -> pd.DataFrame:
    print("\n" + "=" * 90)
    print("PARTE 2c: TÍTULO OBTENIDO VS. NIVEL ALCANZADO (P3042 vs P3043 & P3042S1)")
    print("=" * 90)

    ad = ad.copy()
    ad["is_p3042_univ_plus"] = ad["P3042"].isin([10, 11, 12, 13])
    ad["is_p3042_10"] = ad["P3042"] == 10
    ad["is_p3043_univ_plus"] = ad["P3043"].isin([7, 8, 9, 10])
    ad["is_p3043_7"] = ad["P3043"] == 7
    ad["is_p3043_8_10"] = ad["P3043"].isin([8, 9, 10])
    ad["is_p3042_univ_no_dip"] = ad["is_p3042_univ_plus"] & (~ad["is_p3043_univ_plus"])

    indicators = [
        "p3042_univ_plus_pct",
        "p3043_univ_plus_pct",
        "p3043_univ7_pct",
        "p3043_postgrad8_10_pct",
        "p3042_univ_no_dip_all_pct",
        "no_dip_among_p3042_univ_plus_pct",
        "p3042_10_share_all_pct",
        "p3042_10_no_dip_pct",
        "p3042_10_sem_0_4_pct",
        "p3042_10_sem_5_8_pct",
        "p3042_10_sem_9_10_pct",
        "p3042_10_sem_11_plus_pct",
        "p3042_10_sem_mean",
        "p3042_10_sem_median",
    ]

    def _calc_2c(sub: pd.DataFrame, wt_name: str) -> dict[str, Any]:
        w = get_weights(sub, wt_name)
        tot = float(w.sum())

        m_u = sub["is_p3042_univ_plus"].to_numpy()
        w_u = float(w[m_u].sum())

        sub10 = sub[sub["is_p3042_10"]]
        w10 = get_weights(sub10, wt_name)
        tot10 = float(w10.sum())
        sem = sub10["P3042S1"].to_numpy(dtype=np.float64)
        no_dip10 = (~sub10["is_p3043_univ_plus"]).to_numpy()

        return {
            "n_all_unw": int(len(sub)),
            "fex_all_sum": float(sub["FEX_C18"].sum()),
            "n_p3042_10_unw": int(len(sub10)),
            "fex_p3042_10_sum": float(sub10["FEX_C18"].sum()),
            "p3042_univ_plus_pct": 100.0 * w_u / tot,
            "p3043_univ_plus_pct": 100.0 * float(w[sub["is_p3043_univ_plus"].to_numpy()].sum()) / tot,
            "p3043_univ7_pct": 100.0 * float(w[sub["is_p3043_7"].to_numpy()].sum()) / tot,
            "p3043_postgrad8_10_pct": 100.0 * float(w[sub["is_p3043_8_10"].to_numpy()].sum()) / tot,
            "p3042_univ_no_dip_all_pct": 100.0 * float(w[sub["is_p3042_univ_no_dip"].to_numpy()].sum()) / tot,
            "no_dip_among_p3042_univ_plus_pct": 100.0 * float(w[sub["is_p3042_univ_no_dip"].to_numpy()].sum()) / w_u if w_u > 0 else np.nan,
            "p3042_10_share_all_pct": 100.0 * tot10 / tot,
            "p3042_10_no_dip_pct": 100.0 * float(w10[no_dip10].sum()) / tot10 if tot10 > 0 else np.nan,
            "p3042_10_sem_0_4_pct": 100.0 * float(w10[(sem >= 0) & (sem <= 4)].sum()) / tot10 if tot10 > 0 else np.nan,
            "p3042_10_sem_5_8_pct": 100.0 * float(w10[(sem >= 5) & (sem <= 8)].sum()) / tot10 if tot10 > 0 else np.nan,
            "p3042_10_sem_9_10_pct": 100.0 * float(w10[(sem >= 9) & (sem <= 10)].sum()) / tot10 if tot10 > 0 else np.nan,
            "p3042_10_sem_11_plus_pct": 100.0 * float(w10[sem >= 11].sum()) / tot10 if tot10 > 0 else np.nan,
            "p3042_10_sem_mean": weighted_mean(sem, w10),
            "p3042_10_sem_median": weighted_quantile(sem, w10, 0.50),
        }

    rows: list[dict[str, Any]] = []
    periods = {
        "JanSep_2024": ("2024-01", "2024-09"),
        "JanSep_2025": ("2025-01", "2025-09"),
        "JanSep_2026": ("2026-01", "2026-09"),
    }

    for geo_name, wt_name, sub_g in iter_geos_weights(ad):
        m_rows = []
        for ym, g in sub_g.groupby("YEAR_MONTH", sort=True):
            st = _calc_2c(g, wt_name)
            m_rows.append({
                "record_type": "monthly",
                "geo": geo_name,
                "weighting": wt_name,
                "period": ym,
                "YEAR_MONTH": ym,
                "PER": int(ym[:4]),
                "MES": int(ym[5:7]),
                "t": ym_to_t[ym],
                "indicator": "all",
                **st,
            })
        m_df = pd.DataFrame(m_rows).sort_values("t").reset_index(drop=True)
        rows.extend(m_df.to_dict("records"))

        p_stats = {}
        for pname, (y0, y1) in periods.items():
            sub_p = sub_g[sub_g["YEAR_MONTH"].between(y0, y1)]
            st = _calc_2c(sub_p, wt_name)
            p_stats[pname] = st
            rows.append({
                "record_type": "period_summary",
                "geo": geo_name,
                "weighting": wt_name,
                "period": pname,
                "YEAR_MONTH": f"{y0}..{y1}",
                "indicator": "all",
                **st,
            })

        diff_row = {
            "record_type": "period_diff_25_to_26",
            "geo": geo_name,
            "weighting": wt_name,
            "period": "JanSep_2026_minus_JanSep_2025",
            "indicator": "all",
        }
        for ind in indicators:
            diff_row[ind] = p_stats["JanSep_2026"][ind] - p_stats["JanSep_2025"][ind]
        rows.append(diff_row)

        print(f"\n--- {geo_name} | {wt_name} ---")
        for ind in indicators:
            if m_df[ind].nunique(dropna=True) > 1:
                bt = run_break_tests(m_df, ind)
            else:
                bt = {
                    "d_2026_01": 0.0, "se_2026_01": np.nan, "t_2026_01": np.nan,
                    "p_2026_01": np.nan, "r2_2026_01": np.nan, "slope_2026_01": 0.0,
                    "intercept_2026_01": float(m_df[ind].iloc[0]),
                    "supwald_month": "NA", "supwald_t_star": -1, "supwald_d": 0.0,
                    "supwald_se": np.nan, "supwald_t": np.nan, "supwald_F": np.nan,
                    "supwald_p": np.nan, "supwald_r2": np.nan,
                }
            rows.append({
                "record_type": "break_test",
                "geo": geo_name,
                "weighting": wt_name,
                "period": "2024-01..2026-09",
                "indicator": ind,
                "val_2024_JanSep": p_stats["JanSep_2024"][ind],
                "val_2025_JanSep": p_stats["JanSep_2025"][ind],
                "val_2026_JanSep": p_stats["JanSep_2026"][ind],
                "diff_25_to_26": p_stats["JanSep_2026"][ind] - p_stats["JanSep_2025"][ind],
                **bt,
            })
            print(
                f"  {ind:32s}: 24={p_stats['JanSep_2024'][ind]:6.3f}  25={p_stats['JanSep_2025'][ind]:6.3f}  "
                f"26={p_stats['JanSep_2026'][ind]:6.3f}  diff={p_stats['JanSep_2026'][ind]-p_stats['JanSep_2025'][ind]:+6.3f} | "
                f"d26={bt['d_2026_01']:+6.3f} (t={bt['t_2026_01']:+5.2f}, p={bt['p_2026_01']:.4f}, R2={bt['r2_2026_01']:.3f}) | "
                f"supW={bt['supwald_month']} (d={bt['supwald_d']:+6.3f}, t={bt['supwald_t']:+5.2f})"
            )

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_TABLES / "09_p2c_p3042_vs_p3043_semesters.csv", index=False, float_format="%.6f")
    return out_df


# =============================================================================
# PARTE 2d: INGRESO LABORAL REAL POR NIVEL EDUCATIVO (OCI == 1 & INGLABO > 0)
# =============================================================================

def run_parte_2d(ad: pd.DataFrame, ym_to_t: dict[str, int]) -> pd.DataFrame:
    print("\n" + "=" * 90)
    print("PARTE 2d: INGRESO LABORAL REAL POR NIVEL EDUCATIVO (OCUPADOS 35-60, INGLABO > 0)")
    print("=" * 90)

    cpi = pd.read_csv(CPI_PATH)
    cpi_map = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    pos = ad[(ad["OCI"] == 1) & ad["INGLABO"].notna() & (ad["INGLABO"] > 0)].copy()
    pos["CPI_DEC2025"] = pos["YEAR_MONTH"].map(cpi_map)
    assert pos["CPI_DEC2025"].notna().all(), "Missing CPI_DEC2025 for some months"
    pos["REAL_INGLABO"] = pos["INGLABO"] / (pos["CPI_DEC2025"] / 100.0)

    def map_edu(p):
        if p in (1, 2, 3, 4, 5, 6):
            return "le_bachillerato"
        if p in (7, 8, 9):
            return "tecnica_tecnologica"
        if p in (10, 11, 12, 13):
            return "universitaria_plus"
        return "other_99"

    pos["edu_group"] = pos["P3042"].map(map_edu)
    edu_groups = [
        ("total", pd.Series(True, index=pos.index)),
        ("le_bachillerato", pos["edu_group"] == "le_bachillerato"),
        ("tecnica_tecnologica", pos["edu_group"] == "tecnica_tecnologica"),
        ("universitaria_plus", pos["edu_group"] == "universitaria_plus"),
    ]

    rows: list[dict[str, Any]] = []
    periods = {
        "JanSep_2024": ("2024-01", "2024-09"),
        "JanSep_2025": ("2025-01", "2025-09"),
        "JanSep_2026": ("2026-01", "2026-09"),
    }

    for geo_name, wt_name, sub_g in iter_geos_weights(pos):
        # Monthly by group
        m_dict: dict[str, list[dict[str, Any]]] = {g: [] for g, _ in edu_groups}
        for ym, gdf in sub_g.groupby("YEAR_MONTH", sort=True):
            # Total first
            w_tot = get_weights(gdf, wt_name)
            v_tot = gdf["REAL_INGLABO"].to_numpy(dtype=np.float64)
            med_tot = weighted_quantile(v_tot, w_tot, 0.50)
            mean_tot = weighted_mean(v_tot, w_tot)

            for eg_name, eg_mask_all in edu_groups:
                eg_mask = eg_mask_all.loc[gdf.index]
                sub_e = gdf[eg_mask]
                w_e = get_weights(sub_e, wt_name)
                v_e = sub_e["REAL_INGLABO"].to_numpy(dtype=np.float64)
                med_e = weighted_quantile(v_e, w_e, 0.50)
                mean_e = weighted_mean(v_e, w_e)
                rec = {
                    "record_type": "monthly",
                    "geo": geo_name,
                    "weighting": wt_name,
                    "period": ym,
                    "YEAR_MONTH": ym,
                    "PER": int(ym[:4]),
                    "MES": int(ym[5:7]),
                    "t": ym_to_t[ym],
                    "edu_group": eg_name,
                    "n_unw": int(len(sub_e)),
                    "fex_sum": float(sub_e["FEX_C18"].sum()),
                    "median_real_cop": med_e,
                    "mean_real_cop": mean_e,
                    "rel_median_to_total": med_e / med_tot if med_tot > 0 else np.nan,
                    "rel_mean_to_total": mean_e / mean_tot if mean_tot > 0 else np.nan,
                }
                m_dict[eg_name].append(rec)
                rows.append(rec)

        # Period summaries
        p_stats: dict[str, dict[str, dict[str, float]]] = {}
        for pname, (y0, y1) in periods.items():
            sub_p = sub_g[sub_g["YEAR_MONTH"].between(y0, y1)]
            w_tot = get_weights(sub_p, wt_name)
            v_tot = sub_p["REAL_INGLABO"].to_numpy(dtype=np.float64)
            med_tot = weighted_quantile(v_tot, w_tot, 0.50)
            mean_tot = weighted_mean(v_tot, w_tot)
            p_stats[pname] = {}
            for eg_name, eg_mask_all in edu_groups:
                sub_e = sub_p[eg_mask_all.loc[sub_p.index]]
                w_e = get_weights(sub_e, wt_name)
                v_e = sub_e["REAL_INGLABO"].to_numpy(dtype=np.float64)
                med_e = weighted_quantile(v_e, w_e, 0.50)
                mean_e = weighted_mean(v_e, w_e)
                st = {
                    "n_unw": int(len(sub_e)),
                    "fex_sum": float(sub_e["FEX_C18"].sum()),
                    "median_real_cop": med_e,
                    "mean_real_cop": mean_e,
                    "rel_median_to_total": med_e / med_tot if med_tot > 0 else np.nan,
                    "rel_mean_to_total": mean_e / mean_tot if mean_tot > 0 else np.nan,
                }
                p_stats[pname][eg_name] = st
                rows.append({
                    "record_type": "period_summary",
                    "geo": geo_name,
                    "weighting": wt_name,
                    "period": pname,
                    "YEAR_MONTH": f"{y0}..{y1}",
                    "edu_group": eg_name,
                    **st,
                })

        print(f"\n--- {geo_name} | {wt_name} ---")
        for eg_name, _ in edu_groups:
            s24 = p_stats["JanSep_2024"][eg_name]
            s25 = p_stats["JanSep_2025"][eg_name]
            s26 = p_stats["JanSep_2026"][eg_name]
            pct_med = 100.0 * (s26["median_real_cop"] / s25["median_real_cop"] - 1.0)
            pct_mean = 100.0 * (s26["mean_real_cop"] / s25["mean_real_cop"] - 1.0)
            diff_rel_med = s26["rel_median_to_total"] - s25["rel_median_to_total"]
            pct_rel_med = 100.0 * (s26["rel_median_to_total"] / s25["rel_median_to_total"] - 1.0)
            diff_rel_mean = s26["rel_mean_to_total"] - s25["rel_mean_to_total"]
            pct_rel_mean = 100.0 * (s26["rel_mean_to_total"] / s25["rel_mean_to_total"] - 1.0)

            rows.append({
                "record_type": "period_diff_25_to_26",
                "geo": geo_name,
                "weighting": wt_name,
                "period": "JanSep_2025_to_JanSep_2026",
                "edu_group": eg_name,
                "med_24_cop": s24["median_real_cop"],
                "med_25_cop": s25["median_real_cop"],
                "med_26_cop": s26["median_real_cop"],
                "pct_chg_median_25_26": pct_med,
                "mean_24_cop": s24["mean_real_cop"],
                "mean_25_cop": s25["mean_real_cop"],
                "mean_26_cop": s26["mean_real_cop"],
                "pct_chg_mean_25_26": pct_mean,
                "rel_med_24": s24["rel_median_to_total"],
                "rel_med_25": s25["rel_median_to_total"],
                "rel_med_26": s26["rel_median_to_total"],
                "diff_rel_median_25_26": diff_rel_med,
                "pct_chg_rel_median_25_26": pct_rel_med,
                "rel_mean_24": s24["rel_mean_to_total"],
                "rel_mean_25": s25["rel_mean_to_total"],
                "rel_mean_26": s26["rel_mean_to_total"],
                "diff_rel_mean_25_26": diff_rel_mean,
                "pct_chg_rel_mean_25_26": pct_rel_mean,
            })

            print(
                f"  {eg_name:20s} | Med24={s24['median_real_cop']:,.0f}  Med25={s25['median_real_cop']:,.0f}  "
                f"Med26={s26['median_real_cop']:,.0f} ({pct_med:+.2f}%) | "
                f"RelMed: 24={s24['rel_median_to_total']:.4f} 25={s25['rel_median_to_total']:.4f} "
                f"26={s26['rel_median_to_total']:.4f} (diff={diff_rel_med:+.4f}, {pct_rel_med:+.2f}%) | "
                f"Mean25={s25['mean_real_cop']:,.0f} Mean26={s26['mean_real_cop']:,.0f} ({pct_mean:+.2f}%) "
                f"RelMean25={s25['rel_mean_to_total']:.4f} 26={s26['rel_mean_to_total']:.4f} ({diff_rel_mean:+.4f})"
            )

            # Break tests on monthly series
            m_df = pd.DataFrame(m_dict[eg_name]).sort_values("t").reset_index(drop=True)
            for metric in ("rel_median_to_total", "rel_mean_to_total", "median_real_cop", "mean_real_cop"):
                if m_df[metric].nunique(dropna=True) > 1:
                    bt = run_break_tests(m_df, metric)
                else:
                    bt = {
                        "d_2026_01": 0.0, "se_2026_01": np.nan, "t_2026_01": np.nan,
                        "p_2026_01": np.nan, "r2_2026_01": np.nan, "slope_2026_01": 0.0,
                        "intercept_2026_01": float(m_df[metric].iloc[0]),
                        "supwald_month": "NA", "supwald_t_star": -1, "supwald_d": 0.0,
                        "supwald_se": np.nan, "supwald_t": np.nan, "supwald_F": np.nan,
                        "supwald_p": np.nan, "supwald_r2": np.nan,
                    }
                rows.append({
                    "record_type": "break_test",
                    "geo": geo_name,
                    "weighting": wt_name,
                    "period": "2024-01..2026-09",
                    "edu_group": eg_name,
                    "indicator": metric,
                    **bt,
                })
                if metric == "rel_median_to_total" and eg_name != "total":
                    print(
                        f"    -> break rel_med: 2026-01 d={bt['d_2026_01']:+.4f} (SE={bt['se_2026_01']:.4f}, "
                        f"t={bt['t_2026_01']:+.2f}, p={bt['p_2026_01']:.4f}, R2={bt['r2_2026_01']:.3f}) | "
                        f"supW={bt['supwald_month']} (d={bt['supwald_d']:+.4f}, t={bt['supwald_t']:+.2f}, p={bt['supwald_p']:.4f})"
                    )

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_TABLES / "09_p2d_income_by_edu.csv", index=False, float_format="%.6f")
    return out_df


def _setup_x_ticks(ax: plt.Axes, yms: list[str]) -> None:
    tick_idx = [i for i, ym in enumerate(yms) if ym.endswith(("-01", "-05", "-09"))]
    mes_es = {"01": "Ene", "05": "May", "09": "Sep"}
    tick_lbl = [f"{mes_es[yms[i][5:7]]}\n{yms[i][:4]}" for i in tick_idx]
    ax.set_xticks(tick_idx)
    ax.set_xticklabels(tick_lbl)
    ax.set_xlim(-0.6, len(yms) - 0.4)


def plot_2b_2c_chart(df_2b: pd.DataFrame, df_2c: pd.DataFrame) -> None:
    m2b = df_2b[(df_2b["record_type"] == "monthly") & (df_2b["geo"] == "23_ciudades") & (df_2b["weighting"] == "FEX_C18")].sort_values("t").reset_index(drop=True)
    b2b = df_2b[(df_2b["record_type"] == "break_test") & (df_2b["geo"] == "23_ciudades") & (df_2b["weighting"] == "FEX_C18") & (df_2b["indicator"] == "gg1_3_pct")].iloc[0]

    m2c = df_2c[(df_2c["record_type"] == "monthly") & (df_2c["geo"] == "23_ciudades") & (df_2c["weighting"] == "FEX_C18")].sort_values("t").reset_index(drop=True)
    b2c_p42 = df_2c[(df_2c["record_type"] == "break_test") & (df_2c["geo"] == "23_ciudades") & (df_2c["weighting"] == "FEX_C18") & (df_2c["indicator"] == "p3042_univ_plus_pct")].iloc[0]
    b2c_p43 = df_2c[(df_2c["record_type"] == "break_test") & (df_2c["geo"] == "23_ciudades") & (df_2c["weighting"] == "FEX_C18") & (df_2c["indicator"] == "p3043_univ_plus_pct")].iloc[0]
    b2c_nd = df_2c[(df_2c["record_type"] == "break_test") & (df_2c["geo"] == "23_ciudades") & (df_2c["weighting"] == "FEX_C18") & (df_2c["indicator"] == "p3042_10_no_dip_pct")].iloc[0]

    yms = m2b["YEAR_MONTH"].tolist()
    x = np.arange(len(yms))
    idx_jan26 = int(m2b.index[m2b["YEAR_MONTH"] == "2026-01"][0])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 6.0), facecolor=CREAM, gridspec_kw={"wspace": 0.22})
    fig.subplots_adjust(left=0.06, right=0.97, top=0.75, bottom=0.16)

    fig.text(0.06, 0.955, "AUDITORÍA GEIH · OCUPACIÓN CIUO-08 Y TÍTULO OBTENIDO (23 CIUDADES, ADULTOS 35–60)", fontsize=8.4, fontweight="bold", color=MUTED, va="top")
    fig.text(0.06, 0.915, "El salto de enero de 2026 elevó ocupaciones profesionales y diplomas universitarios reales", fontsize=13.5, fontweight="bold", color=TEXT, va="top")
    fig.text(0.06, 0.855, "Serie mensual ponderada (FEX_C18), ene. 2024 – sep. 2026. Quiebre estructural simultáneo en ocupaciones GG 1–3 y títulos P3043, sin cambio en deserción universitaria.", fontsize=9.3, color=SUB, va="top")

    # Panel A: CIUO-08 GG 1-3
    clean_ax(ax1)
    ax1.axvspan(idx_jan26 - 0.5, len(x) - 0.4, color=SHADE, alpha=0.65, zorder=0)
    ax1.axvline(idx_jan26 - 0.5, color=RED, linestyle="--", linewidth=1.2, zorder=2)

    y_occ = m2b["gg1_3_pct"].to_numpy()
    fit_occ = b2b["intercept_2026_01"] + b2b["slope_2026_01"] * x + b2b["d_2026_01"] * (x >= idx_jan26).astype(float)
    ax1.plot(x, y_occ, color=NAVY, linewidth=2.1, marker="o", markersize=3.8, zorder=4, label="CIUO-08 GG 1–3 (% ocupados 35–60)")
    ax1.plot(x[:idx_jan26], fit_occ[:idx_jan26], color=SLATE, linestyle=":", linewidth=1.5, zorder=3, label="Tendencia + escalón ene. 2026")
    ax1.plot(x[idx_jan26:], fit_occ[idx_jan26:], color=RED, linestyle=":", linewidth=1.7, zorder=3)

    ax1.set_title("A. Ocupados en CIUO-08 GG 1–3 (directivos, profesionales, técnicos)", loc="left", fontsize=10.3, fontweight="bold", color=TEXT, pad=10)
    ax1.set_ylabel("% de ocupados 35–60 (FEX_C18)", fontsize=8.8, color=SUB)
    ax1.set_ylim(29.5, 40.0)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, suffix="%")))
    _setup_x_ticks(ax1, yms)

    ann_a = (
        f"Ene–Sep 2025: {fmt_es(b2b['val_2025_JanSep'], 1, suffix='%')}  →  2026: {fmt_es(b2b['val_2026_JanSep'], 1, suffix='%')} ({fmt_es(b2b['diff_25_to_26_pp'], 2, sign=True, suffix=' pp')})\n"
        f"Escalón ene. 2026: d = {fmt_es(b2b['d_2026_01'], 2, sign=True, suffix=' pp')} (t = {fmt_es(b2b['t_2026_01'], 2)}, p < 0,001)\n"
        f"Sup-Wald argmax: {b2b['supwald_month']} (F = {fmt_es(b2b['supwald_F'], 1)})"
    )
    ax1.text(0.03, 0.95, ann_a, transform=ax1.transAxes, va="top", ha="left", fontsize=8.0, color=TEXT,
             bbox=dict(boxstyle="round,pad=0.38", facecolor=CREAM, edgecolor=GRID, linewidth=0.9))
    ax1.legend(loc="lower left", frameon=False, fontsize=7.9, labelcolor=SUB)

    # Panel B: P3042 vs P3043 and no-diploma share
    clean_ax(ax2)
    ax2.axvspan(idx_jan26 - 0.5, len(x) - 0.4, color=SHADE, alpha=0.65, zorder=0)
    ax2.axvline(idx_jan26 - 0.5, color=RED, linestyle="--", linewidth=1.2, zorder=2)

    y_p42 = m2c["p3042_univ_plus_pct"].to_numpy()
    y_p43 = m2c["p3043_univ_plus_pct"].to_numpy()
    y_nd = m2c["p3042_10_no_dip_pct"].to_numpy()

    ax2.plot(x, y_p42, color=NAVY, linewidth=2.1, marker="o", markersize=3.5, zorder=4,
             label=f"P3042 ∈ {{10–13}} (d26={fmt_es(b2c_p42['d_2026_01'], 2, sign=True)} pp, t={fmt_es(b2c_p42['t_2026_01'], 2)})")
    ax2.plot(x, y_p43, color=TEAL, linewidth=2.0, marker="s", markersize=3.3, zorder=4,
             label=f"P3043 ∈ {{7–10}} (d26={fmt_es(b2c_p43['d_2026_01'], 2, sign=True)} pp, t={fmt_es(b2c_p43['t_2026_01'], 2)})")
    ax2.plot(x, y_nd, color=AMBER, linewidth=1.8, linestyle="--", marker="^", markersize=3.3, zorder=3,
             label=f"Sin título en P3042=10 (d26={fmt_es(b2c_nd['d_2026_01'], 2, sign=True)} pp, p={fmt_es(b2c_nd['p_2026_01'], 2)})")

    ax2.set_title("B. Nivel alcanzado (P3042) vs. título obtenido (P3043)", loc="left", fontsize=10.3, fontweight="bold", color=TEXT, pad=10)
    ax2.set_ylabel("Porcentaje (%, FEX_C18)", fontsize=8.8, color=SUB)
    ax2.set_ylim(5.0, 36.0)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, suffix="%")))
    _setup_x_ticks(ax2, yms)

    ann_b = (
        f"2025 → 2026 (Ene–Sep): P3042 10–13: {fmt_es(b2c_p42['val_2025_JanSep'], 1)}% → {fmt_es(b2c_p42['val_2026_JanSep'], 1)}%\n"
        f"Título P3043 7–10: {fmt_es(b2c_p43['val_2025_JanSep'], 1)}% → {fmt_es(b2c_p43['val_2026_JanSep'], 1)}% (sup-Wald: {b2c_p43['supwald_month']})\n"
        f"Sin título en P3042=10: {fmt_es(b2c_nd['val_2025_JanSep'], 1)}% → {fmt_es(b2c_nd['val_2026_JanSep'], 1)}% (estable)"
    )
    ax2.text(0.03, 0.53, ann_b, transform=ax2.transAxes, va="top", ha="left", fontsize=7.8, color=TEXT,
             bbox=dict(boxstyle="round,pad=0.35", facecolor=CREAM, edgecolor=GRID, linewidth=0.9))
    ax2.legend(loc="upper left", frameon=False, fontsize=7.4, labelcolor=SUB)

    fig.text(0.06, 0.032, "Fuente: DANE GEIH (ene. 2024 – sep. 2026), adultos 35–60 años en 23 ciudades y áreas metropolitanas (CLASE=1), factor FEX_C18.", fontsize=7.6, color=MUTED, va="bottom")
    fig.text(0.97, 0.032, "@ordnungsrahmen", fontsize=8.3, fontweight="bold", color=MUTED, ha="right", va="bottom")

    out_path = OUT_CHARTS / "09_p2b_2c_occ_diploma.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)
    print(f"Saved chart: {out_path}")


def plot_2d_chart(df_2d: pd.DataFrame) -> None:
    sub_pd = df_2d[(df_2d["record_type"] == "period_diff_25_to_26") & (df_2d["geo"] == "23_ciudades") & (df_2d["weighting"] == "FEX_C18")].copy()
    sub_m = df_2d[(df_2d["record_type"] == "monthly") & (df_2d["geo"] == "23_ciudades") & (df_2d["weighting"] == "FEX_C18")].copy()
    sub_bt = df_2d[(df_2d["record_type"] == "break_test") & (df_2d["geo"] == "23_ciudades") & (df_2d["weighting"] == "FEX_C18") & (df_2d["indicator"] == "rel_median_to_total")].copy()

    order = [
        ("le_bachillerato", "≤ Bachillerato\n(P3042 1–6)"),
        ("tecnica_tecnologica", "Técnica / Tecnol.\n(P3042 7–9)"),
        ("universitaria_plus", "Universitaria+\n(P3042 10–13)"),
        ("total", "Total ocupados\n(INGLABO > 0)"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 6.0), facecolor=CREAM, gridspec_kw={"wspace": 0.22})
    fig.subplots_adjust(left=0.06, right=0.97, top=0.75, bottom=0.16)

    fig.text(0.06, 0.955, "AUDITORÍA GEIH · INGRESO LABORAL REAL POR NIVEL EDUCATIVO (23 CIUDADES, OCUPADOS 35–60)", fontsize=8.4, fontweight="bold", color=MUTED, va="top")
    fig.text(0.06, 0.915, "La mediana real universitaria se estancó en 2026 y su premio relativo cayó 15,9%", fontsize=13.5, fontweight="bold", color=TEXT, va="top")
    fig.text(0.06, 0.855, "Ingreso laboral real (INGLABO > 0 en COP constantes dic. 2025, FEX_C18). Quiebre abrupto en ene. 2026 en la razón mediana universitaria+ / total.", fontsize=9.3, color=SUB, va="top")

    # Panel A: Grouped bars 2025 vs 2026 real median (M COP)
    clean_ax(ax1)
    x_pos = np.arange(len(order))
    w_bar = 0.35
    vals25 = [float(sub_pd.loc[sub_pd["edu_group"] == k, "med_25_cop"].iloc[0]) / 1e6 for k, _ in order]
    vals26 = [float(sub_pd.loc[sub_pd["edu_group"] == k, "med_26_cop"].iloc[0]) / 1e6 for k, _ in order]
    pcts = [float(sub_pd.loc[sub_pd["edu_group"] == k, "pct_chg_median_25_26"].iloc[0]) for k, _ in order]

    b1 = ax1.bar(x_pos - w_bar / 2, vals25, width=w_bar, color=PALE, edgecolor=CREAM, label="Ene–Sep 2025", zorder=3)
    b2 = ax1.bar(x_pos + w_bar / 2, vals26, width=w_bar, color=NAVY, edgecolor=CREAM, label="Ene–Sep 2026", zorder=3)

    for i, (v25, v26, pch) in enumerate(zip(vals25, vals26, pcts)):
        ax1.text(x_pos[i] - w_bar / 2, v25 + 0.06, fmt_es(v25, 2), ha="center", va="bottom", fontsize=8.0, color=SUB)
        ax1.text(x_pos[i] + w_bar / 2, v26 + 0.06, fmt_es(v26, 2), ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=NAVY)
        clr_chg = RED if pch < 0 else TEAL
        ax1.text(x_pos[i], max(v25, v26) + 0.27, fmt_es(pch, 1, sign=True, suffix="%"), ha="center", va="bottom", fontsize=8.6, fontweight="bold", color=clr_chg)

    ax1.set_title("A. Mediana del ingreso laboral real (millones COP dic. 2025)", loc="left", fontsize=10.3, fontweight="bold", color=TEXT, pad=10)
    ax1.set_ylabel("Millones de COP (dic. 2025 = 100)", fontsize=8.8, color=SUB)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([lbl for _, lbl in order], fontsize=8.4)
    ax1.set_ylim(0, 4.75)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${fmt_es(v, 1)}M"))
    ax1.legend(loc="upper left", frameon=False, fontsize=8.4, labelcolor=SUB)

    # Panel B: Monthly relative median ratio
    clean_ax(ax2)
    yms = sorted(sub_m["YEAR_MONTH"].unique())
    xm = np.arange(len(yms))
    idx_jan26 = yms.index("2026-01")
    ax2.axvspan(idx_jan26 - 0.5, len(xm) - 0.4, color=SHADE, alpha=0.65, zorder=0)
    ax2.axvline(idx_jan26 - 0.5, color=RED, linestyle="--", linewidth=1.2, zorder=2)
    ax2.axhline(1.0, color=SLATE, linestyle=":", linewidth=1.1, zorder=2)

    series_cfg = [
        ("universitaria_plus", "Universitaria+ (10–13)", NAVY, "o", 2.2),
        ("tecnica_tecnologica", "Técnica / Tecnol. (7–9)", TEAL, "s", 1.9),
        ("le_bachillerato", "≤ Bachillerato (1–6)", AMBER, "^", 1.9),
    ]
    for eg, lbl, clr, mrk, lw in series_cfg:
        s = sub_m[sub_m["edu_group"] == eg].sort_values("t")
        ax2.plot(xm, s["rel_median_to_total"].to_numpy(), color=clr, linewidth=lw, marker=mrk, markersize=3.5, zorder=4, label=lbl)

    bt_u = sub_bt[sub_bt["edu_group"] == "universitaria_plus"].iloc[0]
    bt_b = sub_bt[sub_bt["edu_group"] == "le_bachillerato"].iloc[0]
    pd_u = sub_pd[sub_pd["edu_group"] == "universitaria_plus"].iloc[0]

    ann_b = (
        f"Universitaria+ / Total (Ene–Sep): {fmt_es(pd_u['rel_med_25'], 2)} → {fmt_es(pd_u['rel_med_26'], 2)} ({fmt_es(pd_u['pct_chg_rel_median_25_26'], 1, sign=True, suffix='%')})\n"
        f"Quiebre ene. 2026: d = {fmt_es(bt_u['d_2026_01'], 3, sign=True)} (t = {fmt_es(bt_u['t_2026_01'], 2)}, p < 0,001)\n"
        f"Sup-Wald argmax: {bt_u['supwald_month']} · ≤ Bach. d = {fmt_es(bt_b['d_2026_01'], 3, sign=True)} (t = {fmt_es(bt_b['t_2026_01'], 2)})"
    )
    ax2.text(0.03, 0.58, ann_b, transform=ax2.transAxes, va="top", ha="left", fontsize=7.9, color=TEXT,
             bbox=dict(boxstyle="round,pad=0.35", facecolor=CREAM, edgecolor=GRID, linewidth=0.9))

    ax2.set_title("B. Ingreso relativo mensual (mediana grupo / mediana total)", loc="left", fontsize=10.3, fontweight="bold", color=TEXT, pad=10)
    ax2.set_ylabel("Razón mediana grupo / mediana total", fontsize=8.8, color=SUB)
    ax2.set_ylim(0.70, 2.85)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 2)))
    _setup_x_ticks(ax2, yms)
    ax2.legend(loc="lower left", bbox_to_anchor=(0.02, 0.25), frameon=False, fontsize=8.1, labelcolor=SUB)

    fig.text(0.06, 0.032, "Fuente: DANE GEIH + IPC oficial (ene. 2024 – sep. 2026), ocupados 35–60 con INGLABO > 0 en 23 ciudades (CLASE=1), factor FEX_C18.", fontsize=7.6, color=MUTED, va="bottom")
    fig.text(0.97, 0.032, "@ordnungsrahmen", fontsize=8.3, fontweight="bold", color=MUTED, ha="right", va="bottom")

    out_path = OUT_CHARTS / "09_p2d_income_by_edu.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)
    print(f"Saved chart: {out_path}")


def run_parte_2b_2c_2d() -> None:
    cols = [
        "YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "FEX_C18",
        "P6040", "P3042", "P3042S1", "P3043", "OCI", "OFICIO_C8", "INGLABO"
    ]
    df = pd.read_parquet(PANEL_PATH, columns=cols)
    ad = df[(df["P6040"] >= 35) & (df["P6040"] <= 60)].copy()
    ad = add_geo_flags(ad)

    yms = sorted(ad["YEAR_MONTH"].unique())
    assert len(yms) == 33 and yms[0] == "2024-01" and yms[-1] == "2026-09"
    ym_to_t = {ym: i for i, ym in enumerate(yms)}

    df_2b = run_parte_2b(ad, ym_to_t)
    df_2c = run_parte_2c(ad, ym_to_t)
    df_2d = run_parte_2d(ad, ym_to_t)
    plot_2b_2c_chart(df_2b, df_2c)
    plot_2d_chart(df_2d)
    print("\nTables and charts saved successfully.")

# =============================================================================
# PARTE 3
# =============================================================================
import pathlib
import warnings
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.ticker import FuncFormatter

warnings.filterwarnings("ignore")

ROOT = pathlib.Path("c:/dev/geih")
INTERIM_GEIH = ROOT / "data" / "interim" / "GEIH"
PANEL_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
CPI_CSV = ROOT / "outputs" / "tables" / "02_cpi_monthly_2003_2026.csv"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"
OUT_TABLES.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

SMMLV = {2024: 1_300_000.0, 2025: 1_423_500.0, 2026: 1_750_905.0}
SMMLV_2024 = 1_300_000.0
SMMLV_2025 = 1_423_500.0
SMMLV_2026 = 1_750_905.0

CITIES_23 = {
    5, 8, 11, 13, 15, 17, 18, 19, 20, 23, 27, 41,
    44, 47, 50, 52, 54, 63, 66, 68, 70, 73, 76,
}

# Editorial palette
CREAM = "#F4F1EA"
NAVY = "#1E5A96"
PALE = "#5E9BD6"
SLATE = "#6E7B8B"
TEXT = "#1B2733"
SUB = "#55606B"
MUTED = "#8A9099"
GRID = "#E0DACE"
SHADE = "#E6E1D6"
RED = "#C0392B"
TEAL = "#16A085"
AMBER = "#D35400"
MINUS = "\u2212"


def pick_font() -> str:
    available = {f.name for f in fm.fontManager.ttflist}
    for cand in ("Inter", "Roboto", "Liberation Sans", "DejaVu Sans"):
        if cand in available:
            return cand
    return "DejaVu Sans"


FONT = pick_font()
plt.rcParams.update({
    "font.family": FONT,
    "axes.edgecolor": GRID,
    "axes.grid": False,
    "figure.facecolor": CREAM,
    "axes.facecolor": CREAM,
    "savefig.facecolor": CREAM,
    "text.color": TEXT,
    "text.parse_math": False,
})


def fmt_es(val: float, decimals: int = 1, sign: bool = False, suffix: str = "") -> str:
    if abs(val) < 10 ** (-(decimals + 2)):
        val = 0.0
    s = f"{abs(val):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if val < 0:
        prefix = MINUS
    elif sign and val > 0:
        prefix = "+"
    else:
        prefix = ""
    return f"{prefix}{s}{suffix}"


# =============================================================================
# HELPER FUNCTIONS (Matching src/02, src/04, src/06)
# =============================================================================
def map_edu4(p3042: pd.Series) -> pd.Series:
    out = pd.Series("primaria", index=p3042.index, dtype="object")
    out.loc[p3042.isin([1, 2, 3])] = "primaria"
    out.loc[p3042.isin([4, 5, 6])] = "bachillerato"
    out.loc[p3042.isin([7, 8, 9])] = "tecnica"
    out.loc[p3042.isin([10, 11, 12, 13])] = "universitaria"
    return out


def map_age5(p6040: pd.Series) -> pd.Series:
    out = pd.Series("lt15", index=p6040.index, dtype="object")
    out.loc[(p6040 >= 15) & (p6040 <= 17)] = "15-17"
    out.loc[(p6040 >= 18) & (p6040 <= 28)] = "18-28"
    out.loc[(p6040 >= 29) & (p6040 <= 44)] = "29-44"
    out.loc[(p6040 >= 45) & (p6040 <= 59)] = "45-59"
    out.loc[p6040 >= 60] = "60+"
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


def map_estrato_grp(p4030: pd.Series) -> pd.Series:
    out = pd.Series("est_0_9_na", index=p4030.index, dtype="object")
    out.loc[p4030.isin([1, 2])] = "est_1_2"
    out.loc[p4030 == 3] = "est_3"
    out.loc[p4030.isin([4, 5, 6])] = "est_4_6"
    return out


def weighted_quantile_step(values: np.ndarray, weights: np.ndarray, q: float = 0.50) -> float:
    mask = np.isfinite(values) & np.isfinite(weights) & (weights > 0)
    if not np.any(mask):
        return np.nan
    v, w = values[mask], weights[mask]
    idx = np.argsort(v)
    v, w = v[idx], w[idx]
    cw = np.cumsum(w)
    return float(v[np.searchsorted(cw, q * cw[-1])])


def weighted_quantile_interp(values: np.ndarray, quantiles: list[float], sample_weight: np.ndarray) -> np.ndarray:
    sorter = np.argsort(values)
    v = values[sorter]
    w = sample_weight[sorter]
    cdf = np.cumsum(w) - 0.5 * w
    cdf /= np.sum(w)
    return np.interp(quantiles, cdf, v)


def fast_wls_cluster(
    X: np.ndarray, y: np.ndarray, w: np.ndarray, cluster_ids: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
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


def load_vivienda_estrato(months: list[str]) -> pd.DataFrame:
    viv_dfs = []
    for ym in months:
        mdir = INTERIM_GEIH / ym
        csvs = sorted(mdir.rglob("*.[cC][sS][vV]"))
        viv_files = [p for p in csvs if "vivienda" in p.name.replace("\xa0", " ").lower()]
        assert len(viv_files) == 1, f"Expected 1 vivienda CSV in {ym}, found {viv_files}"
        f = viv_files[0]
        raw = f.read_bytes()[:32768]
        enc = "latin-1"
        txt = ""
        for e in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                txt = raw.decode(e)
                enc = e
                break
            except UnicodeDecodeError:
                continue
        fl = txt.splitlines()[0] if txt else ""
        delim = ";" if fl.count(";") >= fl.count(",") else ","
        cols = [c.strip().strip('"').strip("\ufeff") for c in fl.split(delim)]
        use_cols = [c for c in ("DIRECTORIO", "SECUENCIA_P", "P4030S1A1") if c in cols]
        assert len(use_cols) == 3, f"Missing estrato/key cols in {f}: {cols}"
        df_v = None
        for try_enc in (enc, "cp1252", "latin-1"):
            try:
                df_v = pd.read_csv(f, sep=delim, encoding=try_enc, usecols=use_cols, low_memory=False)
                break
            except UnicodeDecodeError:
                continue
        assert df_v is not None, f"Failed reading {f}"
        df_v.columns = [c.strip().strip('"').strip("\ufeff") for c in df_v.columns]
        for c in df_v.columns:
            df_v[c] = pd.to_numeric(df_v[c], errors="coerce")
        df_v["YEAR_MONTH"] = ym
        viv_dfs.append(df_v)
    viv_all = pd.concat(viv_dfs, ignore_index=True)
    assert not viv_all.duplicated(subset=["YEAR_MONTH", "DIRECTORIO", "SECUENCIA_P"]).any()
    return viv_all


# =============================================================================
# STEP 1: CONSTRUCT 2026 REWEIGHTED WEIGHTS
# =============================================================================
def build_reweighted_weights(df: pd.DataFrame) -> pd.DataFrame:
    print("=" * 90)
    print("STEP 1: CONSTRUCTING 2026 REWEIGHTED WEIGHTS (EXACT CELL PET PRESERVED)")
    print("=" * 90)

    df["edu4"] = map_edu4(df["P3042"])
    df["age5"] = map_age5(df["P6040"])
    df["sex2"] = map_sex2(df["P3271"])
    df["dom3"] = map_domain3(df["AREA"], df["CLASE"])
    df["dom25"] = map_domain25(df["AREA"], df["CLASE"])
    df["estrato_grp"] = map_estrato_grp(df["P4030S1A1"])

    for col in ("FEX_DFL_EDU3", "FEX_DFL_EDU25", "FEX_RAKE_EDU_EST"):
        df[col] = df["FEX_C18"].to_numpy(dtype=np.float64)

    m_15p_25 = (df["P6040"] >= 15) & df["YEAR_MONTH"].between("2025-01", "2025-09")
    m_15p_26 = (df["P6040"] >= 15) & (df["PER"] == 2026)

    d25 = df.loc[m_15p_25, ["age5", "sex2", "dom3", "dom25", "edu4", "estrato_grp", "FEX_C18"]]
    d26 = df.loc[m_15p_26, ["YEAR_MONTH", "age5", "sex2", "dom3", "dom25", "edu4", "estrato_grp", "FEX_C18"]].copy()

    # --- 1. FEX_DFL_EDU3 (monthly cell-exact DFL within age5 x sex2 x dom3) ---
    w25_c3 = d25.groupby(["age5", "sex2", "dom3"])["FEX_C18"].sum()
    w25_c3_e = d25.groupby(["age5", "sex2", "dom3", "edu4"])["FEX_C18"].sum()
    s25_dom3 = (w25_c3_e / w25_c3).rename("s25_3").reset_index()

    w26m_c3 = d26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3"])["FEX_C18"].transform("sum")
    w26m_c3_e = d26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3", "edu4"])["FEX_C18"].transform("sum")
    s26m_dom3 = w26m_c3_e / w26m_c3

    d26 = d26.merge(s25_dom3, on=["age5", "sex2", "dom3", "edu4"], how="left")
    assert d26["s25_3"].notna().all() and (d26["s25_3"] > 0).all()
    d26["s26m_3"] = s26m_dom3.to_numpy(dtype=np.float64)
    w_raw3 = d26["FEX_C18"].to_numpy(dtype=np.float64) * (d26["s25_3"].to_numpy() / d26["s26m_3"].to_numpy())
    d26["_w3_raw"] = w_raw3
    sum_raw3 = d26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3"])["_w3_raw"].transform("sum").to_numpy()
    w3_exact = w_raw3 * (w26m_c3.to_numpy() / sum_raw3)
    df.loc[m_15p_26, "FEX_DFL_EDU3"] = w3_exact

    # --- 2. FEX_DFL_EDU25 (monthly cell-exact DFL within age5 x sex2 x dom25, fallback dom3) ---
    w25_c25 = d25.groupby(["age5", "sex2", "dom25"])["FEX_C18"].sum()
    w25_c25_e = d25.groupby(["age5", "sex2", "dom25", "edu4"])["FEX_C18"].sum()
    s25_dom25 = (w25_c25_e / w25_c25).rename("s25_25").reset_index()

    w26m_c25 = d26.groupby(["YEAR_MONTH", "age5", "sex2", "dom25"])["FEX_C18"].transform("sum")
    w26m_c25_e = d26.groupby(["YEAR_MONTH", "age5", "sex2", "dom25", "edu4"])["FEX_C18"].transform("sum")
    s26m_dom25 = w26m_c25_e / w26m_c25

    d26 = d26.merge(s25_dom25, on=["age5", "sex2", "dom25", "edu4"], how="left")
    s25_25_arr = d26["s25_25"].fillna(0.0).to_numpy(dtype=np.float64)
    s26m_25_arr = s26m_dom25.to_numpy(dtype=np.float64)
    fallback_mask = (s25_25_arr <= 0.0) | (s26m_25_arr <= 0.0)
    n_fallback = int(fallback_mask.sum())
    factor_25 = np.where(
        fallback_mask,
        d26["s25_3"].to_numpy() / d26["s26m_3"].to_numpy(),
        s25_25_arr / np.where(s26m_25_arr > 0, s26m_25_arr, 1.0),
    )
    w_raw25 = d26["FEX_C18"].to_numpy(dtype=np.float64) * factor_25
    d26["_w25_raw"] = w_raw25
    sum_raw25 = d26.groupby(["YEAR_MONTH", "age5", "sex2", "dom25"])["_w25_raw"].transform("sum").to_numpy()
    w25_exact = w_raw25 * (w26m_c25.to_numpy() / sum_raw25)
    df.loc[m_15p_26, "FEX_DFL_EDU25"] = w25_exact

    # --- 3. FEX_RAKE_EDU_EST (30-iteration IPF within month x age5 x sex2 x dom3) ---
    w25_c3_est = d25.groupby(["age5", "sex2", "dom3", "estrato_grp"])["FEX_C18"].sum()
    p25_est = (w25_c3_est / w25_c3).to_dict()
    p25_edu = (w25_c3_e / w25_c3).to_dict()

    w_rake = d26["FEX_C18"].to_numpy(dtype=np.float64).copy()
    edu_arr = d26["edu4"].to_numpy()
    est_arr = d26["estrato_grp"].to_numpy()

    max_marg_err = 0.0
    grouped = d26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3"], sort=False).indices
    for (ym, a5, s2, d3), idx in grouped.items():
        w_cell = w_rake[idx].copy()
        W_tot = float(np.sum(w_cell))
        e_cell = edu_arr[idx]
        k_cell = est_arr[idx]

        u_e = np.unique(e_cell)
        u_k = np.unique(k_cell)
        targ_e = np.array([p25_edu[(a5, s2, d3, e)] for e in u_e], dtype=np.float64)
        targ_e = targ_e / np.sum(targ_e) * W_tot
        targ_k = np.array([p25_est[(a5, s2, d3, k)] for k in u_k], dtype=np.float64)
        targ_k = targ_k / np.sum(targ_k) * W_tot

        e_masks = [e_cell == e for e in u_e]
        k_masks = [k_cell == k for k in u_k]

        for _ in range(30):
            for m_e, te in zip(e_masks, targ_e):
                cur = float(np.sum(w_cell[m_e]))
                if cur > 0:
                    w_cell[m_e] *= te / cur
            for m_k, tk in zip(k_masks, targ_k):
                cur = float(np.sum(w_cell[m_k]))
                if cur > 0:
                    w_cell[m_k] *= tk / cur

        w_cell *= W_tot / float(np.sum(w_cell))
        w_rake[idx] = w_cell

        for m_e, te in zip(e_masks, targ_e):
            max_marg_err = max(max_marg_err, abs(float(np.sum(w_cell[m_e])) - te) / W_tot)
        for m_k, tk in zip(k_masks, targ_k):
            max_marg_err = max(max_marg_err, abs(float(np.sum(w_cell[m_k])) - tk) / W_tot)

    df.loc[m_15p_26, "FEX_RAKE_EDU_EST"] = w_rake

    # Strict assertions
    for wcol in ("FEX_DFL_EDU3", "FEX_DFL_EDU25", "FEX_RAKE_EDU_EST"):
        arr = df[wcol].to_numpy(dtype=np.float64)
        assert np.all(np.isfinite(arr)) and np.all(arr > 0), f"Invalid weights in {wcol}"

    # Check cell PET conservation
    sub26 = df.loc[m_15p_26]
    pet_diff_edu3 = (
        sub26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3"])["FEX_DFL_EDU3"].sum()
        - sub26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3"])["FEX_C18"].sum()
    ).abs().max()
    pet_diff_rake = (
        sub26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3"])["FEX_RAKE_EDU_EST"].sum()
        - sub26.groupby(["YEAR_MONTH", "age5", "sex2", "dom3"])["FEX_C18"].sum()
    ).abs().max()
    pet_diff_edu25 = (
        sub26.groupby(["YEAR_MONTH", "age5", "sex2", "dom25"])["FEX_DFL_EDU25"].sum()
        - sub26.groupby(["YEAR_MONTH", "age5", "sex2", "dom25"])["FEX_C18"].sum()
    ).abs().max()

    assert pet_diff_edu3 < 1e-6, f"EDU3 PET diff {pet_diff_edu3}"
    assert pet_diff_edu25 < 1e-6, f"EDU25 PET diff {pet_diff_edu25}"
    assert pet_diff_rake < 1e-6, f"RAKE PET diff {pet_diff_rake}"

    # Check Jan-Sep 2026 edu4 shares match Jan-Sep 2025 within dom3 cells under EDU3
    s26_edu3_check = (
        sub26.groupby(["age5", "sex2", "dom3", "edu4"])["FEX_DFL_EDU3"].sum()
        / sub26.groupby(["age5", "sex2", "dom3"])["FEX_DFL_EDU3"].sum()
    )
    max_edu3_share_diff = (s26_edu3_check - (w25_c3_e / w25_c3)).abs().max()
    assert max_edu3_share_diff < 1e-10, f"EDU3 share mismatch: {max_edu3_share_diff}"

    print(f"  Max PET diff (month x cell): EDU3={pet_diff_edu3:.2e}, EDU25={pet_diff_edu25:.2e}, RAKE={pet_diff_rake:.2e}")
    print(f"  EDU25 fallback obs count (to dom3 factor): {n_fallback} / {len(sub26):,} (2026 15+ obs)")
    print(f"  EDU3 max Jan-Sep 2026 vs 2025 cell edu4 share diff: {max_edu3_share_diff:.2e}")
    print(f"  RAKE max marginal share error (30 iter IPF): {max_marg_err:.2e}")

    # Print aggregate Jan-Sep 2025 vs 2026 edu4 and estrato shares (PET 15+)
    print("\n  Aggregate Jan-Sep PET 15+ shares (%):")
    for grp_col, grp_name in [("edu4", "Education"), ("estrato_grp", "Estrato")]:
        print(f"    [{grp_name}]")
        for lbl, mask, wc in [
            ("2025 Orig", m_15p_25, "FEX_C18"),
            ("2026 Orig", m_15p_26, "FEX_C18"),
            ("2026 DFL-Edu3", m_15p_26, "FEX_DFL_EDU3"),
            ("2026 DFL-Edu25", m_15p_26, "FEX_DFL_EDU25"),
            ("2026 Rake Edu+Est", m_15p_26, "FEX_RAKE_EDU_EST"),
        ]:
            s = df.loc[mask].groupby(grp_col)[wc].sum()
            s = (s / s.sum() * 100.0).round(2).to_dict()
            print(f"      {lbl:18s}: {s}")

    return df


# =============================================================================
# BUNCHING HELPER (Exact src/04 logic parameterized by weight_col)
# =============================================================================
def psu_window_delta_k_se_w(
    wap_df: pd.DataFrame, hit_mask: np.ndarray, weight_col: str, n_months_per_period: float = 4.0
) -> tuple[float, float, float]:
    tmp = wap_df[["YEAR_MONTH", "PERIOD_GRP", "DIRECTORIO"]].copy()
    tmp["w_hit"] = np.where(hit_mask, wap_df[weight_col].to_numpy(dtype=np.float64), 0.0)
    psu = tmp.groupby(["PERIOD_GRP", "YEAR_MONTH", "DIRECTORIO"], as_index=False)["w_hit"].sum()
    psu["s_k"] = psu["w_hit"] / n_months_per_period / 1000.0

    totals, variances, g_counts = {}, {}, {}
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


def fast_wls_two_period(
    y: np.ndarray, post: np.ndarray, w: np.ndarray, cl_ids: np.ndarray
) -> tuple[float, float, float]:
    X = np.column_stack([np.ones(len(y)), post])
    b, se, p, _ = fast_wls_cluster(X, y, w, cl_ids)
    return float(b[1]), float(se[1]), float(p[1])


def compute_bunching_for_weight(sub: pd.DataFrame, weight_col: str) -> pd.DataFrame:
    wap_df = sub[sub["P6040"] >= 15].copy()
    wap_df["CL_KEY"] = (
        wap_df["PER"].astype("int64") * 100_000_000_000
        + wap_df["MES"].astype("int64") * 1_000_000_000
        + wap_df["DIRECTORIO"].astype("int64")
    )

    bin_width = 50_000.0
    edges = np.arange(0.0, 5_000_000.0 + bin_width, bin_width)
    n_bins = len(edges) - 1

    is_pos_occ = (wap_df["OCI"] == 1) & wap_df["INGLABO"].notna() & (wap_df["INGLABO"] > 0)
    wap_df["REAL_INGLABO"] = np.where(
        is_pos_occ, wap_df["INGLABO"] / (wap_df["CPI_DEC2025"] / 100.0), np.nan
    )
    bin_idx_arr = np.where(
        is_pos_occ,
        np.clip(np.floor(wap_df["REAL_INGLABO"] / bin_width), 0, n_bins - 1),
        -1,
    ).astype(int)
    bin_lo_person = np.where(bin_idx_arr >= 0, bin_idx_arr * bin_width, -1.0)

    seg_defs = [
        ("formal_pension", is_pos_occ & (wap_df["PENSION_COTIZ"] == 1)),
        ("informal_pension", is_pos_occ & (wap_df["PENSION_COTIZ"] == 0)),
        ("all_occupied", is_pos_occ),
    ]
    below_lo, below_hi = 1_250_000.0, 1_650_000.0
    above_lo = 1_650_000.0
    upper_caps = [2_150_000.0, 2_500_000.0, 2_800_000.0]

    post_vec_wap = (wap_df["PERIOD_GRP"] == "post").to_numpy(dtype=np.float64)
    w_wap = wap_df[weight_col].to_numpy(dtype=np.float64)
    cl_wap = wap_df["CL_KEY"].to_numpy()

    rows = []
    for seg_code, wap_seg_mask in seg_defs:
        seg_arr = wap_seg_mask.to_numpy()
        hit_bel = seg_arr & (bin_lo_person >= below_lo) & (bin_lo_person < below_hi)
        dB_k, se_B_k, p_B_k = psu_window_delta_k_se_w(wap_df, hit_bel, weight_col)
        dB_ep, se_B_ep, p_B_ep = fast_wls_two_period(hit_bel.astype(np.float64) * 100.0, post_vec_wap, w_wap, cl_wap)

        for hi_cap in upper_caps:
            hit_abv = seg_arr & (bin_lo_person >= above_lo) & (bin_lo_person < hi_cap)
            hit_net = seg_arr & (bin_lo_person >= below_lo) & (bin_lo_person < hi_cap)

            dA_k, se_A_k, p_A_k = psu_window_delta_k_se_w(wap_df, hit_abv, weight_col)
            dN_k, se_N_k, p_N_k = psu_window_delta_k_se_w(wap_df, hit_net, weight_col)
            dN_ep, se_N_ep, p_N_ep = fast_wls_two_period(hit_net.astype(np.float64) * 100.0, post_vec_wap, w_wap, cl_wap)

            rows.append({
                "weight": weight_col,
                "segment": seg_code,
                "upper_cap_cop": int(hi_cap),
                "missing_mass_k": round(dB_k, 1),
                "excess_mass_k": round(dA_k, 1),
                "net_change_k": round(dN_k, 1),
                "se_net_k": round(se_N_k, 1),
                "p_net_k": round(p_N_k, 4),
                "net_change_epop_pp": round(dN_ep, 3),
                "se_net_epop_pp": round(se_N_ep, 3),
                "p_net_epop_pp": round(p_N_ep, 4),
                "excess_to_missing_ratio_k": round(-dA_k / dB_k, 3) if dB_k < 0 else np.nan,
            })
    return pd.DataFrame(rows)


# =============================================================================
# CELLS WITHOUT EDUCATION TWFE (age4 x sex2 x dom25, PET 18+, 2024Q1-2026Q3)
# =============================================================================
class FWLClusterResult:
    def __init__(self, params, bse, pvalues, vcov, nobs, n_clusters, rsquared):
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
    data: pd.DataFrame, y_col: str, x_cols: list[str], weight_col: str, cluster_col: str,
    cell_col: str = "cell_id", time_col: str = "QTR"
) -> FWLClusterResult:
    n = len(data)
    y = data[y_col].to_numpy(dtype=np.float64)
    w = data[weight_col].to_numpy(dtype=np.float64)
    q_dummies = pd.get_dummies(data[time_col], drop_first=True, dtype=np.float64)
    z_names = list(x_cols) + [f"Q_{c}" for c in q_dummies.columns]
    Z = np.column_stack([data[x_cols].to_numpy(dtype=np.float64), q_dummies.to_numpy(dtype=np.float64)])

    cell_codes, cell_uniques = pd.factorize(data[cell_col], sort=False)
    n_cells = len(cell_uniques)
    cell_counts = np.bincount(cell_codes, minlength=n_cells).astype(np.float64)
    y_dm = y - (np.bincount(cell_codes, weights=y, minlength=n_cells) / cell_counts)[cell_codes]
    Z_dm = np.empty_like(Z)
    for j in range(Z.shape[1]):
        Z_dm[:, j] = Z[:, j] - (np.bincount(cell_codes, weights=Z[:, j], minlength=n_cells) / cell_counts)[cell_codes]

    sw = np.sqrt(w)
    Zw = Z_dm * sw[:, None]
    yw = y_dm * sw
    ZtWZ = Zw.T @ Zw
    beta = np.linalg.solve(ZtWZ, Zw.T @ yw)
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
    scale = (G / (G - 1.0)) * ((n - 1.0) / (n - (k + n_cells)))
    V = scale * (bread @ meat @ bread)
    se = np.sqrt(np.diag(V))
    pvals = 2.0 * stats.norm.sf(np.abs(beta / se))
    return FWLClusterResult(
        params=pd.Series(beta, index=z_names),
        bse=pd.Series(se, index=z_names),
        pvalues=pd.Series(pvals, index=z_names),
        vcov=pd.DataFrame(V, index=z_names, columns=z_names),
        nobs=n, n_clusters=G, rsquared=r2,
    )


OUTCOMES_NO_EDU = [
    ("log_real_hw_oci", "Log salario real por hora (ocupados)"),
    ("log_real_hw_asal", "Log salario real por hora (asalariados priv.)"),
    ("occ_pet_pp", "Tasa de ocupación total (OCI/PET, pp)"),
    ("log_pet", "Log(PET 18+ mensual)"),
    ("asal_priv_pet_pp", "Asalariados privados / PET (pp)"),
    ("log_asal_priv", "Log(asalariados privados)"),
    ("asal_priv_form_pet_pp", "Asalariados privados formales / PET (pp)"),
    ("asal_priv_inf_pet_pp", "Asalariados privados informales / PET (pp)"),
    ("indep_pet_pp", "Cuentapropistas e independientes / PET (pp)"),
    ("indep_inf_pet_pp", "Cuentapropistas informales / PET (pp)"),
    ("indep_pens_cotiz_pet_pp", "Independientes cotizantes pensión / PET (pp)"),
    ("indep_form_dane_pet_pp", "Independientes formales DANE / PET (pp)"),
    ("otros_oci_pet_pp", "Otros ocupados / PET (pp)"),
    ("desoc_pet_pp", "Desocupación / PET (pp)"),
    ("inact_pet_pp", "Inactividad / PET (pp)"),
    ("mean_hours_oci", "Horas habituales medias P6800 (ocupados)"),
    ("mean_hours_asal", "Horas habituales medias P6800 (asalariados priv.)"),
]


def run_cells_no_edu_for_weight(df18: pd.DataFrame, weight_col: str, weight_label: str) -> tuple[list[dict], pd.DataFrame]:
    g_df = df18.copy()
    w = g_df[weight_col].to_numpy(dtype=np.float64)

    is_oci = (g_df["OCI"] == 1).to_numpy()
    is_dsi = (g_df["DSI"] == 1).to_numpy()
    is_ini = (g_df["FFT"] == 1).to_numpy()
    assert np.all((is_oci.astype(int) + is_dsi.astype(int) + is_ini.astype(int)) == 1)

    p6430 = g_df["P6430"].to_numpy()
    pens = g_df["PENSION_COTIZ"].fillna(0).to_numpy()
    fdane = g_df["FORMAL_DANE"].fillna(0).to_numpy()

    g_df["w_pet"] = w
    g_df["w_oci"] = np.where(is_oci, w, 0.0)
    g_df["w_dsi"] = np.where(is_dsi, w, 0.0)
    g_df["w_ini"] = np.where(is_ini, w, 0.0)

    is_asal = is_oci & (p6430 == 1)
    is_asal_form = is_asal & (pens == 1)
    is_asal_inf = is_asal & (pens == 0)
    is_indep = is_oci & np.isin(p6430, [4, 5])
    is_indep_inf = is_indep & (pens == 0)
    is_indep_pens = is_indep & (pens == 1)
    is_indep_fdane = is_indep & (fdane == 1)
    is_otros_oci = is_oci & (~is_asal) & (~is_indep)

    g_df["w_asal"] = np.where(is_asal, w, 0.0)
    g_df["w_asal_form"] = np.where(is_asal_form, w, 0.0)
    g_df["w_asal_inf"] = np.where(is_asal_inf, w, 0.0)
    g_df["w_indep"] = np.where(is_indep, w, 0.0)
    g_df["w_indep_inf"] = np.where(is_indep_inf, w, 0.0)
    g_df["w_indep_pens"] = np.where(is_indep_pens, w, 0.0)
    g_df["w_indep_fdane"] = np.where(is_indep_fdane, w, 0.0)
    g_df["w_otros_oci"] = np.where(is_otros_oci, w, 0.0)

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

    ing = g_df["INGLABO"].to_numpy(dtype=np.float64)
    m_ing_pos = np.isfinite(ing) & (ing > 0)
    in_bite25 = (ing >= 0.95 * SMMLV_2025) & (ing < SMMLV_2026)
    gt44 = np.isfinite(hrs) & (hrs > 44.0)

    g_df["w_oci_ing"] = np.where(is_oci & m_ing_pos, w, 0.0)
    g_df["w_asal_ing"] = np.where(is_asal & m_ing_pos, w, 0.0)
    g_df["w_bite25_emp"] = np.where(is_oci & m_ing_pos & in_bite25, w, 0.0)
    g_df["w_bite25_asal"] = np.where(is_asal & m_ing_pos & in_bite25, w, 0.0)
    g_df["w_ley_emp"] = np.where(is_oci & gt44, w, 0.0)

    # Predetermined 2025 cell metadata
    sub25 = g_df[g_df["PER"] == 2025]
    ag25 = sub25.groupby("cell_id", sort=True).agg(
        n_2025=("w_pet", "size"),
        w_pet=("w_pet", "sum"),
        w_oci=("w_oci", "sum"),
        w_oci_ing=("w_oci_ing", "sum"),
        w_asal_ing=("w_asal_ing", "sum"),
        w_bite25_emp=("w_bite25_emp", "sum"),
        w_bite25_asal=("w_bite25_asal", "sum"),
        w_ley_emp=("w_ley_emp", "sum"),
    )
    assert (ag25["n_2025"] >= 250).all(), f"Cell < 250 obs: {ag25['n_2025'].min()}"
    meta25 = pd.DataFrame(index=ag25.index)
    meta25["n_2025"] = ag25["n_2025"]
    meta25["pet_2025_mo"] = ag25["w_pet"] / 12.0
    meta25["bite_2025_emp"] = ag25["w_bite25_emp"] / ag25["w_oci_ing"]
    meta25["bite_2025_asal"] = ag25["w_bite25_asal"] / ag25["w_asal_ing"]
    meta25["ley_exp_2025"] = ag25["w_ley_emp"] / ag25["w_oci"]
    meta25["dom"] = g_df.groupby("cell_id")["dom25"].first()
    meta25 = meta25.reset_index()

    # Cell x Quarter panel
    q_agg = g_df.groupby(["cell_id", "QTR"], sort=True).agg(
        w_pet=("w_pet", "sum"),
        w_oci=("w_oci", "sum"),
        w_dsi=("w_dsi", "sum"),
        w_ini=("w_ini", "sum"),
        w_asal=("w_asal", "sum"),
        w_asal_form=("w_asal_form", "sum"),
        w_asal_inf=("w_asal_inf", "sum"),
        w_indep=("w_indep", "sum"),
        w_indep_inf=("w_indep_inf", "sum"),
        w_indep_pens=("w_indep_pens", "sum"),
        w_indep_fdane=("w_indep_fdane", "sum"),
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
    q_agg["log_pet"] = np.log(q_agg["pet_mo"])
    q_agg["asal_priv_mo"] = q_agg["w_asal"] / 3.0
    q_agg["log_asal_priv"] = np.where(q_agg["asal_priv_mo"] > 0, np.log(q_agg["asal_priv_mo"]), np.nan)

    q_agg["occ_pet_pp"] = q_agg["w_oci"] / q_agg["w_pet"] * 100.0
    q_agg["desoc_pet_pp"] = q_agg["w_dsi"] / q_agg["w_pet"] * 100.0
    q_agg["inact_pet_pp"] = q_agg["w_ini"] / q_agg["w_pet"] * 100.0

    q_agg["asal_priv_pet_pp"] = q_agg["w_asal"] / q_agg["w_pet"] * 100.0
    q_agg["asal_priv_form_pet_pp"] = q_agg["w_asal_form"] / q_agg["w_pet"] * 100.0
    q_agg["asal_priv_inf_pet_pp"] = q_agg["w_asal_inf"] / q_agg["w_pet"] * 100.0

    q_agg["indep_pet_pp"] = q_agg["w_indep"] / q_agg["w_pet"] * 100.0
    q_agg["indep_inf_pet_pp"] = q_agg["w_indep_inf"] / q_agg["w_pet"] * 100.0
    q_agg["indep_pens_cotiz_pet_pp"] = q_agg["w_indep_pens"] / q_agg["w_pet"] * 100.0
    q_agg["indep_form_dane_pet_pp"] = q_agg["w_indep_fdane"] / q_agg["w_pet"] * 100.0
    q_agg["otros_oci_pet_pp"] = q_agg["w_otros_oci"] / q_agg["w_pet"] * 100.0

    hw_oci = np.where(q_agg["whw_oci_den"] > 0, q_agg["whw_oci_num"] / q_agg["whw_oci_den"], np.nan)
    hw_asal = np.where(q_agg["whw_asal_den"] > 0, q_agg["whw_asal_num"] / q_agg["whw_asal_den"], np.nan)
    q_agg["log_real_hw_oci"] = np.where(hw_oci > 0, np.log(hw_oci), np.nan)
    q_agg["log_real_hw_asal"] = np.where(hw_asal > 0, np.log(hw_asal), np.nan)
    q_agg["mean_hours_oci"] = np.where(q_agg["whrs_oci_den"] > 0, q_agg["whrs_oci_num"] / q_agg["whrs_oci_den"], np.nan)
    q_agg["mean_hours_asal"] = np.where(q_agg["whrs_asal_den"] > 0, q_agg["whrs_asal_num"] / q_agg["whrs_asal_den"], np.nan)

    # Accounting assertions
    assert np.allclose(q_agg["occ_pet_pp"] + q_agg["desoc_pet_pp"] + q_agg["inact_pet_pp"], 100.0, atol=1e-9)
    assert np.allclose(q_agg["asal_priv_pet_pp"] + q_agg["indep_pet_pp"] + q_agg["otros_oci_pet_pp"], q_agg["occ_pet_pp"], atol=1e-9)
    assert np.allclose(q_agg["indep_inf_pet_pp"] + q_agg["indep_pens_cotiz_pet_pp"], q_agg["indep_pet_pp"], atol=1e-9)

    panel = q_agg.merge(meta25, on="cell_id", how="left")
    assert len(panel) == panel["cell_id"].nunique() * panel["QTR"].nunique() == 200 * 11

    # Exposure IQR
    v = meta25["bite_2025_emp"].to_numpy(dtype=np.float64)
    wt = meta25["pet_2025_mo"].to_numpy(dtype=np.float64)
    wp25, wp75 = weighted_quantile_interp(v, [0.25, 0.75], wt)
    iqr_w = float(wp75 - wp25)

    panel["post_s1_26"] = panel["QTR"].isin(["2026Q1", "2026Q2"]).astype(float)
    panel["post_t3_26"] = (panel["QTR"] == "2026Q3").astype(float)
    panel["post_26_all"] = (panel["PER"] == 2026).astype(float)

    panel["tr_s1"] = panel["bite_2025_emp"] * panel["post_s1_26"]
    panel["tr_t3"] = panel["bite_2025_emp"] * panel["post_t3_26"]
    panel["tr_all"] = panel["bite_2025_emp"] * panel["post_26_all"]

    panel["ley_s1"] = panel["ley_exp_2025"] * panel["post_s1_26"]
    panel["ley_t3"] = panel["ley_exp_2025"] * panel["post_t3_26"]
    panel["ley_all"] = panel["ley_exp_2025"] * panel["post_26_all"]

    # Event study setup for pretrend F-test
    qtrs = sorted(panel["QTR"].unique())
    ref_q = "2025Q4"
    es_qtrs = [q for q in qtrs if q != ref_q]
    pre_qtrs = [q for q in es_qtrs if q < "2026Q1"]
    es_tr, es_ley = [], []
    for q in es_qtrs:
        ind = (panel["QTR"] == q).astype(float)
        panel[f"es_q_{q}"] = panel["bite_2025_emp"] * ind
        panel[f"ley_q_{q}"] = panel["ley_exp_2025"] * ind
        es_tr.append(f"es_q_{q}")
        es_ley.append(f"ley_q_{q}")
    pre_cols = [f"es_q_{q}" for q in pre_qtrs]

    p25_sub = panel[panel["PER"] == 2025]
    rows = []
    betas_all = {}
    for y_col, y_lbl in OUTCOMES_NO_EDU:
        sub = panel.dropna(subset=[y_col, "bite_2025_emp", "ley_exp_2025", "pet_2025_mo"]).copy()
        bm = float(np.average(p25_sub[y_col].dropna(), weights=p25_sub.loc[p25_sub[y_col].notna(), "pet_2025_mo"]))

        m_cell = fit_twfe_fwl(sub, y_col, ["tr_s1", "tr_t3", "ley_s1", "ley_t3"], "pet_2025_mo", "cell_id")
        m_cell_p = fit_twfe_fwl(sub, y_col, ["tr_all", "ley_all"], "pet_2025_mo", "cell_id")
        m_dom_p = fit_twfe_fwl(sub, y_col, ["tr_all", "ley_all"], "pet_2025_mo", "dom")
        m_es = fit_twfe_fwl(sub, y_col, es_tr + es_ley, "pet_2025_mo", "cell_id")
        f_pre, p_pre = m_es.f_test_zero(pre_cols)

        b_s1 = float(m_cell.params["tr_s1"])
        b_t3 = float(m_cell.params["tr_t3"])
        b_all = float(m_cell_p.params["tr_all"])
        betas_all[y_col] = b_all

        rows.append({
            "weight": weight_col,
            "weight_label": weight_label,
            "outcome": y_col,
            "outcome_label": y_lbl,
            "n_obs": int(m_cell.nobs),
            "n_cells": int(sub["cell_id"].nunique()),
            "base_mean_2025": round(bm, 4),
            "bite_w_iqr": round(iqr_w, 4),
            "beta_S1_2026": round(b_s1, 4),
            "se_cell_S1": round(float(m_cell.bse["tr_s1"]), 4),
            "p_cell_S1": round(float(m_cell.pvalues["tr_s1"]), 4),
            "beta_T3_2026": round(b_t3, 4),
            "se_cell_T3": round(float(m_cell.bse["tr_t3"]), 4),
            "p_cell_T3": round(float(m_cell.pvalues["tr_t3"]), 4),
            "beta_2026_total": round(b_all, 4),
            "se_cell_2026": round(float(m_cell_p.bse["tr_all"]), 4),
            "p_cell_2026": round(float(m_cell_p.pvalues["tr_all"]), 4),
            "se_dom_2026": round(float(m_dom_p.bse["tr_all"]), 4),
            "p_dom_2026": round(float(m_dom_p.pvalues["tr_all"]), 4),
            "iqr_eff_2026": round(b_all * iqr_w, 4),
            "pretrend_F": round(f_pre, 3),
            "pretrend_p": round(p_pre, 4),
            "r2_split": round(float(m_cell.rsquared), 4),
        })

    assert abs(betas_all["occ_pet_pp"] + betas_all["desoc_pet_pp"] + betas_all["inact_pet_pp"]) < 1e-6
    assert abs(betas_all["asal_priv_pet_pp"] + betas_all["indep_pet_pp"] + betas_all["otros_oci_pet_pp"] - betas_all["occ_pet_pp"]) < 1e-6
    assert abs(betas_all["indep_inf_pet_pp"] + betas_all["indep_pens_cotiz_pet_pp"] - betas_all["indep_pet_pp"]) < 1e-6

    return rows, panel


# =============================================================================
# STEP 2: MAIN EVALUATION ACROSS ALL 6 CORE BRIEF RESULTS
# =============================================================================
def run_parte_3() -> None:
    cpi = pd.read_csv(CPI_CSV)
    cpi_map = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    cols = [
        "YEAR_MONTH", "PER", "MES", "DIRECTORIO", "SECUENCIA_P", "ORDEN",
        "AREA", "CLASE", "DPTO", "FEX_C18",
        "P6040", "P3271", "P3042",
        "OCI", "DSI", "FFT", "INGLABO", "P6430", "P6800", "P6920",
        "PENSION_COTIZ", "FORMAL_DANE",
    ]
    df = pd.read_parquet(PANEL_PATH, columns=cols)
    months = sorted(df["YEAR_MONTH"].unique())
    viv_all = load_vivienda_estrato(months)
    df = df.merge(viv_all, on=["YEAR_MONTH", "DIRECTORIO", "SECUENCIA_P"], how="left", validate="many_to_one")
    print(f"Loaded panel: {len(df):,} obs across {len(months)} months ({months[0]}..{months[-1]}).")

    df = build_reweighted_weights(df)
    df["CPI_DEC2025"] = df["YEAR_MONTH"].map(cpi_map)
    df["QTR"] = df["PER"].astype(str) + "Q" + (((df["MES"] - 1) // 3) + 1).astype(str)
    df["CL_KEY"] = (
        df["PER"].astype("int64") * 100_000_000_000
        + df["MES"].astype("int64") * 1_000_000_000
        + df["DIRECTORIO"].astype("int64")
    )

    weights_list = [
        ("FEX_C18", "Original (FEX_C18)"),
        ("FEX_DFL_EDU3", "DFL-Edu3 (age x sex x dom3)"),
        ("FEX_DFL_EDU25", "DFL-Edu25 (age x sex x dom25)"),
        ("FEX_RAKE_EDU_EST", "Raking Edu+Estrato (dom3)"),
    ]

    # Pre-filter subsets for Metrics 1, 2, 3, 4, 6-agg
    occ_pos = df[(df["OCI"] == 1) & df["INGLABO"].notna() & (df["INGLABO"] > 0)].copy()
    occ_pos["REAL_INGLABO"] = occ_pos["INGLABO"] / (occ_pos["CPI_DEC2025"] / 100.0)
    occ_pos["SMMLV"] = occ_pos["PER"].map(SMMLV)

    p25_pos = occ_pos[occ_pos["YEAR_MONTH"].between("2025-01", "2025-09")].copy()
    p26_pos = occ_pos[occ_pos["YEAR_MONTH"].between("2026-01", "2026-09")].copy()

    # Bunching Mar-Jun subset
    pre_m_b = ["2025-03", "2025-04", "2025-05", "2025-06"]
    post_m_b = ["2026-03", "2026-04", "2026-05", "2026-06"]
    b_sub = df[df["YEAR_MONTH"].isin(pre_m_b + post_m_b)].copy()
    b_sub["PERIOD_GRP"] = np.where(b_sub["YEAR_MONTH"].isin(pre_m_b), "pre", "post")

    # PET 15+ Jan-Sep for aggregate independents share of PET
    pet15_25 = df[(df["P6040"] >= 15) & df["YEAR_MONTH"].between("2025-01", "2025-09")].copy()
    pet15_26 = df[(df["P6040"] >= 15) & df["YEAR_MONTH"].between("2026-01", "2026-09")].copy()

    # PET 18+ for Cells without education (2024Q1-2026Q3)
    df18 = df[df["P6040"] >= 18].copy()
    df18["REAL_INGLABO"] = np.where(
        df18["INGLABO"].notna() & (df18["INGLABO"] > 0),
        df18["INGLABO"] / (df18["CPI_DEC2025"] / 100.0),
        np.nan,
    )
    df18["REAL_HOURLY_WAGE"] = np.where(
        df18["REAL_INGLABO"].notna() & (df18["P6800"] > 0),
        df18["REAL_INGLABO"] / (df18["P6800"] * 4.33),
        np.nan,
    )
    df18["age4"] = map_age4(df18["P6040"])
    df18["cell_id"] = df18["age4"] + "|" + df18["sex2"] + "|" + df18["dom25"]

    brief_rows = []
    cells_rows = []

    def add_brief_row(result_id, result_label, metric_unit, wcol, wlbl, val25, val26, diff, se=np.nan, pval=np.nan, extra=""):
        brief_rows.append({
            "result_id": result_id,
            "result_label": result_label,
            "unit": metric_unit,
            "weight": wcol,
            "weight_label": wlbl,
            "val_2025": round(val25, 4) if np.isfinite(val25) else np.nan,
            "val_2026": round(val26, 4) if np.isfinite(val26) else np.nan,
            "diff_or_beta": round(diff, 4) if np.isfinite(diff) else np.nan,
            "se": round(se, 4) if np.isfinite(se) else np.nan,
            "p_value": round(pval, 4) if np.isfinite(pval) else np.nan,
            "notes": extra,
        })

    # Loop over all 4 weights
    print("\n" + "=" * 90)
    print("STEP 2: COMPUTING ALL 6 CORE BRIEF RESULTS ACROSS ALL 4 WEIGHT SCHEMES")
    print("=" * 90)

    for wcol, wlbl in weights_list:
        w25 = p25_pos[wcol].to_numpy(dtype=np.float64)
        w26 = p26_pos[wcol].to_numpy(dtype=np.float64)
        cl25 = p25_pos["CL_KEY"].to_numpy()
        cl26 = p26_pos["CL_KEY"].to_numpy()
        r25 = p25_pos["REAL_INGLABO"].to_numpy(dtype=np.float64)
        r26 = p26_pos["REAL_INGLABO"].to_numpy(dtype=np.float64)
        ing25 = p25_pos["INGLABO"].to_numpy(dtype=np.float64)
        ing26 = p26_pos["INGLABO"].to_numpy(dtype=np.float64)
        sm25 = p25_pos["SMMLV"].to_numpy(dtype=np.float64)
        sm26 = p26_pos["SMMLV"].to_numpy(dtype=np.float64)

        # --- 1. Vara fija: REAL_INGLABO < 1,423,500 (pooled Jan-Sep, exact src/02 & fig01) ---
        y25_vf = (r25 < SMMLV_2025).astype(np.float64) * 100.0
        y26_vf = (r26 < SMMLV_2025).astype(np.float64) * 100.0
        v25_vf, _ = wls_mean_and_se(y25_vf, w25, cl25)
        v26_vf, _ = wls_mean_and_se(y26_vf, w26, cl26)
        d_vf, se_vf, p_vf, _ = wls_two_sample_diff(y25_vf, w25, cl25, y26_vf, w26, cl26)
        add_brief_row("1_vara_fija", "Vara fija (<$1.423.500 real dic-2025, Jan-Sep)", "pp (%)", wcol, wlbl, v25_vf, v26_vf, d_vf, se_vf, p_vf)

        # --- 2. Mediana ingreso laboral real ---
        # 2a. Mean of 9 monthly medians (matches 02_pradatos_vs_ossa_summary.csv +$219,836 / +$220k)
        meds25 = [weighted_quantile_step(g["REAL_INGLABO"].to_numpy(float), g[wcol].to_numpy(float), 0.5) for _, g in p25_pos.groupby("YEAR_MONTH")]
        meds26 = [weighted_quantile_step(g["REAL_INGLABO"].to_numpy(float), g[wcol].to_numpy(float), 0.5) for _, g in p26_pos.groupby("YEAR_MONTH")]
        m25_mean, m26_mean = float(np.mean(meds25)), float(np.mean(meds26))
        add_brief_row("2a_mediana_real_mensual", "Mediana ingreso laboral real (prom. 9 meses, Dec-2025 COP)", "COP", wcol, wlbl, m25_mean, m26_mean, m26_mean - m25_mean)
        # 2b. Pooled weighted median across Jan-Sep
        m25_pool = weighted_quantile_step(r25, w25, 0.5)
        m26_pool = weighted_quantile_step(r26, w26, 0.5)
        add_brief_row("2b_mediana_real_pooled", "Mediana ingreso laboral real (pooled Jan-Sep, Dec-2025 COP)", "COP", wcol, wlbl, m25_pool, m26_pool, m26_pool - m25_pool)

        # --- 3. % ocupados bajo SMMLV vigente ---
        # 3a. Strict nominal INGLABO < SMMLV
        y25_sm_st = (ing25 < sm25).astype(np.float64) * 100.0
        y26_sm_st = (ing26 < sm26).astype(np.float64) * 100.0
        v25_st, _ = wls_mean_and_se(y25_sm_st, w25, cl25)
        v26_st, _ = wls_mean_and_se(y26_sm_st, w26, cl26)
        d_st, se_st, p_st, _ = wls_two_sample_diff(y25_sm_st, w25, cl25, y26_sm_st, w26, cl26)
        add_brief_row("3a_bajo_smmlv_strict", "% ocupados < 100% SMMLV nominal vigente (pooled Jan-Sep)", "pp (%)", wcol, wlbl, v25_st, v26_st, d_st, se_st, p_st)

        # 3b. exact_lt_pct (INGLABO < SMMLV - 1000, mean of 9 months matching 02_pradatos_vs_ossa_summary.csv)
        m25_ex = [float(np.sum(g[wcol][g["INGLABO"] < g["SMMLV"] - 1000.0]) / np.sum(g[wcol]) * 100.0) for _, g in p25_pos.groupby("YEAR_MONTH")]
        m26_ex = [float(np.sum(g[wcol][g["INGLABO"] < g["SMMLV"] - 1000.0]) / np.sum(g[wcol]) * 100.0) for _, g in p26_pos.groupby("YEAR_MONTH")]
        v25_ex_m, v26_ex_m = float(np.mean(m25_ex)), float(np.mean(m26_ex))
        y25_ex = (ing25 < sm25 - 1000.0).astype(np.float64) * 100.0
        y26_ex = (ing26 < sm26 - 1000.0).astype(np.float64) * 100.0
        _, se_ex, p_ex, _ = wls_two_sample_diff(y25_ex, w25, cl25, y26_ex, w26, cl26)
        add_brief_row("3b_bajo_smmlv_tol1k", "% ocupados < SMMLV - $1.000 (prom. 9 meses, src/02 exact_lt_pct)", "pp (%)", wcol, wlbl, v25_ex_m, v26_ex_m, v26_ex_m - v25_ex_m, se_ex, p_ex)

        # 3c. b5_lt_pct (INGLABO < 0.95 * SMMLV, mean of 9 months matching 02_pradatos_vs_ossa_summary.csv)
        m25_b5 = [float(np.sum(g[wcol][g["INGLABO"] < 0.95 * g["SMMLV"]]) / np.sum(g[wcol]) * 100.0) for _, g in p25_pos.groupby("YEAR_MONTH")]
        m26_b5 = [float(np.sum(g[wcol][g["INGLABO"] < 0.95 * g["SMMLV"]]) / np.sum(g[wcol]) * 100.0) for _, g in p26_pos.groupby("YEAR_MONTH")]
        v25_b5_m, v26_b5_m = float(np.mean(m25_b5)), float(np.mean(m26_b5))
        y25_b5 = (ing25 < 0.95 * sm25).astype(np.float64) * 100.0
        y26_b5 = (ing26 < 0.95 * sm26).astype(np.float64) * 100.0
        _, se_b5, p_b5, _ = wls_two_sample_diff(y25_b5, w25, cl25, y26_b5, w26, cl26)
        add_brief_row("3c_bajo_95_smmlv", "% ocupados < 95% SMMLV vigente (prom. 9 meses, src/02 b5_lt_pct)", "pp (%)", wcol, wlbl, v25_b5_m, v26_b5_m, v26_b5_m - v25_b5_m, se_b5, p_b5)

        # --- 4. Bunching Cengiz et al. (Mar-Jun 2025 vs Mar-Jun 2026) ---
        bdf = compute_bunching_for_weight(b_sub, wcol)
        for seg in ("formal_pension", "all_occupied", "informal_pension"):
            for cap in (2_150_000, 2_500_000, 2_800_000):
                row_b = bdf[(bdf["segment"] == seg) & (bdf["upper_cap_cop"] == cap)].iloc[0]
                cap_str = f"{cap/1e6:.2f}M"
                add_brief_row(
                    f"4_bunching_{seg}_{cap_str}_k",
                    f"Bunching {seg} tope ${cap_str} (balance neto miles)",
                    "miles", wcol, wlbl,
                    row_b["missing_mass_k"], row_b["excess_mass_k"], row_b["net_change_k"],
                    row_b["se_net_k"], row_b["p_net_k"],
                    extra=f"ratio={row_b['excess_to_missing_ratio_k']}; epop_pp={row_b['net_change_epop_pp']}"
                )
                add_brief_row(
                    f"4_bunching_{seg}_{cap_str}_epop",
                    f"Bunching {seg} tope ${cap_str} (balance neto pp PET)",
                    "pp PET", wcol, wlbl,
                    np.nan, np.nan, row_b["net_change_epop_pp"],
                    row_b["se_net_epop_pp"], row_b["p_net_epop_pp"],
                    extra=f"net_k={row_b['net_change_k']}"
                )

        # --- 5 & 6b. Cells WITHOUT Education (200 cells: age4 x sex2 x dom25, PET 18+, 2024Q1-2026Q3) ---
        c_rows, _ = run_cells_no_edu_for_weight(df18, wcol, wlbl)
        cells_rows.extend(c_rows)
        c_df_w = pd.DataFrame(c_rows)
        for oc in ("log_real_hw_oci", "log_real_hw_asal", "occ_pet_pp", "log_pet",
                   "asal_priv_pet_pp", "indep_pet_pp", "indep_pens_cotiz_pet_pp", "indep_form_dane_pet_pp"):
            r_oc = c_df_w[c_df_w["outcome"] == oc].iloc[0]
            add_brief_row(
                f"5_cells_no_edu_{oc}",
                f"Celdas sin edu (N=200): {oc} (beta 2026)",
                "beta", wcol, wlbl,
                r_oc["base_mean_2025"], np.nan, r_oc["beta_2026_total"],
                r_oc["se_cell_2026"], r_oc["p_cell_2026"],
                extra=f"S1={r_oc['beta_S1_2026']}(p={r_oc['p_cell_S1']}); T3={r_oc['beta_T3_2026']}(p={r_oc['p_cell_T3']}); p_dom={r_oc['p_dom_2026']}"
            )

        # --- 6a. Aggregate Independientes cotizantes (Jan-Sep 2025 vs 2026) ---
        m_ip_25 = ((pet15_25["OCI"] == 1) & pet15_25["P6430"].isin([4, 5]) & (pet15_25["PENSION_COTIZ"] == 1)).to_numpy(dtype=np.float64)
        m_ip_26 = ((pet15_26["OCI"] == 1) & pet15_26["P6430"].isin([4, 5]) & (pet15_26["PENSION_COTIZ"] == 1)).to_numpy(dtype=np.float64)
        w15_25 = pet15_25[wcol].to_numpy(dtype=np.float64)
        w15_26 = pet15_26[wcol].to_numpy(dtype=np.float64)
        k_ip_25 = float(np.sum(w15_25 * m_ip_25) / 9.0 / 1000.0)
        k_ip_26 = float(np.sum(w15_26 * m_ip_26) / 9.0 / 1000.0)
        d_ip_pp, se_ip_pp, p_ip_pp, _ = wls_two_sample_diff(
            m_ip_25 * 100.0, w15_25, pet15_25["CL_KEY"].to_numpy(),
            m_ip_26 * 100.0, w15_26, pet15_26["CL_KEY"].to_numpy(),
        )
        v25_ip_pp, _ = wls_mean_and_se(m_ip_25 * 100.0, w15_25, pet15_25["CL_KEY"].to_numpy())
        v26_ip_pp, _ = wls_mean_and_se(m_ip_26 * 100.0, w15_26, pet15_26["CL_KEY"].to_numpy())
        add_brief_row("6a_indep_cotiz_agg_k", "Independientes cotizantes pension (miles, prom. Jan-Sep)", "miles", wcol, wlbl, k_ip_25, k_ip_26, k_ip_26 - k_ip_25)
        add_brief_row("6b_indep_cotiz_agg_pet_pp", "Independientes cotizantes pension / PET 15+ (Jan-Sep)", "pp PET", wcol, wlbl, v25_ip_pp, v26_ip_pp, d_ip_pp, se_ip_pp, p_ip_pp)

        m_if_25 = ((pet15_25["OCI"] == 1) & pet15_25["P6430"].isin([4, 5]) & (pet15_25["FORMAL_DANE"] == 1)).to_numpy(dtype=np.float64)
        m_if_26 = ((pet15_26["OCI"] == 1) & pet15_26["P6430"].isin([4, 5]) & (pet15_26["FORMAL_DANE"] == 1)).to_numpy(dtype=np.float64)
        k_if_25 = float(np.sum(w15_25 * m_if_25) / 9.0 / 1000.0)
        k_if_26 = float(np.sum(w15_26 * m_if_26) / 9.0 / 1000.0)
        d_if_pp, se_if_pp, p_if_pp, _ = wls_two_sample_diff(
            m_if_25 * 100.0, w15_25, pet15_25["CL_KEY"].to_numpy(),
            m_if_26 * 100.0, w15_26, pet15_26["CL_KEY"].to_numpy(),
        )
        v25_if_pp, _ = wls_mean_and_se(m_if_25 * 100.0, w15_25, pet15_25["CL_KEY"].to_numpy())
        v26_if_pp, _ = wls_mean_and_se(m_if_26 * 100.0, w15_26, pet15_26["CL_KEY"].to_numpy())
        add_brief_row("6c_indep_fdane_agg_k", "Independientes formales DANE (miles, prom. Jan-Sep)", "miles", wcol, wlbl, k_if_25, k_if_26, k_if_26 - k_if_25)
        add_brief_row("6d_indep_fdane_agg_pet_pp", "Independientes formales DANE / PET 15+ (Jan-Sep)", "pp PET", wcol, wlbl, v25_if_pp, v26_if_pp, d_if_pp, se_if_pp, p_if_pp)

    brief_df = pd.DataFrame(brief_rows)
    orig_map = brief_df[brief_df["weight"] == "FEX_C18"].set_index("result_id")["diff_or_beta"].to_dict()
    brief_df["orig_diff_or_beta"] = brief_df["result_id"].map(orig_map)
    brief_df["pct_change_vs_orig"] = np.where(
        brief_df["orig_diff_or_beta"].abs() > 1e-9,
        (brief_df["diff_or_beta"] - brief_df["orig_diff_or_beta"]) / brief_df["orig_diff_or_beta"].abs() * 100.0,
        np.nan,
    ).round(2)

    cells_df = pd.DataFrame(cells_rows)

    brief_df.to_csv(OUT_TABLES / "09_p3_reweighting_brief_results.csv", index=False)
    cells_df.to_csv(OUT_TABLES / "09_p3_cells_no_edu_twfe.csv", index=False)

    # Assertions verifying baseline reproduction
    b_vf = brief_df[(brief_df["result_id"] == "1_vara_fija") & (brief_df["weight"] == "FEX_C18")].iloc[0]
    assert abs(b_vf["val_2025"] - 44.9142) < 0.01 and abs(b_vf["val_2026"] - 38.7127) < 0.01
    b_med = brief_df[(brief_df["result_id"] == "2a_mediana_real_mensual") & (brief_df["weight"] == "FEX_C18")].iloc[0]
    assert abs(b_med["diff_or_beta"] - 219836.0) < 10.0
    b_bun = brief_df[(brief_df["result_id"] == "4_bunching_formal_pension_2.15M_k") & (brief_df["weight"] == "FEX_C18")].iloc[0]
    assert abs(b_bun["diff_or_beta"] - (-700.2)) < 0.2
    b_ind = brief_df[(brief_df["result_id"] == "6a_indep_cotiz_agg_k") & (brief_df["weight"] == "FEX_C18")].iloc[0]
    assert abs(b_ind["diff_or_beta"] - 171.73) < 0.1

    print("\n--- BASELINE VERIFICATION PASSED ---")
    print("\n--- SUMMARY OF BRIEF RESULTS ACROSS 4 WEIGHTS ---")
    piv = brief_df.pivot(index="result_id", columns="weight", values="diff_or_beta")[
        ["FEX_C18", "FEX_DFL_EDU3", "FEX_DFL_EDU25", "FEX_RAKE_EDU_EST"]
    ]
    print(piv.to_string())

    print("\n--- CELLS WITHOUT EDUCATION (N=200: age4 x sex2 x dom25) KEY OUTCOMES ---")
    key_oc = ["log_real_hw_oci", "log_real_hw_asal", "occ_pet_pp", "log_pet",
              "asal_priv_pet_pp", "indep_pet_pp", "indep_pens_cotiz_pet_pp", "indep_form_dane_pet_pp"]
    sub_c = cells_df[cells_df["outcome"].isin(key_oc)][
        ["weight", "outcome", "beta_2026_total", "se_cell_2026", "p_cell_2026", "p_dom_2026", "beta_S1_2026", "beta_T3_2026", "pretrend_p"]
    ]
    print(sub_c.to_string(index=False))

    make_editorial_chart(brief_df, cells_df)
    print("\nSaved tables and chart successfully.")


def make_editorial_chart(brief_df: pd.DataFrame, cells_df: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 6.3), facecolor=CREAM)
    fig.subplots_adjust(left=0.075, right=0.975, top=0.68, bottom=0.14, wspace=0.52)

    x_left, x_right = 0.075, 0.975
    fig.text(
        x_left, 0.955, "COLOMBIA · AUDITORÍA DE PONDERACIÓN GEIH 2026 (DFL Y RAKING)",
        fontsize=8.4, fontweight="bold", color=MUTED, ha="left", va="top",
    )
    fig.text(
        x_left, 0.916,
        "Los 6 resultados centrales sobreviven al reponderar educación y estrato de 2026",
        fontsize=13.5, fontweight="bold", color=TEXT, ha="left", va="top",
    )
    fig.text(
        x_left, 0.855,
        "Comparación entre factor DANE original (FEX_C18) y pesos contrafactuales 2026 fijados a la estructura de ene.–sep. 2025",
        fontsize=9.6, color=SUB, ha="left", va="top",
    )
    fig.text(
        x_left, 0.028,
        "Fuente: DANE, microdatos GEIH (2024-01 a 2026-09) + estrato P4030S1A1. Reponderación mensual preserva PET exacta por celda.",
        fontsize=7.7, color=MUTED, ha="left", va="bottom",
    )
    fig.text(
        x_right, 0.028, "@ordnungsrahmen",
        fontsize=8.5, fontweight="bold", color=MUTED, ha="right", va="bottom",
    )

    weights_cfg = [
        ("FEX_C18", "Original (FEX_C18)", NAVY, "o"),
        ("FEX_DFL_EDU3", "DFL Educación (3 dom.)", PALE, "s"),
        ("FEX_DFL_EDU25", "DFL Educación (25 dom.)", TEAL, "^"),
        ("FEX_RAKE_EDU_EST", "Raking Edu + Estrato", AMBER, "D"),
    ]

    # --- Panel A: Bunching Formal ($2.15M, $2.50M, $2.80M) + Vara fija / Mediana annotations ---
    ax1.set_facecolor(CREAM)
    for sp in ("top", "right", "left"):
        ax1.spines[sp].set_visible(False)
    ax1.spines["bottom"].set_color(GRID)
    ax1.yaxis.grid(True, color=GRID, linewidth=0.7)
    ax1.set_axisbelow(True)
    ax1.axhline(0.0, color=SLATE, linewidth=0.95, zorder=2)

    caps = [2_150_000, 2_500_000, 2_800_000]
    cap_lbls = ["$2,15M\n(tope estrecho)", "$2,50M\n(cubre derrame)", "$2,80M\n(techo amplio)"]
    x_a = np.arange(len(caps))
    offsets = [-0.15, -0.05, 0.05, 0.15]

    for (wcol, wlbl, col, mk), dx in zip(weights_cfg, offsets):
        vals, ses = [], []
        for c in caps:
            rid = f"4_bunching_formal_pension_{c/1e6:.2f}M_k"
            r = brief_df[(brief_df["result_id"] == rid) & (brief_df["weight"] == wcol)].iloc[0]
            vals.append(float(r["diff_or_beta"]))
            ses.append(float(r["se"]))
        vals = np.array(vals)
        ses = np.array(ses)
        ax1.errorbar(
            x_a + dx, vals, yerr=1.96 * ses, fmt=f"{mk}-", color=col,
            lw=1.7, ms=5.5, capsize=3.0, elinewidth=1.2, label=wlbl, zorder=4,
        )

    ax1.set_xticks(x_a)
    ax1.set_xticklabels(cap_lbls, fontsize=8.8, color=TEXT)
    ax1.set_ylim(-1020, 240)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, suffix=" mil")))
    ax1.tick_params(axis="y", colors=SUB, labelsize=8.8, length=0)
    ax1.tick_params(axis="x", colors=SUB, labelsize=8.8, length=0, pad=6)
    ax1.set_title(
        "A. Bunching Cengiz: balance neto formal (mar.–jun.)\n(miles de cotizantes a pensión, IC 95 %)",
        fontsize=9.8, fontweight="bold", color=TEXT, loc="left", pad=10,
    )

    vf_orig = brief_df[(brief_df["result_id"] == "1_vara_fija") & (brief_df["weight"] == "FEX_C18")]["diff_or_beta"].iloc[0]
    vf_rake = brief_df[(brief_df["result_id"] == "1_vara_fija") & (brief_df["weight"] == "FEX_RAKE_EDU_EST")]["diff_or_beta"].iloc[0]
    med_orig = brief_df[(brief_df["result_id"] == "2a_mediana_real_mensual") & (brief_df["weight"] == "FEX_C18")]["diff_or_beta"].iloc[0] / 1000.0
    med_rake = brief_df[(brief_df["result_id"] == "2a_mediana_real_mensual") & (brief_df["weight"] == "FEX_RAKE_EDU_EST")]["diff_or_beta"].iloc[0] / 1000.0
    ax1.text(
        0.97, 0.05,
        f"Vara fija (<$1,42M): {fmt_es(vf_orig, 2, sign=True, suffix=' pp')} orig. vs. {fmt_es(vf_rake, 2, sign=True, suffix=' pp')} raking\n"
        f"Mediana real: +{fmt_es(med_orig, 0, suffix='k')} orig. vs. +{fmt_es(med_rake, 0, suffix='k')} raking",
        transform=ax1.transAxes, ha="right", va="bottom", fontsize=7.8, color=TEXT,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=SHADE, edgecolor=GRID, lw=0.8),
    )

    # --- Panel B: 200 Cells WITHOUT Education (TWFE beta 2026) ---
    ax2.set_facecolor(CREAM)
    for sp in ("top", "right", "left"):
        ax2.spines[sp].set_visible(False)
    ax2.spines["bottom"].set_color(GRID)
    ax2.xaxis.grid(True, color=GRID, linewidth=0.7)
    ax2.set_axisbelow(True)
    ax2.axvline(0.0, color=SLATE, linewidth=0.95, zorder=2)

    oc_list = [
        ("indep_pens_cotiz_pet_pp", "Indep. cotizantes / PET (pp)"),
        ("indep_pet_pp", "Independientes total / PET (pp)"),
        ("asal_priv_pet_pp", "Asalariados priv. / PET (pp)"),
        ("occ_pet_pp", "Tasa de ocupación / PET (pp)"),
        ("log_real_hw_asal", "Salario real/hora asal. (×10)"),
    ]
    y_b = np.arange(len(oc_list))
    y_offsets = [0.21, 0.07, -0.07, -0.21]

    for (wcol, wlbl, col, mk), dy in zip(weights_cfg, y_offsets):
        vals, ses = [], []
        for oc, _ in oc_list:
            r = cells_df[(cells_df["outcome"] == oc) & (cells_df["weight"] == wcol)].iloc[0]
            mult = 10.0 if oc == "log_real_hw_asal" else 1.0
            vals.append(float(r["beta_2026_total"]) * mult)
            ses.append(float(r["se_cell_2026"]) * mult)
        vals = np.array(vals)
        ses = np.array(ses)
        ax2.errorbar(
            vals, y_b + dy, xerr=1.96 * ses, fmt=mk, color=col,
            ms=5.6, capsize=2.8, elinewidth=1.3, label=wlbl, zorder=4,
        )

    ax2.set_yticks(y_b)
    ax2.set_yticklabels([lbl for _, lbl in oc_list], fontsize=8.8, color=TEXT)
    ax2.set_ylim(-0.55, len(oc_list) - 0.45)
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, sign=True)))
    ax2.tick_params(axis="x", colors=SUB, labelsize=8.8, length=0, pad=6)
    ax2.tick_params(axis="y", colors=TEXT, labelsize=8.8, length=0, pad=8)
    ax2.set_title(
        "B. Celdas SIN educación (200 celdas edad × sexo × 25 dom.)\n(β TWFE 2026 por 100 pp de Bite_2025, IC 95 % por celda)",
        fontsize=9.8, fontweight="bold", color=TEXT, loc="left", pad=10,
    )

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.525, 0.805),
        ncol=4, frameon=False, fontsize=8.8,
    )

    out_path = OUT_CHARTS / "09_p3_reweighting_robustness.png"
    fig.savefig(out_path, dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)
    print(f"Chart exported: {out_path}")


# =============================================================================
# PARTE 2e: CONSOLIDATED VERDICT MATRIX (A: RECORDING vs. B: SAMPLE)
# =============================================================================

def run_parte_2e_verdict_matrix() -> pd.DataFrame:
    b2a = pd.read_csv(OUT_TABLES / "09_p2a_socioecon_breaks.csv")

    def _get2a(ind: str, geo: str = "23_ciudades", wt: str = "weighted"):
        r = b2a[(b2a["indicator"] == ind) & (b2a["geo"] == geo) & (b2a["weight"] == wt)].iloc[0]
        return float(r["delta_25_26"]), float(r["d_2026_01"]), float(r["t_2026_01"]), float(r["p_2026_01"]), str(r["supwald_break_month"])

    e46_d25, e46_d, e46_t, e46_p, e46_sw = _get2a("estrato_4_6_pct")
    apt_d25, apt_d, apt_t, apt_p, apt_sw = _get2a("viv_apartamento_pct")
    sub_d25, sub_d, sub_t, sub_p, sub_sw = _get2a("salud_subsidiado_pct")
    tc_d25, tc_d, tc_t, tc_p, tc_sw = _get2a("fin_s6_tarjeta_cred_pct")

    rows = [
        {
            "block": "2a. Socioeconómicos (Estrato 4-6, 23 ciudades)",
            "prediction_A_recording": "Sin cambio en 2026-01 (d ≈ 0)",
            "prediction_B_sample": "Salto positivo en 2026-01 (hogares de mayor estrato)",
            "observed_23cities_weighted": f"Δ25→26={e46_d25:+.2f} pp; escalón 2026-01 d={e46_d:+.2f} pp (t={e46_t:+.2f}, p={e46_p:.4f}, sup-Wald={e46_sw})",
            "observed_23cities_unweighted": "Δ25→26=+3.04 pp; escalón 2026-01 d=+4.21 pp (t=+8.68, p<0.0001, sup-Wald=2026-01)",
            "supports": "B (Cambio de muestra)",
        },
        {
            "block": "2a. Vivienda, salud y finanzas (23 ciudades)",
            "prediction_A_recording": "Sin cambio en apartamento, pisos, cuartos, tenencia, salud ni crédito",
            "prediction_B_sample": "Saltan hacia perfil urbano de mayor ingreso en 2026-01",
            "observed_23cities_weighted": f"Apto d={apt_d:+.2f} pp (p={apt_p:.3f}); Salud subsidiado d={sub_d:+.2f} pp (p={sub_p:.3f}); Tarjeta créd. d={tc_d:+.2f} pp (t={tc_t:+.2f}, sup-Wald={tc_sw}); Créd. viv. d=+2.20 pp (t=+4.60)",
            "observed_23cities_unweighted": "Apto d=+4.24 pp (t=+5.38); Salud contrib. d=+2.08 pp (t=+4.79); Subsidiado d=-2.61 pp (t=-5.93); Créd. viv. d=+1.75 pp (t=+6.58)",
            "supports": "B (Cambio de muestra)",
        },
        {
            "block": "2b. Ocupación CIUO-08 GG 1-3 (ocupados 35-60, 23 ciudades)",
            "prediction_A_recording": "No se mueve en el módulo Ocupados (d ≈ 0)",
            "prediction_B_sample": "Sube en 2026-01 junto con la educación",
            "observed_23cities_weighted": "33.25% → 36.10% (+2.86 pp); escalón 2026-01 d=+3.33 pp (t=+5.13, p<0.0001, sup-Wald=2026-02)",
            "observed_23cities_unweighted": "28.54% → 32.17% (+3.64 pp); escalón 2026-01 d=+4.22 pp (t=+9.31, p<0.0001, sup-Wald=2026-01)",
            "supports": "B (Cambio de muestra)",
        },
        {
            "block": "2c. Título P3043 y semestres P3042S1 (35-60, 23 ciudades)",
            "prediction_A_recording": "Salto solo en P3042 sin P3043; suben universitarios con pocos semestres y sin título",
            "prediction_B_sample": "P3043 sube en proporción similar; semestres y % sin título estables",
            "observed_23cities_weighted": "P3042(10-13) d=+3.66 pp (t=+6.72) y P3043(7-10) d=+3.52 pp (t=+7.05, sup-Wald=2026-01); semestres P3042=10 planos (9.46) y sin título plano (11.98%→11.86%, p=0.71)",
            "observed_23cities_unweighted": "P3042(10-13) d=+4.69 pp (t=+11.63) y P3043(7-10) d=+4.55 pp (t=+12.57); sin título plano (10.12%→10.08%, p=0.30)",
            "supports": "B (Cambio de muestra)",
        },
        {
            "block": "2d. Ingreso laboral real por educación (ocupados 35-60, 23 ciudades)",
            "prediction_A_recording": "Cae ingreso relativo de universitaria+ y sube el de <= bachillerato",
            "prediction_B_sample": "Ingresos relativos por nivel estables y sube el ingreso agregado",
            "observed_23cities_weighted": "Mediana total +18.23% ($1.62M→$1.92M); <=bach +16.01% (ratio 0.89→0.87, no sube); univ+ mediana -0.56% (ratio 2.43→2.04, -15.9%), media +4.58%",
            "observed_23cities_unweighted": "Mediana total +18.64%; <=bach +9.52% (ratio 0.93→0.86); univ+ mediana +13.71% (ratio 2.12→2.03, -4.15%, p=0.102 NS)",
            "supports": "Mixto / consistente con B + compresión salarial del +23% SMMLV",
        },
    ]
    df_v = pd.DataFrame(rows)
    df_v.to_csv(OUT_TABLES / "09_p2e_verdict_matrix.csv", index=False)
    print(f"Saved verdict matrix: {OUT_TABLES / '09_p2e_verdict_matrix.csv'}")
    return df_v


if __name__ == "__main__":
    run_parte_1()
    run_parte_2a()
    run_parte_2b_2c_2d()
    run_parte_2e_verdict_matrix()
    run_parte_3()
    print("\nALL STEP 9 SAMPLE-VS-RECORDING TESTS COMPLETED SUCCESSFULLY.")
