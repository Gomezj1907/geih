"""Vara fija, mediana real y % bajo el SMMLV vigente (ene.–sep. 2025 vs. 2026).

Cifras: I01–I04 (vara fija 2025, 2026, cambio en pp y en personas), I07 (mediana real),
I09 (% bajo el SMMLV vigente), I11 (% bajo el 95 % del SMMLV; no va al brief).
Tablas: resultados/brief/tablas/vara_fija_mediana.csv, cobertura_inglabo.csv.
Sus funciones base_ocupados() y metricas() las reutilizan repesado.py (I05, I06, I08, I10, I12) y shapley.py.

Definiciones (escritas antes de comparar con src/):
- Ingreso real = INGLABO × IPC(dic. 2025) / IPC(mes).
- Universo principal: ocupados (OCI = 1) con INGLABO > 0. Variante: ocupados con INGLABO
  no faltante (los ceros cuentan como "debajo").
- Vara fija: ingreso real < $1.423.500 (SMMLV 2025, en pesos de dic. 2025).
- % bajo el SMMLV vigente: INGLABO nominal < SMMLV del año del mes.
- Proporciones = media ponderada (FEX_C18) agrupando los 9 meses; personas = suma de
  pesos / 9 (promedio mensual). EE por linealización con conglomerado = DIRECTORIO
  (la GEIH pública no trae el UPM). Diferencia 2026 − 2025 con muestras independientes.
- Mediana: promedio de las 9 medianas mensuales ponderadas (y la mediana agrupada).
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import MESES_COMPARABLES, SMMLV, TABLAS_BRIEF as RES, VARA, VENTANA_INGRESOS  # noqa: E402
from src.comun.cargar_microdatos import cargar  # noqa: E402
from src.comun.deflactor import deflactor_dic2025  # noqa: E402
from src.comun.estadistica import se_ratio_cluster, wmean, wquantile  # noqa: E402

COLS = ["YM", "ANIO", "MESN", "DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR", "FEX_C18", "OCI", "INGLABO"]


def base_ocupados(desde=VENTANA_INGRESOS[0], hasta=VENTANA_INGRESOS[1]) -> pd.DataFrame:
    d = cargar(desde, hasta, COLS)
    d = d[(d.OCI == 1) & (d.MESN <= MESES_COMPARABLES)].copy()
    d["real"] = d.INGLABO * d.YM.map(deflactor_dic2025())
    d["smmlv"] = d.ANIO.map(SMMLV)
    return d


def prop(d, mask, w):
    y = mask.astype(float).to_numpy()
    return wmean(y, d[w]), se_ratio_cluster(y, d[w], d.DIRECTORIO), d.loc[mask, w].sum() / MESES_COMPARABLES / 1e3


def comparar(d: pd.DataFrame, w: str, nombre: str, fn) -> dict:
    a, b = d[d.ANIO == 2025], d[d.ANIO == 2026]
    p25, s25, k25 = prop(a, fn(a), w)
    p26, s26, k26 = prop(b, fn(b), w)
    diff = 100 * (p26 - p25)
    se = 100 * np.hypot(s25, s26)
    return {"cifra": nombre, "peso": w, "v2025": 100 * p25, "v2026": 100 * p26, "dif": diff, "ee": se,
            "p": 2 * stats.norm.sf(abs(diff / se)), "k2025": k25, "k2026": k26, "dif_k": k26 - k25,
            "n2025": len(a), "n2026": len(b)}


def metricas(d: pd.DataFrame, w: str = "FEX_C18") -> pd.DataFrame:
    pos = d[d.INGLABO > 0]
    nn = d[d.INGLABO.notna()]
    filas = [
        comparar(pos, w, "Vara fija: % ocupados INGLABO>0 con ingreso real < $1.423.500", lambda x: x.real < VARA),
        comparar(nn, w, "Vara fija (variante: incluye INGLABO=0)", lambda x: x.real < VARA),
        comparar(pos, w, "% ocupados INGLABO>0 bajo el SMMLV vigente (nominal)", lambda x: x.INGLABO < x.smmlv),
        comparar(pos, w, "% ocupados INGLABO>0 bajo 95% del SMMLV vigente", lambda x: x.INGLABO < 0.95 * x.smmlv),
        comparar(nn, w, "% bajo SMMLV vigente (variante: incluye INGLABO=0)", lambda x: x.INGLABO < x.smmlv),
    ]
    med = {}
    for anio in (2025, 2026):
        s = pos[pos.ANIO == anio]
        mens = [wquantile(g.real, g[w]) for _, g in s.groupby("YM")]
        med[anio] = (np.mean(mens), wquantile(s.real, s[w]))
    filas.append({"cifra": "Mediana ingreso laboral real (prom. de medianas mensuales, $ dic. 2025)", "peso": w,
                  "v2025": med[2025][0], "v2026": med[2026][0], "dif": med[2026][0] - med[2025][0]})
    filas.append({"cifra": "Mediana ingreso laboral real (agrupada 9 meses, $ dic. 2025)", "peso": w,
                  "v2025": med[2025][1], "v2026": med[2026][1], "dif": med[2026][1] - med[2025][1]})
    return pd.DataFrame(filas)


def main() -> None:
    d = base_ocupados()
    # Cobertura del filtro INGLABO > 0
    cob = []
    for anio in (2025, 2026):
        s = d[d.ANIO == anio]
        cob.append({"anio": anio, "ocupados_k": s.FEX_C18.sum() / MESES_COMPARABLES / 1e3,
                    "pct_inglabo_faltante": 100 * s.loc[s.INGLABO.isna(), "FEX_C18"].sum() / s.FEX_C18.sum(),
                    "pct_inglabo_cero": 100 * s.loc[s.INGLABO == 0, "FEX_C18"].sum() / s.FEX_C18.sum()})
    pd.DataFrame(cob).to_csv(RES / "cobertura_inglabo.csv", index=False)
    print(pd.DataFrame(cob).round(3).to_string(index=False))
    m = metricas(d)
    m.to_csv(RES / "vara_fija_mediana.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 70):
        print(m.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
