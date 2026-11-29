"""HEREDADO de audit/a07 (partes B–D): series de educación 35–60, indicadores de 2026 y CINE.
El frente F2 lo reparte en t01…t16. Docstring original:
Bloque 5 — Celdas sin educación (TWFE) y discontinuidad de la muestra en 2026.

Parte A — 200 celdas edad(4) × sexo(2) × dominio(25) sin educación, panel trimestral 2024T1–2026T3:
  y_ct = α_c + δ_t + β·(Bite_c × Post_t) + γ·(LeyExp_c × Post_t) + ε_ct
  Bite_c   = % de ocupados 18+ de la celda (2025) con INGLABO nominal en [0,95×SM25; SM26).
  LeyExp_c = % de ocupados 18+ de la celda (2025) con P6800 > 44 horas.
  Edades: 18–28, 29–44, 45–59, 60+ (las de la descripción de src/05–06).
  Resultados: ocupados/PET 18+ (pp), asalariados privados/PET (pp), independientes que
  cotizan pensión/PET (pp), log salario real por hora de ocupados (media de logs,
  INGLABO real / (P6800 × 4,33), INGLABO > 0 y P6800 > 0), log PET.
  Ponderación: PET 18+ media de 2025 de la celda; EE agrupados por celda (200 grupos).
  Pre-tendencias: estudio de eventos (base 2025T4) con Bite × trimestre y LeyExp × trimestre;
  prueba F conjunta de los 7 coeficientes pre de Bite.
Parte B — % con hasta bachillerato (P3042 1–6), 35–60 años, mensual 2022-01 a 2026-09.
Parte C — Indicadores ajenos a educación (35–60), escalón en 2026-01 con tendencia lineal.
Parte D — CINE 11 (sintaxis SAS del DANE, anex-GEIHFLE-2025) validado contra el anexo 2024–2025.
"""
from __future__ import annotations

import sys

import numpy as np
import openpyxl
import pandas as pd
import statsmodels.api as sm
from scipy import stats

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import CIUDADES23, EXT, KEY, RES_DANE as RES  # noqa: E402,F401
from src.comun.cargar_microdatos import cargar  # noqa: E402





# --------------------------------------------------------------------------- Parte A






# --------------------------------------------------------------------------- Partes B y C
def escalon(serie: pd.Series, desde: str = "2022-01") -> tuple[float, float, float]:
    """y_t = a + b·t + d·I(t ≥ 2026-01) por MCO en [desde, 2026-09]; devuelve d, t, p."""
    s = serie.dropna().loc[desde:]
    X = pd.DataFrame({"t": np.arange(len(s)), "d": (s.index >= "2026-01").astype(float)}, index=s.index)
    r = sm.OLS(s, sm.add_constant(X)).fit()
    return float(r.params["d"]), float(r.tvalues["d"]), float(r.pvalues["d"])


def partes_bc() -> None:
    cols = KEY + ["ANIO", "MESN", "FEX_C18", "P6040", "CLASE", "AREA", "P3042", "P3042S1", "P3043", "P4030S1A1",
                  "P4005", "P5090", "P5222S4", "P5222S6", "OCI", "OFICIO_C8", "P6016"]
    d = cargar("2022-01", "2026-09", cols)
    d = d[d.P6040.between(35, 60)].copy()
    d["hs"] = d.P3042.between(1, 6).astype(float)
    d["dom"] = np.where(d.CLASE == 2, "rural", np.where(d.AREA.isin(CIUDADES23), "23 ciudades", "resto urbano"))
    d["c1"] = np.where(d.CLASE == 1, "cabecera", "resto")
    d["sinP3042"] = d.P3042.isna() | (d.P3042 == 99)

    def serie(sub, var, pond=True):
        g = sub.groupby("YM")
        return g.apply(lambda x: 100 * (np.average(x[var], weights=x.FEX_C18) if pond else x[var].mean()),
                       include_groups=False)

    S = {"Nacional pond.": serie(d, "hs"), "Nacional sin pond.": serie(d, "hs", False),
         "23 ciudades pond.": serie(d[d.dom == "23 ciudades"], "hs"),
         "23 ciudades sin pond.": serie(d[d.dom == "23 ciudades"], "hs", False),
         "Cabecera (CLASE=1) pond.": serie(d[d.CLASE == 1], "hs"),
         "Resto urbano pond.": serie(d[d.dom == "resto urbano"], "hs"),
         "Rural pond.": serie(d[d.dom == "rural"], "hs")}
    S = pd.DataFrame(S)
    S.to_csv(RES / "a07_serie_hasta_bachillerato_35_60.csv")
    res = []
    pre = S.loc[:"2025-12"]
    for c in S:
        dif = S[c].diff().loc["2022-02":"2025-12"]
        dm = S[c]["2026-01"] - S[c]["2025-12"]
        dd, tt, pp = escalon(S[c])
        fila = {"serie": c, **{f"prom_{a}": S[c][[i for i in S.index if i.startswith(str(a))]].mean() for a in range(2022, 2027)},
                "dic2025": S[c]["2025-12"], "ene2026": S[c]["2026-01"], "delta_dic_ene": dm,
                "z_delta": dm / dif.std(), "n_cambios_ref": len(dif), "rango_min_22_25": pre[c].min(),
                "rango_max_22_25": pre[c].max(), "meses2026_dentro_rango": int(S[c].loc["2026-01":].between(pre[c].min(), pre[c].max()).sum()),
                "min_2026": S[c].loc["2026-01":].min(), "max_2026": S[c].loc["2026-01":].max(),
                "escalon_d": dd, "escalon_t": tt, "escalon_p": pp,
                **dict(zip(["escalon24_d", "escalon24_t", "escalon24_p"], escalon(S[c], "2024-01"))),
                "dif_enesep_26_25": S[c].loc["2026-01":"2026-09"].mean() - S[c].loc["2025-01":"2025-09"].mean()}
        res.append(fila)
    R = pd.DataFrame(res)
    R.to_csv(RES / "a07_resumen_series_educacion.csv", index=False)
    with pd.option_context("display.width", 300):
        print(R.round(3).to_string(index=False))
    # dic→ene previos (estacionalidad)
    est = pd.DataFrame({c: {f"{a}12→{a+1}01": S[c][f"{a+1}-01"] - S[c][f"{a}-12"] for a in range(2022, 2026)} for c in S}).T
    est.to_csv(RES / "a07_saltos_dic_ene.csv")
    print(est.round(3).to_string())
    # Ciudades: cambio ene.–sep. 2026 vs. 2025
    c23 = d[d.dom == "23 ciudades"]
    cam = c23.groupby(["AREA", "ANIO"]).apply(
        lambda x: 100 * np.average(x.hs[x.MESN <= 9], weights=x.FEX_C18[x.MESN <= 9]) if (x.MESN <= 9).any() else np.nan,
        include_groups=False).unstack()
    cam["dif_26_25"] = cam[2026] - cam[2025]
    cam.sort_values("dif_26_25").to_csv(RES / "a07_ciudades_cambio.csv")
    print("Ciudades con descenso:", int((cam.dif_26_25 < 0).sum()), "de", len(cam))
    print(cam.dif_26_25.sort_values().round(2).head(10).to_string())
    # Composición por código P3042 (nacional, 35–60)
    cod = d[d.MESN <= 9].assign(c=d.P3042.fillna(-1)).groupby(["ANIO", "c"]).FEX_C18.sum()
    cod = 100 * cod / cod.groupby(level=0).transform("sum")
    cod = cod.unstack(0)
    cod["dif_26_25"] = cod[2026] - cod[2025]
    cod.to_csv(RES / "a07_codigos_p3042.csv")
    print(cod[[2025, 2026, "dif_26_25"]].round(2).to_string())

    # Parte C: indicadores ajenos a educación (23 ciudades, 35–60)
    d["estr46"] = d.P4030S1A1.isin([4, 5, 6]).astype(float)
    d["apto"] = (d.P4005 == 2).astype(float)
    d["propia"] = d.P5090.isin([1, 2]).astype(float)
    d["tarjeta"] = (d.P5222S6 == 1).astype(float)
    d["credviv"] = (d.P5222S4 == 1).astype(float)
    d["autoinf"] = (d.P6016 == d.ORDEN).astype(float)
    d["univ_titulo"] = d.P3043.isin([7, 8, 9, 10]).astype(float)
    d["posgrado_titulo"] = d.P3043.isin([8, 9, 10]).astype(float)
    oc = d[d.OCI == 1].copy()
    oc["ciuo13"] = oc.OFICIO_C8.astype("string").str[:1].isin(["1", "2", "3"]).astype(float)
    ind = []
    for nombre, base, var in [("Estrato 4–6", d, "estr46"), ("Apartamento (P4005=2)", d, "apto"),
                              ("Vivienda propia (P5090∈{1,2})", d, "propia"), ("Tarjeta de crédito (P5222S6)", d, "tarjeta"),
                              ("Crédito de vivienda (P5222S4)", d, "credviv"),
                              ("Título universitario o más (P3043≥7)", d, "univ_titulo"),
                              ("Título de posgrado (P3043≥8)", d, "posgrado_titulo"),
                              ("CIUO-08 grupos 1–3 (ocupados)", oc, "ciuo13"),
                              ("Informante = la persona (P6016=ORDEN)", d, "autoinf")]:
        for ambito in ["23 ciudades", "Nacional"]:
            sub = base[base.dom == "23 ciudades"] if ambito == "23 ciudades" else base
            for pond in (True, False):
                s = serie(sub, var, pond)
                dd, tt, pp = escalon(s)
                ind.append({"indicador": nombre, "ambito": ambito, "ponderado": pond,
                            "dif_enesep_26_25": s.loc["2026-01":"2026-09"].mean() - s.loc["2025-01":"2025-09"].mean(),
                            "escalon_d": dd, "escalon_t": tt, "escalon_p": pp,
                            **dict(zip(["escalon24_d", "escalon24_t", "escalon24_p"], escalon(s, "2024-01"))),
                            "prom_2025": s.loc["2025-01":"2025-12"].mean(), "prom_2026": s.loc["2026-01":].mean()})
    I = pd.DataFrame(ind)
    I.to_csv(RES / "a07_indicadores_discontinuidad.csv", index=False)
    with pd.option_context("display.width", 250):
        print(I.round(3).to_string(index=False))
    # Llaves: dígitos de DIRECTORIO en 2026
    dd26 = d[d.ANIO == 2026].DIRECTORIO
    print("DIRECTORIO 2026: min", dd26.min(), "max", dd26.max(), "dígitos", sorted(dd26.astype(int).astype(str).str.len().unique()))


# --------------------------------------------------------------------------- Parte D
def cine11(d: pd.DataFrame) -> pd.Series:
    """Traducción de la sintaxis SAS del DANE (marco 2018). En SAS un faltante es menor que todo."""
    educ = d.P3042 * 100 + d.P3042S1  # faltante si cualquiera falta (operador +)
    p43 = d.P3043
    nogt1 = p43.isna() | (p43 <= 1)  # "p3043 not > 1" con faltante = verdadero en SAS
    out = pd.Series(98.0, index=d.index)
    conds = [
        (educ.between(100, 304), 1), (educ.between(305, 403), 2), (educ.between(404, 705) & nogt1, 3),
        (educ.between(502, 1028) & (p43 == 2), 4), (educ.between(602, 1028) & (p43 == 3), 4),
        (educ.between(704, 1028) & (p43 == 4), 4), (educ.between(802, 1028) & (p43 == 5), 5),
        (educ.between(904, 1028) & (p43 == 6), 6), (educ.between(1008, 1306) & (p43 == 7), 7),
        (educ.between(1102, 1306) & (p43 == 8), 8), (educ.between(1204, 1314) & (p43 == 9), 8),
        ((educ >= 1306) & (p43 == 10), 8), (((educ >= 9900) | (p43 == 99)), 99),
    ]
    asignado = pd.Series(False, index=d.index)
    for c, v in conds:  # SELECT/else if: gana la primera condición verdadera
        m = c.fillna(False) & ~asignado
        out[m] = v
        asignado |= m
    out[educ.isna()] = np.nan
    return out


def parte_d() -> None:
    cols = ["YM", "ANIO", "FEX_C18", "OCI", "P6040", "P3042", "P3042S1", "P3043"]
    d = cargar("2024-01", "2026-09", cols)
    d["cine"] = cine11(d)
    etiq = {1: "Ninguno", 2: "Educación básica primaria", 3: "Educación básica secundaria", 4: "Educación media",
            5: "Educación técnica profesional y tecnológica", 6: "Educación técnica profesional y tecnológica",
            7: "Educación universitaria", 8: "Postgrado", 98: "No informa", 99: "No informa"}
    d["nivel"] = d.cine.map(etiq)
    oc = d[d.OCI == 1]
    mio = oc.groupby(["ANIO", "nivel"]).FEX_C18.sum().unstack(0) / 12 / 1e3
    ws = openpyxl.load_workbook(EXT / "anex-GEIHFLE-2025.xlsx", read_only=True, data_only=True)["Nivel CINE 11"]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    hdr = rows[8]
    j24 = next(j for j, v in enumerate(hdr) if str(v).startswith("2024"))
    j25 = next(j for j, v in enumerate(hdr) if str(v).startswith("2025"))
    i0 = next(i for i, r in enumerate(rows) if i > 12 and r[0] == "Población ocupada")
    dane = {r[0]: (r[j24], r[j25]) for r in rows[i0 + 1:i0 + 9]}
    comp = pd.DataFrame([{"nivel": k, "dane_2024": v[0], "mio_2024": mio.get(2024, {}).get(k, np.nan),
                          "dane_2025": v[1], "mio_2025": mio.get(2025, {}).get(k, np.nan)} for k, v in dane.items()])
    comp["dif_2024"] = comp.mio_2024 - comp.dane_2024
    comp["dif_2025"] = comp.mio_2025 - comp.dane_2025
    comp.to_csv(RES / "a07_cine_validacion.csv", index=False)
    print(comp.round(3).to_string(index=False))
    a = d[d.P6040.between(35, 60) & (d.YM.str[5:] <= "09") & d.ANIO.isin([2025, 2026])]
    sh = a.groupby(["ANIO", "nivel"]).FEX_C18.sum()
    sh = (100 * sh / sh.groupby(level=0).transform("sum")).unstack(0)
    sh["dif"] = sh[2026] - sh[2025]
    sh.to_csv(RES / "a07_cine_35_60.csv")
    print(sh.round(3).to_string())


def main() -> None:
    parte_d()
    partes_bc()


if __name__ == "__main__":
    main()
