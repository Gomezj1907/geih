"""Validación de la carga propia contra las cifras publicadas por el DANE.

Cifras: V01 (máx. |dif| de ocupados mensuales vs. DANE), V02 (TD jul.–sep. 2026), V03 (informalidad jul.–sep. 2026).
Tablas: resultados/brief/tablas/validacion_mensual.csv, validacion_informalidad.csv.

Compara, mes a mes (config.DESDE a config.HASTA), PET, ocupados, desocupados y TD del total nacional
contra config.ANEXO_GEIH, y ocupados formales/informales del trimestre móvil jul.–sep. 2026
contra anex-GEIHEISS-jul-sep2026.xlsx (config.DANE_JULSEP2026), construyendo la informalidad con la
sintaxis Código_STATA publicada por el DANE en ese mismo anexo (src/comun/definiciones.informalidad_dane).
"""
from __future__ import annotations

import sys

import numpy as np
import openpyxl
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import ANEXO_GEIH, DANE_JULSEP2026, DESDE, EXT, HASTA, TABLAS_BRIEF as RES, TRIMESTRE_INFORMALIDAD  # noqa: E402
from src.comun.cargar_microdatos import cargar  # noqa: E402
from src.comun.definiciones import informalidad_dane  # noqa: E402

MES_ABR = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6, "jul": 7, "ago": 8, "sep": 9,
           "oct": 10, "nov": 11, "dic": 12}


def serie_dane_mensual() -> pd.DataFrame:
    ws = openpyxl.load_workbook(EXT / ANEXO_GEIH, read_only=True, data_only=True)["Total nacional"]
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


def main() -> None:
    cols = ["YM", "ANIO", "FEX_C18", "PET", "OCI", "DSI", "FFT", "P6430", "RAMA2D_R4", "OFICIO_C8", "P3045S1",
            "P3046", "P3069", "P6765", "P3065", "P3066", "P3067", "P3067S1", "P3067S2", "P6775", "P3068",
            "P6100", "P6110", "P6450", "P6920", "P6930", "P6940", "DIRECTORIO"]
    d = cargar(DESDE, HASTA, cols)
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
    comp.to_csv(RES / "validacion_mensual.csv")
    print(comp[["OCU_mio", "OCU_dane", "OCU_dif_pct", "TD_mio", "TD_dane", "TD_dif_pp"]].tail(9).round(3))
    print("max |dif| ocupados %:", comp.OCU_dif_pct.abs().max(), " max |dif| TD pp:", comp.TD_dif_pp.abs().max(),
          " max |dif| PET %:", comp.PET_dif_pct.abs().max())

    # Informalidad, trimestre móvil jul.–sep. 2026
    t = d[d.YM.isin(TRIMESTRE_INFORMALIDAD) & (d.OCI == 1)].copy()
    t["EI"] = informalidad_dane(t)
    nm = len(TRIMESTRE_INFORMALIDAD)
    tot = t.w.sum() / nm / 1e3
    formal = t.loc[t.EI == 1, "w"].sum() / nm / 1e3
    pub = DANE_JULSEP2026
    res = pd.DataFrame([
        {"cifra": "Ocupados jul-sep 2026 (miles)", "mio": tot, "dane": pub["ocupados"]},
        {"cifra": "Formales jul-sep 2026 (miles)", "mio": formal, "dane": pub["formales"]},
        {"cifra": "Informales jul-sep 2026 (miles)", "mio": tot - formal, "dane": pub["informales"]},
        {"cifra": "Tasa informalidad jul-sep 2026 (%)", "mio": 100 * (tot - formal) / tot,
         "dane": 100 * pub["informales"] / pub["ocupados"]},
        {"cifra": "EI faltante (casos)", "mio": float(t.EI.isna().sum()), "dane": np.nan},
    ])
    res["dif"] = res.mio - res.dane
    res.to_csv(RES / "validacion_informalidad.csv", index=False)
    print(res.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
