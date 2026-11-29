"""
Generador unificado de gráficos editoriales (estilo Ordnungsrahmen)
Columna: Salario mínimo 2026 — «Un mínimo de papel» (@ordnungsrahmen)
Workspace: C:\\dev\\geih\\
Exporta 5 PNG a 200 dpi en outputs/charts/editorial/

Lee directamente de outputs/tables/ y outputs/processed/geih_panel.parquet,
verifica toda la aritmética con assert y NO modifica ningún archivo previo.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.ticker import FuncFormatter

# --- Paleta editorial (azules sobre crema) ---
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
MINUS = "\u2212"

ROOT = Path(__file__).resolve().parents[1]
TABLES_DIR = ROOT / "outputs" / "tables"
PANEL_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
OUT_DIR = ROOT / "outputs" / "charts" / "editorial"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MESES_ES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic",
}


def pick_font() -> str:
    available = {f.name for f in fm.fontManager.ttflist}
    for candidate in ("Inter", "Roboto", "Liberation Sans", "DejaVu Sans"):
        if candidate in available:
            return candidate
    return "DejaVu Sans"


FONT = pick_font()


def _apply_style() -> None:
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


_apply_style()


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


def clean(ax, zero_line: bool = True, y_grid: bool = True, hide_y: bool = False) -> None:
    ax.set_facecolor(CREAM)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="x", colors=SUB, labelsize=9, length=0, pad=6)
    ax.tick_params(axis="y", colors=SUB, labelsize=9, length=0, pad=6)
    ax.xaxis.grid(False)
    if y_grid:
        ax.yaxis.grid(True, color=GRID, linewidth=0.7, linestyle="-")
        ax.set_axisbelow(True)
    else:
        ax.yaxis.grid(False)
    if zero_line:
        ax.axhline(0, color=SLATE, linewidth=0.95, zorder=2)
    if hide_y:
        ax.yaxis.set_visible(False)


def frame(
    kicker: str,
    title: str,
    subtitle: str,
    footer: str,
    figsize: tuple[float, float] = (10.0, 5.625),
    nrows: int = 1,
    ncols: int = 1,
    gridspec_kw: dict | None = None,
    margins: dict | None = None,
):
    fig, axes = plt.subplots(
        nrows, ncols, figsize=figsize, facecolor=CREAM, gridspec_kw=gridspec_kw
    )
    adj = dict(left=0.08, right=0.96, top=0.76, bottom=0.16, wspace=0.24)
    if margins:
        adj.update(margins)
    fig.subplots_adjust(**adj)

    x_left = adj["left"] if nrows == 1 and ncols == 1 and figsize[0] >= 9.5 else 0.06
    x_right = 0.96

    fig.text(
        x_left, 0.945, kicker.upper(), fontsize=8.3, fontweight="bold",
        color=MUTED, ha="left", va="top",
    )
    fig.text(
        x_left, 0.902, title, fontsize=13.4, fontweight="bold",
        color=TEXT, ha="left", va="top",
    )
    fig.text(
        x_left, 0.840, subtitle, fontsize=9.8, color=SUB, ha="left", va="top",
    )
    fig.text(
        x_left, 0.032, footer, fontsize=7.6, color=MUTED, ha="left", va="bottom",
    )
    fig.text(
        x_right, 0.032, "@ordnungsrahmen", fontsize=8.4, fontweight="bold",
        color=MUTED, ha="right", va="bottom",
    )
    return fig, axes


def save(fig, filename: str) -> Path:
    path = OUT_DIR / filename
    fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)
    print(f"Exportado: {path}")
    return path


# =============================================================================
# FIG 1 (Sección 2): Vara fija ($1.423.500 reales) vs. SMMLV nominal
# =============================================================================
def fig01_vara_fija() -> None:
    df = pd.read_csv(TABLES_DIR / "02_ossa_monthly_bands.csv").sort_values("YEAR_MONTH").reset_index(drop=True)
    assert len(df) == 33, f"Esperados 33 meses, encontrados {len(df)}"
    assert df["YEAR_MONTH"].iloc[0] == "2024-01" and df["YEAR_MONTH"].iloc[-1] == "2026-09"

    # Promedio ponderado ene.–sep. 2025 vs. ene.–sep. 2026 en la vara fija ($1.423.500 reales dic. 2025)
    m25 = df[df["YEAR_MONTH"].between("2025-01", "2025-09")]
    m26 = df[df["YEAR_MONTH"].between("2026-01", "2026-09")]
    v25 = float(m25["real_lt_1423k_k"].sum() / m25["w_pos_inglabo_k"].sum() * 100.0)
    v26 = float(m26["real_lt_1423k_k"].sum() / m26["w_pos_inglabo_k"].sum() * 100.0)
    diff_pp = v26 - v25
    diff_mill = float((m26["real_lt_1423k_k"].mean() - m25["real_lt_1423k_k"].mean()) / 1000.0)

    assert abs(v25 - 44.91) < 0.02, f"v25={v25:.4f}"
    assert abs(v26 - 38.71) < 0.02, f"v26={v26:.4f}"
    assert abs(diff_pp - (-6.20)) < 0.02, f"diff_pp={diff_pp:.4f}"
    assert abs(diff_mill - (-1.16)) < 0.02, f"diff_mill={diff_mill:.4f}"

    x = np.arange(len(df))
    idx_jan26 = int(df.index[df["YEAR_MONTH"] == "2026-01"][0])

    fig, ax = frame(
        kicker="COLOMBIA · DISTRIBUCIÓN DE INGRESOS LABORALES (2024–2026)",
        title="Con una vara fija, cayó la proporción de ocupados debajo del antiguo mínimo",
        subtitle="Ocupados con ingreso laboral positivo por debajo de cada umbral (% mensual, ene. 2024 – sep. 2026)",
        footer="Fuente: DANE, microdatos GEIH (ene. 2024 – sep. 2026) deflactados con IPC oficial a dic. 2025. Cálculos propios.",
        figsize=(10.2, 5.625),
        margins=dict(left=0.07, right=0.96, top=0.76, bottom=0.16),
    )
    clean(ax, zero_line=False)

    # Sombreado sutil del periodo 2026 (ene.–sep. 2026)
    ax.axvspan(idx_jan26, x[-1] + 0.35, color=SHADE, alpha=0.55, zorder=0)

    # Dos series principales
    ax.plot(
        x, df["real_lt_1423k_pct"], color=NAVY, lw=2.4, zorder=3,
        label="Debajo de $1.423.500 reales (vara fija dic. 2025)",
    )
    ax.plot(
        x, df["b5_lt_pct"], color=PALE, lw=2.0, ls="--", zorder=3,
        label="Debajo de 95% del SMMLV nominal vigente",
    )

    # Línea vertical punteada en Ene. 2026 (en SLATE, reservando el rojo para el acento único)
    ax.axvline(idx_jan26, color=SLATE, lw=1.2, ls=":", zorder=2)
    ax.text(
        idx_jan26 + 0.35, 65.2, "Ene. 2026\n(+23,0% SMMLV)",
        color=SUB, fontsize=8.4, fontweight="bold", ha="left", va="top",
    )

    # ÚNICO ACENTO ROJO: caída promedio ene.–sep. en la vara fija
    ax.annotate(
        f"Promedio ene.–sep. (vara fija)\n"
        f"{fmt_es(v25, 2, suffix='%')} → {fmt_es(v26, 2, suffix='%')}\n"
        f"{fmt_es(diff_pp, 2, sign=True, suffix=' pp')} ({fmt_es(diff_mill, 2, sign=True)} millones)",
        xy=(idx_jan26 + 4.5, float(df.loc[idx_jan26 + 4, "real_lt_1423k_pct"])),
        xytext=(idx_jan26 - 9.2, 33.8),
        color=RED, fontsize=8.9, fontweight="bold", ha="left", va="center",
        bbox=dict(boxstyle="round,pad=0.38", facecolor=CREAM, edgecolor=RED, lw=0.9),
        arrowprops=dict(arrowstyle="->", color=RED, lw=1.35, connectionstyle="arc3,rad=0.14"),
        zorder=5,
    )

    # Eje X en español cada 4 meses
    tick_idx = [0, 4, 8, 12, 16, 20, 24, 28, 32]
    tick_lbls = []
    for i in tick_idx:
        yr, mo = df.loc[i, "YEAR_MONTH"].split("-")
        tick_lbls.append(f"{MESES_ES[int(mo)]}\n{yr}")
    ax.set_xticks(tick_idx)
    ax.set_xticklabels(tick_lbls, fontsize=8.5, color=SUB)
    ax.set_xlim(-0.5, 32.6)
    ax.set_ylim(28, 67)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, suffix="%")))
    ax.legend(frameon=False, fontsize=8.9, loc="lower left", bbox_to_anchor=(0.0, 0.01))

    save(fig, "fig01_sec2_vara_fija.png")


# =============================================================================
# FIG 2 (Sección 3): Sensibilidad del bunching formal al tope superior
# =============================================================================
def fig02_bunching_topes() -> None:
    df_all = pd.read_csv(TABLES_DIR / "04_bunching_sensitivity.csv")
    df_low = pd.read_csv(TABLES_DIR / "04_bunching_low_edu.csv")

    f_all = df_all[df_all["segment"] == "formal_pension"].sort_values("upper_cap_cop").reset_index(drop=True)
    f_low = df_low[df_low["segment"] == "formal_pension"].sort_values("upper_cap_cop").reset_index(drop=True)

    expected_caps = [2150000, 2300000, 2500000, 2800000]
    assert list(f_all["upper_cap_cop"]) == expected_caps
    assert list(f_low["upper_cap_cop"]) == expected_caps

    tot_net = f_all["net_change_k"].to_numpy(dtype=float)
    tot_se = f_all["se_net_k"].to_numpy(dtype=float)
    low_net = f_low["net_change_k"].to_numpy(dtype=float)
    low_se = f_low["se_net_k"].to_numpy(dtype=float)

    # Chequeos aritméticos obligatorios
    assert abs((-3756.5 + 3056.3) - tot_net[0]) < 0.1
    assert abs((-3756.5 + 3619.7) - tot_net[2]) < 0.1
    assert abs((f_all["missing_mass_k"].iloc[0] + f_all["excess_mass_k"].iloc[0]) - tot_net[0]) < 0.15
    assert abs((f_all["missing_mass_k"].iloc[2] + f_all["excess_mass_k"].iloc[2]) - tot_net[2]) < 0.15
    assert abs(low_net[3] - (-17.9)) < 0.1

    caps = ["$2,15M", "$2,30M", "$2,50M", "$2,80M"]
    x = np.arange(len(caps))

    fig, ax = frame(
        kicker="COLOMBIA · CONTABILIDAD DE LA ESCALERA SALARIAL (BUNCHING FORMAL)",
        title="El supuesto déficit de 700.000 empleos formales se desinfla al capturar derrames",
        subtitle="Balance neto de cotizantes a pensión (miles, IC 95%), mar.–jun. 2026 vs. 2025, según tope superior",
        footer="Fuente: DANE, microdatos GEIH (mar.–jun. 2025 y 2026). Tramo de salida fijo: [$1,25M; $1,65M) reales dic. 2025. Cálculos propios.",
        figsize=(10.2, 5.625),
        margins=dict(left=0.09, right=0.96, top=0.76, bottom=0.19),
    )
    clean(ax, zero_line=True)

    ax.errorbar(
        x - 0.06, tot_net, yerr=1.96 * tot_se, fmt="o-", color=NAVY,
        lw=2.2, markersize=6.5, capsize=4, elinewidth=1.4,
        label="Total formales (cotizantes a pensión)", zorder=3,
    )
    ax.errorbar(
        x + 0.06, low_net, yerr=1.96 * low_se, fmt="s-", color=PALE,
        lw=2.1, markersize=6.2, capsize=4, elinewidth=1.4,
        label="Formales ≤ bachillerato", zorder=3,
    )

    # ÚNICO ACENTO ROJO: punto inicial de -700,2 mil en $2,15M
    ax.scatter([x[0] - 0.06], [tot_net[0]], color=RED, s=85, zorder=5)
    ax.annotate(
        f"{fmt_es(tot_net[0], 1, suffix=' mil')}\n(tope estrecho)",
        xy=(x[0] - 0.06, tot_net[0]),
        xytext=(0.38, -815),
        color=RED, fontsize=9.0, fontweight="bold", ha="left", va="center",
        arrowprops=dict(arrowstyle="->", color=RED, lw=1.25),
        zorder=5,
    )

    # Anotaciones secundarias en azul (sin rojo)
    ax.annotate(
        f"{fmt_es(tot_net[2], 1, suffix=' mil')}\n(no distinto de cero)",
        xy=(x[2] - 0.06, tot_net[2]),
        xytext=(1.78, -510),
        color=NAVY, fontsize=8.8, fontweight="bold", ha="center", va="center",
        arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.15),
        zorder=4,
    )
    ax.annotate(
        f"{fmt_es(low_net[3], 1, suffix=' mil')}\n(≤ bachillerato)",
        xy=(x[3] + 0.06, low_net[3]),
        xytext=(2.62, 165),
        color=PALE, fontsize=8.8, fontweight="bold", ha="center", va="center",
        arrowprops=dict(arrowstyle="->", color=PALE, lw=1.15),
        zorder=4,
    )

    ax.set_xticks(x)
    ax.set_xticklabels(caps, fontsize=10, fontweight="bold", color=TEXT)
    ax.set_xlabel(
        "Tope superior de búsqueda en la escalera salarial (pesos constantes dic. 2025)",
        fontsize=8.9, color=SUB, labelpad=7,
    )
    ax.set_xlim(-0.35, 3.38)
    ax.set_ylim(-960, 285)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0)))
    ax.legend(frameon=False, fontsize=9.0, loc="lower right")

    save(fig, "fig02_sec3_bunching_topes.png")


# =============================================================================
# FIG 3 (Sección 5a): Díptico de las 181 celdas predeterminadas
# =============================================================================
def _compute_cell_hours_residuals(cells_df: pd.DataFrame) -> pd.DataFrame:
    """Reconstruye el cambio interanual 2026 vs. 2025 en horas netas de Ley 2101 por celda."""
    spec = importlib.util.spec_from_file_location("s05_mod", ROOT / "src" / "05_ddd_exposure_cells.py")
    s05 = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(s05)
    _apply_style()  # Restaurar estilo editorial (s05 modifica plt.rcParams al importarse)

    cols = ["PER", "MES", "AREA", "CLASE", "FEX_C18", "OCI", "P6430", "P6040", "P3042", "RAMA2D_R4", "P6800"]
    raw = pd.read_parquet(PANEL_PATH, columns=cols)
    df = raw[(raw["OCI"] == 1) & (raw["P6430"] == 1) & (raw["P6040"] >= 18)].copy()
    df["edu0"] = s05.map_edu4(df["P3042"])
    df["age0"] = s05.map_age4(df["P6040"])
    df["rama0"] = s05.map_ciiu14(df["RAMA2D_R4"])
    df["dom0"] = s05.map_domain3(df["AREA"], df["CLASE"])
    fused, _ = s05.build_fused_cells(df, min_n=200)
    df["cell_id"] = fused["cell_id"].values
    df["QTR"] = df["PER"].astype(str) + "Q" + (((df["MES"] - 1) // 3) + 1).astype(str)

    rows = []
    for cid, g in df.groupby("cell_id", sort=True):
        g_s1 = g[(g["PER"] == 2025) & (g["MES"] <= 6)]
        h_s1 = g_s1["P6800"].to_numpy(dtype=np.float64)
        w_s1 = g_s1["FEX_C18"].to_numpy(dtype=np.float64)
        mu_s1 = {cap: float(np.average(np.minimum(h_s1, float(cap)), weights=w_s1)) for cap in (47, 46, 44, 42)}
        q_res = {}
        for qtr in ("2025Q1", "2025Q2", "2025Q3", "2026Q1", "2026Q2", "2026Q3"):
            gq = g[g["QTR"] == qtr]
            mh = float(np.average(gq["P6800"].to_numpy(dtype=np.float64), weights=gq["FEX_C18"].to_numpy(dtype=np.float64)))
            q_res[qtr] = mh - s05.expected_ley2101_qtr_mean(mu_s1, qtr)
        d_res = (
            np.mean([q_res["2026Q1"], q_res["2026Q2"], q_res["2026Q3"]])
            - np.mean([q_res["2025Q1"], q_res["2025Q2"], q_res["2025Q3"]])
        )
        rows.append({"cell_id": cid, "d_resid_hours_2026": float(d_res)})

    out = cells_df.merge(pd.DataFrame(rows), on="cell_id", how="inner")
    assert len(out) == 181, f"Esperadas 181 celdas, obtenidas {len(out)}"
    return out


def fig03_celdas_181() -> None:
    cells = pd.read_csv(TABLES_DIR / "05_cells_summary_and_balance.csv")
    twfe = pd.read_csv(TABLES_DIR / "05_ddd_cells_main_and_robustness.csv")

    r_hrs = twfe[(twfe["exposure"] == "bite_2025") & (twfe["outcome"] == "resid_hours_ley2101")].iloc[0]
    r_emp = twfe[(twfe["exposure"] == "bite_2025") & (twfe["outcome"] == "log_emp")].iloc[0]

    assert int(r_hrs["n_obs"]) == 1991 and int(r_hrs["n_cells"]) == 181
    assert abs(float(r_hrs["beta_2026_total"]) - 0.01) < 0.005
    assert abs(float(r_emp["beta_2026_total"]) - (-0.129)) < 0.002
    assert abs(float(r_emp["beta_T3_2026"]) - (-0.200)) < 0.002

    df = _compute_cell_hours_residuals(cells)
    bite = df["bite_2025"].to_numpy(dtype=float) * 100.0
    weights = df["emp_2025_mo"].to_numpy(dtype=float)
    sizes = np.clip(weights / weights.max() * 190.0, 14.0, 190.0)
    xg = np.linspace(bite.min(), bite.max(), 80)

    fig, (ax1, ax2) = frame(
        kicker="COLOMBIA · PANEL DE 181 CELDAS PREDETERMINADAS (2024T1–2026T3)",
        title="Sin efecto causal en horas; contracción relativa en el empleo asalariado expuesto",
        subtitle="Cambio interanual (ene.–sep. 2026 vs. 2025) frente a la exposición previa al SMMLV (Bite 2025); tamaño = empleo 2025",
        footer="Fuente: DANE, microdatos GEIH (N = 1.991 celdas-trimestre, 2024T1–2026T3, controlando por Ley 2101). Cálculos propios.",
        figsize=(10.5, 5.625),
        nrows=1, ncols=2,
        margins=dict(left=0.07, right=0.96, top=0.71, bottom=0.18, wspace=0.22),
    )
    clean(ax1, zero_line=True)
    clean(ax2, zero_line=True)

    # Panel A: Horas habituales netas de Ley 2101 (línea en NAVY)
    y_hrs = df["d_resid_hours_2026"].to_numpy(dtype=float)
    ax1.scatter(bite, y_hrs, s=sizes, color=PALE, alpha=0.52, edgecolors=NAVY, lw=0.45, zorder=3)
    z1 = np.polyfit(bite, y_hrs, 1, w=np.sqrt(weights))
    ax1.plot(xg, np.polyval(z1, xg), color=NAVY, lw=2.3, zorder=4)
    ax1.set_ylim(-5.2, 5.2)
    ax1.set_xlim(-2, 78)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, sign=True, suffix=" h")))
    ax1.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, suffix="%")))
    ax1.set_title(
        f"A. Horas habituales netas de Ley 2101\n"
        f"β 2026 = {fmt_es(float(r_hrs['beta_2026_total']), 2, sign=True, suffix=' h')} (cero estadístico)",
        fontsize=9.8, fontweight="bold", color=TEXT, loc="left", pad=10,
    )
    ax1.set_xlabel("Exposición previa al SMMLV en 2025 (Bite, %)", fontsize=8.8, color=SUB, labelpad=6)

    # Panel B: Cambio en log empleo asalariado privado (ÚNICO ACENTO ROJO: línea de ajuste ponderada)
    y_emp = df["dlog_emp_jansep"].to_numpy(dtype=float) * 100.0
    ax2.scatter(bite, y_emp, s=sizes, color=PALE, alpha=0.52, edgecolors=NAVY, lw=0.45, zorder=3)
    z2 = np.polyfit(bite, y_emp, 1, w=np.sqrt(weights))
    ax2.plot(xg, np.polyval(z2, xg), color=RED, lw=2.5, zorder=4)
    ax2.set_ylim(-48, 42)
    ax2.set_xlim(-2, 78)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, sign=True, suffix="%")))
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, suffix="%")))
    ax2.set_title(
        f"B. Empleo asalariado privado (Δ log %)\n"
        f"β 2026 = {fmt_es(float(r_emp['beta_2026_total']), 3)} · 3T 2026 = {fmt_es(float(r_emp['beta_T3_2026']), 3)}",
        fontsize=9.8, fontweight="bold", color=TEXT, loc="left", pad=10,
    )
    ax2.set_xlabel("Exposición previa al SMMLV en 2025 (Bite, %)", fontsize=8.8, color=SUB, labelpad=6)

    save(fig, "fig03_sec5a_celdas_181.png")


# =============================================================================
# FIG 4 (Sección 5b): Gradiente educativo y etario (barras horizontales 8.2x8.2)
# =============================================================================
def fig04_gradiente_educativo() -> None:
    # Bloque superior: asalariados privados 18+ por escolaridad (ene.-sep. 2026 vs. 2025)
    cells = pd.read_csv(TABLES_DIR / "05_cells_summary_and_balance.csv")
    edu_g = cells.groupby("edu")[["emp_2025_jansep_mo", "emp_2026_jansep_mo"]].sum()
    edu_pct = ((edu_g["emp_2026_jansep_mo"] / edu_g["emp_2025_jansep_mo"]) - 1.0) * 100.0

    v_univ = float(edu_pct["universitaria"])
    v_tec = float(edu_pct["tecnica"])
    v_bach = float(edu_pct["bachillerato"])
    v_prim = float(edu_pct["primaria"])

    assert abs(v_univ - 8.80) < 0.02, f"v_univ={v_univ}"
    assert abs(v_tec - 2.34) < 0.02, f"v_tec={v_tec}"
    assert abs(v_bach - 1.25) < 0.02, f"v_bach={v_bach}"
    assert abs(v_prim - (-7.46)) < 0.02, f"v_prim={v_prim}"

    # Bloque inferior: total ocupados por escolaridad y edad (ene.-sep. 2026 vs. 2025)
    dis = pd.read_csv(TABLES_DIR / "03_disagg_jansep_2025_vs_2026.csv")

    def get_dis(dim: str, grp: str) -> float:
        sub = dis[(dis["dimension"] == dim) & (dis["group"] == grp)]
        assert len(sub) == 1
        return float(sub["emp_yoy_pct"].iloc[0])

    v_sup = get_dis("education", "Higher Edu (Tech/Univ+)")
    v_adul = get_dis("age", "Adult (29+)")
    v_jov = get_dis("age", "Youth (18-28)")
    v_low = get_dis("education", "Low Edu (<=HS)")

    assert abs(v_sup - 7.56) < 0.02
    assert abs(v_adul - 2.79) < 0.02
    assert abs(v_jov - 0.18) < 0.02
    assert abs(v_low - (-0.48)) < 0.02

    # Orden visual de arriba hacia abajo (con hueco en el separador)
    # Posiciones Y: bloque inferior [0, 1, 2, 3], separador en 4.0, bloque superior [5, 6, 7, 8]
    y_pos = np.array([8.0, 7.0, 6.0, 5.0, 3.0, 2.0, 1.0, 0.0])
    labels = [
        "Universitaria+",
        "Técnica / tecnológica",
        "Bachillerato",
        "Primaria o menos",
        "Educación superior",
        "Adultos (29+ años)",
        "Jóvenes (18–28 años)",
        "Bachillerato o menos",
    ]
    vals = [v_univ, v_tec, v_bach, v_prim, v_sup, v_adul, v_jov, v_low]
    is_focal = [False, False, False, True, False, False, False, False]
    colors = [
        RED if foc else (NAVY if v >= 0 else PALE)
        for v, foc in zip(vals, is_focal)
    ]

    fig, ax = frame(
        kicker="COLOMBIA · CREACIÓN DE EMPLEO POR ESCOLARIDAD Y EDAD (ENE.–SEP. 2026)",
        title="El empleo nuevo fue para técnicos y universitarios;\nla baja escolaridad retrocedió",
        subtitle="Variación interanual de asalariados privados (18+) y total ocupados (%, ene.–sep. 2026 vs. 2025)",
        footer="Fuente: DANE, microdatos GEIH (ene.–sep. 2025 y 2026).\nBloque superior: estratos puros (181 celdas). Cálculos propios.",
        figsize=(8.2, 8.2),
        margins=dict(left=0.28, right=0.94, top=0.77, bottom=0.13),
    )
    # Ajustar ligeramente la posición vertical del subtítulo para el título de 2 líneas
    fig.texts[2].set_y(0.818)

    clean(ax, zero_line=False, y_grid=False)
    ax.axvline(0, color=SLATE, linewidth=1.0, zorder=2)
    ax.axhline(4.0, color=GRID, linewidth=1.1, ls="--", zorder=1)

    bars = ax.barh(y_pos, vals, height=0.58, color=colors, zorder=3)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=9.8, color=TEXT)
    # Resaltar en negrita únicamente la etiqueta del acento focal
    for lbl, foc in zip(ax.get_yticklabels(), is_focal):
        if foc:
            lbl.set_fontweight("bold")
            lbl.set_color(RED)

    # Títulos de bloque discretos con fondo crema para que la línea cero no cruce el texto
    ax.text(
        -11.2, 8.62, "ASALARIADOS PRIVADOS (18+) POR ESCOLARIDAD",
        fontsize=8.2, fontweight="bold", color=MUTED, ha="left", va="bottom",
        bbox=dict(facecolor=CREAM, edgecolor="none", pad=1.8), zorder=4,
    )
    ax.text(
        -11.2, 3.62, "TOTAL OCUPADOS POR ESCOLARIDAD Y EDAD",
        fontsize=8.2, fontweight="bold", color=MUTED, ha="left", va="bottom",
        bbox=dict(facecolor=CREAM, edgecolor="none", pad=1.8), zorder=4,
    )

    ax.set_xlim(-11.5, 11.8)
    ax.set_ylim(-0.7, 9.25)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fmt_es(v, 0, sign=True, suffix="%")))

    for b, v, foc in zip(bars, vals, is_focal):
        dx = 0.35 if v >= 0 else -0.35
        ha = "left" if v >= 0 else "right"
        col = RED if foc else TEXT
        ax.text(
            v + dx, b.get_y() + b.get_height() / 2,
            fmt_es(v, 2, sign=True, suffix="%"),
            va="center", ha=ha, fontsize=9.8, fontweight="bold", color=col,
        )

    save(fig, "fig04_sec5b_gradiente_educativo.png")


# =============================================================================
# FIG 5 (Sección 6): RELAB por exposición + Independientes cotizantes
# =============================================================================
def fig05_relab_y_ops() -> None:
    relab = pd.read_csv(TABLES_DIR / "03_relab_high_low_exposure.csv")
    sg = relab[relab["row_type"] == "summary_group"].reset_index(drop=True)
    assert len(sg) == 3

    v_alta = float(sg.loc[sg["sector_or_group"].str.startswith("Alta exposición"), "relab_jul_aug_yoy_pct"].iloc[0])
    v_baja_tot = float(sg.loc[sg["sector_or_group"].str.contains("Total"), "relab_jul_aug_yoy_pct"].iloc[0])
    v_baja_priv = float(sg.loc[sg["sector_or_group"].str.contains("Sin Admin"), "relab_jul_aug_yoy_pct"].iloc[0])

    assert abs(v_alta - (-1.74)) < 0.02
    assert abs(v_baja_tot - (-2.72)) < 0.02
    assert abs(v_baja_priv - (-3.55)) < 0.02
    assert abs((v_alta - v_baja_priv) - 1.81) < 0.02

    ind = pd.read_csv(TABLES_DIR / "03_independientes_recomposicion.csv")
    v_sup = float(ind.loc[ind["category_code"] == "Educación Superior (Téc./Univ./Posg.)", "ind_diff_k"].iloc[0])
    v_tot = float(ind.loc[ind["category_code"] == "TOTAL_INDEP_4_5", "ind_diff_k"].iloc[0])
    v_low = float(ind.loc[ind["category_code"] == "Educación <= Bachillerato", "ind_diff_k"].iloc[0])

    assert abs(v_sup - 193.3) < 0.1
    assert abs(v_tot - 171.7) < 0.1
    assert abs(v_low - (-21.6)) < 0.1
    assert abs((round(v_sup, 1) + round(v_low, 1)) - round(v_tot, 1)) < 0.05
    assert abs((v_sup + v_low) - v_tot) < 0.05

    fig, (ax1, ax2) = frame(
        kicker="COLOMBIA · CHEQUEO DE PLANILLAS PILA/RELAB E INDEPENDIENTES (2026)",
        title="Ni el frenazo de PILA ni el salto de independientes vinieron del segmento del mínimo",
        subtitle="Izquierda: variación RELAB (jul.–ago. 2026, %). Derecha: cambio en independientes cotizantes (miles, ene.–sep.)",
        footer="Fuente: DANE, RELAB/PILA (jul.–ago. 2026) y microdatos GEIH (ene.–sep. 2026 vs. 2025). Exposición según RML-38 BanRep. Cálculos propios.",
        figsize=(10.5, 5.625),
        nrows=1, ncols=2,
        margins=dict(left=0.06, right=0.96, top=0.73, bottom=0.18, wspace=0.18),
    )

    # Panel A: RELAB jul.–ago. 2026
    clean(ax1, zero_line=True, y_grid=False, hide_y=True)
    cats_a = ["Alta exposición\n(7 ramas)", "Baja exposición\ntotal", "Baja exposición\nsin Estado/salud"]
    vals_a = [v_alta, v_baja_tot, v_baja_priv]
    bars_a = ax1.bar(np.arange(3), vals_a, width=0.52, color=[NAVY, PALE, PALE], zorder=3)
    ax1.set_xticks(np.arange(3))
    ax1.set_xticklabels(cats_a, fontsize=8.9, color=TEXT)
    ax1.set_ylim(-4.65, 0.75)
    for b, v in zip(bars_a, vals_a):
        ax1.text(
            b.get_x() + b.get_width() / 2, v - 0.16,
            fmt_es(v, 2, sign=True, suffix="%"),
            ha="center", va="top", fontsize=9.8, fontweight="bold", color=TEXT,
        )
    ax1.set_title("A. Planillas PILA/RELAB (jul.–ago. 2026)",
                  fontsize=10.0, fontweight="bold", color=TEXT, loc="left", pad=10)

    # Panel B: Independientes cotizantes a pensión (miles)
    clean(ax2, zero_line=True, y_grid=False, hide_y=True)
    cats_b = ["Educación\nsuperior", "Total\nindependientes", "Bachillerato\no menos"]
    vals_b = [v_sup, v_tot, v_low]
    # ÚNICO ACENTO ROJO: Bachillerato o menos (-21,6 mil)
    bars_b = ax2.bar(np.arange(3), vals_b, width=0.52, color=[NAVY, PALE, RED], zorder=3)
    ax2.set_xticks(np.arange(3))
    ax2.set_xticklabels(cats_b, fontsize=8.9, color=TEXT)
    ax2.set_ylim(-68, 240)
    for b, v in zip(bars_b, vals_b):
        va = "bottom" if v >= 0 else "top"
        dy = 7.0 if v >= 0 else -8.0
        col = RED if v < 0 else TEXT
        ax2.text(
            b.get_x() + b.get_width() / 2, v + dy,
            fmt_es(v, 1, sign=True, suffix=" mil"),
            ha="center", va=va, fontsize=9.8, fontweight="bold", color=col,
        )
    ax2.set_title("B. Independientes cotizantes (ene.–sep. 2026)",
                  fontsize=10.0, fontweight="bold", color=TEXT, loc="left", pad=10)

    save(fig, "fig05_sec6_relab_y_ops.png")


if __name__ == "__main__":
    print(f"Tipografía seleccionada: {FONT}")
    fig01_vara_fija()
    fig02_bunching_topes()
    fig03_celdas_181()
    fig04_gradiente_educativo()
    fig05_relab_y_ops()
    print("Todos los gráficos exportados y verificados con éxito.")
