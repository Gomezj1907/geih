"""T8 — Geografía del quiebre: 23 ciudades / resto urbano / rural y ciudad por ciudad (descarta H2).

Dominios: 23 ciudades = CLASE == 1 y AREA ∈ 23 ciudades; rural = CLASE == 2; resto urbano = lo demás.
El escalón por dominio está en T4 (t04_escalon_ventanas.csv); aquí se resume y se agrega, para cada una de
las 23 ciudades (AREA), el % con hasta bachillerato (35–60) ene.–sep. 2025 vs. 2026, ponderado y sin
ponderar, y el escalón con tendencia (ventana 2022–26).

Predicciones:
  H2 (registro: formulario, codificación o captura, que son nacionales): el cambio aparece en todos los
      dominios con magnitud parecida.
  H3 (muestra): el cambio se concentra en el dominio donde se renovó o recalibró la muestra.
  H1: los cambios reales de escolaridad adulta no se concentran en un mes ni en un dominio.

Salidas: t08_dominios.csv, t08_ciudades.csv, figura t08_ciudades.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import CIUDADES23  # noqa: E402
from src.discontinuidad_2026.base import (AZUL, AZUL_OSCURO, FIG, GRIS, RES, cargar_adultos, escalon, estilo,  # noqa: E402
                                          guardar, serie)

NOMBRES = {"05": "Medellín", "08": "Barranquilla", "11": "Bogotá", "13": "Cartagena", "15": "Tunja", "17": "Manizales",
           "18": "Florencia", "19": "Popayán", "20": "Valledupar", "23": "Montería", "27": "Quibdó", "41": "Neiva",
           "44": "Riohacha", "47": "Santa Marta", "50": "Villavicencio", "52": "Pasto", "54": "Cúcuta",
           "63": "Armenia", "66": "Pereira", "68": "Bucaramanga", "70": "Sincelejo", "73": "Ibagué", "76": "Cali"}


def main() -> None:
    E = pd.read_csv(RES / "t04_escalon_ventanas.csv")
    dom = E[E.serie.str.match(r"^(23 ciudades|Resto urbano|Rural)")]
    guardar(dom, "t08_dominios.csv")
    print(dom.round(4).to_string(index=False))

    d = cargar_adultos(["P3042"])
    d = d[(d.dom == "23 ciudades") & d.P3042.notna()]
    d["hs"] = d.P3042.between(1, 6).astype(float)
    filas = []
    for a, x in d.groupby("AREA"):
        f = {"AREA": a, "ciudad": NOMBRES.get(a, a), "n_2025_enesep": int(((x.ANIO == 2025) & (x.MESN <= 9)).sum())}
        for pond, suf in ((True, ""), (False, "_sin_pond")):
            for anio in (2025, 2026):
                m = (x.ANIO == anio) & (x.MESN <= 9)
                w = x.FEX_C18[m] if pond else np.ones(m.sum())
                f[f"hs_{anio}{suf}"] = 100 * np.average(x.hs[m], weights=w)
            f[f"dif_26_25{suf}"] = f[f"hs_2026{suf}"] - f[f"hs_2025{suf}"]
            e = escalon(serie(x, "hs", pond), "2022-26")
            f[f"escalon_d{suf}"], f[f"escalon_p{suf}"] = e["d"], e["p"]
        filas.append(f)
    C = pd.DataFrame(filas).sort_values("dif_26_25")
    assert set(C.AREA) == set(CIUDADES23)
    guardar(C, "t08_ciudades.csv")
    print(C.round(2).to_string(index=False))
    print("Ciudades con descenso (pond.):", int((C.dif_26_25 < 0).sum()), "de", len(C),
          "| sin pond.:", int((C.dif_26_25_sin_pond < 0).sum()),
          "| escalón negativo con p<0,05 (pond.):", int(((C.escalon_d < 0) & (C.escalon_p < 0.05)).sum()))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 5.2))
    y = np.arange(len(C))
    ax.barh(y, C.dif_26_25, color=[AZUL_OSCURO if v < 0 else GRIS for v in C.dif_26_25], height=0.6, label="ponderado")
    ax.scatter(C.dif_26_25_sin_pond, y, color=AZUL, s=12, zorder=3, label="sin ponderar")
    ax.set_yticks(y, C.ciudad, fontsize=7)
    ax.axvline(0, color=GRIS, lw=0.8)
    estilo(ax, "Cambio en el % de 35–60 con hasta bachillerato, ene.–sep. 2026 vs. 2025 (pp)")
    ax.legend(fontsize=7, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "t08_ciudades.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
