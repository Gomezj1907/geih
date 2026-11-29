"""Definiciones compartidas: grupos de edad, dominios, educación, estrato e informalidad DANE."""
from __future__ import annotations

import numpy as np
import pandas as pd

from config import CIUDADES23, EDAD5_REPESADO, KEY  # noqa: F401  (KEY se re-exporta)


def edad5(e):
    return pd.cut(e, EDAD5_REPESADO[0], labels=EDAD5_REPESADO[1]).astype(str)


def dominio3(d):
    return np.where(d.CLASE == 2, "rural", np.where(d.AREA.isin(CIUDADES23), "23c", "resto_urb"))


def edu4(p):
    return pd.cut(p.fillna(99).replace(99, 1), [0, 3, 6, 9, 13], labels=["prim", "bach", "tec", "univ"]).astype(str)


def estrato4(e):
    return np.select([e.isin([1, 2]), e == 3, e.isin([4, 5, 6])], ["1-2", "3", "4-6"], "otro")


def dom25(d):
    return np.where(d.CLASE == 2, "rural", np.where(d.AREA.isin(CIUDADES23), d.AREA.astype(str), "resto_urb"))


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
