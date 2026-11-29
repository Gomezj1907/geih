"""Bloque 0 — Cargador propio desde los ZIP crudos del DANE (data/raw/GEIH).

No usa data/interim ni el panel de src/01. Para cada mes:
  1. Abre el ZIP y ubica los CSV de 5 módulos por nombre normalizado.
  2. Lee solo las columnas necesarias (todo como texto; conversión explícita).
  3. Une a nivel persona con la llave (DIRECTORIO, SECUENCIA_P, ORDEN, HOGAR) y el
     módulo de hogar con (DIRECTORIO, SECUENCIA_P, HOGAR); verifica unicidad y empates.
  4. Guarda audit/_cache/geih_YYYY-MM.parquet y una fila de diagnóstico.
También lee el IPC oficial (anex-IPC-Indices-oct2026.xlsx) a audit/_cache/ipc.parquet.

Uso: python src/comun/cargar_microdatos.py [--desde 2022-01] [--hasta 2026-09] [--forzar]
"""
from __future__ import annotations

import argparse
import re
import io
import sys
import time
import unicodedata
import zipfile

import numpy as np
import openpyxl
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import CACHE, DESDE, EXT, HASTA, RAW, RES_DANE as RES  # noqa: E402

KP = ["DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR"]
KH = ["DIRECTORIO", "SECUENCIA_P", "HOGAR"]

MODULOS = {
    # clave: (patrón normalizado del nombre de archivo, columnas deseadas)
    "car": ("caracteristicas generales", ["MES", "PER", "CLASE", "AREA", "DPTO", "FEX_C18", "P6016", "P3271",
                                           "P6040", "P6100", "P6110", "P3042", "P3042S1", "P3043"]),
    "ft": ("fuerza de trabajo", ["FT", "FFT", "PET"]),
    "oc": ("ocupados", ["OCI", "INGLABO", "P6430", "P6500", "P6800", "P6920", "P6930", "P6940", "P6450",
                         "P3045S1", "P3046", "P3069", "P6765", "P3065", "P3066", "P3067", "P3067S1", "P3067S2",
                         "P6775", "P3068", "RAMA2D_R4", "OFICIO_C8"]),
    "no": ("no ocupado", ["DSI"]),
    "hog": ("datos del hogar y la vivienda", ["P4030S1A1", "P4000", "P4005", "P5090", "P5222S4", "P5222S6"]),
}
TEXTO = {"RAMA2D_R4", "OFICIO_C8", "AREA", "DPTO"}


def norm(s: str) -> str:
    # Algunos ZIP traen nombres UTF-8 marcados como cp437: se intenta reparar.
    try:
        s = s.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    s = unicodedata.normalize("NFKD", s.replace("\xa0", " ")).encode("ascii", "ignore").decode().lower()
    return s


def ubicar(z: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    csvs = [i for i in z.infolist() if i.filename.lower().endswith(".csv")]
    out = {}
    for clave, (pat, _) in MODULOS.items():
        cand = []
        for i in csvs:
            base = norm(i.filename.rsplit("/", 1)[-1])[:-4]
            base = re.sub(r"^capitulos de ", "", base)  # 2026-04: "Capítulos de características…"
            if clave == "oc":
                ok = base == "ocupados"
            else:
                ok = base.startswith(pat)
            if ok:
                cand.append(i)
        if len(cand) != 1:
            raise RuntimeError(f"Módulo {clave}: {len(cand)} candidatos en {z.filename}: {[c.filename for c in cand]}")
        out[clave] = cand[0]
    return out


def leer_csv(z: zipfile.ZipFile, info: zipfile.ZipInfo, cols: list[str], llave: list[str]) -> tuple[pd.DataFrame, dict]:
    raw = z.read(info)
    for enc in ("utf-8-sig", "latin-1"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    primera = txt[: txt.find("\n")]
    sep = ";" if primera.count(";") > primera.count(",") else ","
    head = [h.strip().upper() for h in primera.strip().split(sep)]
    presentes = [c for c in dict.fromkeys(llave + cols) if c in head]
    df = pd.read_csv(io.StringIO(txt), sep=sep, dtype=str, keep_default_na=False, na_values=[""],
                     usecols=lambda c: c.strip().upper() in presentes)
    df.columns = [c.strip().upper() for c in df.columns]
    for c in df.columns:
        df[c] = df[c].str.strip().replace("", np.nan)
        if c not in TEXTO:
            df[c] = pd.to_numeric(df[c].str.replace(",", ".", regex=False), errors="coerce")
    meta = {"sep": sep, "enc": enc, "n": len(df), "faltan": [c for c in cols if c not in head]}
    return df, meta


def procesar(ym: str) -> dict:
    y, m = ym.split("-")
    z = zipfile.ZipFile(RAW / y / f"GEIH_{ym}.zip")
    if not any(i.filename.lower().endswith(".csv") for i in z.infolist()):
        # Algunos meses (p. ej. 2022-05) traen un ZIP anidado CSV.zip
        interno = [i for i in z.infolist() if re.search(r"csv[^/]*.zip$", norm(i.filename))]
        if len(interno) != 1:
            raise RuntimeError(f"{ym}: sin CSV ni CSV.zip anidado")
        z = zipfile.ZipFile(io.BytesIO(z.read(interno[0])))
        diag_anidado = True
    else:
        diag_anidado = False
    arch = ubicar(z)
    d = {}
    diag = {"ym": ym, "zip_anidado": diag_anidado}
    for clave, (_, cols) in MODULOS.items():
        llave = KH if clave == "hog" else KP
        df, meta = leer_csv(z, arch[clave], cols, llave)
        dup = int(df.duplicated(llave).sum())
        diag[f"n_{clave}"] = meta["n"]
        diag[f"dup_{clave}"] = dup
        diag[f"faltan_{clave}"] = ",".join(meta["faltan"])
        if dup:
            raise RuntimeError(f"{ym} {clave}: {dup} llaves duplicadas")
        d[clave] = df
    base = d["car"]
    for clave in ("ft", "oc", "no"):
        sub = d[clave][[c for c in d[clave].columns if c in KP or c not in base.columns]]
        n0 = len(base)
        base = base.merge(sub, on=KP, how="left", indicator=f"_m_{clave}", validate="one_to_one")
        diag[f"sinpar_{clave}"] = int((d[clave].merge(d["car"][KP], on=KP, how="left", indicator=True)["_merge"] == "left_only").sum())
        assert len(base) == n0
        base = base.drop(columns=f"_m_{clave}")
    hog = d["hog"]
    if "P4005" not in hog.columns and "P4000" in hog.columns:
        hog = hog.rename(columns={"P4000": "P4005"})
    elif "P4005" in hog.columns and "P4000" in hog.columns:
        hog = hog.drop(columns="P4000")
    hog = hog[[c for c in hog.columns if c in KH or c not in base.columns]]
    n0 = len(base)
    base = base.merge(hog, on=KH, how="left", indicator=True, validate="many_to_one")
    diag["persona_sin_hogar"] = int((base["_merge"] == "left_only").sum())
    base = base.drop(columns="_merge")
    assert len(base) == n0
    base["YM"] = ym
    base["ANIO"] = int(y)
    base["MESN"] = int(m)
    # Identidad de la fuerza de trabajo en la PET (15+)
    pet = base["PET"] == 1
    diag["pet_identidad_ok"] = float(((base.loc[pet, ["OCI", "DSI", "FFT"]].fillna(0).sum(axis=1)) == 1).mean())
    diag["n_personas"] = len(base)
    diag["fex_na"] = int(base["FEX_C18"].isna().sum())
    base.to_parquet(CACHE / f"geih_{ym}.parquet", index=False)
    return diag


def leer_ipc() -> None:
    wb = openpyxl.load_workbook(EXT / "anex-IPC-Indices-oct2026.xlsx", read_only=True, data_only=True)
    filas = []
    for ws in wb.worksheets:
        for r in ws.iter_rows(values_only=True):
            filas.append((ws.title, r))
    # Se detecta la tabla de índices: fila de meses en español x columnas de años.
    meses_es = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                "octubre", "noviembre", "diciembre"]
    anios = None
    datos = {}
    for hoja, r in filas:
        vals = list(r)
        nums = [v for v in vals if isinstance(v, (int, float))]
        if anios is None and sum(1 for v in nums if 2000 <= v <= 2030 and float(v).is_integer()) >= 10:
            anios = {i: int(v) for i, v in enumerate(vals) if isinstance(v, (int, float)) and 2000 <= v <= 2030}
            continue
        if anios is not None and isinstance(vals[0], str) and vals[0].strip().lower() in meses_es:
            mi = meses_es.index(vals[0].strip().lower()) + 1
            for i, a in anios.items():
                v = vals[i] if i < len(vals) else None
                if isinstance(v, (int, float)):
                    datos[f"{a}-{mi:02d}"] = float(v)
    s = pd.Series(datos).sort_index()
    if len(s) < 100:
        raise RuntimeError("No se pudo leer la tabla del IPC; revisar formato del anexo.")
    s.to_frame("ipc").to_parquet(CACHE / "ipc.parquet")
    print(f"IPC: {s.index[0]} … {s.index[-1]} ({len(s)} meses); dic-2025 = {s['2025-12']:.2f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", default=DESDE)
    ap.add_argument("--hasta", default=HASTA)
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args()
    leer_ipc()
    diags = []
    for ym in meses(a.desde, a.hasta):
        if (CACHE / f"geih_{ym}.parquet").exists() and not a.forzar:
            continue
        t = time.time()
        dg = procesar(ym)
        diags.append(dg)
        guardar_diag([dg])
        print(f"{ym}: {dg['n_personas']:,} personas, {time.time()-t:.0f}s, identidad PET {dg['pet_identidad_ok']:.4f}", flush=True)



def meses(desde: str, hasta: str) -> list[str]:
    return [p.strftime("%Y-%m") for p in pd.period_range(desde, hasta, freq="M")]


def cargar(desde: str, hasta: str, columnas: list[str] | None = None) -> pd.DataFrame:
    """Une los parquet mensuales de la caché (creados por main())."""
    return pd.concat([pd.read_parquet(CACHE / f"geih_{ym}.parquet", columns=columnas) for ym in meses(desde, hasta)],
                     ignore_index=True)


def guardar_diag(diags: list[dict]) -> None:
    p = RES / "a00_diagnostico_carga.csv"
    nuevo = pd.DataFrame(diags)
    if p.exists():
        viejo = pd.read_csv(p)
        nuevo = pd.concat([viejo[~viejo["ym"].isin(nuevo["ym"])], nuevo]).sort_values("ym")
    nuevo.to_csv(p, index=False)


if __name__ == "__main__":
    main()
