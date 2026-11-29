"""Bloque 1 — Validación de la carga propia contra las cifras publicadas por el DANE.

Compara, mes a mes (2022-01 a 2026-09), PET, ocupados, desocupados y TD del total nacional
contra anex-GEIH-sep2026.xlsx, y ocupados formales/informales del trimestre móvil
contra anex-GEIHEISS-jul-sep2026.xlsx, construyendo la informalidad con la sintaxis
Código_STATA publicada por el DANE en ese mismo anexo.
"""
from __future__ import annotations

import sys

import numpy as np
import openpyxl
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from comun import EXT, RES, cargar, meses  # noqa: E402

MES_ABR = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9,
           "oct": 10, "nov": 11, "dic": 12}


def serie_dane_mensual() -> pd.DataFrame:
    ws = openpyxl.load_workbook(EXT / "anex-GEIH-sep2026.xlsx", read_only=True, data_only=True)["Total nacional"]
    filas = [list(r) for r in ws.iter_rows(values_only=True)]
    # Primer bloque = Total Nacional: fila "Concepto" (años) y la siguiente (meses)
    i0 = next(i for i, r in enumerate(filas) if r[0] == "Concepto")
    anios, mes = filas[i0], filas[i0 + 1]
    a_actual, cols = None, {}
    for j in range(1, len(anios)):
        if isinstance(anios[j], (int, float)):
            a_actual = int(anios[j])
        if a_actual and isinstance(mes[j], str) and mes[j].strip()[:3].lower() in MES_ABR:
            cols[j] = f"{a_actual}-{MES_ABR[mes[j].strip()[:3].lower()]:02d}"
    quiero = {"Población en edad de trabajar (PET)": "PET", "Población ocupada": "OCU",
              "Población desocupada": "DES", "Tasa de Desocupación (TD)": "TD"}
    out = {}
    for r in filas[i0 + 2: i0 + 20]:
        if isinstance(r[0], str) and r[0].strip() in quiero:
            out[quiero[r[0].strip()]] = {ym: r[j] for j, ym in cols.items()}
    df = pd.DataFrame(out)
    df.index.name = "ym"
    return df


def informalidad_dane(d: pd.DataFrame) -> pd.Series:
    """Traducción literal de Código_STATA (anex-GEIHEISS). Devuelve EI (1 = formal) para ocupados."""
    P = lambda c: d[c]  # noqa: E731
    p6430 = P("P6430")
    rama = d["RAMA2D_R4"].astype("string").str.zfill(2)
    # OFICIO_C8 es CIUO-08 a 4 dígitos (texto); substr(1,2) = gran grupo a 2 dígitos.
    # Semántica de Stata: un faltante es mayor que cualquier número, así que en ">= k"
    # cuenta como verdadero y en "<= k" como falso. Se replica con +inf.
    INF = np.inf
    of2 = pd.to_numeric(d["OFICIO_C8"].astype("string").str[:2], errors="coerce").fillna(INF)
    anios = d["ANIO"] - 1
    F = pd.Series(np.nan, index=d.index)
    F[p6430 == 6] = 0
    F[(rama == "84") | (rama == "99")] = 1
    F[p6430 == 8] = 0
    F[p6430 == 2] = 1
    a17 = p6430.isin([1, 7])
    s1, s46, s69 = P("P3045S1"), P("P3046"), P("P3069").fillna(INF)
    F[a17 & (s1 == 1)] = 1
    F[a17 & s1.isin([2, 9]) & (s46 == 1)] = 1
    F[a17 & s1.isin([2, 9]) & (s46 == 2)] = 0
    F[a17 & s1.isin([2, 9]) & (s46 == 9) & (s69 >= 4)] = 1
    F[a17 & s1.isin([2, 9]) & (s46 == 9) & (s69 <= 3)] = 0
    i45 = p6430.isin([4, 5])
    sn = P("P6765").isin([1, 2, 3, 4, 5, 6, 8])
    s65, s66 = P("P3065"), P("P3066")
    F[i45 & sn & (s65 == 1)] = 1
    F[i45 & sn & s65.isin([2, 9]) & (s66 == 1)] = 1
    F[i45 & sn & s65.isin([2, 9]) & (s66 == 2)] = 0
    F[(p6430 == 5) & sn & s65.isin([2, 9]) & (s66 == 9) & (s69 >= 4)] = 1
    F[(p6430 == 5) & sn & s65.isin([2, 9]) & (s66 == 9) & (s69 <= 3)] = 0
    F[(p6430 == 4) & sn & s65.isin([2, 9]) & (s66 == 9) & (of2 >= 0) & (of2 <= 20)] = 1
    F[(p6430 == 4) & sn & s65.isin([2, 9]) & (s66 == 9) & (of2 >= 21)] = 0
    cn = P("P6765") == 7
    s67, s67s1, s67s2, s75, s68 = P("P3067"), P("P3067S1"), P("P3067S2").fillna(INF), P("P6775"), P("P3068")
    b = i45 & cn & (s67 == 1)
    F[b & (s67s1 == 1) & (s67s2 >= anios)] = 1
    F[b & (s67s1 == 1) & (s67s2 < anios)] = 0
    F[b & (s67s1 == 2) & (s75 == 1)] = 1
    F[b & (s67s1 == 2) & (s75 == 3) & (of2 >= 0) & (of2 <= 20)] = 1
    F[b & (s67s1 == 2) & (s75 == 3) & (of2 >= 21)] = 0
    F[b & (s67s1 == 2) & (s75 == 2)] = 0
    F[(p6430 == 4) & cn & (s67 == 1) & (s67s1 == 2) & (s75 == 9) & (of2 >= 0) & (of2 <= 20)] = 1
    F[(p6430 == 4) & cn & (s67 == 1) & (s67s1 == 2) & (s75 == 9) & (of2 >= 21)] = 0
    F[(p6430 == 5) & cn & (s67 == 1) & (s67s1 == 2) & (s75 == 9) & (s69 >= 4)] = 1
    F[(p6430 == 5) & cn & (s67 == 1) & (s67s1 == 2) & (s75 == 9) & (s69 <= 3)] = 0
    c = i45 & cn & (s67 == 2)
    F[c & (s75 == 1) & (s68 == 1)] = 1
    F[c & (s75 == 1) & (s68 == 2)] = 0
    F[c & (s75 == 3) & (of2 >= 0) & (of2 <= 20)] = 1
    F[c & (s75 == 3) & (of2 >= 21)] = 0
    F[c & (s75 == 1) & s68.isin([9, 3])] = 0
    F[c & (s75 == 2)] = 0
    F[(p6430 == 5) & cn & (s67 == 2) & (s75 == 9) & (s69 >= 4)] = 1
    F[(p6430 == 5) & cn & (s67 == 2) & (s75 == 9) & (s69 <= 3)] = 0
    F[(p6430 == 4) & cn & (s67 == 2) & (s75 == 9) & (of2 >= 0) & (of2 <= 20)] = 1
    F[(p6430 == 4) & cn & (s67 == 2) & (s75 == 9) & (of2 >= 21)] = 0
    a137 = p6430.isin([1, 3, 7])
    salud = (a137 & P("P6100").isin([1, 2]) & P("P6110").isin([1, 2, 4])) | \
            (a137 & (P("P6100") == 9) & (P("P6450") == 2)) | (a137 & (P("P6110") == 9) & (P("P6450") == 2))
    pension = (a137 & (P("P6920") == 3)) | \
              (a137 & (P("P6920") == 1) & P("P6930").isin([1, 2, 3]) & P("P6940").isin([1, 3]))
    EI = pd.Series(0.0, index=d.index)
    EI[p6430 == 2] = 1
    EI[i45] = F[i45]  # Stata: missing si FORMAL es missing
    EI[p6430.isin([1, 2, 3, 7]) & salud & pension] = 1
    EI[p6430.isin([1, 2, 3, 4, 5, 7]) & ((rama == "84") | (rama == "99"))] = 1
    return EI


def main() -> None:
    cols = ["YM", "ANIO", "FEX_C18", "PET", "OCI", "DSI", "FFT", "P6430", "RAMA2D_R4", "OFICIO_C8", "P3045S1",
            "P3046", "P3069", "P6765", "P3065", "P3066", "P3067", "P3067S1", "P3067S2", "P6775", "P3068",
            "P6100", "P6110", "P6450", "P6920", "P6930", "P6940", "DIRECTORIO"]
    d = cargar("2022-01", "2026-09", cols)
    d["w"] = d["FEX_C18"]
    g = d.groupby("YM")
    mio = pd.DataFrame({
        "PET": g.apply(lambda x: x.loc[x.PET == 1, "w"].sum() / 1e3, include_groups=False),
        "OCU": g.apply(lambda x: x.loc[x.OCI == 1, "w"].sum() / 1e3, include_groups=False),
        "DES": g.apply(lambda x: x.loc[x.DSI == 1, "w"].sum() / 1e3, include_groups=False),
    })
    mio["TD"] = 100 * mio.DES / (mio.OCU + mio.DES)
    dane = serie_dane_mensual().reindex(mio.index)
    comp = mio.add_suffix("_mio").join(dane.add_suffix("_dane"))
    for v in ["PET", "OCU", "DES"]:
        comp[f"{v}_dif_pct"] = 100 * (comp[f"{v}_mio"] / comp[f"{v}_dane"] - 1)
    comp["TD_dif_pp"] = comp.TD_mio - comp.TD_dane
    comp.to_csv(RES / "a01_validacion_mensual.csv")
    print(comp[["OCU_mio", "OCU_dane", "OCU_dif_pct", "TD_mio", "TD_dane", "TD_dif_pp"]].tail(9).round(3))
    print("max |dif| ocupados %:", comp.OCU_dif_pct.abs().max(), " max |dif| TD pp:", comp.TD_dif_pp.abs().max(),
          " max |dif| PET %:", comp.PET_dif_pct.abs().max())

    # Informalidad, trimestre móvil jul.–sep. 2026
    t = d[d.YM.isin(["2026-07", "2026-08", "2026-09"]) & (d.OCI == 1)].copy()
    t["EI"] = informalidad_dane(t)
    tot = t.w.sum() / 3 / 1e3
    formal = t.loc[t.EI == 1, "w"].sum() / 3 / 1e3
    res = pd.DataFrame([
        {"cifra": "Ocupados jul-sep 2026 (miles)", "mio": tot, "dane": 24160.49591862012},
        {"cifra": "Formales jul-sep 2026 (miles)", "mio": formal, "dane": 10989.91238637124},
        {"cifra": "Informales jul-sep 2026 (miles)", "mio": tot - formal, "dane": 13170.58353224887},
        {"cifra": "Tasa informalidad jul-sep 2026 (%)", "mio": 100 * (tot - formal) / tot,
         "dane": 100 * 13170.58353224887 / 24160.49591862012},
        {"cifra": "EI faltante (casos)", "mio": float(t.EI.isna().sum()), "dane": np.nan},
    ])
    res["dif"] = res.mio - res.dane
    res.to_csv(RES / "a01_validacion_informalidad.csv", index=False)
    print(res.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
