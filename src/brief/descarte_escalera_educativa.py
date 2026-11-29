"""Descarte: "escalera" de asalariados privados por educación (8,80 / 2,34 / 1,25 / −7,46 %).

Cifras: X01–X04 (aprobada_brief = no: documentan que la escalera es un artefacto del cambio de muestra).
Tabla: resultados/brief/tablas/descarte_escalera_educativa.csv.

Origen rastreado: outputs/revision_horas_celdas_resultados.md:136–139 (diagnóstico de src/05) y
fig04 de src/make_editorial_charts.py. Definición: asalariados privados (OCI = 1, P6430 = 1) de 18+,
variación % del promedio mensual ene.–sep. 2026 vs. 2025, por nivel P3042.
Se replica con FEX_C18 y con los pesos repesados (DFL educación, raking edu + estrato, ampliado).
"""
from __future__ import annotations

import sys

import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import CACHE, EDAD_MIN_ADULTOS, KEY, MESES_COMPARABLES, TABLAS_BRIEF as RES, VENTANA_INGRESOS  # noqa: E402
from src.comun.cargar_microdatos import cargar  # noqa: E402
from src.comun.definiciones import edu4  # noqa: E402


def main() -> None:
    d = cargar(*VENTANA_INGRESOS, KEY + ["ANIO", "MESN", "FEX_C18", "OCI", "P6430", "P6040", "P3042"])
    d = d[(d.MESN <= MESES_COMPARABLES) & (d.OCI == 1) & (d.P6430 == 1) & (d.P6040 >= EDAD_MIN_ADULTOS)].copy()
    d = d.merge(pd.read_parquet(CACHE / "pesos_2026.parquet"), on=KEY, how="left")
    d["edu"] = edu4(d.P3042)
    filas = []
    for w in ["FEX_C18", "FEX_DFL_EDU", "FEX_RAKE_EE", "FEX_RAKE_AMP"]:
        d[w] = d[w].fillna(d.FEX_C18)
        t = d.groupby(["edu", "ANIO"])[w].sum().unstack() / MESES_COMPARABLES / 1e3
        t.loc["total"] = t.sum()
        for e, r in t.iterrows():
            filas.append({"peso": w, "nivel": e, "k_2025": r[2025], "k_2026": r[2026], "var_pct": 100 * (r[2026] / r[2025] - 1),
                          "dif_k": r[2026] - r[2025]})
    out = pd.DataFrame(filas)
    out.to_csv(RES / "descarte_escalera_educativa.csv", index=False)
    print(out.pivot(index="nivel", columns="peso", values="var_pct").round(2).to_string())
    print(out.pivot(index="nivel", columns="peso", values="dif_k").round(1).to_string())


if __name__ == "__main__":
    main()
