"""T12 — Ingreso laboral real por nivel educativo y razones relativas (descarta H2).

Población: ocupados (OCI == 1) de 35–60 con INGLABO > 0. Ingreso real = INGLABO × IPC(dic. 2025) / IPC(mes)
(src/comun/deflactor.py). Grupos por P3042: hasta bachillerato (1–6), técnica o tecnológica (7–9) y
universitaria o más (10–13). Para cada mes: mediana (ponderada con FEX_C18 o sin ponderar) de cada grupo
y del total; razón = mediana del grupo / mediana del total. Escalón con tendencia en la razón (dos ventanas)
y medianas ene.–sep. 2025 vs. 2026 (9 meses agrupados).

Predicciones:
  H2 (registro: se anota como universitaria a gente que no lo es): el grupo "universitaria o más" recibe
      personas con ingresos más bajos → su mediana y su razón caen en 2026-01; la de "hasta bachillerato",
      que pierde a sus miembros mejor educados, no sube.
  H3 (muestra de mayor nivel socioeconómico): las razones por nivel se mantienen o suben (los nuevos
      universitarios ganan como los anteriores); la mediana total sube por composición.
  Confusor: el salario mínimo subió 23 % nominal en enero de 2026, lo que comprime la escala (sube la mediana
  total y la de los grupos bajos más que la de los universitarios) en la misma fecha. Por eso esta prueba
  tiene poco poder para separar H2 de H3; se reporta como complementaria.

Salidas: t12_ingreso_por_educacion.csv (ene.–sep. y escalones), t12_series_mensuales.csv,
figura t12_razon_ingreso_23c.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.comun.deflactor import deflactor_dic2025  # noqa: E402
from src.comun.estadistica import wquantile  # noqa: E402
from src.discontinuidad_2026.base import cargar_adultos, escalon, fig_series, guardar  # noqa: E402

GRUPOS = {"hasta bachillerato (1–6)": (1, 6), "técnica o tecnológica (7–9)": (7, 9), "universitaria o más (10–13)": (10, 13)}


def mediana(x: pd.DataFrame, pond: bool) -> float:
    if len(x) == 0:
        return np.nan
    return wquantile(x.real, x.FEX_C18 if pond else np.ones(len(x)), 0.5)


def main() -> None:
    d = cargar_adultos(["OCI", "INGLABO", "P3042"])
    d = d[(d.OCI == 1) & (d.INGLABO > 0)].copy()
    d["real"] = d.INGLABO * d.YM.map(deflactor_dic2025())
    assert d.real.notna().all()
    d["grupo"] = "otro"
    for g, (a, b) in GRUPOS.items():
        d.loc[d.P3042.between(a, b), "grupo"] = g
    filas, series = [], {}
    for amb, sub in (("23 ciudades", d[d.dom == "23 ciudades"]), ("Nacional", d)):
        for pond in (True, False):
            et = f"{amb} | {'pond.' if pond else 'sin pond.'}"
            tot = sub.groupby("YM").apply(lambda x: mediana(x, pond), include_groups=False)
            series[f"mediana total | {et}"] = tot
            e9 = sub[sub.MESN <= 9]
            mt = {a: mediana(e9[e9.ANIO == a], pond) for a in (2025, 2026)}
            filas.append({"ambito": amb, "ponderado": pond, "grupo": "total", "mediana_2025": mt[2025],
                          "mediana_2026": mt[2026], "cambio_real_pct": 100 * (mt[2026] / mt[2025] - 1)})
            for g in GRUPOS:
                sg = sub[sub.grupo == g]
                med = sg.groupby("YM").apply(lambda x: mediana(x, pond), include_groups=False)
                razon = med / tot
                series[f"mediana {g} | {et}"] = med
                series[f"razón {g} | {et}"] = razon
                mg = {a: mediana(e9[(e9.ANIO == a) & (e9.grupo == g)], pond) for a in (2025, 2026)}
                e22, e24 = escalon(razon, "2022-26"), escalon(razon, "2024-26")
                filas.append({"ambito": amb, "ponderado": pond, "grupo": g, "mediana_2025": mg[2025], "mediana_2026": mg[2026],
                              "cambio_real_pct": 100 * (mg[2026] / mg[2025] - 1),
                              "razon_2025": mg[2025] / mt[2025], "razon_2026": mg[2026] / mt[2026],
                              "cambio_razon_pct": 100 * ((mg[2026] / mt[2026]) / (mg[2025] / mt[2025]) - 1),
                              "escalon_razon_d": e22["d"], "escalon_razon_p": e22["p"], "escalon_razon_p_hac": e22["p_hac"],
                              "escalon24_razon_d": e24["d"], "escalon24_razon_p": e24["p"],
                              "escalon24_razon_p_hac": e24["p_hac"]})
    T = pd.DataFrame(filas)
    S = pd.DataFrame(series)
    S.index.name = "YM"
    guardar(T, "t12_ingreso_por_educacion.csv")
    guardar(S, "t12_series_mensuales.csv", index=True)
    with pd.option_context("display.width", 250):
        print(T.round(3).to_string(index=False))
    sel = {f"razón {g} | 23 ciudades | pond.": g for g in GRUPOS}
    fig_series(S[list(sel)].rename(columns=sel), "t12_razon_ingreso_23c.png",
               "Mediana del ingreso laboral real por nivel / mediana total, ocupados 35–60, 23 ciudades", "razón")


if __name__ == "__main__":
    main()
