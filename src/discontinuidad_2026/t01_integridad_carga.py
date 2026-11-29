"""T1 — Integridad de la carga de los microdatos (descarta H0: error nuestro).

Predicciones:
  H0 (error nuestro): duplicados o registros sin par al unir módulos, identidad OCI + DSI + FFT = PET rota,
      llaves que cambian de formato en 2026 o meses leídos desde archivos intermedios.
  H1, H2, H3: la carga es íntegra en todos los meses; el quiebre, si existe, está en los ZIP crudos.

Insumo: resultados/discontinuidad_2026/a00_diagnostico_carga.csv, que escribe src/comun/cargar_microdatos.py
al leer cada ZIP del DANE (data/raw/GEIH). Aquí se resume y se agregan dos controles sobre la caché:
dígitos de DIRECTORIO por año y unicidad de la llave persona (YM, DIRECTORIO, SECUENCIA_P, HOGAR, ORDEN).
Salida: t01_integridad_carga.csv (una fila por control).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from src.comun.cargar_microdatos import cargar, meses  # noqa: E402
from src.discontinuidad_2026.base import RES, guardar  # noqa: E402


def main() -> None:
    dg = pd.read_csv(RES / "a00_diagnostico_carga.csv", dtype={"ym": str})
    esperados = meses(config.DESDE, config.HASTA)
    filas = [
        ("meses leídos de los ZIP crudos", len(dg), f"esperados {len(esperados)}", set(dg.ym) == set(esperados)),
        ("llaves duplicadas (5 módulos, todos los meses)", int(dg.filter(like="dup_").sum().sum()), "0", dg.filter(like="dup_").sum().sum() == 0),
        ("registros de módulos sin par en características generales", int(dg.filter(like="sinpar_").sum().sum()), "0",
         dg.filter(like="sinpar_").sum().sum() == 0),
        ("personas sin registro de hogar/vivienda", int(dg.persona_sin_hogar.sum()), "0", dg.persona_sin_hogar.sum() == 0),
        ("identidad OCI + DSI + FFT = 1 en la PET (mínimo mensual)", float(dg.pet_identidad_ok.min()), "1,0",
         dg.pet_identidad_ok.min() == 1.0),
        ("FEX_C18 faltante (personas)", int(dg.fex_na.sum()), "0", dg.fex_na.sum() == 0),
        ("meses con ZIP anidado (CSV.zip)", int(dg.zip_anidado.sum()), "informativo", True),
        ("meses sin P4005 (el cargador renombra P4000 → P4005)", int(dg.faltan_hog.fillna("").str.contains("P4005").sum()),
         "informativo", True),
    ]
    n26 = dg[dg.ym >= "2026-01"]
    filas.append(("personas por mes, prom. 2025", float(dg[dg.ym.str.startswith("2025")].n_personas.mean()), "informativo", True))
    filas.append(("personas por mes, prom. 2026", float(n26.n_personas.mean()), "informativo", True))

    d = cargar(config.DESDE, config.HASTA, config.KEY + ["ANIO"])
    dup = int(d.duplicated(config.KEY).sum())
    filas.append(("llave persona duplicada en la caché", dup, "0", dup == 0))
    dig = d.groupby("ANIO").DIRECTORIO.agg(lambda x: ",".join(sorted(x.astype("int64").astype(str).str.len().unique().astype(str))))
    for a, v in dig.items():
        filas.append((f"dígitos de DIRECTORIO {a}", v, "7", v == "7"))
    rng = d[d.ANIO == 2026].DIRECTORIO
    filas.append(("rango DIRECTORIO 2026", f"{int(rng.min())}–{int(rng.max())}", "informativo", True))
    hog = d.groupby("ANIO").HOGAR.max()
    filas.append(("HOGAR máximo 2026 (1 dígito)", int(hog.loc[2026]), "≤ 9", hog.loc[2026] <= 9))

    T = pd.DataFrame(filas, columns=["control", "valor", "esperado", "ok"])
    guardar(T, "t01_integridad_carga.csv")
    print(T.to_string(index=False))
    if not T.ok.all():
        raise SystemExit("T1: falla algún control de integridad")


if __name__ == "__main__":
    main()
