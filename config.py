"""Parámetros y rutas del proyecto (única fuente). Cambiar un valor aquí cambia las cifras.

Los datos (8,7 GB, fuera de git) se ubican con la variable de entorno GEIH_DATA; por defecto,
<repo>/data. La caché de microdatos en parquet, con GEIH_CACHE; por defecto, <datos>/cache.
En un worktree o un clon nuevo:  $env:GEIH_DATA = "<ruta-a-datos>"
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# ============================================================================= 1. Rutas
DATA = Path(os.environ.get("GEIH_DATA", ROOT / "data"))
RAW = DATA / "raw" / "GEIH"          # ZIP mensuales del DANE (scripts/descargar_geih.py)
EXT = DATA / "external"              # anexos DANE: GEIH, GEIHEISS, GEIHFLE, IPC, RELAB
CACHE = Path(os.environ.get("GEIH_CACHE", DATA / "cache"))  # parquet por mes (src/comun/cargar_microdatos.py)

RESULTADOS = ROOT / "resultados"
RES_BRIEF = RESULTADOS / "brief"
TABLAS_BRIEF = RES_BRIEF / "tablas"
FIGURAS_BRIEF = RES_BRIEF / "figuras"
RES_DANE = RESULTADOS / "discontinuidad_2026"
# Tablas del pipeline previo (src v0), solo para la comparación de la auditoría.
TABLAS_V0 = Path(os.environ.get("GEIH_TABLAS_V0", ROOT / "archive" / "outputs_v0" / "tables"))

for _p in (RES_BRIEF, TABLAS_BRIEF, FIGURAS_BRIEF, RES_DANE):
    _p.mkdir(parents=True, exist_ok=True)

# ============================================================================= 2. Fuentes externas
ANEXO_GEIH = "anex-GEIH-sep2026.xlsx"              # hoja "Total nacional": PET, ocupados, desocupados, TD
ANEXO_RELAB = "anex-RELAB-empleo-ago2026.xlsx"     # hoja "RL dep sector"
ANEXO_IPC = "anex-IPC-oct2026.xlsx"                # hojas "1" (Total IPC) y "13"–"16" (servicios y bienes)
# anex-GEIHEISS-jul-sep2026.xlsx, trimestre móvil jul.–sep. 2026 (miles)
DANE_JULSEP2026 = {"ocupados": 24160.49591862012, "formales": 10989.91238637124, "informales": 13170.58353224887}

# ============================================================================= 3. Periodos y ventanas
DESDE, HASTA = "2022-01", "2026-09"        # meses cargados desde los ZIP
VENTANA_INGRESOS = ("2025-01", "2026-09")  # vara fija, mediana, Shapley, bunching, escalera: ene.–sep. 2025 vs. 2026
MESES_COMPARABLES = 9                      # ene.–sep.: meses 1..9 de cada año; personas = suma / 9
TRIMESTRE_INFORMALIDAD = ["2026-07", "2026-08", "2026-09"]
VENTANA_CELDAS = ("2024-01", "2026-09")    # panel trimestral 2024T1–2026T3 de las celdas
CELDAS_POST = "2026Q1"                     # primer trimestre tratado
CELDAS_BASE_EVENTOS = "2025Q4"             # trimestre omitido del estudio de eventos (también fijo en src/comun/estadistica.twfe)
BUNCHING_MESES = [3, 4, 5, 6]              # mar.–jun. 2026 vs. 2025
RELAB_MESES_POST = [7, 8]                  # RELAB jul.+ago. 2026 vs. jul.+ago. 2025
RELAB_MESES_S1 = [1, 2, 3, 4, 5, 6]
DANE_QUIEBRE = "2026-01"                   # mes del escalón que se contrasta (paquete DANE)
DANE_VENTANAS = {"2022-26": ("2022-01", "2026-09"), "2024-26": ("2024-01", "2026-09")}

# ============================================================================= 4. Salario mínimo y deflactor
# Decretos 1724/2021 (2022), 2613/2022 (2023), 2292/2023 (2024), 1572/2024 (2025), 1469/2025 y 159/2026 (2026)
SMMLV = {2022: 1_000_000.0, 2023: 1_160_000.0, 2024: 1_300_000.0, 2025: 1_423_500.0, 2026: 1_750_905.0}
VARA = 1_423_500.0                 # vara fija: SMMLV 2025 en pesos de dic. 2025
MES_BASE_DEFLACTOR = "2025-12"
# Shapley, convención "previa" (src/02 v0): líneas medias ene.–sep. en pesos de dic. 2025 (se reporta como descartada)
SHAPLEY_LINEAS_PREVIAS = (1_449_169.0, 1_684_446.0)

# ============================================================================= 5. Geografía y llaves
# 23 ciudades y áreas metropolitanas (código AREA del DANE)
CIUDADES23 = ["05", "08", "11", "13", "15", "17", "18", "19", "20", "23", "27", "41", "44", "47", "50", "52",
              "54", "63", "66", "68", "70", "73", "76"]
KEY = ["YM", "DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR"]

# ============================================================================= 6. Poblaciones y bandas
EDAD_MIN_ADULTOS = 18              # celdas y escalera: 18+
DANE_EDAD = (35, 60)               # paquete DANE: adultos que ya terminaron su formación
EDAD5_REPESADO = ([14, 24, 34, 44, 59, 200], ["15-24", "25-34", "35-44", "45-59", "60+"])
EDAD4_CELDAS = ([17, 28, 44, 59, 200], ["18-28", "29-44", "45-59", "60+"])
MIN_N_CELDA_2025 = 250             # celdas con educación: fusión rural + resto urbano si n_2025 < 250
DANE_COHORTES = (1966, 1986, 3)    # pseudo-cohortes: nacidos (ANIO − P6040) con 35–60 en todo 2022–2026; bandas de 3 años

# ============================================================================= 7. Exposición al mínimo
BITE_PISO = 0.95                   # Bite: INGLABO nominal 2025 en [0,95 × SMMLV 2025 ; SMMLV 2026)
HORAS_LEY = 44                     # LeyExp: P6800 > 44 horas (Ley 2101)
SEMANAS_POR_MES = 4.33             # salario por hora = ingreso mensual / (P6800 × 4,33)
RELAB_BANDA = (0.95, 1.05)         # exposición sectorial: INGLABO en [0,95 ; 1,05] × SMMLV 2025

# ============================================================================= 8. Bunching
BUNCHING_FALTANTE = (1_250_000, 1_650_000)
BUNCHING_TOPES = [2_150_000, 2_300_000, 2_500_000, 2_800_000]
BUNCHING_PLACEBO = (3_000_000, 4_500_000)

# ============================================================================= 9. Repesado (raking / IPF)
RAKING_MAX_ITER = 100
RAKING_TOL = 1e-10

# ============================================================================= 10. Pruebas de quiebre (paquete DANE)
DANE_SUPWALD_MIN_TRAMO = 6         # sup-Wald: meses mínimos antes y después del quiebre candidato
# (un recorte del 15 % dejaría 2026-01 como último candidato en la ventana 2022–26 y sesgaría la búsqueda)

# ============================================================================= 11. Cifras y chequeo final
CIFRAS = RESULTADOS / "cifras.csv"   # fuente única; la escribe src/brief/cifras.py uniendo los fragmentos
FRAGMENTOS_CIFRAS = [RES_BRIEF / "cifras_brief.csv", RES_DANE / "cifras_dane.csv"]  # si falta uno, avisa y sigue
# Tolerancia por unidad para las cifras con aprobada_brief = si (vs. la versión commiteada).
#   ("abs", x): |nuevo − ref| ≤ x;  ("rel", x): |nuevo − ref| ≤ x·|ref|
TOLERANCIA_CIFRAS = {
    "pp": ("abs", 0.05),          # 0,05 pp
    "nivel": ("rel", 0.005),      # 0,5 % en niveles (miles de personas, pesos)
    "coef": ("rel", 0.05),        # 5 % en coeficientes
    "p": ("abs", 0.01),           # p-valores: ±0,01 y además la misma conclusión al 5 %
    "abs_miles": ("abs", 0.01),   # V01: máx. |dif| con el DANE, en miles
    "fuente_externa": ("abs", 0.0),
}

# ============================================================================= 12. Gráficos
PALETA_BRIEF = {"crema": "#F4F1EA", "azul": "#1E5A96", "texto": "#1B2733", "sub": "#55606B", "rejilla": "#E0DACE"}
