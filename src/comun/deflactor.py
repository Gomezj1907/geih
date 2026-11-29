"""IPC total nacional (DANE, base dic. 2018 = 100) y deflactor a pesos de dic. 2025."""
from __future__ import annotations

import pandas as pd

import config


def ipc_mensual() -> pd.Series:
    """Serie indexada por 'YYYY-MM' (la escribe src/comun/cargar_microdatos.py desde el anexo IPC)."""
    return pd.read_parquet(config.CACHE / "ipc.parquet")["ipc"]


def deflactor_dic2025() -> pd.Series:
    ipc = ipc_mensual()
    return ipc.loc[config.MES_BASE_DEFLACTOR] / ipc
