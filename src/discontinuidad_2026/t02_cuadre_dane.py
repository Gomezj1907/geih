"""T2 — Cuadre con las cifras publicadas por el DANE (descarta H0: error nuestro).

Predicciones:
  H0 (error nuestro): nuestras cifras 2024–2025 no reproducen las publicadas por el DANE.
  H1, H2, H3: reproducimos lo publicado; el cambio de 2026 no viene de definiciones propias.

Qué hace: aplica la sintaxis oficial CINE 11 (Código SAS del anexo anex-GEIHFLE-2025.xlsx, hoja
"Nivel CINE 11", que usa P3042, P3042S1 y P3043) a los ocupados (OCI == 1) y compara los promedios anuales
2024 y 2025, en miles, con el anexo. También calcula la distribución CINE de los adultos de 35–60,
ene.–sep. 2025 vs. 2026 (que usa T11).
El cuadre de ocupados, TD e informalidad con los anexos GEIH y GEIHEISS está en src/brief/validacion_dane.py.
Salidas: t02_cine_validacion.csv, t02_cine_35_60.csv (y a07_cine_35_60.csv, copia de compatibilidad
que lee src/brief/cifras.py hasta que F5 la actualice).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import EXT  # noqa: E402
from src.discontinuidad_2026.base import ETIQ_CINE, RES, cargar_adultos, cine11, guardar  # noqa: E402


def main() -> None:
    d = cargar_adultos(["OCI", "P3042", "P3042S1", "P3043"], "2024-01", "2026-09", edad=None)
    d["nivel"] = cine11(d).map(ETIQ_CINE)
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
    guardar(comp, "t02_cine_validacion.csv")
    print(comp.round(3).to_string(index=False))
    print("max |dif| (miles):", float(comp[["dif_2024", "dif_2025"]].abs().max().max()))

    a = d[d.P6040.between(35, 60) & (d.MESN <= 9) & d.ANIO.isin([2025, 2026])]
    sh = a.groupby(["ANIO", "nivel"]).FEX_C18.sum()
    sh = (100 * sh / sh.groupby(level=0).transform("sum")).unstack(0)
    sh["dif"] = sh[2026] - sh[2025]
    guardar(sh, "t02_cine_35_60.csv", index=True)
    sh.to_csv(RES / "a07_cine_35_60.csv")  # compatibilidad con src/brief/cifras.py (fila E09)
    print(sh.round(3).to_string())


if __name__ == "__main__":
    main()
