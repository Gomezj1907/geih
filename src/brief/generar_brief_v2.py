"""Ensambla brief_v2/brief_v2.html (autocontenido con figuras embebidas) y genera brief_v2/brief_v2.pdf.

Lee:
  - src/brief/brief_v2_plantilla.html (con comentarios <!-- ID --> para scripts/verificar_docs.py)
  - resultados/brief/figuras/fig01_*.png … fig05_*.png (generadas por src/brief/graficos_brief.py)

Escribe:
  - brief_v2/brief_v2.html
  - brief_v2/brief_v2.pdf (vía Microsoft Edge o Google Chrome en modo headless)

Uso: python src/brief/generar_brief_v2.py [--sin-pdf]
"""
from __future__ import annotations

import argparse
import base64
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import FIGURAS_BRIEF, ROOT  # noqa: E402

PLANTILLA = ROOT / "src" / "brief" / "brief_v2_plantilla.html"
OUT_DIR = ROOT / "brief_v2"
HTML_OUT = OUT_DIR / "brief_v2.html"
PDF_OUT = OUT_DIR / "brief_v2.pdf"

FIGURAS = {
    "{{FIG01}}": FIGURAS_BRIEF / "fig01_espejismo_shapley.png",
    "{{FIG02}}": FIGURAS_BRIEF / "fig02_redondeo_casilla.png",
    "{{FIG03}}": FIGURAS_BRIEF / "fig03_empleo_bunching_relab.png",
    "{{FIG04}}": FIGURAS_BRIEF / "fig04_primera_etapa_ipc.png",
    "{{FIG05}}": FIGURAS_BRIEF / "fig05_calidad_muestra_2026.png",
}

NAVEGADORES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
]


def data_uri_png(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Falta la figura {path}. Ejecuta src/brief/graficos_brief.py primero.")
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def ubicar_navegador() -> Path | None:
    for p in NAVEGADORES:
        if p.exists():
            return p
    for cmd in ("msedge", "chrome", "chromium", "google-chrome"):
        w = shutil.which(cmd)
        if w:
            return Path(w)
    return None


def generar_pdf(html_path: Path, pdf_path: Path) -> bool:
    nav = ubicar_navegador()
    if nav is None:
        print("AVISO: no se encontró Edge ni Chrome para renderizar el PDF.")
        return False
    url = html_path.resolve().as_uri()
    cmd = [
        str(nav),
        "--headless",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path.resolve()}",
        url,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size == 0:
        print(f"AVISO: no se pudo generar {pdf_path.name} con {nav.name} (código {r.returncode}): {r.stderr.strip()[:300]}")
        return False
    print(f"PDF generado: {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size / 1e6:.2f} MB) vía {nav.name}")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-pdf", action="store_true", help="omitir la conversión a PDF")
    a = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    html = PLANTILLA.read_text(encoding="utf-8")
    for tok, path in FIGURAS.items():
        if tok not in html:
            raise RuntimeError(f"Marcador {tok} no encontrado en {PLANTILLA.name}")
        html = html.replace(tok, data_uri_png(path))
    HTML_OUT.write_text(html, encoding="utf-8")
    print(f"HTML generado: {HTML_OUT.relative_to(ROOT)} ({HTML_OUT.stat().st_size / 1e6:.2f} MB)")

    if not a.sin_pdf:
        ok = generar_pdf(HTML_OUT, PDF_OUT)
        if not ok:
            sys.exit(1)


if __name__ == "__main__":
    main()
