"""T4 — Escalón en 2026-01 con tendencia lineal, en dos ventanas (descarta H1: tendencia).

Modelo, por serie mensual de T3: y_t = a + b·t + d·I(t ≥ 2026-01) + e_t, por MCO; p clásico y
p de Newey-West (3 rezagos). Ventanas: 2022-01…2026-09 (larga) y 2024-01…2026-09 (corta).
El tamaño del escalón depende de la ventana porque la pendiente b se estima con meses distintos:
se reportan siempre las dos.

Predicciones:
  H1 (tendencia): d ≈ 0 una vez se controla la tendencia; el resultado no depende del dominio.
  H2/H3: d < 0 y significativo, concentrado donde cambió el registro o la muestra.

Salidas: t04_escalon_ventanas.csv (serie × ventana) y a07_resumen_series_educacion.csv (copia de
compatibilidad con las columnas del script heredado, que lee src/brief/cifras.py: filas E01–E04).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DANE_VENTANAS  # noqa: E402
from src.discontinuidad_2026.base import RES, escalon, guardar  # noqa: E402
from src.discontinuidad_2026.t03_serie_hasta_bachillerato import leer_series  # noqa: E402


def main() -> None:
    S = leer_series()
    filas = []
    for c in S:
        for v in DANE_VENTANAS:
            filas.append({"serie": c, "ventana": v, **escalon(S[c], v)})
    E = pd.DataFrame(filas)
    guardar(E, "t04_escalon_ventanas.csv")
    with pd.option_context("display.width", 200):
        print(E.round(4).to_string(index=False))
    # compatibilidad con src/brief/cifras.py (nombres de columnas del heredado)
    R = pd.read_csv(RES / "t03_resumen_series.csv")
    w = E.pivot(index="serie", columns="ventana", values=["d", "t", "p"])
    R["escalon_d"] = R.serie.map(w[("d", "2022-26")])
    R["escalon_t"] = R.serie.map(w[("t", "2022-26")])
    R["escalon_p"] = R.serie.map(w[("p", "2022-26")])
    R["escalon24_d"] = R.serie.map(w[("d", "2024-26")])
    R["escalon24_t"] = R.serie.map(w[("t", "2024-26")])
    R["escalon24_p"] = R.serie.map(w[("p", "2024-26")])
    R.to_csv(RES / "a07_resumen_series_educacion.csv", index=False)


if __name__ == "__main__":
    main()
