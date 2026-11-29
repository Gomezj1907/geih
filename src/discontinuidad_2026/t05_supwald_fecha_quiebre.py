"""T5 — Fecha del quiebre sin fijarla: búsqueda sup-Wald (descarta H1: tendencia o cambio gradual).

Para cada serie de T3 y cada ventana (2022–26, 2024–26) se estima y_t = a + b·t + d·I(t ≥ k) + e_t para
todos los meses candidatos k con al menos 6 meses antes y después (config.DANE_SUPWALD_MIN_TRAMO), y se toma
el k que maximiza F (= t² del escalón). No se usa el recorte habitual del 15 % porque en la ventana 2022–26
(57 meses) dejaría 2026-01 como último candidato y la búsqueda no podría elegir un mes posterior. Se reporta:
  - el mes elegido (mes_supwald), su supF y el F en 2026-01;
  - valores críticos del supF simulados (4.000 réplicas, tendencia + ruido iid) con los mismos candidatos y
    el tamaño de cada ventana (referencia: Andrews 1993, una restricción, π0 = 0,15: ≈ 7,1 / 8,7 / 12,2 al
    10 / 5 / 1 %). Los residuos de una serie mensual pueden estar autocorrelacionados: el valor crítico es
    orientativo;
  - el mismo barrido restringido a 2024-07…2026-06, que es la especificación de src/09 (para comparar).
Los indicadores de T9–T11 aplican la misma función (base.supwald) en sus propias tablas.

Predicciones:
  H1 (cambio gradual o tendencia): el máximo de F es bajo o cae en un mes cualquiera; no sobresale 2026-01.
  H2/H3: el máximo de F cae en 2026-01 y supera el valor crítico.

Salidas: t05_supwald.csv (serie × ventana × rango), t05_perfil_F.csv (F para cada mes candidato),
figura t05_perfil_F.png.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DANE_VENTANAS  # noqa: E402
from src.discontinuidad_2026.base import fig_series, guardar, supwald, valores_criticos_supF, ventana  # noqa: E402
from src.discontinuidad_2026.t03_serie_hasta_bachillerato import leer_series  # noqa: E402


def main() -> None:
    S = leer_series()
    vc = {v: valores_criticos_supF(len(ventana(S.iloc[:, 0], v))) for v in DANE_VENTANAS}
    filas, perfiles = [], []
    for c in S:
        for v in DANE_VENTANAS:
            for nombre_rango, rango in (("tramo mínimo 6 meses", None), ("2024-07…2026-06 (src/09)", ("2024-07", "2026-06"))):
                r, F = supwald(S[c], v, rango=rango)
                filas.append({"serie": c, "ventana": v, "rango": nombre_rango, **r, **vc[v],
                              "es_2026_01": r["mes_supwald"] == "2026-01", "supera_vc_95": r["supF"] > vc[v]["vc_95"]})
                if rango is None:
                    perfiles += [{"serie": c, "ventana": v, "mes": m, "F": f} for m, f in F.items()]
    T = pd.DataFrame(filas)
    guardar(T, "t05_supwald.csv")
    P = pd.DataFrame(perfiles)
    guardar(P, "t05_perfil_F.csv")
    with pd.option_context("display.width", 250):
        print(T.drop(columns=["rango_desde", "rango_hasta"]).round(2).to_string(index=False))
    print("valores críticos simulados:", {k: {a: round(b, 2) for a, b in x.items()} for k, x in vc.items()})
    pf = P[P.ventana == "2022-26"].pivot(index="mes", columns="serie", values="F")
    fig_series(pf[["Nacional pond.", "23 ciudades pond.", "23 ciudades sin pond.", "Rural pond."]], "t05_perfil_F.png",
               "Estadístico F del escalón según el mes de quiebre (ventana 2022–26)", "F")


if __name__ == "__main__":
    main()
