"""Genera docs/dane_2026/DERECHO_PETICION_DANE_2026.docx a partir del .md, con formato de carta formal.

Uso:  uv run --with python-docx python scripts/peticion_docx.py
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs" / "dane_2026" / "DERECHO_PETICION_DANE_2026.md"
OUT = MD.with_suffix(".docx")

FUENTE = "Arial"
GRIS = RGBColor(0x59, 0x59, 0x59)


# --------------------------------------------------------------------------- utilidades de formato
def fuente(run, size=11, bold=None, italic=None, color=None):
    run.font.name = FUENTE
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def espaciado(p, antes=0, despues=6, interlineado=1.15, justificar=True):
    pf = p.paragraph_format
    pf.space_before = Pt(antes)
    pf.space_after = Pt(despues)
    pf.line_spacing = interlineado
    if justificar:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def inline(p, texto, size=11, base_bold=False):
    """Agrega texto con **negrita** y `código` (el código se escribe sin formato especial)."""
    texto = texto.replace("`", "")
    for i, trozo in enumerate(re.split(r"\*\*", texto)):
        if trozo:
            fuente(p.add_run(trozo), size=size, bold=base_bold or (i % 2 == 1))


def borde_inferior(p, color="7F7F7F", grosor=6):
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in {"w:val": "single", "w:sz": str(grosor), "w:space": "2", "w:color": color}.items():
        b.set(qn(k), v)
    bdr.append(b)
    pPr.append(bdr)


def campo(run, instr):
    for tipo, texto in (("begin", None), (None, instr), ("separate", None), (None, "1"), ("end", None)):
        if tipo:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tipo)
        elif texto == instr:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = f" {instr} "
        else:
            el = OxmlElement("w:t")
            el.text = texto
        run._r.append(el)


def sombrear(celda, color):
    tcPr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def bordes_tabla(tabla, color="A6A6A6"):
    tblPr = tabla._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lado}")
        for k, v in {"w:val": "single", "w:sz": "4", "w:space": "0", "w:color": color}.items():
            e.set(qn(k), v)
        b.append(e)
    tblPr.append(b)


# --------------------------------------------------------------------------- bloques
def parrafo(doc, texto, **kw):
    p = doc.add_paragraph()
    espaciado(p, **{k: v for k, v in kw.items() if k in ("antes", "despues", "interlineado", "justificar")})
    inline(p, texto, size=kw.get("size", 11), base_bold=kw.get("bold", False))
    return p


def titulo_seccion(doc, texto):
    p = doc.add_paragraph()
    espaciado(p, antes=16, despues=8, justificar=False)
    p.paragraph_format.keep_with_next = True
    fuente(p.add_run(texto.upper()), size=11, bold=True)
    borde_inferior(p)


def subtitulo(doc, texto):
    p = doc.add_paragraph()
    espaciado(p, antes=10, despues=4, justificar=False)
    p.paragraph_format.keep_with_next = True
    fuente(p.add_run(texto), size=11, bold=True, italic=True)


def item(doc, marca, texto, nivel):
    """Ítem con sangría francesa: nivel 0 = numerado/viñeta principal, 1 = subítem."""
    izq = Cm(0.9 + 0.8 * nivel)
    p = doc.add_paragraph()
    espaciado(p, despues=3)
    p.paragraph_format.left_indent = izq
    p.paragraph_format.first_line_indent = -Cm(0.6)
    p.paragraph_format.tab_stops.add_tab_stop(izq)
    fuente(p.add_run(f"{marca}\t"), bold=marca[0].isdigit())
    inline(p, texto)


def tabla(doc, filas):
    enc, *cuerpo = filas
    t = doc.add_table(rows=len(filas), cols=len(enc))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    bordes_tabla(t)
    anchos = [Cm(5.4), Cm(3.0), Cm(3.0), Cm(5.0)][: len(enc)]
    for i, fila in enumerate(filas):
        for j, val in enumerate(fila):
            c = t.cell(i, j)
            c.width = anchos[j]
            c.text = ""
            p = c.paragraphs[0]
            espaciado(p, antes=2, despues=2, interlineado=1.0, justificar=False)
            if j > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            inline(p, val, size=10, base_bold=(i == 0))
            if i == 0:
                sombrear(c, "E7E6E6")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# --------------------------------------------------------------------------- cuerpo
def cuerpo(doc, lineas):
    i = 0
    while i < len(lineas):
        ln = lineas[i].rstrip()
        if not ln.strip() or ln.strip() in ("---", "&nbsp;"):
            i += 1
            continue
        if ln.startswith("## "):
            titulo_seccion(doc, ln[3:])
        elif ln.startswith("### "):
            subtitulo(doc, ln[4:])
        elif ln.startswith("|"):
            filas = []
            while i < len(lineas) and lineas[i].startswith("|"):
                celdas = [c.strip() for c in lineas[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in celdas):
                    filas.append(celdas)
                i += 1
            tabla(doc, filas)
            continue
        elif m := re.match(r"^(\d+)\. (.*)", ln):
            item(doc, f"{m.group(1)}.", m.group(2), 0)
        elif m := re.match(r"^- (.*)", ln):
            item(doc, "•", m.group(1), 0)
        elif m := re.match(r"^\s+- ([a-z]\)) (.*)", ln):
            item(doc, m.group(1), m.group(2), 1)
        elif m := re.match(r"^\s+- (.*)", ln):
            item(doc, "–", m.group(1), 1)
        else:
            parrafo(doc, ln)
        i += 1


def main():
    md = MD.read_text(encoding="utf-8").splitlines()
    ini = next(k for k, l in enumerate(md) if l.startswith("## I."))
    fin = next(k for k, l in enumerate(md) if l.startswith("Atentamente"))
    ref = next(l for l in md if l.startswith("**Referencia:**"))
    intro = next(l for l in md if l.startswith("[NOMBRE COMPLETO], identificado"))

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)  # carta
    sec.left_margin = sec.right_margin = Cm(2.5)
    sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.2)

    normal = doc.styles["Normal"]
    normal.font.name = FUENTE
    normal.font.size = Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FUENTE)

    # encabezado y pie
    h = sec.header.paragraphs[0]
    h.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fuente(h.add_run("Derecho de petición · Ley 1755 de 2015 · GEIH 2026"), size=8, color=GRIS)
    f = sec.footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fuente(f.add_run("Página "), size=8, color=GRIS)
    r = f.add_run(); fuente(r, size=8, color=GRIS); campo(r, "PAGE")
    fuente(f.add_run(" de "), size=8, color=GRIS)
    r = f.add_run(); fuente(r, size=8, color=GRIS); campo(r, "NUMPAGES")

    # fecha
    parrafo(doc, md[0], despues=18, justificar=False)

    # destinatario
    for k, txt in enumerate(["Señores",
                             "**DEPARTAMENTO ADMINISTRATIVO NACIONAL DE ESTADÍSTICA – DANE**",
                             "Dirección de Metodología y Producción Estadística (DIMPE)",
                             "Equipo temático de la Gran Encuesta Integrada de Hogares (GEIH)",
                             "Bogotá D.C."]):
        parrafo(doc, txt, despues=0, interlineado=1.0, justificar=False)
    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # referencia, con sangría
    p = doc.add_paragraph()
    espaciado(p, despues=14)
    p.paragraph_format.left_indent = Cm(5.0)
    inline(p, ref)

    parrafo(doc, intro, despues=8)

    cuerpo(doc, md[ini:fin])

    # firma
    parrafo(doc, "Atentamente,", antes=12, despues=40, justificar=False)
    p = doc.add_paragraph()
    espaciado(p, despues=0, interlineado=1.0, justificar=False)
    fuente(p.add_run("_" * 38))
    for txt in ("**[NOMBRE COMPLETO]**", "C.C. [NÚMERO] de [CIUDAD]", "[CORREO] · [TELÉFONO]"):
        parrafo(doc, txt, despues=0, interlineado=1.0, justificar=False)

    doc.save(OUT)
    print(f"-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
