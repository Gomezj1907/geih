"""Redondeo en la casilla de ingreso nominal (ene.–sep. 2025 vs. 2026).

Verifica las respuestas exactas de INGLABO (ocupados con INGLABO > 0):
- $1.750.000 (redondeo $905 por debajo del SMMLV 2026 de $1.750.905);
- $1.750.905 (SMMLV 2026 exacto);
- $1.610.833 (neto teórico tras 8 % de salud y pensión: resulta prácticamente inexistente, n = 1);
- $2.000.000 (SMMLV 2026 + auxilio de transporte $249.095);
- $1.423.500 y $1.423.000 en 2025;
- efecto del redondeo al millar inferior sobre el "% bajo el SMMLV vigente".

Cifras registradas en cifras_brief.csv: Q01–Q09.
Tablas: resultados/brief/tablas/redondeo_casilla.csv, redondeo_top_valores.csv.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import CACHE, KEY, MESES_COMPARABLES, SMMLV, TABLAS_BRIEF as RES, VENTANA_INGRESOS  # noqa: E402
from src.comun.cargar_microdatos import cargar  # noqa: E402

VALORES_EXACTOS = [
    ("1750000", 1_750_000.0, "Exactamente $1.750.000 (redondeo -$905 bajo SMMLV 2026)"),
    ("1750905", 1_750_905.0, "Exactamente $1.750.905 (SMMLV 2026)"),
    ("1610833", 1_610_833.0, "Exactamente $1.610.833 (neto teórico 92 % SMMLV 2026)"),
    ("2000000", 2_000_000.0, "Exactamente $2.000.000 (SMMLV + auxilio transporte 2026)"),
    ("1423500", 1_423_500.0, "Exactamente $1.423.500 (SMMLV 2025)"),
    ("1423000", 1_423_000.0, "Exactamente $1.423.000 (redondeo -$500 bajo SMMLV 2025)"),
]


def cargar_base() -> pd.DataFrame:
    cols = KEY + ["ANIO", "MESN", "FEX_C18", "OCI", "INGLABO", "P6500", "P6920"]
    d = cargar(*VENTANA_INGRESOS, cols)
    d = d[(d.OCI == 1) & (d.MESN <= MESES_COMPARABLES) & (d.INGLABO > 0)].copy()
    p = pd.read_parquet(CACHE / "pesos_2026.parquet")
    d = d.merge(p, on=KEY, how="left")
    for w in ("FEX_DFL_EDU", "FEX_RAKE_EE", "FEX_RAKE_AMP"):
        d[w] = d[w].fillna(d.FEX_C18)
    return d


def main() -> None:
    d = cargar_base()
    filas = []
    for w in ("FEX_C18", "FEX_RAKE_EE", "FEX_RAKE_AMP"):
        s25 = d[d.ANIO == 2025]
        s26 = d[d.ANIO == 2026]
        tot25 = s25[w].sum()
        tot26 = s26[w].sum()
        for clave, val, desc in VALORES_EXACTOS:
            m25 = s25.INGLABO == val
            m26 = s26.INGLABO == val
            k25 = s25.loc[m25, w].sum() / MESES_COMPARABLES / 1e3
            k26 = s26.loc[m26, w].sum() / MESES_COMPARABLES / 1e3
            kf26 = s26.loc[m26 & (s26.P6920 == 1), w].sum() / MESES_COMPARABLES / 1e3
            pct25 = 100.0 * s25.loc[m25, w].sum() / tot25
            pct26 = 100.0 * s26.loc[m26, w].sum() / tot26
            filas.append({
                "peso": w, "clave": clave, "valor_cop": val, "descripcion": desc,
                "n_2025": int(m25.sum()), "n_2026": int(m26.sum()),
                "k_2025": k25, "k_2026": k26, "dif_k": k26 - k25,
                "k_formal_2026": kf26,
                "pct_2025": pct25, "pct_2026": pct26, "dif_pp": pct26 - pct25,
            })
        # Comparación: corte estricto vs. tolerando redondeo al millar inferior ($1.423.000 y $1.750.000)
        for clave, desc, c25, c26 in (
            ("bajo_estricto", "% ocupados INGLABO>0 < SMMLV vigente (corte estricto al peso)",
             SMMLV[2025], SMMLV[2026]),
            ("bajo_sin_redondeo_mil", "% ocupados INGLABO>0 < SMMLV redondeado al millar inferior ($1.423k / $1.750k)",
             1_423_000.0, 1_750_000.0),
        ):
            m25 = s25.INGLABO < c25
            m26 = s26.INGLABO < c26
            k25 = s25.loc[m25, w].sum() / MESES_COMPARABLES / 1e3
            k26 = s26.loc[m26, w].sum() / MESES_COMPARABLES / 1e3
            pct25 = 100.0 * s25.loc[m25, w].sum() / tot25
            pct26 = 100.0 * s26.loc[m26, w].sum() / tot26
            filas.append({
                "peso": w, "clave": clave, "valor_cop": np.nan, "descripcion": desc,
                "n_2025": int(m25.sum()), "n_2026": int(m26.sum()),
                "k_2025": k25, "k_2026": k26, "dif_k": k26 - k25,
                "k_formal_2026": np.nan,
                "pct_2025": pct25, "pct_2026": pct26, "dif_pp": pct26 - pct25,
            })

    res = pd.DataFrame(filas)
    res.to_csv(RES / "redondeo_casilla.csv", index=False)

    # Top 15 valores exactos por año (FEX_C18) para inspección y figuras
    tops = []
    for anio in (2025, 2026):
        s = d[d.ANIO == anio]
        tot = s.FEX_C18.sum()
        g = s.groupby("INGLABO").agg(w=("FEX_C18", "sum"), n=("INGLABO", "size")).sort_values("w", ascending=False).head(15)
        for val, row in g.iterrows():
            tops.append({
                "anio": anio, "inglabo": float(val), "k": row.w / MESES_COMPARABLES / 1e3,
                "pct": 100.0 * row.w / tot, "n": int(row.n),
            })
    pd.DataFrame(tops).to_csv(RES / "redondeo_top_valores.csv", index=False)

    with pd.option_context("display.width", 220, "display.max_colwidth", 55):
        print(res[res.peso == "FEX_C18"][["clave", "n_2025", "n_2026", "k_2025", "k_2026", "pct_2025", "pct_2026", "dif_pp"]].round(2).to_string(index=False))
        print("\nRaking edu+estrato (corte estricto vs. sin redondeo mil):")
        print(res[(res.peso == "FEX_RAKE_EE") & res.clave.str.startswith("bajo")][["clave", "pct_2025", "pct_2026", "dif_pp"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
