"""Primera etapa salarial en celdas CON educación (réplica independiente de src/06).

Cifras: F01 (β log salario/hora, ocupados), F02 (asalariados), F03 (p pre-tendencias), F04 (β con raking),
F05 (β ocupados/PET). Las magnitudes p75 vs. p25 (P01–P02) salen de exposicion_bite.py con esta tabla.
Tablas: resultados/brief/tablas/celdas_con_edu_twfe.csv, celdas_con_edu_exposicion.csv.

Especificación (outputs/revision_celdas_demograficas_resultados.md §1–2):
- Celdas educación(4) × edad(4: 18–28, 29–44, 45–59, 60+) × sexo(2) × dominio(3) = 96.
- Regla de fusión (config.MIN_N_CELDA_2025): si n_2025 < 250, unir resto urbano + rural → "resto país" (mismo edu×edad×sexo).
- Bite_2025_emp = % de ocupados con INGLABO > 0 de la celda (2025) con INGLABO en [0,95×SM25; SM26).
- LeyExp_2025 = % de ocupados con P6800 > 44.
- Panel trimestral 2024T1–2026T3; TWFE con efectos de celda y trimestre; β(Bite×Post), γ(LeyExp×Post);
  ponderación PET 18+ 2025 de la celda; EE agrupados por celda; prueba F de pre-tendencias.
- Resultados: log del salario real por hora medio (log de la media; ocupados y asalariados privados),
  y la media de logs como variante. También ocupados/PET.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import (BITE_PISO, CACHE, CELDAS_BASE_EVENTOS, CELDAS_POST, EDAD4_CELDAS, EDAD_MIN_ADULTOS,  # noqa: E402
                    HORAS_LEY, KEY, MIN_N_CELDA_2025, SEMANAS_POR_MES, SMMLV, TABLAS_BRIEF as RES, VENTANA_CELDAS)
from src.comun.cargar_microdatos import cargar  # noqa: E402
from src.comun.deflactor import deflactor_dic2025  # noqa: E402
from src.comun.definiciones import dominio3, edu4  # noqa: E402
from src.comun.estadistica import twfe  # noqa: E402


def panel(w: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    cols = KEY + ["ANIO", "MESN", "FEX_C18", "OCI", "P6040", "P3271", "CLASE", "AREA", "P3042", "INGLABO", "P6800", "P6430"]
    d = cargar(*VENTANA_CELDAS, cols)
    d = d[d.P6040 >= EDAD_MIN_ADULTOS].copy()
    if w != "FEX_C18":
        d = d.merge(pd.read_parquet(CACHE / "pesos_2026.parquet", columns=KEY + [w]), on=KEY, how="left")
        d[w] = d[w].fillna(d.FEX_C18)
    d["w"] = d[w]
    d["edad"] = pd.cut(d.P6040, EDAD4_CELDAS[0], labels=EDAD4_CELDAS[1]).astype(str)
    d["dom"] = dominio3(d)
    d["edu"] = edu4(d.P3042)
    base = d.edu + "|" + d.edad + "|" + d.P3271.astype(int).astype(str)
    d["celda"] = base + "|" + d.dom
    n25 = d[d.ANIO == 2025].groupby("celda").size()
    chicas = set(n25[n25 < MIN_N_CELDA_2025].index)
    fusion = d.celda.isin(chicas) | (d.dom.isin(["rural", "resto_urb"]) & (base + "|rural").isin(chicas)) | \
             (d.dom.isin(["rural", "resto_urb"]) & (base + "|resto_urb").isin(chicas))
    d.loc[fusion & d.dom.isin(["rural", "resto_urb"]), "celda"] = base + "|resto_pais"
    d["q"] = d.ANIO.astype(str) + "Q" + ((d.MESN - 1) // 3 + 1).astype(str)
    oc = d.OCI == 1
    real = d.INGLABO * d.YM.map(deflactor_dic2025())
    hwm = oc & (d.INGLABO > 0) & (d.P6800 > 0)
    d["hw"] = np.where(hwm, real / (d.P6800 * SEMANAS_POR_MES), np.nan)
    d["hw_asal"] = np.where(hwm & (d.P6430 == 1), d.hw, np.nan)
    d["oc"] = oc.astype(float)
    e = d[(d.ANIO == 2025) & oc]
    ei = e[e.INGLABO > 0]
    expo = pd.DataFrame({
        "bite": ei.assign(b=ei.INGLABO.between(BITE_PISO * SMMLV[2025], SMMLV[2026], inclusive="left") * ei.FEX_C18)
                  .groupby("celda").b.sum() / ei.groupby("celda").FEX_C18.sum(),
        "leyexp": e.assign(l=(e.P6800 > HORAS_LEY) * e.FEX_C18).groupby("celda").l.sum() / e.groupby("celda").FEX_C18.sum(),
        "pet25": d[d.ANIO == 2025].groupby("celda").FEX_C18.sum() / 12,
        "n2025": d[d.ANIO == 2025].groupby("celda").size()})
    g = d.groupby(["celda", "q"])

    def lmean(x, c):
        m = x[c].notna()
        return np.log(np.average(x.loc[m, c], weights=x.loc[m, "w"])) if m.any() else np.nan

    def meanlog(x, c):
        m = x[c].notna()
        return np.average(np.log(x.loc[m, c]), weights=x.loc[m, "w"]) if m.any() else np.nan

    pan = pd.DataFrame({
        "log_hw": g.apply(lambda x: lmean(x, "hw"), include_groups=False),
        "log_hw_asal": g.apply(lambda x: lmean(x, "hw_asal"), include_groups=False),
        "meanlog_hw": g.apply(lambda x: meanlog(x, "hw"), include_groups=False),
        "occ_pet": 100 * g.apply(lambda x: np.average(x.oc, weights=x.w), include_groups=False),
    }).reset_index().merge(expo, left_on="celda", right_index=True)
    pan["post"] = (pan.q >= CELDAS_POST).astype(float)
    return pan, expo


def main() -> None:
    filas = []
    for w in ["FEX_C18", "FEX_RAKE_EE"]:
        pan, expo = panel(w)
        q = lambda p: float(np.interp(p, np.cumsum(expo.sort_values("bite").pet25) / expo.pet25.sum(),  # noqa: E731
                                      expo.sort_values("bite").bite))
        iqr = q(0.75) - q(0.25)
        if w == "FEX_C18":
            print(f"celdas={len(expo)}, n2025 mín={expo.n2025.min()}, Bite media pond={np.average(expo.bite, weights=expo.pet25):.4f}, "
                  f"p25={q(.25):.4f}, p75={q(.75):.4f}, IQR={iqr:.4f}")
            expo.to_csv(RES / "celdas_con_edu_exposicion.csv")
        for y in ["log_hw", "log_hw_asal", "meanlog_hw", "occ_pet"]:
            r = twfe(pan, y)
            re = twfe(pan, y, eventos=True)
            pre = [c for c in re.params.index if c.startswith("B_") and c[2:] < CELDAS_BASE_EVENTOS]
            ft = re.f_test(" = 0, ".join(pre) + " = 0")
            filas.append({"peso": w, "resultado": y, "celdas": len(expo), "beta": r.params["bite_post"], "ee": r.bse["bite_post"],
                          "p": r.pvalues["bite_post"], "pretend_p": float(ft.pvalue), "iqr_bite": iqr,
                          "efecto_p75_p25": r.params["bite_post"] * iqr})
    t = pd.DataFrame(filas)
    t.to_csv(RES / "celdas_con_edu_twfe.csv", index=False)
    print(t.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
