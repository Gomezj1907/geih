"""T9 — Otros módulos se mueven el mismo mes: vivienda, activos financieros y régimen de salud (descarta H2).

Indicadores (personas de 35–60; los del hogar se asignan a cada persona del hogar):
  - Estrato 4–6: P4030S1A1 ∈ {4, 5, 6} (estrato de la tarifa de energía; módulo de vivienda y hogar);
  - Apartamento: P4005 == 2 (tipo de vivienda; en 2022–2024 la variable se llama P4000);
  - Vivienda propia: P5090 ∈ {1, 2} (propia pagada o pagándola);
  - Crédito de vivienda: P5222S4 == 1; tarjeta de crédito: P5222S6 == 1 (productos financieros del hogar);
  - Régimen de salud contributivo o especial: P6100 ∈ {1, 2}, y subsidiado: P6100 == 3, entre quienes
    informan P6100 (módulo de características generales; capítulo de seguridad social en salud).
Ámbitos: 23 ciudades (CLASE == 1 y AREA ∈ 23 ciudades), nacional, resto urbano y rural; ponderado y sin ponderar.
Escalón en dos ventanas y sup-Wald como en T4–T5.

Predicciones:
  H2 (cambio en el registro de la educación: formulario, codificación o captura de P3042/P3043): solo se
      mueven las variables de educación; vivienda, activos y salud siguen su tendencia.
  H3 (otra muestra: hogares de mayor nivel socioeconómico): todos estos indicadores saltan en 2026-01 en la
      misma dirección (más estrato alto, apartamento, crédito, tarjeta, régimen contributivo; menos subsidiado),
      sobre todo en 23 ciudades y más sin ponderar.
  H1: un cambio real de la población no ocurre en un mes en todos estos módulos a la vez.

Salidas: t09_indicadores_otros_modulos.csv, t09_series_mensuales.csv, figura t09_indicadores_23c.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.discontinuidad_2026.base import cargar_adultos, fig_series, guardar, tabla_indicadores  # noqa: E402

COLS = ["P4030S1A1", "P4005", "P5090", "P5222S4", "P5222S6", "P6100"]


def main() -> None:
    d = cargar_adultos(COLS)
    d["estr46"] = d.P4030S1A1.isin([4, 5, 6]).astype(float)
    d["apto"] = (d.P4005 == 2).astype(float)
    d["propia"] = d.P5090.isin([1, 2]).astype(float)
    d["credviv"] = (d.P5222S4 == 1).astype(float)
    d["tarjeta"] = (d.P5222S6 == 1).astype(float)
    inf = d.P6100.isin([1, 2, 3])  # 9 = no sabe y faltante quedan fuera del denominador
    d["contrib"] = (d.P6100.isin([1, 2])).astype(float).where(inf)
    d["subsid"] = (d.P6100 == 3).astype(float).where(inf)
    defs = [("Estrato 4–6 (P4030S1A1)", d, "estr46"), ("Apartamento (P4005=2)", d, "apto"),
            ("Vivienda propia (P5090∈{1,2})", d, "propia"), ("Crédito de vivienda (P5222S4)", d, "credviv"),
            ("Tarjeta de crédito (P5222S6)", d, "tarjeta"),
            ("Salud: régimen contributivo o especial (P6100∈{1,2})", d, "contrib"),
            ("Salud: régimen subsidiado (P6100=3)", d, "subsid")]
    T, S = tabla_indicadores(defs)
    guardar(T, "t09_indicadores_otros_modulos.csv")
    guardar(S, "t09_series_mensuales.csv", index=True)
    with pd.option_context("display.width", 250):
        print(T[T.ambito.isin(["23 ciudades", "resto urbano"])][["indicador", "ambito", "ponderado", "enesep_2025", "enesep_2026",
                                                                  "escalon_d", "escalon_p", "escalon24_d", "escalon24_p",
                                                                  "mes_supwald"]].round(3).to_string(index=False))
    sel = [c for c in S.columns if c.endswith("23 ciudades | pond.") and not c.startswith("Salud: régimen sub")]
    fig_series(S[sel].rename(columns=lambda c: c.split(" (")[0]), "t09_indicadores_23c.png",
               "Indicadores ajenos a la educación, 35–60, 23 ciudades (ponderado)")


if __name__ == "__main__":
    main()
