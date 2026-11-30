"""Genera los 5 gráficos editoriales del Brief v2 desde resultados/ con config.PALETA_BRIEF.

Lee únicamente tablas de resultados/brief/tablas/ y resultados/discontinuidad_2026/.
Escribe PNG de alta resolución (200 dpi) en resultados/brief/figuras/:
  1. fig01_espejismo_shapley.png       — Vara fija vs. mínimo vigente + cascada de Shapley
  2. fig02_redondeo_casilla.png        — Respuestas exactas en INGLABO (2025 vs. 2026)
  3. fig03_empleo_bunching_relab.png   — Rango de bunching formal + 14 ramas RELAB
  4. fig04_primera_etapa_ipc.png       — Primera etapa salarial p75 vs. p25 + IPC servicios y bienes
  5. fig05_calidad_muestra_2026.png    — Serie 2022–2026 ≤ bachillerato + escalones simultáneos 2026-01
"""
from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import FIGURAS_BRIEF, PALETA_BRIEF, RES_DANE, TABLAS_BRIEF  # noqa: E402

CREAM = PALETA_BRIEF["crema"]
AZUL = PALETA_BRIEF["azul"]
TEXT = PALETA_BRIEF["texto"]
SUB = PALETA_BRIEF["sub"]
GRID = PALETA_BRIEF["rejilla"]

# Gama armónica de azules sobre crema derivada de config.PALETA_BRIEF
NAVY = "#0F3559"
AZUL_MED = "#4B83B8"
AZUL_CLARO = "#8FB5D6"
AZUL_PALIDO = "#C7D9EA"
PIZARRA = "#607385"
CAJA_BG = "#EDE8DC"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "axes.edgecolor": GRID,
    "axes.linewidth": 0.8,
    "text.color": TEXT,
    "axes.labelcolor": SUB,
    "xtick.color": SUB,
    "ytick.color": SUB,
    "figure.facecolor": CREAM,
    "axes.facecolor": CREAM,
})


def fmt_es(v: float, dec: int = 1, signo: bool = False) -> str:
    s = f"{v:+.{dec}f}" if signo else f"{v:.{dec}f}"
    return s.replace("-", "−").replace(".", ",")


def estilo_ejes(ax, grid_axis: str = "x") -> None:
    ax.set_facecolor(CREAM)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, lw=0.7, zorder=0)
    ax.set_axisbelow(True)


# --------------------------------------------------------------------------- Fig 1
def fig01_espejismo_shapley() -> None:
    vm = pd.read_csv(TABLAS_BRIEF / "vara_fija_mediana_repesado.csv")
    sh = pd.read_csv(TABLAS_BRIEF / "shapley.csv")
    rd = pd.read_csv(TABLAS_BRIEF / "redondeo_casilla.csv")

    v = lambda pref, w: float(vm[vm.cifra.str.startswith(pref) & (vm.peso == w)].dif.iloc[0])  # noqa: E731
    r = lambda clave, w: float(rd[(rd.clave == clave) & (rd.peso == w)].dif_pp.iloc[0])  # noqa: E731
    s_orig = sh[(sh.convencion == "A") & (sh.peso == "FEX_C18")].iloc[0]
    s_rake = sh[(sh.convencion == "A") & (sh.peso == "FEX_RAKE_EE")].iloc[0]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.0), gridspec_kw={"width_ratios": [1.18, 1.0]}, facecolor=CREAM)

    # Panel A: comparativa de medidas
    etiquetas = [
        "Bajo SMMLV vigente\n(repesado raking)",
        "Bajo SMMLV vigente\n(pesos originales)",
        "Sin redondeo al millar\n(repesado raking)",
        "Sin redondeo al millar\n(pesos originales)",
        "Vara fija $1,42 M real\n(raking ampliado)",
        "Vara fija $1,42 M real\n(raking edu.+estrato)",
        "Vara fija $1,42 M real\n(pesos originales)",
    ]
    vals = [
        v("% ocupados INGLABO>0 bajo el SMMLV", "FEX_RAKE_EE"),
        v("% ocupados INGLABO>0 bajo el SMMLV", "FEX_C18"),
        r("bajo_sin_redondeo_mil", "FEX_RAKE_EE"),
        r("bajo_sin_redondeo_mil", "FEX_C18"),
        v("Vara fija: %", "FEX_RAKE_AMP"),
        v("Vara fija: %", "FEX_RAKE_EE"),
        v("Vara fija: %", "FEX_C18"),
    ]
    colores = [PIZARRA, PIZARRA, AZUL_CLARO, AZUL_CLARO, AZUL_MED, AZUL, NAVY]
    y = np.arange(len(etiquetas))
    ax1.barh(y, vals, height=0.62, color=colores, zorder=3)
    ax1.axvline(0, color=TEXT, lw=1.0, zorder=4)
    for yi, val in zip(y, vals):
        off = 0.25 if val >= 0 else -0.25
        ha = "left" if val >= 0 else "right"
        ax1.text(val + off, yi, f"{fmt_es(val, 2 if abs(val) < 1 else 1, True)} pp",
                 va="center", ha=ha, fontsize=9, fontweight="semibold", color=TEXT)
    ax1.set_yticks(y)
    ax1.set_yticklabels(etiquetas, fontsize=9, color=TEXT)
    ax1.invert_yaxis()
    ax1.set_xlim(-8.8, 7.6)
    ax1.set_xlabel("Cambio ene.–sep. 2026 vs. 2025 (puntos porcentuales)", fontsize=9)
    ax1.set_title("A. La dirección depende de si la vara se mueve", fontsize=10.5, fontweight="bold", loc="left", color=TEXT, pad=10)
    estilo_ejes(ax1, "x")

    # Panel B: Cascada de Shapley (convención A, pesos originales + nota raking sin solapamiento)
    lin = float(s_orig.componente_linea_pp)
    ing = float(s_orig.componente_distribucion_pp)
    net = float(s_orig.cambio_observado_pp)
    x = np.arange(3)
    bottoms = [0.0, lin + ing, 0.0]
    heights = [lin, -ing, net]
    bcols = [PIZARRA, AZUL, NAVY]
    ax2.bar(x, heights, bottom=bottoms, width=0.52, color=bcols, zorder=3)
    ax2.plot([0.26, 0.74], [lin, lin], color=SUB, lw=0.9, ls="--", zorder=4)
    ax2.plot([1.26, 1.74], [net, net], color=SUB, lw=0.9, ls="--", zorder=4)
    ax2.axhline(0, color=TEXT, lw=1.0, zorder=4)

    ax2.text(0, lin + 0.45, f"{fmt_es(lin, 1, True)} pp", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=TEXT)
    ax2.text(1, bottoms[1] + heights[1] / 2, f"{fmt_es(ing, 1, True)} pp", ha="center", va="center",
             fontsize=9.8, fontweight="bold", color="#FFFFFF")
    ax2.text(2, net + 0.45, f"{fmt_es(net, 1, True)} pp", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Subir la línea\n(+23 % nominal)", "Alza real de\nlos ingresos", "Cambio neto\nobservado"], fontsize=9, color=TEXT)
    ax2.set_ylim(-1.2, 20.8)
    ax2.set_ylabel("Puntos porcentuales (pp)", fontsize=9)
    ax2.set_title("B. Descomposición de Shapley del «% bajo el mínimo»", fontsize=10.5, fontweight="bold", loc="left", color=TEXT, pad=10)
    estilo_ejes(ax2, "y")

    nota_rake = (
        f"Con repesado raking (2026→2025):\n"
        f"línea {fmt_es(float(s_rake.componente_linea_pp), 1, True)} pp  |  "
        f"ingresos {fmt_es(float(s_rake.componente_distribucion_pp), 1, True)} pp  |  "
        f"neto {fmt_es(float(s_rake.cambio_observado_pp), 1, True)} pp"
    )
    ax2.text(0.98, 0.97, nota_rake, transform=ax2.transAxes, ha="right", va="top", fontsize=8.3,
             color=SUB, bbox=dict(boxstyle="square,pad=0.45", facecolor=CAJA_BG, edgecolor=GRID, lw=0.8))

    fig.suptitle("Por qué sube el porcentaje «bajo un mínimo» mientras cae el porcentaje bajo una vara fija",
                 fontsize=12.4, fontweight="bold", color=TEXT, x=0.015, ha="left", y=0.98)
    fig.text(0.015, 0.012, "Fuente: cálculos propios sobre GEIH DANE (ene.–sep. 2025 vs. 2026, ocupados con INGLABO > 0). Vara fija = $1.423.500 en pesos constantes de dic. 2025.",
             fontsize=8.2, color=SUB)
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(FIGURAS_BRIEF / "fig01_espejismo_shapley.png", dpi=200, facecolor=CREAM)
    plt.close(fig)


# --------------------------------------------------------------------------- Fig 2
def fig02_redondeo_casilla() -> None:
    rd = pd.read_csv(TABLAS_BRIEF / "redondeo_casilla.csv")
    rd = rd[rd.peso == "FEX_C18"].set_index("clave")

    items = [
        ("2000000", "$2.000.000\n(SMMLV 2026 + auxilio)"),
        ("1750000", "$1.750.000\n(redondeo −$905 bajo SMMLV)"),
        ("1750905", "$1.750.905\n(SMMLV 2026 exacto)"),
        ("1610833", "$1.610.833\n(neto teórico 92 %; n = 1)"),
        ("1423500", "$1.423.500\n(SMMLV 2025 exacto)"),
        ("1423000", "$1.423.000\n(redondeo −$500 en 2025)"),
    ]
    y = np.arange(len(items))
    v25 = [float(rd.loc[k, "k_2025"]) / 1e3 for k, _ in items]
    v26 = [float(rd.loc[k, "k_2026"]) / 1e3 for k, _ in items]
    p26 = [float(rd.loc[k, "pct_2026"]) for k, _ in items]

    fig, ax = plt.subplots(figsize=(11.0, 4.9), facecolor=CREAM)
    h = 0.34
    ax.barh(y - h / 2, v25, height=h, color=AZUL_CLARO, label="Ene.–sep. 2025", zorder=3)
    ax.barh(y + h / 2, v26, height=h, color=AZUL, label="Ene.–sep. 2026", zorder=3)

    for yi, (clave, _), a, b, pct in zip(y, items, v25, v26, p26):
        if a >= 0.02:
            ax.text(a + 0.04, yi - h / 2, f"{fmt_es(a, 2)} M", va="center", ha="left", fontsize=8.5, color=SUB)
        if clave == "1610833":
            ax.text(0.04, yi + h / 2, "≈ 0 (0,08 mil; n = 1 observación)", va="center", ha="left",
                    fontsize=8.5, style="italic", color=SUB)
        else:
            ax.text(b + 0.04, yi + h / 2, f"{fmt_es(b, 2)} M ({fmt_es(pct, 1)} %)", va="center", ha="left",
                    fontsize=8.8, fontweight="bold", color=NAVY)

    ax.set_yticks(y)
    ax.set_yticklabels([lab for _, lab in items], fontsize=9.2, color=TEXT)
    ax.invert_yaxis()
    ax.set_xlim(0, 2.85)
    ax.set_xlabel("Ocupados promedio mensual que reportan exactamente ese valor (millones)", fontsize=9.2)
    ax.legend(frameon=True, facecolor=CAJA_BG, edgecolor=GRID, fontsize=9, loc="lower right")
    estilo_ejes(ax, "x")

    fig.suptitle("En 2026, más personas reportaron $1.750.000 redondos que $1.750.905 exactos — y casi nadie reportó $1.610.833",
                 fontsize=11.4, fontweight="bold", color=TEXT, x=0.015, ha="left", y=0.97)
    fig.text(0.015, 0.012, "Fuente: cálculos propios sobre GEIH DANE (ene.–sep. 2025 y 2026, ocupados con INGLABO > 0, ponderados con FEX_C18). Porcentaje sobre ocupados con INGLABO > 0 en 2026.",
             fontsize=8.1, color=SUB)
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(FIGURAS_BRIEF / "fig02_redondeo_casilla.png", dpi=200, facecolor=CREAM)
    plt.close(fig)


# --------------------------------------------------------------------------- Fig 3
def fig03_empleo_bunching_relab() -> None:
    bu = pd.read_csv(TABLAS_BRIEF / "bunching.csv")
    bf = bu[bu.segmento == "Formales (P6920=1)"].copy()
    rs = pd.read_csv(TABLAS_BRIEF / "relab_secciones.csv")
    rg = pd.read_csv(TABLAS_BRIEF / "relab_grupos.csv").set_index("grupo")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.4), gridspec_kw={"width_ratios": [1.0, 1.18]}, facecolor=CREAM)

    # Panel A: Bunching formal por tope y peso
    topes = [2_150_000, 2_300_000, 2_500_000, 2_800_000]
    x = np.arange(len(topes))
    pesos = [
        ("FEX_C18", "Original (FEX_C18)", AZUL, -0.22),
        ("FEX_RAKE_EE", "Raking edu.+estrato", AZUL_MED, 0.0),
        ("FEX_RAKE_AMP", "Raking ampliado", NAVY, 0.22),
    ]
    ax1.axhspan(-725.0, -136.8, color=AZUL_PALIDO, alpha=0.55, zorder=1, label="Rango [−725k ; −137k]")
    ax1.axhline(0, color=TEXT, lw=1.0, zorder=2)

    for w, lab, col, dx in pesos:
        sub = bf[bf.peso == w].set_index("tope").reindex(topes)
        y = sub.neto_k.to_numpy()
        ci = 1.96 * sub.neto_ee.to_numpy()
        ax1.errorbar(x + dx, y, yerr=ci, fmt="o", color=col, markersize=6.5, elinewidth=1.4,
                     capsize=3.5, label=lab, zorder=4)

    # Etiquetas limpias sin tocar barras de error
    ax1.annotate("−700k", xy=(0 - 0.22, -700.2), xytext=(-0.47, -640), fontsize=8.3, fontweight="bold", color=AZUL, ha="center")
    ax1.annotate("−725k", xy=(0 + 0.22, -725.0), xytext=(0.48, -770), fontsize=8.3, fontweight="bold", color=NAVY, ha="center")
    ax1.annotate("−137k", xy=(2 - 0.22, -136.8), xytext=(1.50, -90), fontsize=8.3, fontweight="bold", color=AZUL, ha="center",
                 arrowprops=dict(arrowstyle="-", color=AZUL, lw=0.8))
    ax1.annotate("−235k*", xy=(3 + 0.22, -234.8), xytext=(3.22, -520), fontsize=8.2, fontweight="bold", color=NAVY, ha="center",
                 arrowprops=dict(arrowstyle="-", color=NAVY, lw=0.8))

    ax1.set_xticks(x)
    ax1.set_xticklabels(["$2,15 M", "$2,30 M", "$2,50 M", "$2,80 M"], fontsize=9.2, color=TEXT)
    ax1.set_xlim(-0.62, 3.55)
    ax1.set_xlabel("Tope superior de la ventana de exceso (pesos dic. 2025)", fontsize=9)
    ax1.set_ylabel("Balance neto formal (miles de empleos)", fontsize=9)
    ax1.set_ylim(-1020, 180)
    ax1.set_title("A. Bunching formal (cotizantes a pensión, mar.–jun.)", fontsize=10.2, fontweight="bold", loc="left", color=TEXT, pad=10)
    ax1.legend(frameon=True, facecolor=CAJA_BG, edgecolor=GRID, fontsize=8.2, loc="lower right")
    estilo_ejes(ax1, "y")

    # Panel B: RELAB 14 ramas (leyenda y nota arriba a la izquierda donde hay espacio libre)
    rs_s = rs.sort_values("relab_julago_yoy_pct", ascending=True).reset_index(drop=True)
    nombres_cortos = {
        "Agricultura. ganadería. caza. silvicultura y pesca": "Agricultura y pesca",
        "Construcción": "Construcción",
        "Actividades profesionales. científicas. técnicas y servicios administrativos": "Prof., técnicas y admin.",
        "Información y comunicaciones": "Información y comunic.",
        "Industrias manufactureras": "Manufactura",
        "Explotación de minas y canteras": "Minas y canteras",
        "Actividades artísticas. entretenimiento. recreación y otras actividades de servicios": "Artísticas y otros serv.",
        "Transporte y almacenamiento": "Transporte y almacenam.",
        "Comercio y reparación de vehículos": "Comercio",
        "Suministro de electricidad. gas. agua y gestión de desechos": "Electricidad, gas y agua",
        "Actividades financieras y de seguros": "Financieras y seguros",
        "Actividades inmobiliarias": "Inmobiliarias",
        "Administración pública y defensa. educación y atención de la salud humana": "Admin. púb., educ. y salud",
        "Alojamiento y servicios de comida": "Alojamiento y comida",
    }
    yb = np.arange(len(rs_s))
    cols_r = [AZUL if g == "Alta" else AZUL_CLARO for g in rs_s.grupo]
    ax2.barh(yb, rs_s.relab_julago_yoy_pct, height=0.66, color=cols_r, zorder=3)
    ax2.axvline(0, color=TEXT, lw=1.0, zorder=4)
    alta_m = float(rg.loc["Alta", "relab_julago_yoy_pct"])
    baja_m = float(rg.loc["Baja", "relab_julago_yoy_pct"])
    ax2.axvline(alta_m, color=NAVY, lw=1.2, ls="--", zorder=2)
    ax2.axvline(baja_m, color=PIZARRA, lw=1.2, ls=":", zorder=2)

    for yi, val in zip(yb, rs_s.relab_julago_yoy_pct):
        off = -0.14 if val < 0 else 0.14
        ha = "right" if val < 0 else "left"
        ax2.text(val + off, yi, f"{fmt_es(val, 1, True)} %", va="center", ha=ha, fontsize=8.1, color=TEXT)

    ax2.set_yticks(yb)
    ax2.set_yticklabels([nombres_cortos.get(s, s) for s in rs_s.sec], fontsize=8.4, color=TEXT)
    ax2.set_xlim(-7.2, 1.5)
    ax2.set_xlabel("Variación anual de nómina formal RELAB jul.–ago. 2026 (%)", fontsize=9)
    ax2.set_title("B. RELAB (PILA) por exposición sectorial (jul.–ago. 2026)", fontsize=10.2, fontweight="bold", loc="left", color=TEXT, pad=10)
    estilo_ejes(ax2, "x")

    handles = [
        Patch(facecolor=AZUL, label=f"Alta exposición (prom. {fmt_es(alta_m, 2, True)} %)"),
        Patch(facecolor=AZUL_CLARO, label=f"Baja exposición (prom. {fmt_es(baja_m, 2, True)} %)"),
    ]
    ax2.legend(handles=handles, frameon=True, facecolor=CAJA_BG, edgecolor=GRID, fontsize=8.2, loc="upper left")
    ax2.text(0.02, 0.80, "Brecha Alta − Baja: p = 0,38 (N = 14)\nEl frenazo no se concentra\nen las ramas expuestas.",
             transform=ax2.transAxes, va="top", ha="left", fontsize=8.0, color=SUB,
             bbox=dict(boxstyle="square,pad=0.38", facecolor=CAJA_BG, edgecolor=GRID, lw=0.7))

    fig.suptitle("Balance de empleo formal: un rango sensible a la ventana y un frenazo transversal en PILA",
                 fontsize=12.3, fontweight="bold", color=TEXT, x=0.015, ha="left", y=0.98)
    fig.text(0.015, 0.012, "Fuente: Panel A, GEIH DANE mar.–jun. 2026 vs. 2025 (cotizantes P6920 = 1; barras = ±1,96 EE por vivienda; * p = 0,033 con raking ampliado). Panel B, DANE RELAB y exposición GEIH 2025.",
             fontsize=8.0, color=SUB)
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])
    fig.savefig(FIGURAS_BRIEF / "fig03_empleo_bunching_relab.png", dpi=200, facecolor=CREAM)
    plt.close(fig)


# --------------------------------------------------------------------------- Fig 4
def fig04_primera_etapa_ipc() -> None:
    c10 = pd.read_csv(TABLAS_BRIEF / "celdas_con_edu_twfe.csv")
    ipc = pd.read_csv(TABLAS_BRIEF / "ipc_series_mensuales.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.9), gridspec_kw={"width_ratios": [0.95, 1.25]}, facecolor=CREAM)

    # Panel A: Primera etapa p75 vs p25 (celdas con educación)
    filas = [
        ("FEX_C18", "log_hw", "Todos los ocupados\n(pesos originales)"),
        ("FEX_RAKE_EE", "log_hw", "Todos los ocupados\n(repesado raking)"),
        ("FEX_C18", "log_hw_asal", "Asalariados privados\n(pesos originales)"),
        ("FEX_RAKE_EE", "log_hw_asal", "Asalariados privados\n(repesado raking)"),
    ]
    yp = np.arange(len(filas))
    ef, lo, hi = [], [], []
    cols_p = [AZUL, AZUL_MED, NAVY, AZUL_MED]
    for w, res, _ in filas:
        row = c10[(c10.peso == w) & (c10.resultado == res)].iloc[0]
        iqr = float(row.iqr_bite)
        b = float(row.beta) * iqr
        se = float(row.ee) * iqr
        p_est = (np.exp(b) - 1) * 100
        p_lo = (np.exp(b - 1.96 * se) - 1) * 100
        p_hi = (np.exp(b + 1.96 * se) - 1) * 100
        ef.append(p_est)
        lo.append(p_est - p_lo)
        hi.append(p_hi - p_est)

    ax1.barh(yp, ef, height=0.52, color=cols_p, zorder=3)
    ax1.errorbar(ef, yp, xerr=[lo, hi], fmt="none", ecolor=TEXT, elinewidth=1.3, capsize=3.5, zorder=4)
    ax1.axvline(0, color=TEXT, lw=1.0, zorder=4)
    for yi, val, h_err in zip(yp, ef, hi):
        ax1.text(val + h_err + 0.35, yi, f"{fmt_es(val, 1, True)} %", va="center", ha="left",
                 fontsize=9.2, fontweight="bold", color=TEXT)
    ax1.set_yticks(yp)
    ax1.set_yticklabels([f[2] for f in filas], fontsize=9, color=TEXT)
    ax1.invert_yaxis()
    ax1.set_xlim(-0.5, 17.5)
    ax1.set_ylim(3.75, -0.95)
    ax1.set_xlabel("Diferencia en salario real por hora, p75 vs. p25 de exposición (%)", fontsize=8.8)
    ax1.set_title("A. Primera etapa salarial (93 celdas con educación)", fontsize=10.2, fontweight="bold", loc="left", color=TEXT, pad=10)
    estilo_ejes(ax1, "x")
    ax1.text(0.98, 0.96, "Pre-tendencias OK (p = 0,48 ocup.)\nBite p25 = 13,3 % | p75 = 36,5 %\np < 0,001 en las 4 barras",
             transform=ax1.transAxes, ha="right", va="top", fontsize=7.9, color=SUB,
             bbox=dict(boxstyle="square,pad=0.36", facecolor=CAJA_BG, edgecolor=GRID, lw=0.7))

    # Panel B: IPC servicios vs total vs bienes (2025-01 a 2026-10)
    sub = ipc[ipc.ym >= "2025-01"].copy()
    meses = sorted(sub.ym.unique())
    idx = {m: i for i, m in enumerate(meses)}
    trazos = [
        ("servicios", "Servicios", NAVY, "-", 2.6),
        ("total_ipc", "Total IPC", AZUL, "--", 2.0),
        ("bienes_no_durables", "Bienes no durables", AZUL_MED, "-", 1.6),
        ("bienes_semidurables", "Bienes semi-durables", AZUL_CLARO, "-", 1.5),
        ("bienes_durables", "Bienes durables", PIZARRA, ":", 1.8),
    ]
    for grp, lab, col, ls, lw in trazos:
        g = sub[sub.grupo == grp].sort_values("ym")
        xs = [idx[m] for m in g.ym]
        ys = g.var_anual.to_numpy()
        ax2.plot(xs, ys, color=col, ls=ls, lw=lw, label=lab, zorder=4)
        ax2.text(xs[-1] + 0.25, ys[-1], f"{fmt_es(ys[-1], 2)} %", va="center", ha="left",
                 fontsize=8.2, fontweight="bold" if grp in ("servicios", "total_ipc") else "normal", color=col)

    x_ene26 = idx["2026-01"]
    ax2.axvline(x_ene26, color=SUB, lw=1.0, ls="--", zorder=2)
    ax2.text(x_ene26 + 0.25, 8.75, "Ene. 2026\nSMMLV +23 %", fontsize=8, color=SUB, va="top")
    ax2.axhline(0, color=TEXT, lw=0.8, zorder=2)

    ticks = [0, 3, 6, 9, 12, 15, 18, 21]
    ax2.set_xticks(ticks)
    ax2.set_xticklabels([meses[t][2:] for t in ticks], fontsize=8.5)
    ax2.set_xlim(-0.3, len(meses) + 2.5)
    ax2.set_ylim(-3.8, 9.3)
    ax2.set_ylabel("Variación anual del IPC (%)", fontsize=9)
    ax2.set_xlabel("Mes (AA-MM)", fontsize=9)
    ax2.set_title("B. Inflación anual: servicios, total y bienes (evolución paralela)", fontsize=10.2, fontweight="bold", loc="left", color=TEXT, pad=10)
    ax2.legend(frameon=True, facecolor=CAJA_BG, edgecolor=GRID, fontsize=7.9, loc="lower center", ncol=3, columnspacing=1.0)
    estilo_ejes(ax2, "y")

    fig.suptitle("Dónde sí aparece la señal: salario real por hora en celdas expuestas, y precios en paralelo",
                 fontsize=12.2, fontweight="bold", color=TEXT, x=0.015, ha="left", y=0.98)
    fig.text(0.015, 0.012, "Fuente: Panel A, TWFE trimestral GEIH 2024T1–2026T3 (IC 95 % agrupados por celda). Panel B, DANE anex-IPC-oct2026.xlsx (hojas 1, 13–16) y anex-IPC-Indices-oct2026.xlsx.\nPanel B es estrictamente descriptivo (evolución paralela) y no implica causalidad directa desde el salario mínimo.",
             fontsize=7.9, color=SUB)
    fig.tight_layout(rect=[0, 0.055, 1, 0.93])
    fig.savefig(FIGURAS_BRIEF / "fig04_primera_etapa_ipc.png", dpi=200, facecolor=CREAM)
    plt.close(fig)


# --------------------------------------------------------------------------- Fig 5
def fig05_calidad_muestra_2026() -> None:
    ser = pd.read_csv(RES_DANE / "t03_serie_hasta_bachillerato_35_60.csv")
    t09 = pd.read_csv(RES_DANE / "t09_indicadores_otros_modulos.csv")
    t10 = pd.read_csv(RES_DANE / "t10_ocupacion_ciuo.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0), gridspec_kw={"width_ratios": [1.15, 1.0]}, facecolor=CREAM)

    # Panel A: Serie mensual 2022-01 a 2026-09 (23 ciudades ponderado)
    x = np.arange(len(ser))
    y = ser["23 ciudades pond."].to_numpy()
    i_q = int(ser.index[ser.YM == "2026-01"][0])
    ax1.plot(x[:i_q], y[:i_q], color=AZUL, lw=2.0, label="2022–2025", zorder=3)
    ax1.plot(x[i_q:], y[i_q:], color=NAVY, lw=2.5, marker="o", markersize=4.5, label="2026 (ene.–sep.)", zorder=4)
    ax1.plot([i_q - 1, i_q], [y[i_q - 1], y[i_q]], color=SUB, lw=1.2, ls=":", zorder=3)
    ax1.axvline(i_q - 0.5, color=SUB, lw=1.1, ls="--", zorder=2)

    ymin_pre, ymax_pre = y[:i_q].min(), y[:i_q].max()
    ax1.axhspan(ymin_pre, ymax_pre, color=AZUL_PALIDO, alpha=0.4, zorder=1, label="Rango 2022–2025")

    ax1.annotate("Quiebre 2026-01\n−3,91 pp (2024–26)\n−2,85 pp (2022–26)",
                 xy=(i_q, y[i_q]), xytext=(i_q - 21, 54.0),
                 arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.1),
                 fontsize=8.3, fontweight="bold", color=NAVY,
                 bbox=dict(boxstyle="square,pad=0.35", facecolor=CAJA_BG, edgecolor=GRID, lw=0.7))

    ticks = [i for i, m in enumerate(ser.YM) if m.endswith("-01")]
    ax1.set_xticks(ticks)
    ax1.set_xticklabels([ser.YM.iloc[i][:4] for i in ticks], fontsize=9)
    ax1.set_ylim(52.5, 65.5)
    ax1.set_ylabel("% con educación hasta bachillerato (35–60 años)", fontsize=9)
    ax1.set_xlabel("Año (serie mensual, 23 ciudades ponderado)", fontsize=9)
    ax1.set_title("A. Caída abrupta del % ≤ bachillerato en 23 ciudades", fontsize=10.2, fontweight="bold", loc="left", color=TEXT, pad=10)
    ax1.legend(frameon=True, facecolor=CAJA_BG, edgecolor=GRID, fontsize=8.2, loc="lower left")
    estilo_ejes(ax1, "y")

    # Panel B: Escalones simultáneos en otros módulos (23 ciudades pond., ventana 2024-26)
    sel09 = t09[(t09.ambito == "23 ciudades") & (t09.ponderado == True)]  # noqa: E712
    sel10 = t10[(t10.ambito == "23 ciudades") & (t10.ponderado == True)]  # noqa: E712

    def get_esc(df, pref):
        return float(df[df.indicador.str.startswith(pref)].escalon24_d.iloc[0])

    indics = [
        ("Ocupaciones CIUO 1–3\n(directivos y prof.)", get_esc(sel10, "CIUO-08 grupos 1–3")),
        ("Estrato 4–6", get_esc(sel09, "Estrato 4–6")),
        ("Vivienda en apartamento", get_esc(sel09, "Apartamento")),
        ("Vivienda propia", get_esc(sel09, "Vivienda propia")),
        ("Crédito de vivienda", get_esc(sel09, "Crédito de vivienda")),
        ("Tarjeta de crédito", get_esc(sel09, "Tarjeta de crédito")),
        ("Salud contributivo/especial", get_esc(sel09, "Salud: régimen contributivo")),
    ]
    yb = np.arange(len(indics))
    vals = [v for _, v in indics]
    ax2.barh(yb, vals, height=0.6, color=[NAVY if i < 2 else AZUL for i in range(len(indics))], zorder=3)
    ax2.axvline(0, color=TEXT, lw=1.0, zorder=4)
    for yi, val in zip(yb, vals):
        ax2.text(val + 0.08, yi, f"{fmt_es(val, 2, True)} pp", va="center", ha="left", fontsize=8.8, fontweight="bold", color=TEXT)
    ax2.set_yticks(yb)
    ax2.set_yticklabels([n for n, _ in indics], fontsize=8.8, color=TEXT)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 4.35)
    ax2.set_xlabel("Escalón estimado en enero de 2026 (pp, ventana 2024–26)", fontsize=9)
    ax2.set_title("B. Escalones simultáneos en otros módulos (23 ciudades)", fontsize=10.2, fontweight="bold", loc="left", color=TEXT, pad=10)
    estilo_ejes(ax2, "x")

    fig.suptitle("Calidad de datos GEIH 2026: salto simultáneo hacia hogares de mayor nivel socioeconómico en 23 ciudades",
                 fontsize=11.9, fontweight="bold", color=TEXT, x=0.015, ha="left", y=0.98)
    fig.text(0.015, 0.012, "Fuente: cálculos propios sobre GEIH DANE (pruebas T3, T4, T9 y T10; adultos 35–60 años en las 23 ciudades con CLASE = 1 y AREA en las 23 ciudades, ponderado con FEX_C18).\nCon la ventana larga 2022–26, el escalón rural también es significativo (−1,28 pp, p = 0,001).",
             fontsize=7.9, color=SUB)
    fig.tight_layout(rect=[0, 0.055, 1, 0.93])
    fig.savefig(FIGURAS_BRIEF / "fig05_calidad_muestra_2026.png", dpi=200, facecolor=CREAM)
    plt.close(fig)


def main() -> None:
    fig01_espejismo_shapley()
    fig02_redondeo_casilla()
    fig03_empleo_bunching_relab()
    fig04_primera_etapa_ipc()
    fig05_calidad_muestra_2026()
    print(f"5 figuras generadas en {FIGURAS_BRIEF}")


if __name__ == "__main__":
    main()
