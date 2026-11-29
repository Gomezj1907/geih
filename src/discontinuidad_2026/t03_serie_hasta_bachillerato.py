"""T3 — Serie mensual del % con hasta bachillerato, 35–60 años, 2022-01 a 2026-09 (descarta H1: cambio real).

Indicador: P3042 ∈ 1–6 (ninguno … media) sobre el total con P3042 informado (incluye 99 en el denominador,
como en la serie previa). Ponderado con FEX_C18 y sin ponderar; nacional, 23 ciudades
(CLASE == 1 y AREA ∈ 23 ciudades), cabecera (CLASE == 1), resto urbano y rural (CLASE == 2).

Predicciones:
  H1 (cambio real): la escolaridad de adultos de 35–60 cambia despacio (reemplazo de cohortes,
      ~0,3–0,5 pp por año); no produce un salto de un mes a otro ni deja 2026 fuera del rango 2022–2025.
  H2 (registro) y H3 (muestra): salto en un mes concreto, que persiste.
  H0: descartada en T1–T2.

Salidas: t03_serie_hasta_bachillerato_35_60.csv (series), t03_resumen_series.csv (promedios anuales,
rango 2022–2025 y cuántos meses de 2026 caen dentro), t03_codigos_p3042.csv (composición por código,
ene.–sep. 2025 vs. 2026), figura t03_serie_hasta_bachillerato.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.discontinuidad_2026.base import RES, cargar_adultos, fig_series, guardar, serie  # noqa: E402

ARCH_SERIES = "t03_serie_hasta_bachillerato_35_60.csv"


def series_hasta_bachillerato(d: pd.DataFrame) -> pd.DataFrame:
    d = d[d.P3042.notna()]
    grupos = {"Nacional": d, "23 ciudades": d[d.dom == "23 ciudades"], "Cabecera (CLASE=1)": d[d.CLASE == 1],
              "Resto urbano": d[d.dom == "resto urbano"], "Rural": d[d.dom == "rural"]}
    S = {}
    for g, sub in grupos.items():
        S[f"{g} pond."] = serie(sub, "hs", True)
        S[f"{g} sin pond."] = serie(sub, "hs", False)
    return pd.DataFrame(S)


def leer_series() -> pd.DataFrame:
    return pd.read_csv(RES / ARCH_SERIES, index_col=0)


def main() -> None:
    d = cargar_adultos(["P3042"])
    d["hs"] = d.P3042.between(1, 6).astype(float)
    S = series_hasta_bachillerato(d)
    S.index.name = "YM"
    guardar(S, ARCH_SERIES, index=True)
    pre = S.loc[:"2025-12"]
    R = []
    for c in S:
        R.append({"serie": c, **{f"prom_{a}": S[c][S.index.str.startswith(str(a))].mean() for a in range(2022, 2027)},
                  "dic2025": S[c]["2025-12"], "ene2026": S[c]["2026-01"], "delta_dic_ene": S[c]["2026-01"] - S[c]["2025-12"],
                  "rango_min_22_25": pre[c].min(), "rango_max_22_25": pre[c].max(),
                  "meses2026_dentro_rango": int(S[c].loc["2026-01":].between(pre[c].min(), pre[c].max()).sum()),
                  "meses2026_bajo_minimo": int((S[c].loc["2026-01":] < pre[c].min()).sum()),
                  "min_2026": S[c].loc["2026-01":].min(), "max_2026": S[c].loc["2026-01":].max(),
                  "dif_enesep_26_25": S[c].loc["2026-01":"2026-09"].mean() - S[c].loc["2025-01":"2025-09"].mean()})
    R = pd.DataFrame(R)
    guardar(R, "t03_resumen_series.csv")
    with pd.option_context("display.width", 250):
        print(R.round(2).to_string(index=False))

    cod = d[d.MESN <= 9].assign(c=d.P3042.fillna(-1)).groupby(["ANIO", "c"]).FEX_C18.sum()
    cod = 100 * cod / cod.groupby(level=0).transform("sum")
    cod = cod.unstack(0)
    cod["dif_26_25"] = cod[2026] - cod[2025]
    guardar(cod, "t03_codigos_p3042.csv", index=True)
    print(cod[[2025, 2026, "dif_26_25"]].round(2).to_string())
    fig_series(S[["Nacional pond.", "23 ciudades pond.", "23 ciudades sin pond.", "Rural pond."]],
               "t03_serie_hasta_bachillerato.png", "% de 35–60 años con hasta bachillerato (P3042 1–6)")


if __name__ == "__main__":
    main()
