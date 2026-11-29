"""T11 — Coherencia interna de la educación: nivel P3042 vs. título P3043 vs. semestres P3042S1 (descarta H2).

Personas de 35–60. Variables del módulo de características generales (capítulo de educación):
  P3042 nivel más alto alcanzado (10 = universitaria, 11 = especialización, 12 = maestría, 13 = doctorado);
  P3042S1 último año o semestre aprobado en ese nivel; P3043 título o diploma más alto obtenido
  (7 = universitario, 8 = especialización, 9 = maestría, 10 = doctorado).
Indicadores:
  - nivel universitario o más: P3042 ∈ 10–13;
  - título universitario o más: P3043 ∈ 7–10; solo universitario P3043 = 7; posgrado P3043 ∈ 8–10;
  - entre quienes tienen P3042 ∈ 10–13: % sin título universitario (P3043 ∉ 7–10);
  - entre quienes tienen P3042 = 10: % sin título, semestres aprobados (media de P3042S1) y % con 0–4 y
    9–10 semestres.
La distribución CINE 11 (que combina las tres preguntas) está en T2 (t02_cine_35_60.csv).

Predicciones:
  H2 (registro: se anota como universitaria a quien solo cursó algunos semestres o no terminó): sube P3042
      10–13 sin que suba P3043; sube el % sin título; bajan los semestres aprobados.
  H3 (otra muestra): P3042 y P3043 suben juntos; % sin título y semestres no cambian.
  H1: nada salta en un mes.

Salidas: t11_coherencia_educacion.csv, t11_series_mensuales.csv, figura t11_nivel_titulo_23c.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.discontinuidad_2026.base import cargar_adultos, fig_series, guardar, tabla_indicadores  # noqa: E402


def main() -> None:
    d = cargar_adultos(["P3042", "P3042S1", "P3043"])
    d = d[d.P3042.notna()].copy()
    tit = d.P3043.isin([7, 8, 9, 10])
    d["niv_univ"] = d.P3042.between(10, 13).astype(float)
    d["tit_univ"] = tit.astype(float)
    d["tit_7"] = (d.P3043 == 7).astype(float)
    d["tit_posg"] = d.P3043.isin([8, 9, 10]).astype(float)
    u = d[d.P3042.between(10, 13)].copy()
    u["sin_tit"] = (~u.P3043.isin([7, 8, 9, 10])).astype(float)
    u10 = d[d.P3042 == 10].copy()
    u10["sin_tit"] = (~u10.P3043.isin([7, 8, 9, 10])).astype(float)
    u10["sem"] = u10.P3042S1
    u10["sem_0_4"] = u10.P3042S1.between(0, 4).astype(float).where(u10.P3042S1.notna())
    u10["sem_9_10"] = u10.P3042S1.between(9, 10).astype(float).where(u10.P3042S1.notna())
    defs = [("Nivel universitario o más (P3042∈10–13)", d, "niv_univ"),
            ("Título universitario o más (P3043∈7–10)", d, "tit_univ"),
            ("Título universitario (P3043=7)", d, "tit_7"),
            ("Título de posgrado (P3043∈8–10)", d, "tit_posg"),
            ("Sin título, entre P3042∈10–13", u, "sin_tit"),
            ("Sin título, entre P3042=10", u10, "sin_tit"),
            ("Semestres aprobados P3042S1, media, entre P3042=10", u10, "sem"),
            ("0–4 semestres, entre P3042=10", u10, "sem_0_4"),
            ("9–10 semestres, entre P3042=10", u10, "sem_9_10")]
    T, S = tabla_indicadores(defs, media=("Semestres aprobados P3042S1, media, entre P3042=10",))
    guardar(T, "t11_coherencia_educacion.csv")
    guardar(S, "t11_series_mensuales.csv", index=True)
    with pd.option_context("display.width", 250):
        print(T[T.ambito.isin(["23 ciudades", "Nacional"])][["indicador", "ambito", "ponderado", "enesep_2025", "enesep_2026",
                                                              "dif_enesep_26_25", "escalon_d", "escalon_p", "escalon24_d",
                                                              "escalon24_p", "mes_supwald"]].round(3).to_string(index=False))
    sel = {"Nivel universitario o más (P3042∈10–13) | 23 ciudades | pond.": "Nivel P3042 10–13",
           "Título universitario o más (P3043∈7–10) | 23 ciudades | pond.": "Título P3043 7–10",
           "Sin título, entre P3042=10 | 23 ciudades | pond.": "Sin título, entre P3042=10"}
    fig_series(S[list(sel)].rename(columns=sel), "t11_nivel_titulo_23c.png",
               "Nivel alcanzado, título y % sin título, 35–60, 23 ciudades (ponderado)")


if __name__ == "__main__":
    main()
