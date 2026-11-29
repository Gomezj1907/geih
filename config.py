"""Parámetros y rutas del proyecto (única fuente).

Los datos (8,7 GB, fuera de git) se ubican con la variable de entorno GEIH_DATA; por defecto,
<repo>/data. La caché de microdatos en parquet, con GEIH_CACHE; por defecto, <datos>/cache.
En un worktree o un clon nuevo:  $env:GEIH_DATA = "C:\\dev\\geih\\data"
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# ----------------------------------------------------------------------------- rutas
DATA = Path(os.environ.get("GEIH_DATA", ROOT / "data"))
RAW = DATA / "raw" / "GEIH"          # ZIP mensuales del DANE (scripts/descargar_geih.py)
EXT = DATA / "external"              # anexos DANE: GEIH, GEIHEISS, GEIHFLE, IPC, RELAB
CACHE = Path(os.environ.get("GEIH_CACHE", DATA / "cache"))  # parquet por mes (src/comun/cargar_microdatos.py)

RESULTADOS = ROOT / "resultados"
RES_BRIEF = RESULTADOS / "brief"
RES_DANE = RESULTADOS / "discontinuidad_2026"
CIFRAS = RESULTADOS / "cifras.csv"   # fuente única; la escribe src/brief/cifras.py
# Tablas del pipeline previo (src v0), solo para la comparación de la auditoría.
TABLAS_V0 = Path(os.environ.get("GEIH_TABLAS_V0", ROOT / "outputs" / "tables"))

for _p in (RES_BRIEF, RES_DANE):
    _p.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------- periodo
DESDE, HASTA = "2022-01", "2026-09"  # meses cargados desde los ZIP

# ----------------------------------------------------------------------------- salario mínimo
# Decretos 1724/2021 (2022), 2613/2022 (2023), 2292/2023 (2024), 1572/2024 (2025), 1469/2025 y 159/2026 (2026)
SMMLV = {2022: 1_000_000.0, 2023: 1_160_000.0, 2024: 1_300_000.0, 2025: 1_423_500.0, 2026: 1_750_905.0}
VARA = 1_423_500.0           # vara fija: SMMLV 2025 en pesos de dic. 2025
MES_BASE_DEFLACTOR = "2025-12"

# ----------------------------------------------------------------------------- geografía y llaves
# 23 ciudades y áreas metropolitanas (código AREA del DANE)
CIUDADES23 = ["05", "08", "11", "13", "15", "17", "18", "19", "20", "23", "27", "41", "44", "47", "50", "52",
              "54", "63", "66", "68", "70", "73", "76"]
KEY = ["YM", "DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR"]

# ----------------------------------------------------------------------------- bandas
EDAD5_REPESADO = ([14, 24, 34, 44, 59, 200], ["15-24", "25-34", "35-44", "45-59", "60+"])
EDAD4_CELDAS = ([17, 28, 44, 59, 200], ["18-28", "29-44", "45-59", "60+"])
MIN_N_CELDA_2025 = 250       # celdas con educación: fusión rural + resto urbano si n_2025 < 250

# ----------------------------------------------------------------------------- bunching
BUNCHING_MESES = [3, 4, 5, 6]             # mar.–jun. 2026 vs. 2025
BUNCHING_FALTANTE = (1_250_000, 1_650_000)
BUNCHING_TOPES = [2_150_000, 2_300_000, 2_500_000, 2_800_000]
BUNCHING_PLACEBO = (3_000_000, 4_500_000)

# --- F2 (paquete DANE, src/discontinuidad_2026) ------------------------------------------------
DANE_EDAD = (35, 60)                     # adultos que ya terminaron su formación
DANE_QUIEBRE = "2026-01"                 # mes del escalón que se contrasta
DANE_VENTANAS = {"2022-26": ("2022-01", "2026-09"), "2024-26": ("2024-01", "2026-09")}
DANE_SUPWALD_MIN_TRAMO = 6               # sup-Wald: meses mínimos antes y después del quiebre candidato
# (un recorte del 15 % dejaría 2026-01 como último candidato en la ventana 2022–26 y sesgaría la búsqueda)
DANE_COHORTES = (1966, 1986, 3)          # nacidos (ANIO − P6040) con 35–60 en todo 2022–2026; 7 bandas de 3 años
