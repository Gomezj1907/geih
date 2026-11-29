"""Repesado propio de 2026 a la estructura de 2025.

Cifras: I05 (vara fija, DFL educación), I06 (vara fija, raking edu + estrato), I08 (mediana real, raking),
I10 (% bajo el SMMLV vigente, raking), I12 (vara fija, raking ampliado).
Tablas: resultados/brief/tablas/vara_fija_mediana_repesado.csv, repesado_verificacion.csv,
repesado_categorias_faltantes.csv, repesado_participaciones.csv.
Escribe los pesos 2026 en <caché>/pesos_2026.parquet; los usan bunching, celdas, Shapley y la escalera.

Para cada mes de 2026 (ene.–sep.) y dentro de cada celda edad(5) × sexo(2) × dominio(3)
se conserva la PET 15+ de la celda (FEX_C18 original) y se redistribuye entre categorías:
  - FEX_DFL_EDU : DFL por educación (4 niveles P3042) → participaciones de ene.–sep. 2025.
  - FEX_RAKE_EE : raking (IPF) que iguala a la vez educación (4) y estrato (4) a 2025.
  - FEX_RAKE_AMP: raking ampliado (tarea 5.3): educación, estrato, apartamento (P4005=2),
                  vivienda propia (P5090 ∈ {1,2}) y tarjeta de crédito (P5222S6 = 1).
Las metas son las participaciones agrupadas ene.–sep. 2025 de cada celda (FEX_C18).
Los menores de 15 años y 2025 conservan su FEX_C18.

Bandas de edad (config.EDAD5_REPESADO, elección propia, documentada): 15–24, 25–34, 35–44, 45–59, 60+.
Dominios: 23 ciudades (AREA ∈ lista DANE), resto urbano (CLASE = 1, fuera de las 23), rural (CLASE = 2).
Educación: 1–3 y 99/faltante → primaria; 4–6 bachillerato; 7–9 técnica; 10–13 universitaria.
Estrato (P4030S1A1): 1–2, 3, 4–6, otro (0, 9, faltante).
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import CACHE, RAKING_MAX_ITER, RAKING_TOL, TABLAS_BRIEF as RES, VENTANA_INGRESOS  # noqa: E402
from src.comun.cargar_microdatos import cargar  # noqa: E402
from src.comun.definiciones import KEY, dominio3, edad5, edu4, estrato4  # noqa: E402

FALTANTES: list[dict] = []


def preparar(desde, hasta) -> pd.DataFrame:
    cols = KEY + ["ANIO", "MESN", "FEX_C18", "PET", "P6040", "P3271", "CLASE", "AREA", "P3042", "P4030S1A1",
                  "P4005", "P5090", "P5222S6"]
    d = cargar(desde, hasta, cols)
    d = d[d.PET == 1].copy()
    d["celda"] = edad5(d.P6040) + "|" + d.P3271.astype(int).astype(str) + "|" + dominio3(d)
    d["edu"] = edu4(d.P3042)
    d["estr"] = estrato4(d.P4030S1A1)
    d["apto"] = np.where(d.P4005 == 2, "si", "no")
    d["propia"] = np.where(d.P5090.isin([1, 2]), "si", "no")
    d["tarjeta"] = np.where(d.P5222S6 == 1, "si", "no")
    return d


def metas_2025(d25: pd.DataFrame, var: str) -> pd.DataFrame:
    t = d25.groupby(["celda", var]).FEX_C18.sum()
    return (t / t.groupby(level=0).transform("sum")).rename("meta").reset_index()


def raking(g: pd.DataFrame, metas: dict[str, pd.DataFrame], it: int = RAKING_MAX_ITER, tol: float = RAKING_TOL) -> np.ndarray:
    w = g.FEX_C18.to_numpy(float).copy()
    total = w.sum()
    celda = g.celda.iloc[0]
    idx = {v: g[v].to_numpy() for v in metas}
    obj = {}
    for v in metas:
        m = metas[v][metas[v].celda == celda].set_index(v).meta
        presentes = set(idx[v])
        faltan = [c for c in m.index if c not in presentes and m[c] > 0]
        if faltan:
            FALTANTES.append({"celda": celda, "YM": g.YM.iloc[0], "margen": v, "faltan": ",".join(faltan),
                              "meta_perdida": float(m[faltan].sum())})
            m = m.drop(faltan)
            m = m / m.sum()  # se reescala la meta a las categorías observadas
        obj[v] = m
    for _ in range(it):
        err = 0.0
        for v, m in obj.items():
            cat = idx[v]
            act = pd.Series(w).groupby(cat).sum()
            f = (m.reindex(act.index).fillna(0) * total / act).reindex(cat).to_numpy()
            # Categorías con meta 2025 > 0 pero sin casos en 2026 no se pueden igualar (se informan).
            w = w * f
            err = max(err, float(np.max(np.abs(act.reindex(m.index).fillna(0).to_numpy() / total - m.to_numpy()))))
        if err < tol:
            break
    return w


def construir_pesos() -> pd.DataFrame:
    desde, hasta = VENTANA_INGRESOS  # 2025-01 … 2026-09 → ene.–sep. de cada año
    d25 = preparar(desde, f"{desde[:4]}-{hasta[5:]}")
    d26 = preparar(f"{hasta[:4]}-{desde[5:]}", hasta)
    vars_ = {"FEX_DFL_EDU": ["edu"], "FEX_RAKE_EE": ["edu", "estr"],
             "FEX_RAKE_AMP": ["edu", "estr", "apto", "propia", "tarjeta"]}
    metas = {v: metas_2025(d25, v) for v in ["edu", "estr", "apto", "propia", "tarjeta"]}
    out = d26[KEY + ["celda", "FEX_C18", "edu", "estr", "apto", "propia", "tarjeta"]].copy()
    for nombre, vs in vars_.items():
        partes = []
        for (_, _), g in d26.groupby(["YM", "celda"], sort=False):
            partes.append(pd.Series(raking(g, {v: metas[v] for v in vs}), index=g.index))
        out[nombre] = pd.concat(partes)
    # Verificación: PET por mes × celda preservada y márgenes alcanzados
    ver = []
    for nombre, vs in vars_.items():
        pet_err = (out.groupby(["YM", "celda"])[nombre].sum() - out.groupby(["YM", "celda"]).FEX_C18.sum()).abs().max()
        for v in vs:
            t = out.groupby(["YM", "celda", v])[nombre].sum()
            sh = (t / t.groupby(level=[0, 1]).transform("sum")).rename("logrado").reset_index()
            sh = sh.merge(metas[v], on=["celda", v], how="outer").fillna(0)
            ver.append({"peso": nombre, "margen": v,
                        "err_max_participacion_vs_meta_2025": float((sh.logrado - sh.meta).abs().max()),
                        "err_max_PET_celda": float(pet_err)})
    pd.DataFrame(ver).to_csv(RES / "repesado_verificacion.csv", index=False)
    f = pd.DataFrame(FALTANTES).drop_duplicates()
    f.to_csv(RES / "repesado_categorias_faltantes.csv", index=False)
    print(f"Celdas-mes con categoría meta sin casos en 2026: {len(f)}; meta perdida máx {f.meta_perdida.max() if len(f) else 0:.4f}")
    print(pd.DataFrame(ver).to_string(index=False))
    # Participaciones nacionales PET 15+ antes/después
    res = []
    for v, cat in [("edu", "univ"), ("estr", "4-6"), ("apto", "si"), ("tarjeta", "si"), ("propia", "si")]:
        fila = {"indicador": f"% PET 15+ {v}={cat}",
                "2025": 100 * d25.loc[d25[v] == cat, "FEX_C18"].sum() / d25.FEX_C18.sum()}
        for p in ["FEX_C18", *vars_]:
            fila[f"2026_{p}"] = 100 * out.loc[out[v] == cat, p].sum() / out[p].sum()
        res.append(fila)
    pd.DataFrame(res).to_csv(RES / "repesado_participaciones.csv", index=False)
    print(pd.DataFrame(res).round(2).to_string(index=False))
    out[KEY + list(vars_)].to_parquet(CACHE / "pesos_2026.parquet", index=False)
    return out


def main() -> None:
    construir_pesos()
    # Recalcular las cifras de ingreso con los pesos nuevos
    from src.brief.vara_fija_mediana import base_ocupados, metricas
    d = base_ocupados()
    p = pd.read_parquet(CACHE / "pesos_2026.parquet")
    d = d.merge(p, on=KEY, how="left")
    tabla = [metricas(d, "FEX_C18")]
    for w in ["FEX_DFL_EDU", "FEX_RAKE_EE", "FEX_RAKE_AMP"]:
        d[w] = d[w].fillna(d.FEX_C18)  # 2025 y ocupados < 15 (no existen) conservan FEX_C18
        assert (d.loc[d.ANIO == 2025, w] == d.loc[d.ANIO == 2025, "FEX_C18"]).all()
        tabla.append(metricas(d, w))
    t = pd.concat(tabla)
    t.to_csv(RES / "vara_fija_mediana_repesado.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_colwidth", 60):
        print(t[["cifra", "peso", "v2025", "v2026", "dif", "ee", "p", "dif_k"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
