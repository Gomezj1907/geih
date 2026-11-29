"""T14 — Factores de expansión (FEX_C18): ¿hubo una recalibración de pesos en 2026-01? (descarta "solo pesos").

Tres piezas:
1. Saltos de ΣFEX_C18 mensual (población total, PET 18+ y 24 celdas edad × sexo × dominio, 18+, con las
   bandas de config.EDAD4_CELDAS): variación de enero de 2026 frente a los 12 meses previos (z) y escalón en
   log(ΣFEX) con tendencia lineal (m1) y con tendencia + efectos de mes (m3), EE HC1. Especificación de
   src/07 (test 2c).
2. Desplazamiento-participación del % con hasta bachillerato (35–60), ene.–sep. 2025 → 2026, con celdas
   edad (35–44, 45–60) × sexo (P3271) × 25 dominios (23 ciudades por AREA, resto urbano, rural): parte "entre
   celdas" (cambio del peso de cada celda) y parte "dentro de celdas" (cambio del % dentro de cada celda).
3. Razón entre el escalón sin ponderar y el ponderado para los indicadores principales en 23 ciudades
   (de t04, t09, t10 y t11).

Predicciones:
  "Solo pesos" (una recalibración o un cambio de proyecciones de población, sin cambio en los hogares
      encuestados): ΣFEX salta en 2026-01, el cambio del % viene de la parte entre celdas y el escalón es
      MAYOR ponderado que sin ponderar (sin ponderar no habría nada).
  H3 (otros hogares en la muestra): ΣFEX sigue su tendencia (los pesos se calibran a proyecciones), el cambio
      viene de dentro de las celdas y es MAYOR sin ponderar (la calibración lo atenúa en parte).
Salidas: t14_saltos_fex.csv, t14_desplazamiento_participacion.csv, t14_pond_vs_sin_pond.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from src.comun.definiciones import dom25  # noqa: E402
from src.discontinuidad_2026.base import RES, cargar_adultos, guardar  # noqa: E402


def analizar(s: pd.Series, nombre: str) -> dict:
    s = s.sort_index()
    n = len(s)
    t = np.arange(n, dtype=float)
    k = list(s.index).index(config.DANE_QUIEBRE)
    mom = 100 * s.pct_change()
    prev = mom.iloc[k - 12:k]
    X1 = pd.DataFrame({"c": 1.0, "t": t, "post": (t >= k).astype(float)})
    y = np.log(s.to_numpy(float))
    m1 = sm.OLS(y, X1).fit(cov_type="HC1")
    mes = pd.get_dummies(pd.Series([m[5:] for m in s.index]), prefix="m", drop_first=True, dtype=float)
    X3 = pd.concat([X1, pd.Series(np.where(t >= k, t - k, 0.0), name="pend_post"), mes], axis=1)
    m3 = sm.OLS(y, X3).fit(cov_type="HC1")
    e25 = s[[i for i in s.index if i.startswith("2025") and int(i[5:]) <= 9]].sum()
    e26 = s[[i for i in s.index if i.startswith("2026") and int(i[5:]) <= 9]].sum()
    return {"serie": nombre, "fex_dic2025_mill": s.iloc[k - 1] / 1e6, "fex_ene2026_mill": s.iloc[k] / 1e6,
            "var_ene2026_pct": mom.iloc[k], "z_ene2026": (mom.iloc[k] - prev.mean()) / prev.std(),
            **{f"var_ene{a}_pct": mom.loc[f"{a}-01"] for a in (2023, 2024, 2025)},
            "m1_escalon_log": m1.params["post"], "m1_p": m1.pvalues["post"],
            "m3_escalon_log": m3.params["post"], "m3_p": m3.pvalues["post"], "dlog_enesep_26_25": np.log(e26 / e25)}


def main() -> None:
    d = cargar_adultos(["P3271", "P3042"], edad=None)
    filas = [analizar(d.groupby("YM").FEX_C18.sum(), "población total")]
    a = d[d.P6040 >= 18].copy()
    filas.append(analizar(a.groupby("YM").FEX_C18.sum(), "PET 18+"))
    cortes, etiq = config.EDAD4_CELDAS
    a["edad4"] = pd.cut(a.P6040, cortes, labels=etiq).astype(str)
    a["sexo"] = np.where(a.P3271 == 1, "H", "M")
    for (e, s, dm), x in a.groupby(["edad4", "sexo", "dom"]):
        filas.append(analizar(x.groupby("YM").FEX_C18.sum(), f"{e} | {s} | {dm}"))
    F = pd.DataFrame(filas)
    F["tipo"] = np.where(F.serie.str.contains(r"\|"), "celda edad×sexo×dominio", "agregado")
    guardar(F, "t14_saltos_fex.csv")
    with pd.option_context("display.width", 250):
        print(F.round(4).to_string(index=False))
    c = F[F.tipo != "agregado"]
    print(f"Celdas con escalón m3 p<0,05: {int((c.m3_p < 0.05).sum())} de {len(c)}; |escalón m3| máx {c.m3_escalon_log.abs().max():.4f}")

    # 2. desplazamiento-participación
    b = d[d.P6040.between(*config.DANE_EDAD) & (d.MESN <= 9) & d.ANIO.isin([2025, 2026]) & d.P3042.notna()].copy()
    b["hs"] = b.P3042.between(1, 6).astype(float)
    b["celda"] = np.where(b.P6040 <= 44, "35-44", "45-60") + "|" + b.P3271.astype(int).astype(str) + "|" + dom25(b)
    filas = []
    for amb, sub in (("Nacional", b), ("23 ciudades", b[b.dom == "23 ciudades"])):
        for pond in (True, False):
            w = sub.FEX_C18 if pond else pd.Series(1.0, index=sub.index)
            g = sub.assign(w=w, whs=w * sub.hs).groupby(["ANIO", "celda"])[["w", "whs"]].sum()
            sh = (g.w / g.w.groupby(level=0).transform("sum")).unstack(0).fillna(0)
            pc = (g.whs / g.w).unstack(0)
            pc = pc.fillna(pc.mean())
            s0, s1 = (sh[2025] * pc[2025]).sum(), (sh[2026] * pc[2026]).sum()
            entre = ((sh[2026] - sh[2025]) * 0.5 * (pc[2025] + pc[2026])).sum()
            dentro = (0.5 * (sh[2025] + sh[2026]) * (pc[2026] - pc[2025])).sum()
            filas.append({"ambito": amb, "ponderado": pond, "n_celdas": len(sh), "hs_2025": 100 * s0, "hs_2026": 100 * s1,
                          "delta_pp": 100 * (s1 - s0), "entre_celdas_pp": 100 * entre, "dentro_celdas_pp": 100 * dentro,
                          "dentro_pct_del_cambio": 100 * dentro / (s1 - s0)})
    D = pd.DataFrame(filas)
    guardar(D, "t14_desplazamiento_participacion.csv")
    print(D.round(3).to_string(index=False))

    # 3. ponderado vs. sin ponderar (23 ciudades)
    r = []
    e4 = pd.read_csv(RES / "t04_escalon_ventanas.csv")
    for v in ("2022-26", "2024-26"):
        x = e4[e4.ventana == v].set_index("serie").d
        r.append({"indicador": "Hasta bachillerato (P3042 1–6)", "ventana": v, "d_pond": x["23 ciudades pond."],
                  "d_sin_pond": x["23 ciudades sin pond."]})
    for f in ("t09_indicadores_otros_modulos.csv", "t10_ocupacion_ciuo.csv", "t11_coherencia_educacion.csv"):
        t = pd.read_csv(RES / f)
        t = t[t.ambito == "23 ciudades"]
        for ind, x in t.groupby("indicador", sort=False):
            for v, col in (("2022-26", "escalon_d"), ("2024-26", "escalon24_d")):
                r.append({"indicador": ind, "ventana": v, "d_pond": float(x[x.ponderado][col].iloc[0]),
                          "d_sin_pond": float(x[~x.ponderado][col].iloc[0])})
    R = pd.DataFrame(r)
    R["razon_sin_pond_sobre_pond"] = R.d_sin_pond / R.d_pond
    R["mayor_sin_ponderar"] = R.d_sin_pond.abs() > R.d_pond.abs()
    guardar(R, "t14_pond_vs_sin_pond.csv")
    print(R.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
