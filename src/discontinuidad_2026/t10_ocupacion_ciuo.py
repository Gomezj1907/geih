"""T10 — Ocupación: grandes grupos CIUO-08 1–3 entre los ocupados de 35–60 (descarta H2).

Indicadores (ocupados, OCI == 1, 35–60): primer dígito de OFICIO_C8 (CIUO-08 adaptada) ∈ {1, 2, 3}
(directivos, profesionales, técnicos) y, por separado, el grupo 2 (profesionales). La ocupación se registra
en el módulo de ocupados y se codifica en oficina, con preguntas distintas a las de educación.
Ámbitos, ponderación, escalón y sup-Wald como en T9.

Predicciones:
  H2 (registro de la educación): la ocupación no cambia (d ≈ 0).
  H3 (muestra de mayor nivel socioeconómico): CIUO 1–3 sube en 2026-01, más en 23 ciudades y sin ponderar.
  H1: la estructura ocupacional no salta en un mes.

Salidas: t10_ocupacion_ciuo.csv, t10_series_mensuales.csv y a07_indicadores_discontinuidad.csv (copia de
compatibilidad = T9 + T10, que lee src/brief/cifras.py para E05–E08).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.discontinuidad_2026.base import RES, cargar_adultos, guardar, tabla_indicadores  # noqa: E402


def main() -> None:
    d = cargar_adultos(["OCI", "OFICIO_C8"])
    oc = d[d.OCI == 1].copy()
    g = oc.OFICIO_C8.astype("string").str.strip().str[:1]
    ok = g.notna() & g.str.isdigit().fillna(False)
    oc["ciuo13"] = g.isin(["1", "2", "3"]).astype(float).where(ok)
    oc["ciuo2"] = (g == "2").astype(float).where(ok)
    T, S = tabla_indicadores([("CIUO-08 grupos 1–3 (ocupados)", oc, "ciuo13"),
                              ("CIUO-08 grupo 2, profesionales (ocupados)", oc, "ciuo2")])
    guardar(T, "t10_ocupacion_ciuo.csv")
    guardar(S, "t10_series_mensuales.csv", index=True)
    print(T[["indicador", "ambito", "ponderado", "enesep_2025", "enesep_2026", "escalon_d", "escalon_p", "escalon24_d",
             "escalon24_p", "mes_supwald"]].round(3).to_string(index=False))
    compat = pd.concat([pd.read_csv(RES / "t09_indicadores_otros_modulos.csv"), T], ignore_index=True)
    compat.to_csv(RES / "a07_indicadores_discontinuidad.csv", index=False)


if __name__ == "__main__":
    main()
