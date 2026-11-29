"""T6 — Estacionalidad: saltos diciembre → enero en 2022–2026 (descarta H1: estacionalidad).

Para cada serie de T3 se calcula y(ene. a+1) − y(dic. a) para a = 2022…2025 y su z frente a la
desviación estándar de los 47 cambios mensuales de 2022-02…2025-12. La lectura vale solo para la
serie PONDERADA: sin ponderar, dic. 2023 → ene. 2024 ya fue negativo (−1,57 pp en 23 ciudades).

Predicciones:
  H1 (estacionalidad): los eneros anteriores muestran saltos parecidos al de 2026.
  H2/H3: el salto de 2026 no tiene precedente en los eneros anteriores.

Salida: t06_saltos_dic_ene.csv (serie × enero, con z).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.discontinuidad_2026.base import guardar  # noqa: E402
from src.discontinuidad_2026.t03_serie_hasta_bachillerato import leer_series  # noqa: E402


def main() -> None:
    S = leer_series()
    filas = []
    for c in S:
        sd = S[c].diff().loc["2022-02":"2025-12"].std()
        fila = {"serie": c, "ponderada": "sin pond." not in c, "sd_cambio_mensual_22_25": sd}
        for a in range(2022, 2026):
            j = S[c][f"{a + 1}-01"] - S[c][f"{a}-12"]
            fila[f"dic{a}_ene{a + 1}"] = j
            fila[f"z_dic{a}_ene{a + 1}"] = j / sd
        prev = [fila[f"dic{a}_ene{a + 1}"] for a in range(2022, 2025)]
        fila["min_saltos_previos"] = min(prev)
        fila["salto_2026_menor_que_todos"] = fila["dic2025_ene2026"] < min(prev)
        filas.append(fila)
    T = pd.DataFrame(filas)
    guardar(T, "t06_saltos_dic_ene.csv")
    with pd.option_context("display.width", 250):
        print(T.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
