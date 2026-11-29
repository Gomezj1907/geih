"""Bunching a la Cengiz et al. (2019): masa faltante y excedente alrededor del nuevo mínimo.

Cifras: B{2.15,2.30,2.50,2.80}M (neto formal, miles), BP* (en pp de la PET), BPp* (p-valor),
BR* (raking edu + estrato), BA* y BAp2.80M (raking ampliado), BPL (placebo $3,0–4,5 M).
Tabla: resultados/brief/tablas/bunching.csv. Parámetros: config.BUNCHING_*.

Especificación (tomada de la descripción metodológica de outputs/*.md, no del código):
- Periodos (config.BUNCHING_MESES): mar.–jun. 2026 (post) vs. mar.–jun. 2025 (pre). Promedio mensual de personas.
- Ingreso laboral real (INGLABO > 0) en pesos de dic. 2025; bins de $50.000.
- Masa faltante: cambio en personas con ingreso real en [$1,25M; $1,65M).
- Masa excedente: cambio en [$1,65M; tope), tope ∈ {2,15; 2,30; 2,50; 2,80} M.
- Placebo: cambio en [$3,0M; $4,5M).
- Neto en pp de la PET: cambio en (personas / PET 15+) × 100.
- Segmentos: todos los ocupados; formales = cotizan a pensión (P6920 = 1); informales = resto.
  Variantes: formal = P6920 ∈ {1, 3}; formal = definición DANE de informalidad (EI = 1).
- EE: totales con conglomerado DIRECTORIO; periodos independientes; la PET se trata como fija
  (está calibrada a proyecciones de población).
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import (BUNCHING_FALTANTE, BUNCHING_MESES, BUNCHING_PLACEBO, BUNCHING_TOPES, CACHE, KEY,  # noqa: E402
                    TABLAS_BRIEF as RES, VENTANA_INGRESOS)
from src.comun.cargar_microdatos import cargar  # noqa: E402
from src.comun.deflactor import deflactor_dic2025  # noqa: E402
from src.comun.definiciones import informalidad_dane  # noqa: E402
from src.comun.estadistica import se_total_cluster  # noqa: E402

TOPES = BUNCHING_TOPES
LO, MID = BUNCHING_FALTANTE
PLACEBO = BUNCHING_PLACEBO


def datos(meses_: list[str]) -> pd.DataFrame:
    cols = KEY + ["ANIO", "MESN", "FEX_C18", "PET", "OCI", "INGLABO", "P6920", "P6430", "RAMA2D_R4", "OFICIO_C8",
                  "P3045S1", "P3046", "P3069", "P6765", "P3065", "P3066", "P3067", "P3067S1", "P3067S2", "P6775",
                  "P3068", "P6100", "P6110", "P6450", "P6930", "P6940", "P3042"]
    d = cargar(*VENTANA_INGRESOS, cols)
    d = d[d.MESN.isin(meses_)].copy()
    p = pd.read_parquet(CACHE / "pesos_2026.parquet")
    d = d.merge(p, on=KEY, how="left")
    for w in ["FEX_DFL_EDU", "FEX_RAKE_EE", "FEX_RAKE_AMP"]:
        d[w] = d[w].fillna(d.FEX_C18)
    d["real"] = d.INGLABO * d.YM.map(deflactor_dic2025())
    oc = d.OCI == 1
    d["EI"] = np.nan
    d.loc[oc, "EI"] = informalidad_dane(d[oc])
    return d


def tramo(d, seg, a, b):
    return (d.OCI == 1) & (d.INGLABO > 0) & seg & (d.real >= a) & (d.real < b)


def cambio(d, mask, w, nmes):
    """Cambio post − pre en personas (miles, prom. mensual) y en pp de PET."""
    out = {}
    for anio in (2025, 2026):
        s = d[d.ANIO == anio]
        y = mask[s.index].astype(float)
        pet = s.loc[s.PET == 1, w].sum() / nmes
        tot = (s[w] * y).sum() / nmes
        se = se_total_cluster(y, s[w], s.DIRECTORIO, k=nmes)
        out[anio] = (tot, se, pet)
    dk = (out[2026][0] - out[2025][0]) / 1e3
    sek = np.hypot(out[2026][1], out[2025][1]) / 1e3
    dpp = 100 * (out[2026][0] / out[2026][2] - out[2025][0] / out[2025][2])
    sepp = 100 * np.hypot(out[2026][1] / out[2026][2], out[2025][1] / out[2025][2])
    return dk, sek, dpp, sepp, out[2025][2] / 1e6, out[2026][2] / 1e6


def tabla(d: pd.DataFrame, w: str, nmes: int) -> pd.DataFrame:
    segs = {
        "Todos los ocupados": pd.Series(True, index=d.index),
        "Formales (P6920=1)": d.P6920 == 1,
        "Informales (P6920≠1)": d.P6920 != 1,
        "Formales (P6920∈{1,3})": d.P6920.isin([1, 3]),
        "Formales (EI DANE)": d.EI == 1,
        "Formales (P6920=1), educ. ≤ bachillerato": (d.P6920 == 1) & d.P3042.between(1, 6),
    }
    filas = []
    for nombre, seg in segs.items():
        f_k, f_se, f_pp, f_sepp, pet0, pet1 = cambio(d, tramo(d, seg, LO, MID), w, nmes)
        pl = cambio(d, tramo(d, seg, *PLACEBO), w, nmes)
        for tope in TOPES:
            e_k, e_se, e_pp, e_sepp, *_ = cambio(d, tramo(d, seg, MID, tope), w, nmes)
            n_k, n_se, n_pp, n_sepp, *_ = cambio(d, tramo(d, seg, LO, tope), w, nmes)
            filas.append({"peso": w, "segmento": nombre, "tope": tope, "faltante_k": f_k, "faltante_ee": f_se,
                          "excedente_k": e_k, "excedente_ee": e_se, "neto_k": n_k, "neto_ee": n_se,
                          "neto_p": 2 * stats.norm.sf(abs(n_k / n_se)), "ratio_exc_falt": -e_k / f_k,
                          "neto_pp_pet": n_pp, "neto_pp_ee": n_sepp, "neto_pp_p": 2 * stats.norm.sf(abs(n_pp / n_sepp)),
                          "placebo_pp_pet": pl[2], "placebo_pp_ee": pl[3], "placebo_p": 2 * stats.norm.sf(abs(pl[2] / pl[3])),
                          "pet_pre_M": pet0, "pet_post_M": pet1})
    return pd.DataFrame(filas)


def main() -> None:
    d = datos(BUNCHING_MESES)
    t = pd.concat([tabla(d, w, len(BUNCHING_MESES)) for w in ["FEX_C18", "FEX_DFL_EDU", "FEX_RAKE_EE", "FEX_RAKE_AMP"]])
    t.to_csv(RES / "bunching.csv", index=False)
    cols = ["peso", "segmento", "tope", "faltante_k", "excedente_k", "neto_k", "neto_ee", "neto_p", "neto_pp_pet",
            "neto_pp_ee", "neto_pp_p", "placebo_pp_pet", "placebo_p"]
    with pd.option_context("display.width", 250):
        print(t[t.segmento.isin(["Todos los ocupados", "Formales (P6920=1)"])][cols].round(3).to_string(index=False))
        print(t[(t.peso == "FEX_C18") & ~t.segmento.isin(["Todos los ocupados", "Formales (P6920=1)"])][cols].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
