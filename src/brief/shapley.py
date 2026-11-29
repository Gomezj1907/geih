"""Descomposición de Shapley del cambio en "% de ocupados bajo el mínimo".

Cifras: S01 (componente línea), S02 (componente ingresos), S03 (cambio observado), S04–S05 (con raking).
Tabla: resultados/brief/tablas/shapley.csv.

Δ = F26(<T26) − F25(<T25) = componente "línea" (mecánico) + componente "distribución" (ingresos).
  línea         = ½ [ (F25(<T26) − F25(<T25)) + (F26(<T26) − F26(<T25)) ]
  distribución  = ½ [ (F26(<T25) − F25(<T25)) + (F26(<T26) − F25(<T26)) ]
Universo: ocupados con INGLABO > 0, ene.–sep., FEX_C18 (o pesos repesados para 2026).

Dos convenciones para las líneas (en pesos reales de dic. 2025):
 A) "Mínimo vigente": la línea de cada año en cada mes es su SMMLV nominal → Δ coincide con el
    "% bajo el SMMLV vigente" del brief (+3,71 pp). Los contrafactuales cruzados usan el valor
    real de la otra línea en el mismo mes calendario de su propio año.
 B) "Vara fija": líneas constantes en pesos de dic. 2025: T25 = $1.423.500 y T26 = $1.750.905
    (valor de cada mínimo justo antes de entrar en vigor). F26(<T25) − F25(<T25) es la vara fija.
La versión previa (src/02) usaba las líneas medias ene.–sep. ($1.449.169 y $1.684.446; config.SHAPLEY_LINEAS_PREVIAS), que
clasifican mal la masa de personas que gana exactamente el mínimo.
"""
from __future__ import annotations

import sys

import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import CACHE, KEY, SHAPLEY_LINEAS_PREVIAS, SMMLV, TABLAS_BRIEF as RES  # noqa: E402
from src.brief.vara_fija_mediana import base_ocupados  # noqa: E402
from src.comun.deflactor import deflactor_dic2025  # noqa: E402


def share(d, mask, w):
    return 100 * d.loc[mask, w].sum() / d[w].sum()


def shapley(d: pd.DataFrame, w: str, conv: str) -> dict:
    defl = deflactor_dic2025()
    a = d[(d.ANIO == 2025) & (d.INGLABO > 0)]
    b = d[(d.ANIO == 2026) & (d.INGLABO > 0)]
    if conv == "A":
        t25_a = SMMLV[2025] * a.YM.map(defl)                       # propia (= nominal)
        t26_a = SMMLV[2026] * ("2026" + a.YM.str[4:]).map(defl)    # 2026 mismo mes calendario
        t26_b = SMMLV[2026] * b.YM.map(defl)
        t25_b = SMMLV[2025] * ("2025" + b.YM.str[4:]).map(defl)
    elif conv == "B":
        t25_a = t25_b = SMMLV[2025]
        t26_a = t26_b = SMMLV[2026]
    else:  # "previa": líneas medias ene.–sep. (src/02)
        t25_a = t25_b = SHAPLEY_LINEAS_PREVIAS[0]
        t26_a = t26_b = SHAPLEY_LINEAS_PREVIAS[1]
    F = {"F25_T25": share(a, a.real < t25_a, w), "F25_T26": share(a, a.real < t26_a, w),
         "F26_T25": share(b, b.real < t25_b, w), "F26_T26": share(b, b.real < t26_b, w)}
    obs = F["F26_T26"] - F["F25_T25"]
    linea = 0.5 * ((F["F25_T26"] - F["F25_T25"]) + (F["F26_T26"] - F["F26_T25"]))
    dist = 0.5 * ((F["F26_T25"] - F["F25_T25"]) + (F["F26_T26"] - F["F25_T26"]))
    assert abs(obs - linea - dist) < 1e-9
    return {"convencion": conv, "peso": w, **F, "cambio_observado_pp": obs, "componente_linea_pp": linea,
            "componente_distribucion_pp": dist}


def main() -> None:
    d = base_ocupados()
    p = pd.read_parquet(CACHE / "pesos_2026.parquet")
    d = d.merge(p, on=KEY, how="left")
    filas = []
    for w in ["FEX_C18", "FEX_RAKE_EE", "FEX_RAKE_AMP"]:
        d[w] = d[w].fillna(d.FEX_C18)
        for conv in ["previa", "A", "B"]:
            filas.append(shapley(d, w, conv))
    t = pd.DataFrame(filas)
    t.to_csv(RES / "shapley.csv", index=False)
    with pd.option_context("display.width", 220):
        print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
