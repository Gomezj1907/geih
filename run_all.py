"""Punto de entrada único: de los ZIP crudos del DANE a todas las cifras del brief y de la nota al DANE.

Uso:
    python run_all.py              # usa la caché de microdatos si existe
    python run_all.py --forzar     # vuelve a leer los 57 ZIP (≈ 5 min)
    python run_all.py --solo brief # solo un bloque: brief | dane

Requiere los datos en config.DATA (variable de entorno GEIH_DATA). Ver data/README.md.

Convención (para los frentes de la reorganización):
- Cada script expone main() y escribe solo en su carpeta de resultados (config.RES_BRIEF o config.RES_DANE).
- Nadie edita resultados/cifras.csv a mano: la escribe src/brief/cifras.py, el último paso.
- Los frentes registran sus cifras en un fragmento propio (resultados/brief/cifras_brief.csv,
  resultados/discontinuidad_2026/cifras_dane.csv), que src/brief/cifras.py une.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time

import config

CARGA = "src/comun/cargar_microdatos.py"
BRIEF = [
    "src/brief/validacion_dane.py",
    "src/brief/minimo_real.py",
    "src/brief/vara_fija_mediana.py",
    "src/brief/repesado.py",            # escribe los pesos 2026 en la caché; lo usan los siguientes
    "src/brief/redondeo_casilla.py",
    "src/brief/ipc_servicios.py",
    "src/brief/bunching.py",
    "src/brief/relab.py",
    "src/brief/celdas_sin_educacion.py",
    "src/brief/celdas_con_educacion.py",
    "src/brief/exposicion_bite.py",
    "src/brief/shapley.py",
    "src/brief/descarte_escalera_educativa.py",
]
DANE = [  # pruebas T1–T16 sobre el cambio de muestra de 2026-01 (paquete DANE), en orden
    "src/discontinuidad_2026/t01_integridad_carga.py",
    "src/discontinuidad_2026/t02_cuadre_dane.py",
    "src/discontinuidad_2026/t03_serie_hasta_bachillerato.py",
    "src/discontinuidad_2026/t04_escalon_dos_ventanas.py",
    "src/discontinuidad_2026/t05_supwald_fecha_quiebre.py",
    "src/discontinuidad_2026/t06_estacionalidad_dic_ene.py",
    "src/discontinuidad_2026/t07_pseudocohortes.py",
    "src/discontinuidad_2026/t08_geografia.py",
    "src/discontinuidad_2026/t09_otros_modulos.py",
    "src/discontinuidad_2026/t10_ocupacion_ciuo.py",       # después de t09: une ambos en la tabla de compatibilidad
    "src/discontinuidad_2026/t11_coherencia_educacion.py",
    "src/discontinuidad_2026/t12_ingreso_por_educacion.py",
    "src/discontinuidad_2026/t13_informante_kitagawa.py",
    "src/discontinuidad_2026/t14_pesos_fex.py",
    "src/discontinuidad_2026/t15_documental.py",
    "src/discontinuidad_2026/t16_matriz_veredicto.py",
    "src/discontinuidad_2026/cifras_dane.py",              # fragmento resultados/discontinuidad_2026/cifras_dane.csv
]
FINAL = [
    "src/brief/cifras.py",
    "src/brief/graficos_brief.py",
    "src/brief/generar_brief_v2.py",
    "scripts/verificar_docs.py",
]


def correr(script: str, args: list[str] | None = None) -> None:
    t = time.time()
    print(f"\n=== {script}", flush=True)
    r = subprocess.run([sys.executable, str(config.ROOT / script), *(args or [])], cwd=config.ROOT)
    if r.returncode != 0:
        sys.exit(f"FALLÓ: {script} (código {r.returncode})")
    print(f"--- ok en {time.time() - t:.0f} s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--forzar", action="store_true", help="releer los ZIP aunque exista la caché")
    ap.add_argument("--solo", choices=["brief", "dane"])
    a = ap.parse_args()
    if not config.RAW.exists():
        sys.exit(f"No encuentro los microdatos en {config.RAW}. Define GEIH_DATA o corre scripts/descargar_geih.py.")
    correr(CARGA, ["--forzar"] if a.forzar else [])
    if a.solo != "dane":
        for s in BRIEF:
            correr(s)
    if a.solo != "brief":
        for s in DANE:
            correr(s)
    if a.solo is None:
        for s in FINAL:
            correr(s)
    print(f"\nListo. Cifras en {config.CIFRAS}")


if __name__ == "__main__":
    main()
