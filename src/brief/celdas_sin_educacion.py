"""Celdas sin educación: TWFE con exposición predeterminada al mínimo (diseño de "bite", Card 1992).

Cifras: C_* (β Bite×Post), Cp_* (p-valor), Cpre_* (p de pre-tendencias) para ocupados/PET, asalariados/PET,
independientes cotizantes/PET, log salario por hora y log PET; Cx_log_hw y Cxp_log_hw (variante media de logs).
Tablas: resultados/brief/tablas/celdas_sin_edu_twfe.csv, celdas_sin_edu_eventos.csv,
celdas_sin_edu_exposicion.csv, celdas_sin_edu_panel.csv. exposicion_bite.py reutiliza panel_celdas().

200 celdas edad(4) × sexo(2) × dominio(25) sin educación, panel trimestral 2024T1–2026T3 (config.VENTANA_CELDAS):
  y_ct = α_c + δ_t + β·(Bite_c × Post_t) + γ·(LeyExp_c × Post_t) + ε_ct
  Bite_c   = % de ocupados 18+ de la celda (2025) con INGLABO nominal en [0,95×SM25; SM26)  (config.BITE_PISO).
  LeyExp_c = % de ocupados 18+ de la celda (2025) con P6800 > 44 horas  (config.HORAS_LEY).
  Post_t   = trimestre >= 2026T1  (config.CELDAS_POST).
  Edades (config.EDAD4_CELDAS): 18–28, 29–44, 45–59, 60+ (las de la descripción de src/05–06).
  Resultados: ocupados/PET 18+ (pp), asalariados privados/PET (pp), independientes que
  cotizan pensión/PET (pp), log salario real por hora de ocupados (INGLABO real / (P6800 × 4,33),
  INGLABO > 0 y P6800 > 0; log de la media y, como variante, media de logs), log PET.
  Ponderación: PET 18+ media de 2025 de la celda; EE agrupados por celda (200 grupos).
  Pre-tendencias: estudio de eventos (base 2025T4) con Bite × trimestre y LeyExp × trimestre;
  prueba F conjunta de los 7 coeficientes pre de Bite.
Las partes B–D de la antigua audit/a07 (series, indicadores y CINE) están en src/discontinuidad_2026/.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import (BITE_PISO, CACHE, CELDAS_BASE_EVENTOS, CELDAS_POST, EDAD4_CELDAS, EDAD_MIN_ADULTOS,  # noqa: E402
                    HORAS_LEY, KEY, SEMANAS_POR_MES, SMMLV, TABLAS_BRIEF as RES, VENTANA_CELDAS)
from src.comun.cargar_microdatos import cargar  # noqa: E402
from src.comun.deflactor import deflactor_dic2025  # noqa: E402
from src.comun.definiciones import dom25  # noqa: E402
from src.comun.estadistica import twfe  # noqa: E402


def panel_celdas(w: str, bite_den: str = "ocupados") -> tuple[pd.DataFrame, pd.DataFrame]:
    """bite_den: 'ocupados' (todos los ocupados 18+) o 'ingreso' (ocupados con INGLABO > 0, como src/09)."""
    cols = KEY + ["ANIO", "MESN", "FEX_C18", "PET", "OCI", "P6040", "P3271", "CLASE", "AREA", "INGLABO", "P6800",
                  "P6430", "P6920"]
    d = cargar(*VENTANA_CELDAS, cols)
    d = d[d.P6040 >= EDAD_MIN_ADULTOS].copy()
    if w != "FEX_C18":
        p = pd.read_parquet(CACHE / "pesos_2026.parquet", columns=KEY + [w])
        d = d.merge(p, on=KEY, how="left")
        d[w] = d[w].fillna(d.FEX_C18)
    d["w"] = d[w]
    d["edad"] = pd.cut(d.P6040, EDAD4_CELDAS[0], labels=EDAD4_CELDAS[1]).astype(str)
    d["celda"] = d.edad + "|" + d.P3271.astype(int).astype(str) + "|" + dom25(d)
    d["q"] = d.ANIO.astype(str) + "Q" + ((d.MESN - 1) // 3 + 1).astype(str)
    oc = d.OCI == 1
    d["real"] = d.INGLABO * d.YM.map(deflactor_dic2025())
    hw = oc & (d.INGLABO > 0) & (d.P6800 > 0)
    d["lhw"] = np.where(hw, np.log(d.real / (d.P6800 * SEMANAS_POR_MES)), np.nan)
    d["hw"] = np.where(hw, d.real / (d.P6800 * SEMANAS_POR_MES), np.nan)
    d["oc"] = oc.astype(float)
    d["asal"] = (oc & (d.P6430 == 1)).astype(float)
    d["indcot"] = (oc & d.P6430.isin([4, 5]) & (d.P6920 == 1)).astype(float)
    # exposición 2025 (pesos originales, predeterminada)
    e = d[(d.ANIO == 2025) & oc]
    if bite_den == "ingreso":
        e = e[e.INGLABO > 0]
    bite = e.assign(b=e.INGLABO.between(BITE_PISO * SMMLV[2025], SMMLV[2026], inclusive="left").astype(float) * e.FEX_C18,
                    l=(e.P6800 > HORAS_LEY).astype(float) * e.FEX_C18).groupby("celda")[["b", "l", "FEX_C18"]].sum()
    expo = pd.DataFrame({"bite": bite.b / bite.FEX_C18, "leyexp": bite.l / bite.FEX_C18})
    pet25 = d[d.ANIO == 2025].groupby("celda").FEX_C18.sum() / 12
    expo["pet25"] = pet25
    expo["n2025"] = d[d.ANIO == 2025].groupby("celda").size()
    g = d.groupby(["celda", "q"])
    pan = pd.DataFrame({
        "pet": g.w.sum() / g.YM.nunique(),
        "occ_pet": 100 * g.apply(lambda x: (x.w * x.oc).sum() / x.w.sum(), include_groups=False),
        "asal_pet": 100 * g.apply(lambda x: (x.w * x.asal).sum() / x.w.sum(), include_groups=False),
        "indcot_pet": 100 * g.apply(lambda x: (x.w * x.indcot).sum() / x.w.sum(), include_groups=False),
        "log_hw": g.apply(lambda x: np.average(x.lhw.dropna(), weights=x.w[x.lhw.notna()]) if x.lhw.notna().any() else np.nan,
                          include_groups=False),
        "log_mean_hw": g.apply(lambda x: np.log(np.average(x.hw.dropna(), weights=x.w[x.hw.notna()])) if x.hw.notna().any() else np.nan,
                               include_groups=False),
        "n": g.size(),
    }).reset_index()
    pan["log_pet"] = np.log(pan.pet)
    pan = pan.merge(expo, left_on="celda", right_index=True)
    pan["post"] = (pan.q >= CELDAS_POST).astype(float)
    return pan, expo


def celdas() -> None:
    filas, ev = [], []
    for w, den in [("FEX_C18", "ocupados"), ("FEX_DFL_EDU", "ocupados"), ("FEX_RAKE_EE", "ocupados"), ("FEX_C18", "ingreso")]:
        pan, expo = panel_celdas(w, den)
        if w == "FEX_C18" and den == "ocupados":
            pan.to_csv(RES / "celdas_sin_edu_panel.csv", index=False)
            wq = lambda q: float(np.interp(q, np.cumsum(expo.sort_values("bite").pet25) / expo.pet25.sum(),  # noqa: E731
                                           expo.sort_values("bite").bite))
            resumen = {"celdas": len(expo), "n2025_min": int(expo.n2025.min()), "n2025_mediana": float(expo.n2025.median()),
                       "bite_media_pond": float(np.average(expo.bite, weights=expo.pet25)), "bite_p25": wq(0.25),
                       "bite_p75": wq(0.75), "leyexp_media_pond": float(np.average(expo.leyexp, weights=expo.pet25)),
                       "corr_bite_leyexp": float(np.corrcoef(expo.bite, expo.leyexp)[0, 1])}
            pd.Series(resumen).to_csv(RES / "celdas_sin_edu_exposicion.csv")
            print(pd.Series(resumen).round(4).to_string())
        for y in ["log_hw", "log_mean_hw", "occ_pet", "asal_pet", "indcot_pet", "log_pet"]:
            r = twfe(pan, y)
            re = twfe(pan, y, eventos=True)
            pre = [c for c in re.params.index if c.startswith("B_") and c[2:] < CELDAS_BASE_EVENTOS]
            ft = re.f_test(" = 0, ".join(pre) + " = 0")
            filas.append({"peso": w, "bite_denominador": den, "resultado": y, "beta_bite_post": r.params["bite_post"], "ee": r.bse["bite_post"],
                          "p": r.pvalues["bite_post"], "gamma_ley_post": r.params["ley_post"],
                          "p_ley": r.pvalues["ley_post"], "N": int(r.nobs), "pretend_F": float(ft.fvalue),
                          "pretend_p": float(ft.pvalue), "iqr_bite": resumen["bite_p75"] - resumen["bite_p25"],
                          "efecto_p75_vs_p25": r.params["bite_post"] * (resumen["bite_p75"] - resumen["bite_p25"])})
            for c in [c for c in re.params.index if c.startswith("B_")]:
                ev.append({"peso": w, "bite_denominador": den, "resultado": y, "q": c[2:], "coef": re.params[c], "ee": re.bse[c]})
    t = pd.DataFrame(filas)
    t.to_csv(RES / "celdas_sin_edu_twfe.csv", index=False)
    pd.DataFrame(ev).to_csv(RES / "celdas_sin_edu_eventos.csv", index=False)
    with pd.option_context("display.width", 250):
        print(t.round(4).to_string(index=False))


def main() -> None:
    celdas()


if __name__ == "__main__":
    main()
