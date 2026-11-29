"""T15 — Verificación documental con los archivos públicos y docs/fuentes/: ¿cambió el instrumento en 2026-01? (descarta H2).

Verifica en cuatro pasos, combinando los ZIP mensuales publicados por el DANE (data/raw/GEIH) y los documentos
oficiales archivados en docs/fuentes/:
1. Encabezados de los CSV de los 8 módulos, mes a mes (2025-01 … 2026-09): variables que aparecen o
   desaparecen, en especial entre 2025-12 y 2026-01.
2. Etiquetas de variable y de valores de los archivos Stata (.DTA) del módulo "Características generales,
   seguridad social en salud y educación" y del de "Datos del hogar y la vivienda", 2025-12 vs. 2026-01.
3. Códigos observados de P3042, P3043 y P3042S1 por año (2022–2026) en la caché.
4. Cotejo documental directo en docs/fuentes/: CONTROL DE CAMBIOS FORMULARIO GEIH 2022-2026.xlsx,
   Diccionario de datos - GEIH 2025.xlsx y 2026.xlsx, FORMULARIO_GEIH.pdf (2024), DSO-GEIH-IDR-001_v9_2026.pdf
   (2026), ManualRecoleccion-GEIH-2025.pdf (v55) y CNT-GEIH_MOT-001_v56_2026.pdf (v56). Valida programáticamente
   las hojas/filas de los tres Excel y los conteos en los CSV 2025-12 y 2026-01, y registra citas exactas de
   archivo + hoja/fila o página para variables clave, ocupación, diseño muestral y variables nuevas/retiradas.

Predicciones:
  H2 (cambio de registro): cambian las preguntas, las instrucciones, los códigos o las variables de educación,
      vivienda, salud, informante u ocupación entre 2025 y 2026.
  H1, H3: el instrumento de recolección y las definiciones de esas variables no cambian entre 2025 y 2026.

Salidas: t15_encabezados.csv, t15_etiquetas_dta.csv, t15_codigos_observados.csv, t15_fuentes_documentales.csv.
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path

import openpyxl
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from src.comun.cargar_microdatos import cargar, meses, norm  # noqa: E402
from src.discontinuidad_2026.base import guardar  # noqa: E402

FUENTES = config.ROOT / "docs" / "fuentes"
ARCHIVOS_FUENTE = {
    "cc": "CONTROL DE CAMBIOS FORMULARIO GEIH 2022-2026.xlsx",
    "d25": "Diccionario de datos - GEIH 2025.xlsx",
    "d26": "Diccionario de datos - GEIH 2026.xlsx",
    "f24": "FORMULARIO_GEIH.pdf",
    "f26": "DSO-GEIH-IDR-001_v9_2026.pdf",
    "m25": "ManualRecoleccion-GEIH-2025.pdf",
    "m26": "CNT-GEIH_MOT-001_v56_2026.pdf",
}

VARS_ETIQ = ["P3042", "P3042S1", "P3043", "P6016", "P6100", "P4030S1A1", "P4005", "P4000", "P5090", "P5222S4", "P5222S6"]
MODULOS_DTA = ("caracteristicas generales", "datos del hogar")


def abrir(ym: str) -> zipfile.ZipFile:
    z = zipfile.ZipFile(config.RAW / ym[:4] / f"GEIH_{ym}.zip")
    if not any(i.filename.lower().endswith(".csv") for i in z.infolist()):
        interno = [i for i in z.infolist() if re.search(r"csv[^/]*.zip$", norm(i.filename))]
        z = zipfile.ZipFile(io.BytesIO(z.read(interno[0])))
    return z


def modulo(nombre: str) -> str:
    base = norm(nombre.rsplit("/", 1)[-1]).rsplit(".", 1)[0]
    return re.sub(r"\s+", " ", re.sub(r"^capitulos de ", "", base)).strip()


def encabezados(ym: str) -> dict[str, list[str]]:
    z = abrir(ym)
    out = {}
    for i in z.infolist():
        if i.filename.lower().endswith(".csv"):
            with z.open(i) as f:
                linea = f.readline().decode("latin-1").strip()
            sep = ";" if linea.count(";") > linea.count(",") else ","
            out[modulo(i.filename)] = [c.strip().upper().strip('"') for c in linea.split(sep)]
    return out


def etiquetas(ym: str) -> list[dict]:
    zf = zipfile.ZipFile(config.RAW / ym[:4] / f"GEIH_{ym}.zip")
    filas = []
    for i in zf.infolist():
        if not i.filename.lower().endswith(".dta") or not modulo(i.filename).startswith(MODULOS_DTA):
            continue
        with pd.io.stata.StataReader(io.BytesIO(zf.read(i))) as r:
            vl = r.variable_labels()
            vals = r.value_labels()
            lbl = dict(zip(r._varlist, r._lbllist))  # nombre de la etiqueta de valores de cada variable
        mapa = {k.upper(): k for k in vl}
        for v in VARS_ETIQ:
            if v in mapa:
                k = mapa[v]
                vv = vals.get(lbl.get(k, ""), {})
                filas.append({"ym": ym, "modulo": modulo(i.filename), "variable": v, "etiqueta_variable": vl[k],
                              "etiquetas_valores": "; ".join(f"{int(a)}={b}" for a, b in sorted(vv.items()))})
    return filas


def main() -> None:
    # 1. encabezados mes a mes
    filas, previo = [], None
    for ym in meses("2025-01", config.HASTA):
        h = encabezados(ym)
        cols = {(m, c) for m, cs in h.items() for c in cs}
        if previo is not None:
            nuevas = sorted(cols - previo)
            quitadas = sorted(previo - cols)
            filas.append({"ym": ym, "n_modulos": len(h), "n_variables": len(cols),
                          "variables_nuevas": "; ".join(f"{m}:{c}" for m, c in nuevas),
                          "variables_quitadas": "; ".join(f"{m}:{c}" for m, c in quitadas),
                          "educacion_presente": all(any(c == v for _, c in cols) for v in ("P3042", "P3042S1", "P3043"))})
        previo = cols
    H = pd.DataFrame(filas)
    guardar(H, "t15_encabezados.csv")
    print(H[["ym", "n_modulos", "n_variables", "educacion_presente"]].to_string(index=False))
    for _, r in H.iterrows():
        if r.variables_nuevas or r.variables_quitadas:
            print(f"{r.ym}: +[{r.variables_nuevas[:300]}] −[{r.variables_quitadas[:300]}]")

    # 2. etiquetas de los .DTA, dic. 2025 vs. ene. 2026
    E = pd.DataFrame(etiquetas("2025-12") + etiquetas("2026-01"))
    w = E.pivot_table(index="variable", columns="ym", values=["etiqueta_variable", "etiquetas_valores"], aggfunc="first")
    comp = pd.DataFrame({"variable": w.index,
                         "etiqueta_2025_12": w[("etiqueta_variable", "2025-12")].values,
                         "etiqueta_2026_01": w[("etiqueta_variable", "2026-01")].values,
                         "valores_2025_12": w[("etiquetas_valores", "2025-12")].values,
                         "valores_2026_01": w[("etiquetas_valores", "2026-01")].values})
    comp["etiqueta_es_el_nombre"] = (comp.etiqueta_2025_12 == comp.variable) & (comp.etiqueta_2026_01 == comp.variable)
    comp["hay_etiquetas_de_valores"] = comp.valores_2025_12.notna() | comp.valores_2026_01.notna()
    comp["misma_etiqueta"] = comp.etiqueta_2025_12 == comp.etiqueta_2026_01
    comp["mismos_valores"] = comp.valores_2025_12.fillna("") == comp.valores_2026_01.fillna("")
    guardar(comp, "t15_etiquetas_dta.csv")
    with pd.option_context("display.width", 250, "display.max_colwidth", 70):
        print(comp[["variable", "etiqueta_2026_01", "etiqueta_es_el_nombre", "hay_etiquetas_de_valores"]].to_string(index=False))

    # 3. códigos observados por año
    d = cargar(config.DESDE, config.HASTA, ["ANIO", "P3042", "P3043", "P3042S1"])
    obs = []
    for v in ("P3042", "P3043", "P3042S1"):
        for a, x in d.groupby("ANIO"):
            cs = sorted(int(c) for c in x[v].dropna().unique())
            obs.append({"variable": v, "anio": a, "codigos": ",".join(map(str, cs)),
                        "codigos_principales": ",".join(str(c) for c in cs if c <= 20 or c == 99),
                        "n_codigos_raros_21_98": int(x[v].between(21, 98).sum())})
    O = pd.DataFrame(obs)
    O["igual_a_2025"] = O.apply(lambda r: r.codigos_principales == O[(O.variable == r.variable) & (O.anio == 2025)]
                                .codigos_principales.iloc[0], axis=1)
    guardar(O, "t15_codigos_observados.csv")
    print(O.to_string(index=False))

    # 4. Verificación documental en docs/fuentes/
    F = verificar_fuentes_documentales()
    guardar(F, "t15_fuentes_documentales.csv")
    print("\n=== Verificación documental (docs/fuentes/) ===")
    with pd.option_context("display.width", 220, "display.max_colwidth", 65):
        print(F[["bloque", "tema_o_variable", "cambio_2025_2026", "verificado", "afecta_edu_viv_ocup"]].to_string(index=False))


def _cargar_dicc_excel(path: Path) -> dict[str, list[tuple[int, str, str, str]]]:
    """Lee la hoja 'Plantilla Diccionario de Datos' asignando filas de continuación a su variable."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["Plantilla Diccionario de Datos"]
    out: dict[str, list[tuple[int, str, str, str]]] = {}
    cur_var = ""
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        if i <= 5:
            continue
        if row[4] is not None and str(row[4]).strip():
            cur_var = str(row[4]).strip().upper()
        if not cur_var or not any(row[j] is not None for j in (4, 5, 11, 12)):
            continue
        desc = re.sub(r"\s+", " ", str(row[5] or "")).strip()
        dom = re.sub(r"\s+", " ", str(row[11] or "")).strip()
        etiq = re.sub(r"\s+", " ", str(row[12] or "")).strip() if len(row) > 12 else ""
        out.setdefault(cur_var, []).append((i, desc, dom, etiq))
    wb.close()
    return out


def _leer_control_cambios(path: Path) -> list[dict]:
    """Lee la hoja 'Cambios Formulario' resolviendo celdas combinadas."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["Cambios Formulario"]
    merged = {}
    for rng in ws.merged_cells.ranges:
        v = ws.cell(rng.min_row, rng.min_col).value
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                merged[(r, c)] = v

    def val(r: int, c: int):
        v = ws.cell(r, c).value
        return merged.get((r, c), v) if v is None else v

    tipos = {4: "IC", 5: "EC", 6: "IP", 7: "EP", 8: "IA", 9: "EA", 10: "O"}
    filas = []
    for r in range(9, ws.max_row + 1):
        anio = val(r, 1)
        if not isinstance(anio, (int, float)):
            continue
        ts = ",".join(t for c, t in tipos.items() if str(val(r, c) or "").strip().upper() == "X")
        filas.append({
            "fila": r,
            "anio": int(anio),
            "etapa": re.sub(r"\s+", " ", str(val(r, 3) or "")).strip(),
            "tipo": ts,
            "capitulo": re.sub(r"\s+", " ", str(val(r, 11) or "")).strip(),
            "pregunta": re.sub(r"\s+", " ", str(val(r, 12) or "")).strip(),
            "modificacion": re.sub(r"\s+", " ", str(val(r, 13) or "")).strip(),
        })
    wb.close()
    return filas


def _conteos_csv(ym: str, mod_prefijo: str, variables: list[str]) -> dict[str, int | None]:
    """Cuenta valores no nulos de `variables` en un módulo CSV dentro del ZIP de `ym`."""
    z = abrir(ym)
    for i in z.infolist():
        if i.filename.lower().endswith(".csv") and modulo(i.filename).startswith(mod_prefijo):
            raw = z.read(i).decode("latin-1")
            primera = raw.splitlines()[0]
            sep = ";" if primera.count(";") > primera.count(",") else ","
            df = pd.read_csv(io.StringIO(raw), sep=sep, low_memory=False)
            cols_up = {c.strip().upper(): c for c in df.columns}
            return {v: (int(df[cols_up[v]].notna().sum()) if v in cols_up else None) for v in variables}
    raise FileNotFoundError(f"Módulo {mod_prefijo!r} no encontrado en {ym}")


def _rango_filas(recs: list[tuple[int, str, str, str]]) -> str:
    return f"F{recs[0][0]}" if recs[0][0] == recs[-1][0] else f"F{recs[0][0]}–F{recs[-1][0]}"


def verificar_fuentes_documentales() -> pd.DataFrame:
    """Valida contra docs/fuentes/ y los CSV 2025-12/2026-01 y construye la tabla de fuentes citadas."""
    faltan = [f for f in ARCHIVOS_FUENTE.values() if not (FUENTES / f).exists()]
    if faltan:
        raise FileNotFoundError(f"Faltan documentos en docs/fuentes/: {faltan}")

    cc = _leer_control_cambios(FUENTES / ARCHIVOS_FUENTE["cc"])
    d25 = _cargar_dicc_excel(FUENTES / ARCHIVOS_FUENTE["d25"])
    d26 = _cargar_dicc_excel(FUENTES / ARCHIVOS_FUENTE["d26"])

    # Comprobaciones programáticas contra los Excel de docs/fuentes/
    cc_2026 = [r for r in cc if r["anio"] == 2026]
    caps_2026 = {r["capitulo"].upper() for r in cc_2026}
    assert not any(k in caps_2026 for k in ("EDUCACIÓN", "SEGURIDAD SOCIAL EN SALUD", "DATOS DE LA VIVIENDA", "CARACTERÍSTICAS GENERALES")), (
        f"Se detectaron cambios inesperados en 2026 en Control de Cambios: {caps_2026}"
    )
    assert len(cc_2026) == 12, f"Se esperaban 12 filas de 2026 en Control de Cambios, halladas {len(cc_2026)}"

    # Identidad exacta en Diccionarios 2025 vs 2026 para variables sin cambios
    for v in ("P3042", "P3042S1", "P3043", "P6016", "P6100", "P4030S1A1", "P5090", "OFICIO_C8"):
        c25 = [(x[1], x[2], x[3]) for x in d25[v]]
        c26 = [(x[1], x[2], x[3]) for x in d26[v]]
        assert c25 == c26, f"Diccionario 2025 != 2026 para {v}"

    # P4005: mismas 5 categorías (1,2,3,5,6); en Dicc 2026 F10-F12 conserva rezago 'P4000', pero CSV 2026-01 usa P4005
    cats_p4005_25 = [(x[2], x[3]) for x in d25["P4005"]]
    cats_p4005_26 = [(x[2], x[3]) for x in d26["P4005"] + d26.get("P4000", [])]
    assert cats_p4005_25 == cats_p4005_26, f"Categorías P4005 difieren: {cats_p4005_25} vs {cats_p4005_26}"

    # Verificar mapeo oficial de P5222S4, P5222S6, P5222S7 en ambos diccionarios
    assert "vivienda" in d25["P5222S4"][0][3].lower() and "vivienda" in d26["P5222S4"][0][3].lower()
    assert "libre inversión" in d25["P5222S6"][0][3].lower() and "libre inversión" in d26["P5222S6"][0][3].lower()
    assert "tarjeta de crédito" in d25["P5222S7"][0][3].lower() and "tarjeta de crédito" in d26["P5222S7"][0][3].lower()

    # Verificar que las 7 nuevas existen en Dicc 2026 y no en Dicc 2025, y que P7440 no está en ninguno (solo S1/S2)
    for v in ("P1879S1", "P3363S1", "P3560", "P3561", "P3562", "P3563", "P750S4"):
        assert v not in d25 and v in d26, f"Esperaba {v} ausente en Dicc 2025 y presente en Dicc 2026"
    assert "P7440" not in d25 and "P7440" not in d26
    assert "P7440S1" in d25 and "P7440S2" in d25 and "P7440S1" in d26 and "P7440S2" in d26

    # Verificar conteos en CSV reales 2025-12 y 2026-01
    n_occ26 = _conteos_csv("2026-01", "ocupados", ["P1879S1", "P3363S1", "P3560", "P3561", "P3562", "P3563"])
    n_oi26 = _conteos_csv("2026-01", "otros ingresos", ["P750S4"])
    n_viv26 = _conteos_csv("2026-01", "datos del hogar", ["P4005", "P4000"])
    n_no25 = _conteos_csv("2025-12", "no ocupados", ["P7440", "P7440S1", "P7440S2"])
    n_no26 = _conteos_csv("2026-01", "no ocupados", ["P7440", "P7440S1", "P7440S2"])
    assert n_viv26["P4005"] and n_viv26["P4000"] is None
    assert n_no25["P7440"] == 0 and n_no26["P7440"] is None
    assert (n_no26["P7440S1"] or 0) > 0 and (n_no26["P7440S2"] or 0) > 0

    CC = ARCHIVOS_FUENTE["cc"] + " (hoja Cambios Formulario)"
    D25 = ARCHIVOS_FUENTE["d25"] + " (hoja Plantilla Diccionario de Datos)"
    D26 = ARCHIVOS_FUENTE["d26"] + " (hoja Plantilla Diccionario de Datos)"
    F24, F26 = ARCHIVOS_FUENTE["f24"], ARCHIVOS_FUENTE["f26"]
    M25, M26 = ARCHIVOS_FUENTE["m25"], ARCHIVOS_FUENTE["m26"]

    filas = [
        # --- Bloque 1: Variables clave (2025 vs 2026) ---
        {
            "bloque": "variables_clave", "tema_o_variable": "P3042",
            "cambio_2025_2026": "no", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Mismo enunciado y 14 códigos (1–13, 99) en diccionarios 2025/2026, formularios 2024/2026 y manuales v55/v56; 0 cambios en Cap. Educación en 2025–2026 (último ajuste en 2022-I).",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025 (F183–F207) y 2026 (F208–F219); último cambio 2022-I F028, F033–F034",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['P3042'])} (14 códigos: 1–13, 99)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P3042'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} (etapas 2401–2412) p. 16 vs. {F26} (v09, 2601–2612) p. 16 (Cap. G, preg. 4; no hay PDF separado del formulario 2025)",
            "cita_manuales": f"{M25} (v55) pp. imp. 51–57 (PDF pp. 52–58) vs. {M26} (v56) pp. 51–57 (texto normativo idéntico)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P3042S1",
            "cambio_2025_2026": "no", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Grado o semestre aprobado en preg. 4: idéntico en diccionarios 2025/2026 (131 filas), formularios 2024/2026 y manuales v55/v56.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025–2026 (F183–F219)",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['P3042S1'])} (131 filas)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P3042S1'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} p. 16 vs. {F26} p. 16 (Cap. G, preg. 4)",
            "cita_manuales": f"{M25} pp. imp. 51–57 (PDF pp. 52–58) vs. {M26} pp. 51–57",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P3043",
            "cambio_2025_2026": "no", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Título o diploma de mayor nivel: mismo enunciado y 11 códigos (1–10, 99) en diccionarios 2025/2026, formularios 2024/2026 y manuales v55/v56.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025–2026 (F183–F219); último cambio 2022-I F035–F036",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['P3043'])} (11 códigos: 1–10, 99)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P3043'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} p. 18 vs. {F26} p. 18 (Cap. G, preg. 5)",
            "cita_manuales": f"{M25} p. imp. 58 (PDF p. 59) vs. {M26} p. 58 (idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P6016",
            "cambio_2025_2026": "no", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Número de orden de la persona que proporciona la información y regla de informante idóneo sin cambios entre 2025 y 2026.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025–2026 (F183–F219)",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['P6016'])}",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P6016'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} p. 2 vs. {F26} p. 2 (Cap. E, encabezado preg. 1)",
            "cita_manuales": f"{M25} pp. imp. 16 y 36 (PDF pp. 17 y 37) vs. {M26} pp. 16 y 36 (idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P6100",
            "cambio_2025_2026": "no", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Régimen de seguridad social en salud (1 Contributivo, 2 Especial, 3 Subsidiado, 9 NS/NI) sin cambios en 2025–2026. En 2025 (F195) solo se retiró 'Pedir Carné de afiliación a EPS' en preg. 1; en v56 Cap. F solo actualizó montos de ejemplo del SMMLV.",
            "cita_control_cambios": f"{CC}: 0 entradas para preg. 2 (P6100) en 2025–2026 (en preg. 1 solo F195 en 2025)",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['P6100'])} (códigos 1, 2, 3, 9)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P6100'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} p. 12 vs. {F26} p. 12 (Cap. F, preg. 2)",
            "cita_manuales": f"{M25} p. imp. 44 (PDF p. 45) vs. {M26} p. 44 (idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P4030S1A1",
            "cambio_2025_2026": "no", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Estrato para tarifa de energía eléctrica (1–6, 0 conexión pirata, 9 no es posible establecer/planta) sin cambios entre 2025 y 2026.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025–2026 (F183–F219)",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['P4030S1A1'])}",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P4030S1A1'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} p. 2 vs. {F26} p. 2 (Cap. B, preg. 4a)",
            "cita_manuales": f"{M25} p. imp. 26 (PDF p. 27) vs. {M26} p. 26 (idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P4005/P4000",
            "cambio_2025_2026": "no (cambio en 2025-01)", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Tipo de vivienda: en 2025-01 (F184) se unificaron opciones 3 y 4 en 3=Cuarto(s) y la columna pasó de P4000 a P4005 (sin tocar 1=Casa ni 2=Apartamento). Entre 2025 y 2026 no hay cambio; en Dicc 2026 F10–F12 hay errata de relleno 'P4000', pero el CSV 2026-01 usa P4005 (n=" + str(n_viv26["P4005"]) + ").",
            "cita_control_cambios": f"{CC}: cambio en 2025 F184 (etapas 2501–2512, Cap. Datos de la Vivienda preg. 1); 0 entradas en 2026 (F208–F219)",
            "cita_diccionario_2025": f"{D25}: F9–F13 (P4005: 1 Casa, 2 Apartamento, 3 Cuarto(s), 5 Vivienda indígena, 6 Otra)",
            "cita_diccionario_2026": f"{D26}: F9–F13 (mismas 5 categorías; errata tipográfica 'P4000' en F10–F12; en CSV 2026-01 solo existe P4005)",
            "cita_formularios": f"{F24} p. 2 (6 opciones, 3 y 4 separadas) vs. {F26} p. 2 (5 opciones tras unificación 2025, 2=Apartamento intacto)",
            "cita_manuales": f"{M25} p. imp. 23 (PDF p. 24) vs. {M26} p. 23 (idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P5090",
            "cambio_2025_2026": "no", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Tenencia de la vivienda (7 categorías: 1 Propia totalmente pagada, 2 Propia la están pagando, …, 7 Otra) sin cambios entre 2025 y 2026.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025–2026 (F183–F219); último cambio 2022-I F011",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['P5090'])} (7 códigos: 1–7)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P5090'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} p. 3 vs. {F26} p. 3 (Cap. C, preg. 9)",
            "cita_manuales": f"{M25} p. imp. 31 (PDF p. 32) vs. {M26} p. 31 (idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_clave", "tema_o_variable": "P5222S*",
            "cambio_2025_2026": "no (solo leyenda)", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Productos financieros (preg. 13): en 2025 ingresó h. Plataforma móvil (P5222S11, F188) y se ajustó c. CDT (F187); en 2026 solo se retiró una leyenda redundante de cobertura (F209), manteniendo aplicación nacional. Nota de auditoría: según ambos diccionarios, P5222S4=Préstamo vivienda, P5222S6=Préstamo libre inversión y P5222S7=Tarjeta de crédito.",
            "cita_control_cambios": f"{CC}: 2025 F187–F188 (CDT y Plataforma móvil); 2026 F209 (retira leyenda 'PARA APLICAR EN LAS CABECERAS DE LAS 24 CIUDADES...', cobertura nacional desde 2022-I F014)",
            "cita_diccionario_2025": f"{D25}: F93–F104 (P5222S1–P5222S11; F96 vivienda, F98 libre inversión, F99 tarjeta de crédito; errata descriptiva en F100 P5222S11)",
            "cita_diccionario_2026": f"{D26}: F94–F105 (mismas opciones y códigos; F97 vivienda, F99 libre inversión, F100 tarjeta de crédito; corrige descripción en F105 P5222S11)",
            "cita_formularios": f"{F24} p. 4 vs. {F26} p. 4 (Cap. C, preg. 13; 2026 incluye h. Plataforma móvil añadida en 2025 y rótulo 'para todos los hogares de la vivienda')",
            "cita_manuales": f"{M25} pp. imp. 34–35 (PDF pp. 35–36) vs. {M26} pp. 34–35 (solo retira la leyenda redundante en p. 34)",
            "afecta_edu_viv_ocup": "no",
        },
        # --- Bloque 2: Ocupación y diseño muestral ---
        {
            "bloque": "ocupacion_y_muestra", "tema_o_variable": "OFICIO_C8",
            "cambio_2025_2026": "no en formulario/diccionario; ejemplos nuevos en manual", "sin_cambio_sustantivo_25_26": True, "verificado": "parcial (codificacion CIUO en oficina no verificada)",
            "resumen_evidencia": "Sin cambios en preg. 1A del formulario ni en OFICIO_C8 (CIUO-08 A.C.) en diccionarios; en Manual v56 se añadieron 4 ejemplos pedagógicos de diligenciamiento (p. 78) y 2 filas agrícolas ('Volear machete', 'Labores culturales', p. 80) manteniendo intacta la norma de preg. 1A. El proceso de codificación en oficina a CIUO-08 no figura en docs/fuentes/ (no verificado).",
            "cita_control_cambios": f"{CC}: 0 entradas para preg. 1A (ocupación/oficio) en 2025–2026 (F183–F219)",
            "cita_diccionario_2025": f"{D25}: {_rango_filas(d25['OFICIO_C8'])} ('Oficio' / 'Oficios CIUO - 08 - A.C.')",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['OFICIO_C8'])} (idéntica a 2025)",
            "cita_formularios": f"{F24} p. 28 vs. {F26} p. 28 (Cap. I, preg. 1A '¿Qué hace… en este trabajo?', idéntica)",
            "cita_manuales": f"{M25} pp. imp. 77–78 (PDF pp. 78–79) vs. {M26} pp. 78–80 (norma idéntica; v56 añade recuadro con 4 ejemplos en p. 78 y 2 filas agrícolas en p. 80; 'CIUO' no aparece en ninguno)",
            "afecta_edu_viv_ocup": "no verificado (codificacion en oficina)",
        },
        {
            "bloque": "ocupacion_y_muestra", "tema_o_variable": "Diseno muestral, marco, rotacion y segmentos",
            "cambio_2025_2026": "no documentado en fuentes", "sin_cambio_sustantivo_25_26": True, "verificado": "no verificado (fuera de alcance de docs/fuentes/)",
            "resumen_evidencia": "Los manuales v55 (2025) y v56 (2026) reproducen el mismo texto sobre marco CNPV 2018, muestra anual (~373.000 hogares) y muestreo probabilístico, multietápico, estratificado y de conglomerados (segmentos de ~10 viviendas). No documentan rotación de segmentos ni actualizaciones operativas de 2026 (DSO-GEIH-MET-001.pdf no está en docs/fuentes/): queda no verificado.",
            "cita_control_cambios": f"{CC}: sin información muestral; hoja Instructivo F45 remite a DSO-GEIH-MET-001.pdf (ausente en docs/fuentes/)",
            "cita_diccionario_2025": f"{D25}: sin metadatos de diseño muestral ni rotación",
            "cita_diccionario_2026": f"{D26}: sin metadatos de diseño muestral ni rotación",
            "cita_formularios": f"{F24} p. 1 vs. {F26} p. 1 (Cap. A.I Identificación conserva mismos campos de Segmento y Estrato de diseño)",
            "cita_manuales": f"{M25} pp. imp. 4–6 y 12–13 (PDF pp. 5–7 y 13–14) vs. {M26} pp. 4–6 y 12–13 (similitud 100 % en pp. 12–13; 0 menciones a 'diseño muestral', 'muestra maestra' o rotación muestral)",
            "afecta_edu_viv_ocup": "no verificado",
        },
        # --- Bloque 3: 7 variables nuevas + 1 retirada en CSV 2026-01 (+ nota de preguntas prueba) ---
        {
            "bloque": "variables_2026_01", "tema_o_variable": "P1879S1 (nueva en CSV, ocupados)",
            "cambio_2025_2026": "publicacion de campo ya existente", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": f"Texto abierto '¿Cuál?' para opción 11 (Otro) de P1879 (razón principal para trabajar independiente, Cap. I preg. 50A). Ya existía en el formulario 2024; 2026-01 publica la columna (n={n_occ26['P1879S1']} no nulos). Posterior a vivienda, educación y preg. 1A, sin saltos hacia atrás.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025–2026 (F183–F219)",
            "cita_diccionario_2025": f"{D25}: ausente (solo P1879 en F920–F930)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P1879S1'])} ('¿Cuál?', tras P1879 F930–F940)",
            "cita_formularios": f"{F24} p. 54 vs. {F26} p. 56 (Cap. I Independientes, preg. 50A opción k. 'Otro ¿Cuál?_____________')",
            "cita_manuales": f"{M25} p. imp. 112 (PDF p. 113) vs. {M26} p. 120 (preg. 50A idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_2026_01", "tema_o_variable": "P3363S1 (nueva en CSV, ocupados)",
            "cambio_2025_2026": "publicacion de campo ya existente", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": f"Texto abierto '¿Cuál? (Otro medio)' para opción 6 de P3363 (medio principal por el que consiguió empleo actual, Cap. I Asalariados preg. 16). Ya existía en el formulario 2024; 2026-01 publica la columna (n={n_occ26['P3363S1']} no nulos). Posterior a vivienda, educación y preg. 1A, sin saltos hacia atrás.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2025–2026 (F183–F219)",
            "cita_diccionario_2025": f"{D25}: ausente (solo P3363 en F729–F735)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P3363S1'])} ('¿Cuál? (Otro medio)', tras P3363 F727–F733)",
            "cita_formularios": f"{F24} p. 34 vs. {F26} p. 34 (Cap. I Asalariados, preg. 16 opción f. 'Otro medio, ¿cuál?')",
            "cita_manuales": f"{M25} p. imp. 92 (PDF p. 93) vs. {M26} p. 97 (preg. 16 idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_2026_01", "tema_o_variable": "P3560 y P3561 (nuevas en CSV, ocupados)",
            "cambio_2025_2026": "publicacion de pregunta creada en 2023", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": f"Preg. 46B (Independientes sin negocio/finca): si la empresa/negocio tiene RUT (P3560) o Personería Jurídica (P3561), códigos 1/2/9 (n={n_occ26['P3560']} no nulos en 2026-01). Ingresó al formulario en 2023 (F175), se documenta en Manual v56 y se publica desde 2026-01. Flujo sigue a preg. 48; no retrocede a vivienda, educación ni preg. 1A.",
            "cita_control_cambios": f"{CC}: ingresó en 2023 F175 (etapas 2301–2312, IP, Cap. Ocupados Independientes preg. 46B); 0 cambios en 2025–2026",
            "cita_diccionario_2025": f"{D25}: ausentes",
            "cita_diccionario_2026": f"{D26}: P3560 {_rango_filas(d26['P3560'])} (RUT) y P3561 {_rango_filas(d26['P3561'])} (Personería Jurídica); códigos 1, 2, 9",
            "cita_formularios": f"{F24} p. 52 (preg. 46 B) vs. {F26} p. 54 (preg. 46B, idéntica)",
            "cita_manuales": f"{M25} p. imp. 110 (omitida en v55) vs. {M26} p. 117 (documenta preg. 46B: 'Cualquiera que sea la respuesta continúe con pregunta 48')",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_2026_01", "tema_o_variable": "P3562 y P3563 (nuevas en CSV, ocupados)",
            "cambio_2025_2026": "publicacion de pregunta creada en 2023", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": f"Preg. 47E (Independientes con negocio/finca): si el negocio/actividad tiene a. RUT (P3562) o b. Personería Jurídica (P3563), códigos 1/2/9 (n={n_occ26['P3562']} no nulos en 2026-01). Ingresó al formulario en 2023 (F176), se documenta en Manual v56 y se publica desde 2026-01. Flujo 'Pase a 48'; sin efecto en educación, vivienda ni preg. 1A.",
            "cita_control_cambios": f"{CC}: ingresó en 2023 F176 (etapas 2301–2312, IP, Cap. Ocupados Independientes preg. 47E); 0 cambios en 2025–2026",
            "cita_diccionario_2025": f"{D25}: ausentes",
            "cita_diccionario_2026": f"{D26}: P3562 {_rango_filas(d26['P3562'])} (RUT) y P3563 {_rango_filas(d26['P3563'])} (Personería Jurídica); códigos 1, 2, 9",
            "cita_formularios": f"{F24} p. 52 (preg. 47 E) vs. {F26} p. 54 (preg. 47E, idéntica)",
            "cita_manuales": f"{M25} p. imp. 111 (omitida en v55) vs. {M26} p. 118 (documenta preg. 47E: 'Cualquiera que sea la respuesta continúe')",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_2026_01", "tema_o_variable": "P750S4 (nueva en CSV, otros ingresos)",
            "cambio_2025_2026": "publicacion de opcion ya existente", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": f"Opción 'No sabe, no informa' (código 1) en Cap. L preg. 4 c1 ('Las ayudas en dinero fueron de:'). Ya existía en formulario 2024 (código 9) y pasa a código 1 y columna publicada en 2026-01 (n={n_oi26['P750S4']} no nulos). Ubicada en Cap. L, posterior a vivienda, educación y ocupación, sin saltos hacia atrás.",
            "cita_control_cambios": f"{CC}: 0 entradas en 2026 (en 2025 F197 solo renombró Renta ciudadana/Renta joven en 4c1)",
            "cita_diccionario_2025": f"{D25}: ausente (solo P750S1–P750S3 en F1564–F1578)",
            "cita_diccionario_2026": f"{D26}: {_rango_filas(d26['P750S4'])} ('No sabe, no informa', código 1, tras P750S3 F1594–F1595)",
            "cita_formularios": f"{F24} p. 96 ('No sabe, no informa 9') vs. {F26} p. 98 ('No sabe, no informa 1')",
            "cita_manuales": f"{M25} p. imp. 138 (PDF p. 139) vs. {M26} pp. 147–148 (subpregunta 4 c1 sin cambio de flujo)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "variables_2026_01", "tema_o_variable": "P7440 (retirada de CSV, no ocupados)",
            "cambio_2025_2026": "retiro de columna vacia (S1/S2 siguen)", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": f"Pregunta 9 de Cap. J No ocupados ('¿Cuánto tiempo hace que … trabajó por última vez?'): solo se diligencian Meses (P7440S1) y Semanas (P7440S2). La columna raíz P7440 no existía en Dicc 2025 ni 2026 y tenía 0 no nulos en 2025-12; P7440S1 y P7440S2 siguen intactas en 2026-01 (n={n_no26['P7440S1']}). Sin efecto en educación, vivienda u ocupación.",
            "cita_control_cambios": f"{CC}: ingresó en 2022-I F101; 0 entradas en 2025–2026 (F183–F219)",
            "cita_diccionario_2025": f"{D25}: P7440 ausente; P7440S1 (F1222 Meses) y P7440S2 (F1223 Semanas)",
            "cita_diccionario_2026": f"{D26}: P7440 ausente; P7440S1 (F1233 Meses) y P7440S2 (F1234 Semanas)",
            "cita_formularios": f"{F24} p. 78 vs. {F26} p. 80 (Cap. J, preg. 9 'Meses / Semanas', idéntica)",
            "cita_manuales": f"{M25} p. imp. 130 (PDF p. 131) vs. {M26} p. 139 (preg. 9 idéntica)",
            "afecta_edu_viv_ocup": "no",
        },
        {
            "bloque": "cambios_2026_no_publicados", "tema_o_variable": "Preguntas prueba 2026 (8A, 12A, 30A–30F) y Micronegocios (7–8)",
            "cambio_2025_2026": "si (periodo de prueba / micronegocios)", "sin_cambio_sustantivo_25_26": True, "verificado": "si",
            "resumen_evidencia": "Únicos cambios sustantivos de cuestionario en 2026 registrados en Control de Cambios: 8 preguntas nuevas en periodo de prueba en Cap. I Ocupados (8A, 12A, 30A–30F, no publicadas en ANDA 2026 según Nota F222) y eliminación de 2 preguntas en Micronegocios (7 y 8). Todas van después de vivienda, educación y preg. 1A (ocupación).",
            "cita_control_cambios": f"{CC}: 2026 F210–F217 (IP en Ocupados, periodo de prueba), F218–F219 (EP en Micronegocios), Nota F222 (excluidas de ANDA 2026)",
            "cita_diccionario_2025": f"{D25}: no aplica (preguntas no existían)",
            "cita_diccionario_2026": f"{D26}: no publicadas en bases anonimizadas (conforme Nota F222)",
            "cita_formularios": f"{F26} pp. 28–31 (8A, 12A) y pp. 46–47 (30A–30F), ausentes en {F24}",
            "cita_manuales": f"{M26} pp. 88, 90 y 107–110, ausentes en {M25}",
            "afecta_edu_viv_ocup": "no",
        },
    ]
    return pd.DataFrame(filas)


if __name__ == "__main__":
    main()
