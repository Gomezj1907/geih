# /// script
# requires-python = ">=3.11"
# dependencies = ["requests>=2.31", "beautifulsoup4>=4.12", "pandas>=2.1"]
# ///
"""Descarga los microdatos mensuales de la GEIH (DANE) sin pasar por el captcha web.

Fuente de enlaces: el registro del paquete pulso (data/sources.json), completado con
los meses que el DANE haya publicado después, leídos del HTML de /get-microdata
(los enlaces están en los onclick del modal; el captcha es solo JavaScript).

Uso (desde la raíz del proyecto):
    uv run scripts/descargar_geih.py                       # 2021-01 hasta el último mes
    uv run scripts/descargar_geih.py --solo-nuevos         # corrida mensual
    uv run scripts/descargar_geih.py --desde 2024-01 --hasta 2024-12
    uv run scripts/descargar_geih.py --verificar 2024-06 2026-09   # tasa de desempleo
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://microdatos.dane.gov.co/index.php"
PULSO_REPO = "https://github.com/Stebandido77/pulso"
COLLECTION_URL = BASE + "/catalog/?collection[]=MERCLAB-Microdatos&page={page}"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
PAUSA_S = 2.0
REINTENTOS = 3
CATALOGO_2021 = 701  # GEIH 2021: meses en marco 2005 + dos semestres en marco 2018

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}
MANIFEST_COLS = [
    "periodo", "marco", "url", "bytes", "sha256", "validado_pulso",
    "fecha_descarga", "archivos_modulo", "nota",
]


class DaneCambioError(RuntimeError):
    """El DANE devolvió HTML en vez de un ZIP: algo cambió en el sitio."""


@dataclass
class Item:
    periodo: str            # "YYYY-MM" o "2021-S1" para los semestres marco 2018
    marco: str              # "2005" | "2018"
    url: str
    size_bytes: int | None
    sha256_esperado: str | None
    validado_pulso: bool
    origen: str             # "pulso" | "dane"
    raw: Path = field(default=Path())
    interim: Path = field(default=Path())
    size_servidor: int | None = None   # Content-Length de la descarga (exacto)
    bytes_manifest: int | None = None  # tamaño ya validado en una corrida anterior
    nota: str = ""


# --------------------------------------------------------------------------- HTTP

def sesion() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "es-CO,es;q=0.9"})
    return s


def get(s: requests.Session, url: str, **kw) -> requests.Response:
    ultimo: Exception | None = None
    for intento in range(REINTENTOS):
        try:
            r = s.get(url, timeout=kw.pop("timeout", 60), **kw)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            ultimo = e
            espera = 2 ** (intento + 1)
            print(f"   ! {e} — reintento {intento + 1}/{REINTENTOS} en {espera}s")
            time.sleep(espera)
    raise RuntimeError(f"Falló {url}: {ultimo}")


# --------------------------------------------------------------------------- Registro

def cargar_pulso(vendor: Path, actualizar: bool) -> dict:
    if not (vendor / "data" / "sources.json").exists():
        vendor.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--depth", "1", PULSO_REPO, str(vendor)], check=True)
    elif actualizar:
        subprocess.run(["git", "-C", str(vendor), "pull", "--ff-only", "--depth", "1"], check=False)
    return json.loads((vendor / "data" / "sources.json").read_text(encoding="utf-8"))


def items_desde_pulso(reg: dict) -> dict[str, Item]:
    out = {}
    for per, v in reg["data"].items():
        out[per] = Item(
            periodo=per,
            marco="2018" if v["epoch"] == "geih_2021_present" else "2005",
            url=v["download_url"].strip(),
            size_bytes=v.get("size_bytes"),
            sha256_esperado=v.get("checksum_sha256"),
            validado_pulso=bool(v.get("validated")),
            origen="pulso",
        )
    return out


def archivos_catalogo(s: requests.Session, cid: int) -> list[tuple[str, str]]:
    """[(nombre_archivo, url_descarga)] del /get-microdata de un catálogo."""
    html = get(s, f"{BASE}/catalog/{cid}/get-microdata").content.decode("utf-8", "replace")
    vistos, out = set(), []
    for nombre, url in re.findall(r"mostrarModal\('([^']*)'\s*,\s*'([^']*)'", html):
        url = url.strip()
        if url not in vistos:
            vistos.add(url)
            out.append((nombre.strip(), url))
    return out


def catalogos_anuales(s: requests.Session) -> dict[int, int]:
    """{año: id_catálogo} de los catálogos anuales principales de la GEIH en MERCLAB."""
    excluir = re.compile(
        r"empalme|san andr|ciudades|m.dulo|modulo|etnia|ciiu|factores|nuevos departamentos|semestre",
        re.I,
    )
    por_anio: dict[int, int] = {}
    vistos: set[int] = set()
    for page in range(1, 30):
        soup = BeautifulSoup(get(s, COLLECTION_URL.format(page=page)).content, "html.parser")
        nuevos = 0
        for a in soup.find_all("a", href=re.compile(r"/catalog/\d+$")):
            cid = int(a["href"].rsplit("/", 1)[1])
            if cid in vistos:
                continue
            vistos.add(cid)
            nuevos += 1
            t = " ".join(a.get_text(" ", strip=True).split())
            m = re.search(r"Gran Encuesta Integrada de Hogares.*GEIH.*?(20\d\d)", t, re.I)
            if m and not excluir.search(t):
                y = int(m.group(1))
                por_anio[y] = max(por_anio.get(y, 0), cid)
        if nuevos == 0:
            break
        time.sleep(0.5)
    return por_anio


def mes_de_nombre(nombre: str) -> int | None:
    n = nombre.lower()
    for k, v in MESES.items():
        if re.search(rf"(^|[^a-z]){k}([^a-z]|$)", n):
            return v
    return None


def es_csv_principal(nombre: str) -> bool:
    n = nombre.lower()
    if re.search(r"\.(dta|sav|spss)|stata|fex|factor|proyecc", n):
        return False
    return n.endswith(".zip")


def descubrir_nuevos(s: requests.Session, items: dict[str, Item], hasta: str) -> list[str]:
    """Agrega a `items` los meses publicados por el DANE que el registro no tiene."""
    ultimo = max(k for k in items if re.fullmatch(r"\d{4}-\d\d", k))
    y0 = int(ultimo[:4])
    hoy = dt.date.today()
    print(f"-> Último mes en el registro: {ultimo}. Buscando meses nuevos en el DANE…")
    cats = catalogos_anuales(s)
    agregados = []
    for y in range(y0, hoy.year + 1):
        cid = cats.get(y)
        if cid is None:
            print(f"   Año {y}: sin catálogo anual en MERCLAB todavía.")
            continue
        for nombre, url in archivos_catalogo(s, cid):
            if not es_csv_principal(nombre):
                continue
            mes = mes_de_nombre(nombre)
            if mes is None:
                continue
            per = f"{y}-{mes:02d}"
            if per in items or per > hasta:
                continue
            tam = None
            try:
                h = s.head(url, allow_redirects=True, timeout=60)
                tam = int(h.headers["Content-Length"]) if "Content-Length" in h.headers else None
            except requests.RequestException:
                pass
            items[per] = Item(per, "2018" if y >= 2022 else "2005", url, tam, None, False, "dane")
            agregados.append(per)
            print(f"   + {per}: {nombre} ({url}) [catálogo {cid}]")
        time.sleep(0.5)
    if not agregados:
        print("   No hay meses nuevos: el registro está al día con el DANE.")
    return sorted(agregados)


def semestres_2021_marco2018(s: requests.Session) -> list[Item]:
    out = []
    for nombre, url in archivos_catalogo(s, CATALOGO_2021):
        if not re.search(r"marco.?2018", nombre, re.I):
            continue
        sem = "S2" if re.search(r"\bII\b|II\.", nombre) else "S1"
        tam = None
        try:
            h = s.head(url, allow_redirects=True, timeout=60)
            tam = int(h.headers.get("Content-Length", 0)) or None
        except requests.RequestException:
            pass
        out.append(Item(f"2021-{sem}", "2018", url, tam, None, False, "dane"))
    return sorted(out, key=lambda i: i.periodo)


# --------------------------------------------------------------------------- Rutas

def asignar_rutas(it: Item, raw_dir: Path, interim_dir: Path) -> None:
    y = it.periodo[:4]
    if y == "2021":
        sub = f"2021_marco{it.marco}"
        it.raw = raw_dir / sub / f"GEIH_{it.periodo}.zip"
        it.interim = interim_dir / sub / it.periodo
    else:
        it.raw = raw_dir / y / f"GEIH_{it.periodo}.zip"
        it.interim = interim_dir / it.periodo


# --------------------------------------------------------------------------- Descarga

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def parece_html(p: Path) -> bool:
    with p.open("rb") as f:
        cab = f.read(512).lstrip().lower()
    return cab.startswith((b"<!doctype", b"<html", b"<?xml", b"<head", b"<body")) or b"<html" in cab


def descargar(s: requests.Session, it: Item) -> bool:
    """Devuelve True si bajó algo, False si lo saltó por ya existir."""
    if it.raw.exists() and it.raw.stat().st_size in {it.size_bytes, it.bytes_manifest} - {None}:
        return False
    it.raw.parent.mkdir(parents=True, exist_ok=True)
    part = it.raw.with_suffix(".zip.part")
    ultimo: Exception | None = None
    for intento in range(REINTENTOS):
        try:
            with s.get(it.url, stream=True, timeout=(30, 300)) as r:
                r.raise_for_status()
                cl = r.headers.get("Content-Length")
                with part.open("wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            if cl and part.stat().st_size != int(cl):
                raise OSError(f"descarga incompleta: {part.stat().st_size} de {cl} bytes")
            it.size_servidor = int(cl) if cl else None
            if parece_html(part):
                destino = it.raw.with_suffix(".respuesta.html")
                part.replace(destino)
                raise DaneCambioError(
                    f"{it.periodo}: el DANE devolvió HTML en vez de ZIP ({it.url}).\n"
                    f"Respuesta guardada en {destino}. Primeros 1500 caracteres:\n"
                    + destino.read_text(encoding="utf-8", errors="replace")[:1500]
                )
            part.replace(it.raw)
            return True
        except DaneCambioError:
            raise
        except (requests.RequestException, OSError) as e:
            ultimo = e
            espera = 5 * 2**intento
            print(f"   ! {it.periodo}: {e} — reintento {intento + 1}/{REINTENTOS} en {espera}s")
            time.sleep(espera)
    part.unlink(missing_ok=True)
    raise RuntimeError(f"{it.periodo}: descarga fallida tras {REINTENTOS} intentos: {ultimo}")


TOLERANCIA_TAMANO = 0.005  # pulso a veces guarda el tamaño redondeado del texto "X.XX MB"


def validar(it: Item) -> str:
    """Valida el ZIP; devuelve el sha256 calculado o lanza ValueError. Deja avisos en it.nota."""
    if parece_html(it.raw):
        raise DaneCambioError(f"{it.periodo}: {it.raw} es HTML, no ZIP.")
    if not zipfile.is_zipfile(it.raw):
        raise ValueError("no es un ZIP válido")
    tam = it.raw.stat().st_size
    h = sha256(it.raw)
    if it.sha256_esperado:
        if h.lower() != it.sha256_esperado.lower():
            raise ValueError(f"SHA-256 {h} != esperado {it.sha256_esperado}")
        notas = ["sha256_pulso_ok"]
    else:
        notas = []
    if it.size_servidor is not None and tam != it.size_servidor:
        raise ValueError(f"tamaño {tam} != Content-Length {it.size_servidor}")
    if it.size_bytes and tam != it.size_bytes:
        dif = abs(tam - it.size_bytes) / it.size_bytes
        if it.bytes_manifest == tam or "sha256_pulso_ok" in notas or dif <= TOLERANCIA_TAMANO:
            notas.append(f"size_bytes_pulso_aproximado({it.size_bytes}, dif {dif:.3%})")
        else:
            raise ValueError(f"tamaño {tam} != esperado {it.size_bytes} (dif {dif:.2%})")
    it.nota = "; ".join(notas)
    with zipfile.ZipFile(it.raw) as z:
        malo = z.testzip()
        if malo:
            raise ValueError(f"CRC inválido en {malo}")
    return h


# --------------------------------------------------------------------------- Extracción

def nombre_real(info: zipfile.ZipInfo) -> str:
    """Corrige nombres con tildes que zipfile lee como cp437 (zips de Windows)."""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        crudo = info.filename.encode("cp437")
    except UnicodeEncodeError:  # zipfile ya lo decodificó bien (p. ej. extra field Unicode)
        return info.filename
    for enc in ("utf-8", "cp850", "cp1252"):
        try:
            return crudo.decode(enc)
        except UnicodeDecodeError:
            continue
    return info.filename


MIN_LIBRE_GB = 10  # no extraer si el disco queda por debajo de esto


def _extraer(z: zipfile.ZipFile, base: Path, formatos: set[str]) -> None:
    """Extrae solo los miembros con extensión en `formatos` (y los ZIP anidados)."""
    base = base.resolve()
    for info in z.infolist():
        nombre = nombre_real(info).replace("\\", "/")
        if info.is_dir() or nombre.endswith("/"):
            continue
        ext = Path(nombre).suffix.lower().lstrip(".")
        if ext != "zip" and ext not in formatos:
            continue
        destino = (base / nombre).resolve()
        if not destino.is_relative_to(base):
            raise ValueError(f"ruta peligrosa en el ZIP: {nombre}")
        if shutil.disk_usage(base).free < MIN_LIBRE_GB * 1e9 + info.file_size:
            raise OSError(f"queda menos de {MIN_LIBRE_GB} GB libres; no extraigo {nombre}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        with z.open(info) as src, destino.open("wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        if ext == "zip":  # p. ej. los semestres marco 2018 de 2021 traen un ZIP por mes
            sub = destino.with_suffix("")
            with zipfile.ZipFile(destino) as zi:
                _extraer(zi, sub, formatos)
            destino.unlink()


def descomprimir(it: Item, h: str, formatos: set[str]) -> list[str]:
    marca = it.interim / ".extraido.sha256"
    firma = f"{h} {','.join(sorted(formatos))}"
    if marca.exists() and marca.read_text().strip() in {firma, h if formatos == {"csv", "txt"} else firma}:
        return listar_modulos(it.interim)
    if it.interim.exists():
        shutil.rmtree(it.interim)
    it.interim.mkdir(parents=True)
    with zipfile.ZipFile(it.raw) as z:
        _extraer(z, it.interim, formatos)
    marca.write_text(firma)
    return listar_modulos(it.interim)


def listar_modulos(d: Path) -> list[str]:
    return sorted(
        p.relative_to(d).as_posix()
        for p in d.rglob("*")
        if p.is_file() and p.suffix.lower() in {".csv", ".txt", ".sav", ".dta"}
    )


# --------------------------------------------------------------------------- Manifest

def leer_manifest(p: Path) -> dict[str, dict]:
    if not p.exists():
        return {}
    with p.open(encoding="utf-8", newline="") as f:
        return {(r["periodo"], r["marco"]): r for r in csv.DictReader(f)}


def escribir_manifest(p: Path, filas: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_COLS)
        w.writeheader()
        for k in sorted(filas):
            w.writerow({c: filas[k].get(c, "") for c in MANIFEST_COLS})
    tmp.replace(p)


# --------------------------------------------------------------------------- Verificación

def _buscar(d: Path, patron: str) -> Path:
    cands = [p for p in d.rglob("*") if p.is_file() and re.search(patron, p.name, re.I)
             and p.suffix.lower() in {".csv", ".txt"}]
    if not cands:
        raise FileNotFoundError(f"No encontré /{patron}/ en {d}")
    return sorted(cands, key=lambda p: len(str(p)))[0]


def _leer(p: Path, cols: list[str] | None = None):
    import pandas as pd

    df = pd.read_csv(p, sep=";", decimal=",", encoding="latin-1", low_memory=False)
    df.columns = [c.strip().upper() for c in df.columns]
    return df if cols is None else df[[c for c in cols if c in df.columns]]


def tasa_desempleo(interim: Path) -> dict:
    """TD nacional ponderada con FEX_C18 (GEIH marco 2018)."""
    import pandas as pd

    llaves = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]
    cg = _leer(_buscar(interim, r"caracter.sticas generales"))
    oc = _leer(_buscar(interim, r"^ocupados"))
    no = _leer(_buscar(interim, r"no ocupados"))
    if "FEX_C18" not in cg.columns:
        raise ValueError("FEX_C18 no está en características generales (¿marco 2005?)")
    base = cg[llaves + ["FEX_C18"] + [c for c in ("PET", "FT", "CLASE") if c in cg.columns]]
    oc_m = oc[llaves].drop_duplicates().assign(_oc=1)
    no_m = no[llaves + ["DSI"]].drop_duplicates(subset=llaves)
    df = base.merge(oc_m, on=llaves, how="left", validate="one_to_one")
    df = df.merge(no_m, on=llaves, how="left", validate="one_to_one")
    sin_par = len(oc_m) - int(df["_oc"].notna().sum())
    df["_oc"] = df["_oc"].fillna(0)
    df["_ds"] = (pd.to_numeric(df["DSI"], errors="coerce") == 1).astype(int)
    w = pd.to_numeric(df["FEX_C18"], errors="coerce")
    ocupados = float((w * df["_oc"]).sum())
    desocupados = float((w * df["_ds"]).sum())
    ft = ocupados + desocupados
    res = {
        "personas": len(df),
        "ocupados_registros": int(df["_oc"].sum()),
        "ocupados_sin_cruce": sin_par,
        "ocupados_exp": ocupados,
        "desocupados_exp": desocupados,
        "td": 100 * desocupados / ft,
    }
    if "PET" in df.columns:
        pet = float((w * (pd.to_numeric(df["PET"], errors="coerce") == 1)).sum())
        res["tgp"] = 100 * ft / pet
        res["to"] = 100 * ocupados / pet
    return res


# --------------------------------------------------------------------------- Main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desde", default="2021-01", help="YYYY-MM (por defecto 2021-01)")
    ap.add_argument("--hasta", default="9999-12", help="YYYY-MM (por defecto el último publicado)")
    ap.add_argument("--solo-nuevos", action="store_true",
                    help="procesa solo los meses que aún no están en el manifest")
    ap.add_argument("--sin-descubrir", action="store_true",
                    help="no consulta el DANE por meses que falten en el registro de pulso")
    ap.add_argument("--sin-2021-marco2018", action="store_true",
                    help="no baja los semestres 2021 en marco 2018 (~800 MB)")
    ap.add_argument("--formatos", default="csv,txt",
                    help="extensiones a descomprimir (por defecto csv,txt; DTA y SAV pesan ~1,9 GB/mes cada uno)")
    ap.add_argument("--actualizar-pulso", action="store_true", help="git pull del registro de pulso")
    ap.add_argument("--verificar", nargs="*", metavar="YYYY-MM",
                    help="calcula la TD nacional (marco 2018) para esos meses; sin valores: el último")
    ap.add_argument("--raiz", type=Path, default=ROOT, help="raíz del proyecto (por defecto: la del script)")
    a = ap.parse_args()

    raiz = a.raiz.resolve()
    raw_dir, interim_dir = raiz / "data" / "raw" / "GEIH", raiz / "data" / "interim" / "GEIH"
    manifest_p = raw_dir / "manifest.csv"
    formatos = {f.strip().lower().lstrip(".") for f in a.formatos.split(",") if f.strip()}
    s = sesion()

    reg = cargar_pulso(raiz / "_vendor" / "pulso", a.actualizar_pulso)
    print(f"Registro pulso: data_version {reg['metadata'].get('data_version')}, "
          f"cubre {reg['metadata'].get('covered_range')}")
    items = items_desde_pulso(reg)
    nuevos = [] if a.sin_descubrir else descubrir_nuevos(s, items, a.hasta)

    sel = [it for k, it in sorted(items.items()) if a.desde <= k <= a.hasta]
    if not a.sin_2021_marco2018 and a.desde <= "2021-12" and a.hasta >= "2021-01":
        sel += semestres_2021_marco2018(s)
    for it in sel:
        asignar_rutas(it, raw_dir, interim_dir)

    manifest = leer_manifest(manifest_p)
    for it in sel:
        fila = manifest.get((it.periodo, it.marco))
        if fila and fila.get("bytes"):
            it.bytes_manifest = int(fila["bytes"])
    if a.solo_nuevos:
        sel = [it for it in sel if (it.periodo, it.marco) not in manifest or not it.raw.exists()]
    print(f"-> {len(sel)} archivos a procesar ({a.desde} … {a.hasta}).")

    fallidos: list[tuple[str, str]] = []
    bajo_algo = False
    for it in sel:
        try:
            if bajo_algo:
                time.sleep(PAUSA_S)
            t0 = time.time()
            bajo = descargar(s, it)
            bajo_algo = bajo
            h = validar(it)
            mods = descomprimir(it, h, formatos)
            clave = (it.periodo, it.marco)
            previa = manifest.get(clave, {})
            manifest[clave] = {
                "periodo": it.periodo,
                "marco": it.marco,
                "url": it.url,
                "bytes": it.raw.stat().st_size,
                "sha256": h,
                "validado_pulso": it.validado_pulso if it.origen == "pulso" else "no_en_pulso",
                "fecha_descarga": (dt.datetime.now().isoformat(timespec="seconds") if bajo
                                   else previa.get("fecha_descarga")
                                   or dt.datetime.fromtimestamp(it.raw.stat().st_mtime).isoformat(timespec="seconds")),
                "archivos_modulo": " | ".join(mods),
                "nota": it.nota,
            }
            escribir_manifest(manifest_p, manifest)
            estado = f"descargado en {time.time() - t0:.0f}s" if bajo else "ya estaba"
            print(f"   OK {it.periodo} marco {it.marco}: {it.raw.stat().st_size / 1e6:.1f} MB, "
                  f"{len(mods)} archivos ({estado})")
        except DaneCambioError as e:
            print("\n*** ALTO: " + str(e))
            return 2
        except Exception as e:  # noqa: BLE001 — se reporta y se sigue con el resto
            fallidos.append((it.periodo, f"{type(e).__name__}: {e}"))
            print(f"   FALLÓ {it.periodo}: {e}")

    ultimo = max((k for k in items if re.fullmatch(r"\d{4}-\d\d", k)), default=None)
    print(f"\nÚltimo mes disponible: {ultimo}. Meses nuevos respecto a pulso: {nuevos or 'ninguno'}")
    if fallidos:
        print("Fallidos:")
        for p, e in fallidos:
            print(f"  {p}: {e}")

    if a.verificar is not None:
        pers = a.verificar or [ultimo]
        for per in pers:
            d = interim_dir / per
            try:
                r = tasa_desempleo(d)
                extra = f", TGP {r['tgp']:.2f}%, TO {r['to']:.2f}%" if "tgp" in r else ""
                print(f"TD {per}: {r['td']:.2f}%{extra}  (personas {r['personas']:,}, "
                      f"ocupados sin cruce {r['ocupados_sin_cruce']})")
            except Exception as e:  # noqa: BLE001
                print(f"TD {per}: no se pudo calcular ({e})")
    return 1 if fallidos else 0


if __name__ == "__main__":
    sys.exit(main())
