"""Verificación automática de coherencia entre los documentos vigentes y resultados/cifras.csv.

Comprueba en los seis documentos vigentes (README.md, LIMITACIONES.md, docs/METODOLOGIA.md,
docs/AUDITORIA_INTERNA.md, docs/dane_2026/NOTA_DANE_2026.md y docs/dane_2026/ANEXO_TECNICO.md):
1. Cifras citadas junto a un id en comentarios HTML (`<!-- D70 -->`, `<!-- I03 -->`), en
   paréntesis (`(I03)`, `(−5,39, I06, a −5,15, I12)`, `(p = 0,48, F03)`) o en tablas de
   auditoría con columna `id`: cada id debe existir en `resultados/cifras.csv` y su valor
   redondeado debe coincidir con el texto que lo cita.
2. En `NOTA_DANE_2026.md`, ninguna cifra citada puede tener `aprobada_brief = no` ni
   `veredicto = difiere`.
3. En `ANEXO_TECNICO.md`, T12 (ingreso laboral por educación) debe presentarse como
   "no concluyente".
4. Ausencia de afirmaciones/cifras prohibidas en documentos de difusión (y fuera de las
   secciones explícitas de errores/descartes históricos en AUDITORIA_INTERNA.md y METODOLOGIA.md).
5. Enlaces internos Markdown válidos (todos los destinos locales existen).

Se ejecuta como último paso de `run_all.py`. Termina con código 1 si encuentra discrepancias.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

for _f in (sys.stdout, sys.stderr):
    _f.reconfigure(encoding="utf-8", errors="replace")

DOCS = [
    ROOT / "README.md",
    ROOT / "LIMITACIONES.md",
    ROOT / "docs" / "METODOLOGIA.md",
    ROOT / "docs" / "AUDITORIA_INTERNA.md",
    ROOT / "docs" / "dane_2026" / "NOTA_DANE_2026.md",
    ROOT / "docs" / "dane_2026" / "ANEXO_TECNICO.md",
    ROOT / "brief_v2" / "brief_v2.html",
]

# Documentos donde ninguna cifra/frase prohibida puede aparecer en absoluto.
DOCS_SIN_PROHIBIDAS = {
    "README.md",
    "LIMITACIONES.md",
    "NOTA_DANE_2026.md",
    "ANEXO_TECNICO.md",
    "brief_v2.html",
}

PROHIBIDAS: list[tuple[str, str]] = [
    (r"12[.,]34", "Shapley previo +12,34"),
    (r"14[.,]55", "Shapley previo −14,55"),
    (r"expuestas cayeron menos", 'frase prohibida "las expuestas cayeron menos"'),
    (r"robusta en todas las especificaciones", 'frase prohibida "robusta en todas las especificaciones"'),
    (r"no significativo desde\s+\$?\s*2[.,]50\s*M", 'frase prohibida "no significativo desde $2,50M"'),
    (r"8[.,]80\s*/\s*2[.,]34\s*/\s*1[.,]25\s*/\s*[−-]7[.,]46", "escalera educativa descartada"),
    (r"1[.,]449[.,]169", "vara descartada $1.449.169"),
    (r"estad[ií]sticamente indistinguible de cero", 'frase prohibida "estadísticamente indistinguible de cero"'),
]

# Referencias meramente descriptivas (sin citar un valor numérico de la fila) que no deben
# exigirse como citas numéricas; igualmente se verifica que sus ids existan en cifras.csv.
RE_SOLO_CATALOGO = re.compile(r"^\s*(?:ids?\b|n\.s\.?\s*$)", re.I)


# Palabras cardinales en español para conteos enteros (unidad == "conteo").
PALABRAS_CONTEO: dict[int, tuple[str, ...]] = {
    0: ("cero", "ninguno", "ninguna"),
    1: ("uno", "una"),
    2: ("dos",),
    3: ("tres",),
    4: ("cuatro",),
    5: ("cinco",),
    6: ("seis",),
    7: ("siete",),
    8: ("ocho",),
    9: ("nueve",),
    10: ("diez",),
    11: ("once",),
    12: ("doce",),
}


def candidatos_valor(valor: float, unidad: str) -> set[str]:
    """Representaciones redondeadas aceptables de |valor| en notación española (coma decimal)."""
    av = abs(float(valor))
    cands: set[str] = set()
    for d in range(5):
        s = f"{av:.{d}f}"
        cands.add(s.replace(".", ","))
        partes = s.split(".")
        entero = f"{int(partes[0]):,}".replace(",", ".")
        cands.add(f"{entero},{partes[1]}" if len(partes) == 2 else entero)
    if unidad == "nivel" and av >= 1000:
        # Ej.: -1158.66 miles -> 1,16 M; 219836 pesos -> 220k o 219,8k
        for d in range(3):
            cands.add(f"{av / 1000:.{d}f}".replace(".", ","))
            cands.add(f"{av / 1000:.{d}f}".replace(".", ",") + "k")
    if unidad == "p" and av < 0.001:
        cands.add("0,001")
    if unidad == "coef":
        # Efectos logarítmicos reportados en %: exp(beta) - 1 (ej. P01: 0,0527 -> +5,4 %)
        pct = abs((math.exp(float(valor)) - 1.0) * 100.0)
        for d in range(3):
            cands.add(f"{pct:.{d}f}".replace(".", ","))
    return cands


def _normalizar(texto: str) -> str:
    return texto.replace("−", "-").replace("–", "-")


def _valor_en_texto(texto: str, valor: float, unidad: str) -> bool:
    t = _normalizar(texto)
    for c in candidatos_valor(valor, unidad):
        if re.search(rf"(?<!\d){re.escape(c)}(?!\d)", t):
            return True
    if unidad == "conteo" and float(valor).is_integer():
        palabras = PALABRAS_CONTEO.get(int(round(abs(float(valor)))), ())
        tl = t.lower()
        for pal in palabras:
            if re.search(rf"\b{pal}\b", tl):
                return True
    return False


def _extraer_ids_en_parentesis(inner: str, id_re: re.Pattern[str]) -> list[str]:
    return id_re.findall(inner)


def _es_contexto_historico_permitido(doc_name: str, seccion: str, linea: str) -> bool:
    """En AUDITORIA_INTERNA.md y METODOLOGIA.md, las menciones a errores/descartes previos son documentales."""
    if doc_name in DOCS_SIN_PROHIBIDAS:
        return False
    low = linea.lower()
    if doc_name == "AUDITORIA_INTERNA.md":
        if any(k in seccion.lower() for k in ("por qué hubo", "shapley", "eliminadas", "errores encontrados", "descartes")):
            return True
        if any(k in low for k in ("nunca ", "descartad", "eliminad", "corregid", "previo", "error e")):
            return True
    if doc_name == "METODOLOGIA.md":
        if any(k in low for k in ("versión previa", "error e1", "descartad")):
            return True
    return False


def verificar_documento(
    path: Path, cifras: pd.DataFrame, id_re: re.Pattern[str]
) -> tuple[list[str], int, int]:
    """Devuelve (errores, n_citas_verificadas, n_enlaces_verificados)."""
    errores: list[str] = []
    citas = 0
    enlaces = 0
    rel = path.relative_to(ROOT).as_posix()
    txt = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".html":
        txt = re.sub(r"data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=]+", "data:image/omitted", txt)
    lineas = txt.splitlines()
    ids_set = set(cifras.index)
    es_difusion = path.name in ("NOTA_DANE_2026.md", "brief_v2.html")
    es_anexo = path.name == "ANEXO_TECNICO.md"

    # 1. Comentarios HTML <!-- ID -->
    for lineno, linea in enumerate(lineas, 1):
        for m in re.finditer(r"<!--\s*([A-Z][A-Za-z0-9._-]{1,20})\s*-->", linea):
            tok = m.group(1)
            if tok.startswith("MATRIZ"):
                continue
            if tok not in ids_set:
                errores.append(f"{rel}:{lineno}: id desconocido en comentario <!-- {tok} -->")
                continue
            row = cifras.loc[tok]
            previo = linea[max(0, m.start() - 180):m.start()]
            citas += 1
            if not _valor_en_texto(previo, float(row.valor_replicado), str(row.unidad)):
                errores.append(
                    f"{rel}:{lineno}: valor de {tok} ({float(row.valor_replicado):.4f}) "
                    f"no coincide antes de <!-- {tok} -->"
                )
            if es_difusion and row.aprobada_brief not in ("si", "condicional"):
                errores.append(f"{rel}:{lineno}: {tok} tiene aprobada_brief='{row.aprobada_brief}' y no puede ir en {path.name}")
            if es_difusion and row.veredicto == "difiere":
                errores.append(f"{rel}:{lineno}: {tok} tiene veredicto='difiere'")

    # 2. Citas entre paréntesis que contienen ids de cifras.csv: p. ej. (I03), (−5,39, I06, a −5,15, I12)
    for lineno, linea in enumerate(lineas, 1):
        es_encabezado = linea.lstrip().startswith("#")
        for m in re.finditer(r"\(([^()]+)\)", linea):
            inner = m.group(1)
            encontrados = _extraer_ids_en_parentesis(inner, id_re)
            if not encontrados:
                continue
            # Si es un encabezado, una lista de catálogo `(ids ...)` o un paréntesis narrativo
            # con `T9/D51` (no cita de valor), solo confirmamos existencia (ya garantizada por id_re).
            if es_encabezado or RE_SOLO_CATALOGO.search(inner) or re.search(r"\bT\d+/", inner):
                continue
            # Comprobar si el paréntesis o la frase inmediata (hasta 120 chars antes) cita un número relevante
            # (ignora numeración de lista, años, códigos de variable/CINE, otros ids y conteos de meses/celdas).
            antes = linea[max(0, m.start() - 120):m.start()]
            limpio_antes = re.sub(r"^\s*\d+\.\s*", "", antes)
            limpio_antes = re.sub(id_re.pattern, "", limpio_antes)
            limpio_antes = re.sub(r"\b(?:20\d{2}|20\d{2}[–-]\d{2}|CINE\s*11|P\d{4}[A-Z0-9]*|FEX_C18|T\d+)\b", "", limpio_antes)
            limpio_antes = re.sub(r"\b\d+\s*(?:meses|medianas|celdas|años|dominios|ramas)\b", "", limpio_antes)
            limpio_inner = re.sub(id_re.pattern, "", inner)
            tiene_numero = bool(re.search(r"\d", limpio_antes) or re.search(r"\d", limpio_inner))
            # Si dentro del paréntesis hay solo ids separados por comas/guiones sin números ni antes ni dentro,
            # es una referencia cruzada (ej. `(I09)`, `(V01, V02)`, `(C_occ_pet, C_asal_pet; n.s.)`).
            if not tiene_numero:
                continue
            # Casos con rango explícito en prosa como `(I01–I04)` o `(D72–D74)` donde se cita el rango completo:
            if re.search(r"[A-Z]\d+[–-][A-Z]?\d+", inner) and not re.search(r"\d[.,]\d", limpio_inner):
                continue
            # Si `antes` tiene un valor junto al cierre (o dentro del paréntesis junto al id), verificar cada id.
            contexto_total = antes + " " + inner
            for cid in encontrados:
                row = cifras.loc[cid]
                # En paréntesis con varios ids acompañados de sus valores (ej. "de −5,39, I06, a −5,15, I12"),
                # verificamos contra el segmento inmediato previo al id dentro de `contexto_total`.
                pos = inner.find(cid)
                subctx = (antes + " " + inner[:pos]) if pos >= 0 else contexto_total
                citas += 1
                if not _valor_en_texto(subctx, float(row.valor_replicado), str(row.unidad)):
                    # Respaldo: verificar también en el resto del paréntesis (ej. `D72–D74: +0,028 pp`)
                    if not _valor_en_texto(contexto_total, float(row.valor_replicado), str(row.unidad)):
                        errores.append(
                            f"{rel}:{lineno}: valor de {cid} ({float(row.valor_replicado):.4f}) "
                            f"no coincide cerca de ({inner})"
                        )

    # 3. Tablas con columna `id` (principalmente AUDITORIA_INTERNA.md)
    for lineno, linea in enumerate(lineas, 1):
        s = linea.strip()
        if not s.startswith("|"):
            continue
        celdas = [c.strip() for c in s.strip("|").split("|")]
        if len(celdas) < 4:
            continue
        ids_col0 = id_re.findall(celdas[0])
        if not ids_col0:
            continue
        # Buscar en las columnas a partir de la 3.ª (valor replicado o valor)
        cuerpo = " | ".join(celdas[2:])
        for cid in ids_col0:
            row = cifras.loc[cid]
            citas += 1
            if not _valor_en_texto(cuerpo, float(row.valor_replicado), str(row.unidad)):
                errores.append(
                    f"{rel}:{lineno}: fila de tabla para {cid} no contiene su valor replicado "
                    f"({float(row.valor_replicado):.4f})"
                )

    # 4. Frases y cifras prohibidas
    seccion_actual = ""
    for lineno, linea in enumerate(lineas, 1):
        if linea.lstrip().startswith("#"):
            seccion_actual = linea.strip()
            continue
        for pat, desc in PROHIBIDAS:
            if re.search(pat, linea, re.I):
                if not _es_contexto_historico_permitido(path.name, seccion_actual, linea):
                    errores.append(f"{rel}:{lineno}: aparición no permitida de {desc}")

    # 5. Regla específica de T12 en ANEXO_TECNICO.md
    if es_anexo:
        m_t12 = re.search(r"###\s+T12\b.*?(?=\n###\s+T13\b|\Z)", txt, flags=re.S)
        if not m_t12 or "no concluyente" not in m_t12.group(0).lower():
            errores.append(f"{rel}: la ficha T12 debe presentarse explícitamente como 'no concluyente'")

    # 6. Enlaces internos Markdown
    for lineno, linea in enumerate(lineas, 1):
        for m in re.finditer(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", linea):
            destino = m.group(1)
            if destino.startswith(("http://", "https://", "mailto:", "#")):
                continue
            ruta_rel = destino.split("#", 1)[0]
            if not ruta_rel:
                continue
            enlaces += 1
            objetivo = (path.parent / ruta_rel).resolve()
            if not objetivo.exists():
                errores.append(f"{rel}:{lineno}: enlace interno roto -> {destino}")

    return errores, citas, enlaces


def main() -> None:
    if not config.CIFRAS.exists():
        sys.exit(f"ERROR: no existe {config.CIFRAS}. Ejecuta src/brief/cifras.py primero.")
    cifras = pd.read_csv(config.CIFRAS).set_index("id")
    # Ordenar ids por longitud descendente para evitar coincidencias parciales
    id_pat = "|".join(sorted((re.escape(str(i)) for i in cifras.index), key=len, reverse=True))
    id_re = re.compile(rf"(?<![A-Za-z0-9_.])({id_pat})(?![A-Za-z0-9_.])")

    errores_totales: list[str] = []
    citas_totales = 0
    enlaces_totales = 0
    for doc in DOCS:
        if not doc.exists():
            errores_totales.append(f"Falta el documento esperado: {doc.relative_to(ROOT).as_posix()}")
            continue
        errs, n_citas, n_enlaces = verificar_documento(doc, cifras, id_re)
        errores_totales.extend(errs)
        citas_totales += n_citas
        enlaces_totales += n_enlaces

    if errores_totales:
        print(f"VERIFICACIÓN DOCUMENTAL FALLIDA ({len(errores_totales)} problemas):")
        for e in errores_totales:
            print(f"  - {e}")
        sys.exit(1)

    print(
        f"Verificación documental OK: {len(DOCS)} documentos, {citas_totales} citas contra "
        f"resultados/cifras.csv y {enlaces_totales} enlaces internos sin discrepancias."
    )


if __name__ == "__main__":
    main()
