"""Distribución de la exposición (Bite_2025) y magnitudes p75 vs. p25.

Cifras: P01 (p75 vs. p25 de Bite, salario/hora ocupados), P02 (asalariados), ambas en celdas con educación.
Tablas: resultados/brief/tablas/magnitudes_p75_p25.csv, bite_resumen.csv;
figura: resultados/brief/figuras/bite_distribucion.png.

Lee las exposiciones de celdas_sin_educacion (200 celdas) y celdas_con_educacion (93 celdas) y las
estimaciones TWFE; produce un histograma ponderado por la PET 2025 y una tabla de efectos
interpretables: cambio esperado al pasar de una celda en p25 a una en p75 de Bite.
"""
from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import FIGURAS_BRIEF, PALETA_BRIEF, TABLAS_BRIEF as RES  # noqa: E402
from src.brief.celdas_sin_educacion import panel_celdas  # noqa: E402

CREAM, NAVY, TEXT, SUB, GRID = (PALETA_BRIEF[k] for k in ("crema", "azul", "texto", "sub", "rejilla"))


def wq(v, w, q):
    o = np.argsort(v)
    return float(np.interp(q, np.cumsum(w[o]) / w.sum(), v[o]))


def main() -> None:
    _, e200 = panel_celdas("FEX_C18")
    e93 = pd.read_csv(RES / "celdas_con_edu_exposicion.csv", index_col=0)
    grids = [("200 celdas sin educación\n(edad × sexo × 25 dominios)", e200), ("93 celdas con educación\n(educación × edad × sexo × 3 dominios)", e93)]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=False, facecolor=CREAM)
    resumen = []
    for ax, (tit, e) in zip(axes, grids):
        v, w = e.bite.to_numpy(), e.pet25.to_numpy()
        p25, p50, p75 = (wq(v, w, q) for q in (0.25, 0.5, 0.75))
        resumen.append({"grilla": tit.split("\n")[0], "celdas": len(e), "media_pond": np.average(v, weights=w),
                        "p10": wq(v, w, .1), "p25": p25, "mediana": p50, "p75": p75, "p90": wq(v, w, .9), "min": v.min(), "max": v.max()})
        bins = np.arange(0, 0.75, 0.025)
        h, edges = np.histogram(v, bins=bins, weights=w / 1e6)
        ax.bar(edges[:-1], h, width=0.025 * 0.88, align="edge", color=NAVY)
        for x, lab, ha in ((p25, "p25", "right"), (p75, "p75", "left")):
            ax.axvline(x, color=SUB, lw=1, ls="--")
            ax.text(x + (0.006 if ha == "left" else -0.006), h.max() * 1.05, f"{lab} = {100*x:.1f} %".replace(".", ","),
                    ha=ha, va="bottom", fontsize=9, color=TEXT)
        ax.set_facecolor(CREAM)
        ax.set_title(tit, fontsize=10, color=TEXT, loc="left")
        ax.set_xlabel("Bite 2025: % de ocupados entre 0,95×SMMLV 2025 y SMMLV 2026", fontsize=9, color=SUB)
        ax.set_ylabel("PET 18+ de 2025 (millones)", fontsize=9, color=SUB)
        ax.set_ylim(0, h.max() * 1.18)
        ax.set_xlim(-0.01, 0.6)
        ax.grid(axis="y", color=GRID, lw=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    fig.suptitle("Distribución de la exposición al mínimo entre celdas (ponderada por población)", fontsize=12,
                 color=TEXT, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(FIGURAS_BRIEF / "bite_distribucion.png", dpi=180, facecolor=CREAM)
    r = pd.DataFrame(resumen)
    r.to_csv(RES / "bite_resumen.csv", index=False)
    print(r.round(4).to_string(index=False))

    # Magnitudes p75 vs. p25
    t7 = pd.read_csv(RES / "celdas_sin_edu_twfe.csv")
    t7 = t7[(t7.peso == "FEX_C18") & (t7.bite_denominador == "ocupados")]
    t10 = pd.read_csv(RES / "celdas_con_edu_twfe.csv")
    t10 = t10[t10.peso == "FEX_C18"]
    iqr200 = resumen[0]["p75"] - resumen[0]["p25"]
    iqr93 = resumen[1]["p75"] - resumen[1]["p25"]
    filas = []
    for _, x in t7.iterrows():
        filas.append({"grilla": "200 sin educación", "resultado": x.resultado, "beta": x.beta_bite_post, "p": x.p,
                      "pretend_p": x.pretend_p, "iqr": iqr200, "efecto_p75_vs_p25": x.beta_bite_post * iqr200})
    for _, x in t10.iterrows():
        filas.append({"grilla": "93 con educación", "resultado": x.resultado, "beta": x.beta, "p": x.p,
                      "pretend_p": x.pretend_p, "iqr": iqr93, "efecto_p75_vs_p25": x.beta * iqr93})
    m = pd.DataFrame(filas)
    m["lectura"] = np.where(m.resultado.str.contains("hw"), (100 * (np.exp(m.efecto_p75_vs_p25) - 1)).round(1).astype(str) + " % salario/hora",
                            np.where(m.resultado == "log_pet", "", m.efecto_p75_vs_p25.round(2).astype(str) + " pp"))
    m.to_csv(RES / "magnitudes_p75_p25.csv", index=False)
    print(m.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
