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
    "src/brief/bunching.py",
    "src/brief/relab.py",
    "src/brief/celdas_sin_educacion.py",
    "src/brief/celdas_con_educacion.py",
    "src/brief/exposicion_bite.py",
    "src/brief/shapley.py",
    "src/brief/descarte_escalera_educativa.py",
]
DANE = [
    "src/discontinuidad_2026/heredado_series_indicadores_cine.py",  # el frente F2 lo reemplaza por t01…t16
]
FINAL = ["src/brief/cifras.py"]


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
