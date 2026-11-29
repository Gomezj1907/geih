"""T13 — Informante (P6016) y descomposición de Kitagawa (descarta H2: cambio en quién responde).

P6016 = número de orden de la persona que dio la información; autorreporte si P6016 == ORDEN
(los dos informados). Personas de 35–60; % con hasta bachillerato = P3042 ∈ 1–6 sobre todas las personas
(como en src/08: un P3042 faltante cuenta como "no").

1. Serie mensual del % de autorreporte (ámbitos, ponderación, escalón y sup-Wald como en T9).
2. Kitagawa simétrica con dos grupos (autorreporte / proxy) entre ene.–sep. 2025 y ene.–sep. 2026
   (y, como placebo, 2024 → 2025):
     Δs = Δp·½[(s_a0 + s_a1) − (s_p0 + s_p1)]  +  [½(p0 + p1)·Δs_a + ½(q0 + q1)·Δs_p]
          (mezcla de informantes)                 (cambio dentro de cada tipo de informante)
   con p = % autorreporte, q = 1 − p, s_a y s_p = % hasta bachillerato entre autorreportados y proxy.
   Es la especificación de src/08 (V4, _kitagawa_decomp). Se compara automáticamente con
   outputs/tables/08_v4_informant_annual_decomp.csv (config.TABLAS_V0) cuando la tabla existe.

Predicciones:
  H2 (cambió quién responde: más proxies que "suben" la educación de otros): el autorreporte cae en 2026-01
      y la parte de mezcla explica una fracción relevante de Δs.
  H3 / H1: autorreporte estable y mezcla ≈ 0; el cambio ocurre dentro de cada tipo de informante.

Salidas: t13_autorreporte.csv, t13_kitagawa.csv (con columnas previas y diferencias).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from src.discontinuidad_2026.base import cargar_adultos, guardar, tabla_indicadores  # noqa: E402

PREVIO = {"Nacional": "All 35-60", "23 ciudades": "23_ciudades", "resto urbano": "resto_urbano", "rural": "rural"}


def stats(d: pd.DataFrame, pond: bool) -> dict:
    w = d.FEX_C18.to_numpy(float) if pond else np.ones(len(d))
    a, p, hs = d.auto.to_numpy(bool), d.proxy.to_numpy(bool), d.hs.to_numpy(float)
    return {"p": w[a].sum() / w.sum(), "q": w[p].sum() / w.sum(), "s": (w * hs).sum() / w.sum(),
            "sa": (w[a] * hs[a]).sum() / w[a].sum(), "sp": (w[p] * hs[p]).sum() / w[p].sum(), "n": len(d)}


def kitagawa(d0: pd.DataFrame, d1: pd.DataFrame, pond: bool) -> dict:
    a, b = stats(d0, pond), stats(d1, pond)
    delta = b["s"] - a["s"]
    mezcla = (b["p"] - a["p"]) * 0.5 * ((a["sa"] + b["sa"]) - (a["sp"] + b["sp"]))
    dentro = 0.5 * (a["p"] + b["p"]) * (b["sa"] - a["sa"]) + 0.5 * (a["q"] + b["q"]) * (b["sp"] - a["sp"])
    resid = delta - mezcla - dentro  # personas sin P6016 u ORDEN válidos (q ≠ 1 − p)
    return {"n_t0": a["n"], "n_t1": b["n"], "autorreporte_t0_pct": 100 * a["p"], "autorreporte_t1_pct": 100 * b["p"],
            "hs_t0_pct": 100 * a["s"], "hs_t1_pct": 100 * b["s"], "delta_hs_pp": 100 * delta,
            "mezcla_informante_pp": 100 * mezcla, "dentro_de_grupo_pp": 100 * dentro, "residuo_pp": 100 * resid,
            "mezcla_pct_del_cambio": 100 * mezcla / delta}


def main() -> None:
    d = cargar_adultos(["ORDEN", "P6016", "P3042"])
    valido = d.P6016.notna() & d.ORDEN.notna()
    d["auto"] = valido & (d.P6016 == d.ORDEN)
    d["proxy"] = valido & (d.P6016 != d.ORDEN)
    d["autoinf"] = d.auto.astype(float).where(valido)
    d["hs"] = d.P3042.between(1, 6).astype(float)
    T, _ = tabla_indicadores([("Informante = la persona (P6016=ORDEN)", d, "autoinf")])
    guardar(T, "t13_autorreporte.csv")
    print(T[["ambito", "ponderado", "enesep_2025", "enesep_2026", "escalon_d", "escalon_p", "escalon24_d", "escalon24_p",
             "mes_supwald"]].round(3).to_string(index=False))

    filas = []
    for comp, (a0, a1) in {"2025_Jan_Sep_to_2026_Jan_Sep": (2025, 2026), "2024_Jan_Sep_to_2025_Jan_Sep": (2024, 2025)}.items():
        e9 = d[d.MESN <= 9]
        for amb in PREVIO:
            sub = e9 if amb == "Nacional" else e9[e9.dom == amb]
            for pond in (True, False):
                filas.append({"comparacion": comp, "ambito": amb, "ponderado": pond,
                              **kitagawa(sub[sub.ANIO == a0], sub[sub.ANIO == a1], pond)})
    K = pd.DataFrame(filas)
    prev_p = config.TABLAS_V0 / "08_v4_informant_annual_decomp.csv"
    if prev_p.exists():
        pv = pd.read_csv(prev_p)
        pv = pv[pv.row_type == "kitagawa_decomp"].assign(
            ambito=lambda x: x.subgroup.map({v: k for k, v in PREVIO.items()}),
            ponderado=lambda x: x.weighting == "FEX_C18")
        pv = pv.dropna(subset=["ambito"])[["period", "ambito", "ponderado", "delta_s_total_pp", "kitagawa_informant_mix_pp",
                                          "kitagawa_mix_share_pct", "p_self_t0_pct", "p_self_t1_pct"]]
        pv.columns = ["comparacion", "ambito", "ponderado", "previo_delta_hs_pp", "previo_mezcla_pp", "previo_mezcla_pct",
                      "previo_autorreporte_t0_pct", "previo_autorreporte_t1_pct"]
        K = K.merge(pv, on=["comparacion", "ambito", "ponderado"], how="left")
        K["dif_delta_hs_pp"] = K.delta_hs_pp - K.previo_delta_hs_pp
        K["dif_mezcla_pp"] = K.mezcla_informante_pp - K.previo_mezcla_pp
        K["replicada"] = (K.dif_delta_hs_pp.abs() < 0.01) & (K.dif_mezcla_pp.abs() < 0.005)
    guardar(K, "t13_kitagawa.csv")
    with pd.option_context("display.width", 250):
        print(K.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
