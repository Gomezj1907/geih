"""Arma el paquete para el DANE: resultados/discontinuidad_2026/paquete/paquete_dane_2026.zip.

Contenido del zip:
  nota/      NOTA_DANE_2026 en PDF (si pandoc + xelatex están disponibles), HTML y Markdown
  anexo/     ANEXO_TECNICO en PDF (si se puede), HTML y Markdown (con la matriz T16 vigente)
  tablas/    las tablas tNN_*.csv, cifras_dane.csv y el diagnóstico de carga a00_diagnostico_carga.csv
  figuras/   las figuras tNN_*.png
  codigo/    config.py, src/comun/, src/discontinuidad_2026/ y LEEME.md (cómo bajar los microdatos y reproducir)

Antes de empaquetar verifica que cada cifra citada en la nota y el anexo (comentarios <!-- Dnn -->) exista en
cifras_dane.csv, que su valor redondeado aparezca en el texto que la precede y que, en la nota, esté aprobada
(aprobada_brief = si o condicional). Si algo falla, no empaqueta.

Uso: python scripts/empaquetar_dane.py [--sin-pdf]
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

DOCS = ROOT / "docs" / "dane_2026"
RES = config.RES_DANE
SALIDA = RES / "paquete"
NOMBRE = "paquete_dane_2026.zip"
PDF_ARGS = ["--pdf-engine=xelatex", "-V", "mainfont=Cambria", "-V", "monofont=Consolas", "-V", "geometry:margin=2.2cm",
            "-V", "fontsize=10pt", "-V", "colorlinks=true"]
# Símbolos que Cambria y Consolas no traen: se toman de fuentes de sistema de Windows.
TEX_SIMBOLOS = r"""\usepackage{newunicodechar}
\newfontfamily\fsimbolos{Segoe UI Symbol}
\newfontfamily\fmates{Cambria Math}
\newunicodechar{✓}{{\fsimbolos ✓}}
\newunicodechar{✗}{{\fsimbolos ✗}}
\newunicodechar{∈}{{\fmates ∈}}
"""
CSS = """<style>body{font-family:Cambria,Georgia,serif;max-width:52rem;margin:2rem auto;padding:0 1rem;color:#0B2545;
background:#FBF7EE;line-height:1.45}table{border-collapse:collapse;font-size:.9em}td,th{border:1px solid #d8d0bd;
padding:.25rem .5rem;vertical-align:top}code{font-family:Consolas,monospace;font-size:.9em}h1,h2,h3{color:#1F5FA8}
blockquote{border-left:4px solid #1F5FA8;margin-left:0;padding-left:1rem}</style>"""

LEEME = """# Reproducir las pruebas T1–T16 (paquete DANE, GEIH 2026)

## 1. Datos (públicos)

**Microdatos mensuales de la GEIH, 2022-01 a 2026-09.**
- Se descargan del catálogo ANDA del DANE (https://microdatos.dane.gov.co), en el formato CSV de cada mes.
- Guarde cada ZIP mensual sin descomprimir en `<DATOS>/raw/GEIH/AAAA/GEIH_AAAA-MM.zip`.

**Anexos del DANE**, en `<DATOS>/external/`:
- `anex-GEIHFLE-2025.xlsx`: fuerza laboral y educación 2025, con la hoja "Nivel CINE 11" y su código SAS. Lo usa T2.
- `anex-IPC-Indices-oct2026.xlsx`: índices del IPC. Lo usan el cargador y T12.

## 2. Entorno

- Python 3.11 o superior, con pandas, numpy, statsmodels, openpyxl, pyarrow y matplotlib.
- Defina la carpeta de datos:

```
set GEIH_DATA=<DATOS>          (Windows)
export GEIH_DATA=<DATOS>       (Linux/macOS)
```

## 3. Ejecución (desde la carpeta `codigo/`)

```
python src/comun/cargar_microdatos.py        # lee los 57 ZIP y crea la caché parquet (≈ 5 min)
python src/discontinuidad_2026/t01_integridad_carga.py
...                                          # t02 … t16, en orden
python src/discontinuidad_2026/cifras_dane.py
```

- Las tablas quedan en `resultados/discontinuidad_2026/` y las figuras en `resultados/discontinuidad_2026/figuras/`.
- Las cifras de la nota están en `cifras_dane.csv`, una fila por cifra, con su script y su tabla.
- T13 compara automáticamente con una tabla del análisis previo solo si existe (`outputs/tables`); si no existe, omite esa comparación.
"""


# --------------------------------------------------------------------------- chequeo de cifras
def chequear(md: Path, cifras: pd.DataFrame, exigir_aprobada: bool) -> list[str]:
    txt = md.read_text(encoding="utf-8")
    problemas = []
    for m in re.finditer(r"<!-- (D\d+) -->", txt):
        i = m.group(1)
        if i not in cifras.index:
            problemas.append(f"{md.name}: {i} no está en cifras_dane.csv")
            continue
        v = float(cifras.loc[i, "valor_replicado"])
        previo = txt[max(0, m.start() - 160):m.start()].replace("−", "-")
        cands = {f"{abs(v):.{d}f}".replace(".", ",") for d in range(5)}
        if cifras.loc[i, "unidad"] == "p" and v < 0.001:
            cands.add("0,001")
        if not any(c in previo for c in cands):
            problemas.append(f"{md.name}: no encuentro el valor de {i} ({v:.4f}) antes de su comentario")
        if exigir_aprobada and cifras.loc[i, "aprobada_brief"] not in ("si", "condicional"):
            problemas.append(f"{md.name}: {i} no está aprobada para la nota")
        if cifras.loc[i, "veredicto"] == "difiere":
            problemas.append(f"{md.name}: {i} difiere de la ficha previa")
    return problemas


def anexo_con_matriz(dst: Path) -> None:
    txt = (DOCS / "ANEXO_TECNICO.md").read_text(encoding="utf-8")
    matriz = (RES / "t16_matriz_veredicto.md").read_text(encoding="utf-8")
    txt = re.sub(r"(<!-- MATRIZ:INICIO[^>]*-->\n).*?(\n<!-- MATRIZ:FIN -->)", lambda m: m.group(1) + matriz + m.group(2),
                 txt, flags=re.S)
    dst.write_text(txt, encoding="utf-8")


# --------------------------------------------------------------------------- conversión
def pandoc(src: Path, dst: Path, extra: list[str]) -> bool:
    if shutil.which("pandoc") is None:
        return False
    r = subprocess.run(["pandoc", str(src), "-o", str(dst), *extra], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=src.parent)
    faltan = sorted(set(re.findall(r"Missing character: There is no (\S+)", r.stderr)))
    if faltan:
        print(f"  aviso: caracteres sin glifo en {dst.name}: {' '.join(faltan)}")
    if r.returncode != 0 or not dst.exists():
        print(f"  no se pudo generar {dst.name}: {r.stderr.strip()[-300:]}")
        return False
    return True


def convertir(md: Path, destino: Path, pdf: bool) -> list[Path]:
    """Copia el Markdown tal cual (con los ids de cifras) y genera HTML/PDF desde una copia sin esos comentarios."""
    hechos = [destino / md.name]
    shutil.copy2(md, hechos[0])
    limpio = Path(tempfile.mkdtemp()) / md.name  # fuera del paquete; mismo nombre de archivo
    txt = re.sub(r"[ \t]*<!-- D\d+ -->", "", md.read_text(encoding="utf-8"))
    limpio.write_text(re.sub(r"<!-- Cada cifra lleva[^>]*-->\n?", "", txt), encoding="utf-8")
    md = limpio
    html = destino / (md.stem + ".html")
    css = destino / "_estilo.html"
    css.write_text(CSS, encoding="utf-8")
    if pandoc(md, html, ["--standalone", "--embed-resources", "-H", str(css)]):
        hechos.append(html)
    css.unlink()
    if pdf and shutil.which("xelatex"):
        p = destino / (md.stem + ".pdf")
        print(f"  generando {p.name} (xelatex, puede tardar)…", flush=True)
        tex = destino / "_simbolos.tex"
        tex.write_text(TEX_SIMBOLOS, encoding="utf-8")
        if pandoc(md, p, PDF_ARGS + ["-H", str(tex)]):
            hechos.append(p)
        tex.unlink()
    elif pdf:
        print("  xelatex no disponible: se entregan Markdown y HTML.")
    shutil.rmtree(limpio.parent, ignore_errors=True)
    return hechos


# --------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-pdf", action="store_true", help="no intentar el PDF (más rápido)")
    a = ap.parse_args()

    cifras = pd.read_csv(RES / "cifras_dane.csv").set_index("id")
    problemas = chequear(DOCS / "NOTA_DANE_2026.md", cifras, True) + chequear(DOCS / "ANEXO_TECNICO.md", cifras, False)
    if problemas:
        print("\n".join(problemas))
        sys.exit("No se empaqueta: hay cifras de la nota o del anexo que no cuadran con cifras_dane.csv.")
    print("Chequeo nota/anexo ↔ cifras_dane.csv: OK")

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "paquete_dane_2026"
        for sub in ("nota", "anexo", "tablas", "figuras", "codigo"):
            (base / sub).mkdir(parents=True)
        convertir(DOCS / "NOTA_DANE_2026.md", base / "nota", not a.sin_pdf)
        anexo = Path(tmp) / "ANEXO_TECNICO.md"
        anexo_con_matriz(anexo)
        convertir(anexo, base / "anexo", not a.sin_pdf)
        for f in sorted(RES.glob("t[0-9][0-9]_*")) + [RES / "cifras_dane.csv", RES / "a00_diagnostico_carga.csv"]:
            if f.is_file():
                shutil.copy2(f, base / "tablas" / f.name)
        for f in sorted((RES / "figuras").glob("*.png")):
            shutil.copy2(f, base / "figuras" / f.name)
        cod = base / "codigo"
        shutil.copy2(ROOT / "config.py", cod / "config.py")
        (cod / "src").mkdir()
        (cod / "src" / "__init__.py").write_text("", encoding="utf-8")
        for pkg in ("comun", "discontinuidad_2026"):
            shutil.copytree(ROOT / "src" / pkg, cod / "src" / pkg, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (cod / "LEEME.md").write_text(LEEME, encoding="utf-8")

        SALIDA.mkdir(parents=True, exist_ok=True)
        (SALIDA / ".gitignore").write_text("*\n", encoding="utf-8")  # el zip se regenera; no va a git
        z = SALIDA / NOMBRE
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(base.rglob("*")):
                if f.is_file():
                    zf.write(f, f.relative_to(base.parent))
        with zipfile.ZipFile(z) as zf:
            nombres = zf.namelist()
    print(f"→ {z.relative_to(ROOT)} ({z.stat().st_size / 1e6:.1f} MB, {len(nombres)} archivos)")
    for carpeta in ("nota", "anexo"):
        print(f"  {carpeta}: " + ", ".join(Path(n).name for n in nombres if f"/{carpeta}/" in n))


if __name__ == "__main__":
    main()
