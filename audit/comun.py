"""Utilidades comunes de la réplica independiente (clean room).

Escrito desde cero a partir de la documentación del DANE; no importa nada de src/.
"""
from __future__ import annotations

import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "GEIH"
EXT = ROOT / "data" / "external"
AUDIT = ROOT / "audit"
CACHE = AUDIT / "_cache"
RES = AUDIT / "resultados"
CACHE.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)

# Decretos 2101/2023 (2024), 1572/2024 (2025), 1469/2025 y 159/2026 (2026)
SMMLV = {2022: 1_000_000.0, 2023: 1_160_000.0, 2024: 1_300_000.0, 2025: 1_423_500.0, 2026: 1_750_905.0}
VARA = 1_423_500.0  # SMMLV 2025 nominal = vara fija en pesos de dic. 2025


def meses(desde: str, hasta: str) -> list[str]:
    return [p.strftime("%Y-%m") for p in pd.period_range(desde, hasta, freq="M")]


def cargar_mes(ym: str) -> pd.DataFrame:
    """Lee el parquet de caché de un mes (creado por a00_cargar.py)."""
    return pd.read_parquet(CACHE / f"geih_{ym}.parquet")


def cargar(desde: str, hasta: str, columnas: list[str] | None = None) -> pd.DataFrame:
    partes = []
    for ym in meses(desde, hasta):
        d = pd.read_parquet(CACHE / f"geih_{ym}.parquet", columns=columnas)
        partes.append(d)
    return pd.concat(partes, ignore_index=True)


def ipc_mensual() -> pd.Series:
    """Índice IPC total nacional (base dic. 2018 = 100) desde el anexo oficial del DANE.

    Devuelve una serie indexada por 'YYYY-MM'.
    """
    return pd.read_parquet(CACHE / "ipc.parquet")["ipc"]


def deflactor_dic2025() -> pd.Series:
    ipc = ipc_mensual()
    return ipc.loc["2025-12"] / ipc


# ---------------------------------------------------------------- estadística
def wmean(y, w):
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    return float(np.sum(w * y) / np.sum(w))


def wquantile(x, w, q=0.5):
    x = np.asarray(x, float)
    w = np.asarray(w, float)
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = np.cumsum(w)
    return float(x[np.searchsorted(cw, q * cw[-1])])


def se_ratio_cluster(y, w, cl):
    """EE por linealización de la media ponderada (razón) con conglomerados `cl`."""
    y = np.asarray(y, float)
    w = np.asarray(w, float)
    m = np.sum(w * y) / np.sum(w)
    z = w * (y - m) / np.sum(w)
    s = pd.Series(z).groupby(np.asarray(cl)).sum().to_numpy()
    g = len(s)
    return float(np.sqrt(g / (g - 1) * np.sum(s**2)))


def se_total_cluster(y, w, cl, k=1.0):
    """EE de un total ponderado sum(w*y)/k con conglomerados (estimador con reemplazo)."""
    t = pd.Series(np.asarray(w, float) * np.asarray(y, float) / k).groupby(np.asarray(cl)).sum().to_numpy()
    g = len(t)
    return float(np.sqrt(g / (g - 1) * np.sum((t - t.mean()) ** 2)))
