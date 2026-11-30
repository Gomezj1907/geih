"""IPC de servicios y bienes (ene. 2025 – oct. 2026) desde el anexo oficial del DANE.

Lee data/external/anex-IPC-oct2026.xlsx (config.ANEXO_IPC):
- Hoja "1": variación mensual, año corrido y anual del Total IPC (octubre).
- Hojas "13"–"16": índice y variaciones de servicios, bienes durables, semi-durables y no durables.
Y combina con la serie mensual de índices totales (data/cache/ipc.parquet, de anex-IPC-Indices-oct2026.xlsx)
para tener la inflación anual total mes a mes junto a servicios y bienes.

Nota de alcance: ejercicio estrictamente descriptivo (evolución paralela de precios); no identifica
causalmente qué proporción del comportamiento del IPC obedece al aumento del salario mínimo.

Cifras registradas en cifras_brief.csv: K01–K05.
Tablas: resultados/brief/tablas/ipc_servicios.csv, ipc_series_mensuales.csv.
"""
from __future__ import annotations

import sys

import openpyxl
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import ANEXO_IPC, CACHE, EXT, TABLAS_BRIEF as RES  # noqa: E402

MESES_ES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}

HOJAS_GRUPOS = {
    "13": "servicios",
    "14": "bienes_durables",
    "15": "bienes_semidurables",
    "16": "bienes_no_durables",
}


def leer_hoja_serie(wb: openpyxl.Workbook, hoja: str, nombre: str) -> pd.DataFrame:
    ws = wb[hoja]
    filas = []
    for r in ws.iter_rows(values_only=True):
        if len(r) < 6:
            continue
        anio, mes = r[0], r[1]
        if isinstance(anio, (int, float)) and 2009 <= anio <= 2030 and isinstance(mes, str):
            m = MESES_ES.get(mes.strip().lower())
            if m is None:
                continue
            filas.append({
                "ym": f"{int(anio)}-{m:02d}",
                "anio": int(anio),
                "mes": m,
                "grupo": nombre,
                "indice": float(r[2]) if r[2] is not None else float("nan"),
                "var_mensual": float(r[3]) if r[3] is not None else float("nan"),
                "var_anio_corrido": float(r[4]) if r[4] is not None else float("nan"),
                "var_anual": float(r[5]) if r[5] is not None else float("nan"),
            })
    return pd.DataFrame(filas)


def leer_total_octubre(wb: openpyxl.Workbook) -> dict[int, dict[str, float]]:
    ws = wb["1"]
    out = {}
    for r in ws.iter_rows(values_only=True):
        if len(r) >= 4 and isinstance(r[0], (int, float)) and 2017 <= r[0] <= 2030:
            out[int(r[0])] = {
                "var_mensual": float(r[1]),
                "var_anio_corrido": float(r[2]),
                "var_anual": float(r[3]),
            }
    return out


def main() -> None:
    wb = openpyxl.load_workbook(EXT / ANEXO_IPC, read_only=True, data_only=True)
    tot_oct = leer_total_octubre(wb)
    partes = [leer_hoja_serie(wb, hoja, nom) for hoja, nom in HOJAS_GRUPOS.items()]
    wb.close()

    # Serie mensual de IPC total desde la caché del deflactor (anex-IPC-Indices-oct2026.xlsx)
    ipc_tot = pd.read_parquet(CACHE / "ipc.parquet")["ipc"].sort_index()
    tot_anual = (ipc_tot / ipc_tot.shift(12) - 1.0) * 100.0
    tot_mens = (ipc_tot / ipc_tot.shift(1) - 1.0) * 100.0
    df_tot = pd.DataFrame({
        "ym": ipc_tot.index,
        "anio": [int(x.split("-")[0]) for x in ipc_tot.index],
        "mes": [int(x.split("-")[1]) for x in ipc_tot.index],
        "grupo": "total_ipc",
        "indice": ipc_tot.to_numpy(),
        "var_mensual": tot_mens.to_numpy(),
        "var_anio_corrido": float("nan"),
        "var_anual": tot_anual.to_numpy(),
    })

    series = pd.concat([df_tot, *partes], ignore_index=True)
    series_rec = series[series.ym >= "2024-01"].sort_values(["grupo", "ym"]).reset_index(drop=True)
    series_rec.to_csv(RES / "ipc_series_mensuales.csv", index=False)

    serv = series[series.grupo == "servicios"].set_index("ym")["var_anual"]
    dur = series[series.grupo == "bienes_durables"].set_index("ym")["var_anual"]
    semi = series[series.grupo == "bienes_semidurables"].set_index("ym")["var_anual"]
    nodur = series[series.grupo == "bienes_no_durables"].set_index("ym")["var_anual"]

    resumen = pd.DataFrame([
        ("ipc_total_anual_dic2025", "IPC total variación anual dic. 2025 (%)", float(tot_anual["2025-12"]), "anex-IPC-Indices-oct2026.xlsx"),
        ("ipc_total_anual_oct2026", "IPC total variación anual oct. 2026 (%)", float(tot_oct[2026]["var_anual"]), "anex-IPC-oct2026.xlsx (hoja 1)"),
        ("ipc_servicios_anual_dic2025", "IPC servicios variación anual dic. 2025 (%)", float(serv["2025-12"]), "anex-IPC-oct2026.xlsx (hoja 13)"),
        ("ipc_servicios_anual_ene2026", "IPC servicios variación anual ene. 2026 (%)", float(serv["2026-01"]), "anex-IPC-oct2026.xlsx (hoja 13)"),
        ("ipc_servicios_anual_oct2026", "IPC servicios variación anual oct. 2026 (%)", float(serv["2026-10"]), "anex-IPC-oct2026.xlsx (hoja 13)"),
        ("ipc_servicios_cambio_dic25_oct26", "IPC servicios cambio anual dic. 2025 → oct. 2026 (pp)", float(serv["2026-10"] - serv["2025-12"]), "anex-IPC-oct2026.xlsx (hoja 13)"),
        ("ipc_bienes_durables_anual_oct2026", "IPC bienes durables variación anual oct. 2026 (%)", float(dur["2026-10"]), "anex-IPC-oct2026.xlsx (hoja 14)"),
        ("ipc_bienes_semidurables_anual_oct2026", "IPC bienes semi-durables variación anual oct. 2026 (%)", float(semi["2026-10"]), "anex-IPC-oct2026.xlsx (hoja 15)"),
        ("ipc_bienes_no_durables_anual_oct2026", "IPC bienes no durables variación anual oct. 2026 (%)", float(nodur["2026-10"]), "anex-IPC-oct2026.xlsx (hoja 16)"),
    ], columns=["clave", "cifra", "valor", "fuente"])
    resumen.to_csv(RES / "ipc_servicios.csv", index=False)
    print(resumen.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
