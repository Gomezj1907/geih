"""T15 — Verificación documental con los archivos públicos: ¿cambió el instrumento en 2026-01? (descarta H2).

Lo que se puede verificar con los ZIP mensuales publicados por el DANE (data/raw/GEIH), sin documentos externos:
1. Encabezados de los CSV de los 8 módulos, mes a mes (2025-01 … 2026-09): variables que aparecen o
   desaparecen, en especial entre 2025-12 y 2026-01.
2. Etiquetas de variable y de valores de los archivos Stata (.DTA) del módulo "Características generales,
   seguridad social en salud y educación" y del de "Datos del hogar y la vivienda", 2025-12 vs. 2026-01, para
   P3042, P3042S1, P3043, P6016, P6100, P4030S1A1, P4005/P4000, P5090, P5222S4 y P5222S6. Las etiquetas
   de los .DTA son el diccionario que el DANE publica con cada mes.
3. Códigos observados de P3042, P3043 y P3042S1 por año (2022–2026) en la caché. En P3042S1 se comparan los
   códigos 0–20 y 99; valores sueltos mayores (21–28, pocos casos) aparecen y desaparecen entre años.
Pendiente (fuera de los microdatos): cotejar el formulario y el manual de recolección (capítulo G, educación)
2025 vs. 2026 y citar páginas. Esos documentos deben guardarse en docs/fuentes/ (frente F3).

Predicciones:
  H2 (cambio de registro): cambian las variables, las etiquetas o los códigos admitidos de educación en
      2026-01 (o aparecen códigos nuevos).
  H1, H3: el instrumento publicado es el mismo en 2025-12 y 2026-01.

Salidas: t15_encabezados.csv, t15_etiquetas_dta.csv, t15_codigos_observados.csv.
"""
from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from src.comun.cargar_microdatos import cargar, meses, norm  # noqa: E402
from src.discontinuidad_2026.base import guardar  # noqa: E402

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


if __name__ == "__main__":
    main()
