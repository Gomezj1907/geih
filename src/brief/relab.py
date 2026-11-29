"""RELAB (PILA) jul.–ago. 2026 por exposición sectorial al SMMLV.

Cifras: R01 (variación anual, secciones de alta exposición), R02 (baja exposición).
Tablas: resultados/brief/tablas/relab_grupos.csv, relab_secciones.csv.

Especificación (descripción metodológica de outputs/revision_externa_resultados.md §3.2):
- Exposición por sección CIIU (14 grupos de RELAB) = proporción, en 2025, de asalariados
  privados formales (P6430 = 1, P6920 = 1, INGLABO > 0) con INGLABO nominal en
  [0,95; 1,05] × SMMLV 2025 (config.RELAB_BANDA). Ponderado con FEX_C18, los 12 meses de 2025.
- Alta exposición: por encima del promedio nacional de ese mismo indicador.
- RELAB (config.ANEXO_RELAB): hoja 'RL dep sector' (relaciones laborales dependientes). Variación anual
  jul.+ago. 2026 vs. jul.+ago. 2025, por sección y agregada Alta vs. Baja.
"""
from __future__ import annotations

import sys

import numpy as np
import openpyxl
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import ANEXO_RELAB, EXT, RELAB_BANDA, RELAB_MESES_POST, RELAB_MESES_S1, SMMLV, TABLAS_BRIEF as RES  # noqa: E402
from src.comun.cargar_microdatos import cargar  # noqa: E402

SECCIONES = [  # (nombre RELAB, rango de divisiones CIIU Rev. 4 A.C.)
    ("Agricultura. ganadería. caza. silvicultura y pesca", 1, 3),
    ("Explotación de minas y canteras", 5, 9),
    ("Industrias manufactureras", 10, 33),
    ("Suministro de electricidad. gas. agua y gestión de desechos", 35, 39),
    ("Construcción", 41, 43),
    ("Comercio y reparación de vehículos", 45, 47),
    ("Transporte y almacenamiento", 49, 53),
    ("Alojamiento y servicios de comida", 55, 56),
    ("Información y comunicaciones", 58, 63),
    ("Actividades financieras y de seguros", 64, 66),
    ("Actividades inmobiliarias", 68, 68),
    ("Actividades profesionales. científicas. técnicas y servicios administrativos", 69, 82),
    ("Administración pública y defensa. educación y atención de la salud humana", 84, 88),
    ("Actividades artísticas. entretenimiento. recreación y otras actividades de servicios", 90, 99),
]


def seccion(rama: pd.Series) -> pd.Series:
    r = pd.to_numeric(rama, errors="coerce")
    out = pd.Series(pd.NA, index=rama.index, dtype="object")
    for nom, a, b in SECCIONES:
        out[(r >= a) & (r <= b)] = nom
    return out


def relab() -> pd.DataFrame:
    ws = openpyxl.load_workbook(EXT / ANEXO_RELAB, read_only=True, data_only=True)["RL dep sector"]
    rows = [r for r in ws.iter_rows(values_only=True)]
    i0 = next(i for i, r in enumerate(rows) if r[1] == "Mes / Sector")
    cols = [c for c in rows[i0][2:] if c]
    datos = [r for r in rows[i0 + 1:] if hasattr(r[1], "year")]
    df = pd.DataFrame([r[2:2 + len(cols)] for r in datos], columns=cols,
                      index=[f"{r[1].year}-{r[1].month:02d}" for r in datos])
    return df.astype(float)


def main() -> None:
    d = cargar("2025-01", "2025-12", ["FEX_C18", "OCI", "P6430", "P6920", "INGLABO", "RAMA2D_R4"])
    a = d[(d.OCI == 1) & (d.P6430 == 1) & (d.P6920 == 1) & (d.INGLABO > 0)].copy()
    a["sec"] = seccion(a.RAMA2D_R4)
    a["exp"] = a.INGLABO.between(RELAB_BANDA[0] * SMMLV[2025], RELAB_BANDA[1] * SMMLV[2025]).astype(float)
    nac = np.average(a.exp, weights=a.FEX_C18)
    ex = a.dropna(subset=["sec"]).groupby("sec").apply(
        lambda g: pd.Series({"exposicion": np.average(g.exp, weights=g.FEX_C18), "n_2025": len(g)}), include_groups=False)
    ex["grupo"] = np.where(ex.exposicion > nac, "Alta", "Baja")
    r = relab()
    jul_ago = lambda y: r.loc[[f"{y}-{m:02d}" for m in RELAB_MESES_POST]].sum()  # noqa: E731
    s1 = lambda y: r.loc[[f"{y}-{m:02d}" for m in RELAB_MESES_S1]].sum()  # noqa: E731
    ex["relab_julago_yoy_pct"] = 100 * (jul_ago(2026) / jul_ago(2025) - 1).reindex(ex.index)
    ex["relab_s1_yoy_pct"] = 100 * (s1(2026) / s1(2025) - 1).reindex(ex.index)
    ex = ex.sort_values("exposicion", ascending=False)
    grupos = []
    for g in ["Alta", "Baja"]:
        secs = ex.index[ex.grupo == g]
        grupos.append({"grupo": g, "secciones": len(secs),
                       "relab_julago_yoy_pct": 100 * (jul_ago(2026)[secs].sum() / jul_ago(2025)[secs].sum() - 1),
                       "relab_s1_yoy_pct": 100 * (s1(2026)[secs].sum() / s1(2025)[secs].sum() - 1)})
    g = pd.DataFrame(grupos)
    g.loc[len(g)] = {"grupo": "Brecha Alta − Baja (pp)", "secciones": np.nan,
                     "relab_julago_yoy_pct": g.relab_julago_yoy_pct[0] - g.relab_julago_yoy_pct[1],
                     "relab_s1_yoy_pct": g.relab_s1_yoy_pct[0] - g.relab_s1_yoy_pct[1]}
    ex.to_csv(RES / "relab_secciones.csv")
    g.to_csv(RES / "relab_grupos.csv", index=False)
    print(f"Exposición nacional (asal. priv. formales en [0,95;1,05]×SM25): {100*nac:.2f}%")
    with pd.option_context("display.width", 220, "display.max_colwidth", 45):
        print(ex.round(4).to_string())
        print(g.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
