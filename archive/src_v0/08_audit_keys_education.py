"""
Step 8: Audit of Raw GEIH Keys, Merge Pipeline, Educational Composition (P3042),
Monthly Structural Break, and Informant Selection (P6016), 2024-01 to 2026-09.

Consolidates Verificaciones 1–4 directly from raw DANE ANDA ZIPs / extracted CSVs
and compares them against outputs/processed/geih_panel.parquet and Step 7 outputs.

Strict isolation: does NOT modify src/01-07, any existing parquet, any 00_*-07_*
table or chart, outputs/charts/editorial/, or any HTML/PDF files.

Outputs:
  Tables (outputs/tables/):
    - 08_v1_schema_keys_monthly.csv
    - 08_v1_directorio_overlap.csv
    - 08_v1_merge_diagnostics.csv
    - 08_v2_p3042_raw_vs_panel.csv
    - 08_v2_pseudocohorts_raw_vs_panel.csv
    - 08_v3_monthly_35_60_hs.csv
    - 08_v3_monthly_35_60_codes.csv
    - 08_v3_monthly_35_60_domains_cities.csv
    - 08_v4_informant_key_validation.csv
    - 08_v4_informant_monthly_35_60.csv
    - 08_v4_informant_annual_decomp.csv
  Charts (outputs/charts/):
    - 08_v2_p3042_raw_vs_panel.png
    - 08_v3_monthly_hs_raw_vs_panel.png
    - 08_v3_monthly_p3042_codes.png
    - 08_v3_monthly_domains_cities.png
    - 08_v4_informant_analysis.png
"""

from __future__ import annotations

import hashlib
import io
import json
import pathlib
import sys
import warnings
import zipfile
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import openpyxl
import pandas as pd
import pyarrow.parquet as pq
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")

# =============================================================================
# Paths, Constants, and Editorial Palette
# =============================================================================

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW_GEIH_DIR = ROOT / "data" / "raw" / "GEIH"
INTERIM_GEIH_DIR = ROOT / "data" / "interim" / "GEIH"
EXTERNAL_DIR = ROOT / "data" / "external"
PANEL_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
REF_2A_REG_PATH = ROOT / "outputs" / "tables" / "07_test2a_pseudocohorts_reg.csv"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"

OUT_TABLES.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

MODULES = ["caracter", "fuerza_trabajo", "ocupados", "no_ocupados"]
KEY_3 = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]
KEY_4 = ["DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR"]

CITIES_23_NAMES = {
    5: "Medellín",
    8: "Barranquilla",
    11: "Bogotá",
    13: "Cartagena",
    15: "Tunja",
    17: "Manizales",
    18: "Florencia",
    19: "Popayán",
    20: "Valledupar",
    23: "Montería",
    27: "Quibdó",
    41: "Neiva",
    44: "Riohacha",
    47: "Santa Marta",
    50: "Villavicencio",
    52: "Pasto",
    54: "Cúcuta",
    63: "Armenia",
    66: "Pereira",
    68: "Bucaramanga",
    70: "Sincelejo",
    73: "Ibagué",
    76: "Cali",
}
CITIES_23 = set(CITIES_23_NAMES.keys())

P3042_LABELS = {
    1: "1. Ninguno",
    2: "2. Preescolar",
    3: "3. Básica primaria (1o-5o)",
    4: "4. Básica secundaria (6o-9o)",
    5: "5. Media académica (Bach. clásico)",
    6: "6. Media técnica (Bach. técnico)",
    7: "7. Normalista",
    8: "8. Técnica profesional",
    9: "9. Tecnológica",
    10: "10. Universitaria",
    11: "11. Especialización",
    12: "12. Maestría",
    13: "13. Doctorado",
    99: "99. No sabe, no informa",
}

P3042_SHORT_LABELS = {
    1: "1. Ninguno",
    2: "2. Preescolar",
    3: "3. Básica primaria",
    4: "4. Básica secundaria",
    5: "5. Media académica",
    6: "6. Media técnica",
    7: "7. Normalista",
    8: "8. Técnica profesional",
    9: "9. Tecnológica",
    10: "10. Universitaria",
    11: "11. Especialización",
    12: "12. Maestría",
    13: "13. Doctorado",
    99: "99. No informa",
}

ADULT_BANDS = [
    ("<=1947", -9999, 1947), ("1948-1950", 1948, 1950), ("1951-1953", 1951, 1953), ("1954-1956", 1954, 1956),
    ("1957-1959", 1957, 1959), ("1960-1962", 1960, 1962), ("1963-1965", 1963, 1965), ("1966-1968", 1966, 1968),
    ("1969-1971", 1969, 1971), ("1972-1974", 1972, 1974), ("1975-1977", 1975, 1977), ("1978-1980", 1978, 1980),
    ("1981-1983", 1981, 1983), ("1984-1986", 1984, 1986), ("1987-1989", 1987, 1989), ("1990-1992", 1990, 1992),
]
YOUTH_BANDS = [
    ("1994-1996", 1994, 1996), ("1997-1999", 1997, 1999), ("2000-2002", 2000, 2002), ("2003-2004", 2003, 2004),
]

# Editorial chart palette (matching src/make_editorial_charts.py & src/07)
CREAM = "#F4F1EA"
NAVY = "#1E5A96"
PALE = "#5E9BD6"
SLATE = "#6E7B8B"
TEXT = "#1B2733"
SUB = "#55606B"
MUTED = "#8A9099"
GRID = "#E0DACE"
SHADE = "#E6E1D6"
RED = "#C0392B"
TEAL = "#16A085"
AMBER = "#D35400"
MINUS = "\u2212"


def pick_font() -> str:
    available = {f.name for f in fm.fontManager.ttflist}
    for candidate in ("Inter", "Roboto", "Liberation Sans", "DejaVu Sans"):
        if candidate in available:
            return candidate
    return "DejaVu Sans"


FONT = pick_font()
plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "font.family": FONT,
    "font.size": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.facecolor": CREAM,
    "figure.facecolor": CREAM,
    "savefig.facecolor": CREAM,
    "text.color": TEXT,
    "axes.edgecolor": GRID,
    "text.parse_math": False,
})


def fmt_es(val: float, decimals: int = 2, sign: bool = False, suffix: str = "") -> str:
    if abs(val) < 10 ** (-(decimals + 2)):
        val = 0.0
    s = f"{abs(val):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if val < 0:
        prefix = MINUS
    elif sign and val > 0:
        prefix = "+"
    else:
        prefix = ""
    return f"{prefix}{s}{suffix}"


def clean_ax(ax: plt.Axes, zero_line: bool = False, y_grid: bool = True) -> None:
    ax.set_facecolor(CREAM)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="x", colors=SUB, labelsize=8.5, length=0, pad=5)
    ax.tick_params(axis="y", colors=SUB, labelsize=8.5, length=0, pad=5)
    ax.xaxis.grid(False)
    if y_grid:
        ax.yaxis.grid(True, color=GRID, linewidth=0.7, linestyle="-")
        ax.set_axisbelow(True)
    else:
        ax.yaxis.grid(False)
    if zero_line:
        ax.axhline(0.0, color=SLATE, linewidth=0.95, zorder=2)


# =============================================================================
# Shared Raw GEIH CSV Helpers
# =============================================================================

def get_months_2426() -> list[str]:
    return [f"{yr}-{mo:02d}" for yr in (2024, 2025, 2026) for mo in range(1, 10 if yr == 2026 else 13)]


def match_module(filename: str) -> str | None:
    low = filename.replace("\xa0", " ").lower()
    if "caracter" in low:
        return "caracter"
    if "fuerza" in low and "trabajo" in low and "otras" not in low:
        return "fuerza_trabajo"
    if "ocupado" in low and "no ocupado" not in low and "no_ocupado" not in low:
        return "ocupados"
    if "no ocupado" in low or "no_ocupado" in low:
        return "no_ocupados"
    return None


def find_module_files(month_dir: pathlib.Path) -> dict[str, pathlib.Path]:
    found: dict[str, pathlib.Path] = {}
    for p in sorted(month_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() == ".csv":
            mod = match_module(p.name)
            if mod is not None:
                if mod in found:
                    raise RuntimeError(f"Duplicate module {mod} in {month_dir}: {found[mod]} vs {p}")
                found[mod] = p
    return found


def detect_encoding_and_delim(csv_path: pathlib.Path) -> tuple[str, str, list[str]]:
    raw = csv_path.read_bytes()[:65536]
    used_enc = "latin-1"
    txt = ""
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            txt = raw.decode(enc)
            used_enc = enc
            break
        except UnicodeDecodeError:
            continue
    first_line = txt.splitlines()[0] if txt else ""
    delim = ";" if first_line.count(";") >= first_line.count(",") else ","
    cols = [c.strip().strip('"').strip("\ufeff") for c in first_line.split(delim)]
    return used_enc, delim, cols


def read_geih_csv_raw(
    csv_path: pathlib.Path,
    usecols: list[str] | None = None,
    dtype_str: bool = False,
) -> tuple[pd.DataFrame, str, str, list[str]]:
    enc_guess, delim, header_cols = detect_encoding_and_delim(csv_path)
    if usecols is not None:
        header_map = {c.strip().strip('"').strip("\ufeff"): c for c in header_cols}
        missing = [c for c in usecols if c not in header_map]
        if missing:
            raise KeyError(f"Missing columns {missing} in {csv_path}")
        req_set = set(usecols)
        use_arg = lambda col: col.strip().strip('"').strip("\ufeff") in req_set
    else:
        use_arg = None

    df = None
    used_enc = enc_guess
    for enc_try in (enc_guess, "cp1252", "latin-1"):
        try:
            kwargs: dict[str, Any] = {
                "sep": delim,
                "encoding": enc_try,
                "usecols": use_arg,
                "low_memory": False,
            }
            if dtype_str:
                kwargs["dtype"] = str
                kwargs["keep_default_na"] = False
            df = pd.read_csv(csv_path, **kwargs)
            used_enc = enc_try
            break
        except UnicodeDecodeError:
            continue

    if df is None:
        raise RuntimeError(f"Failed to decode {csv_path}")

    df.columns = [c.strip().strip('"').strip("\ufeff") for c in df.columns]
    return df, used_enc, delim, header_cols


def coerce_numeric_columns(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        if out[c].dtype == object or str(out[c].dtype) == "str":
            s = out[c].astype(str).str.strip().str.replace(",", ".", regex=False)
            out[c] = pd.to_numeric(s, errors="coerce")
        else:
            out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


def map_sex2(p3271: pd.Series) -> pd.Series:
    out = p3271.map({1: "H", 2: "M"})
    assert out.notna().all(), "Unexpected missing values in P3271"
    return out


def map_domain3(area: pd.Series, clase: pd.Series) -> pd.Series:
    out = pd.Series("resto_urbano", index=area.index, dtype="object")
    out.loc[clase == 2] = "rural"
    out.loc[area.isin(CITIES_23)] = "23_ciudades"
    return out


# =============================================================================
# VERIFICACION 1: Keys, Schema, ZIP Integrity, DIRECTORIO Overlap & Merges
# =============================================================================

def verify_raw_zips_vs_interim(months: list[str], check_sha: bool = True) -> None:
    mismatches: list[str] = []
    nested_months: list[str] = []

    for ym in months:
        yr = ym[:4]
        zp = RAW_GEIH_DIR / yr / f"GEIH_{ym}.zip"
        idir = INTERIM_GEIH_DIR / ym
        if not zp.exists() or not idir.exists():
            mismatches.append(f"{ym}: missing zip={not zp.exists()}, interim={not idir.exists()}")
            continue

        if check_sha:
            sha_f = idir / ".extraido.sha256"
            if not sha_f.exists():
                mismatches.append(f"{ym}: missing .extraido.sha256")
            else:
                recorded = sha_f.read_text(encoding="utf-8").strip().split()[0].lower()
                actual = hashlib.sha256(zp.read_bytes()).hexdigest().lower()
                if recorded != actual:
                    mismatches.append(f"{ym}: sha256 mismatch")

        with zipfile.ZipFile(zp, "r") as zf:
            names = zf.namelist()
            zip_csvs = {
                info.filename.replace("\\", "/"): info.file_size
                for info in zf.infolist()
                if not info.is_dir() and info.filename.lower().endswith(".csv")
            }
            if not zip_csvs:
                csv_zips = [n for n in names if n.lower().endswith(".zip") and "csv" in pathlib.Path(n).name.lower()]
                if csv_zips:
                    nested_months.append(ym)
                    with zipfile.ZipFile(io.BytesIO(zf.read(csv_zips[0]))) as nz:
                        zip_csvs = {
                            f"CSV/{info.filename.replace(chr(92), '/')}": info.file_size
                            for info in nz.infolist()
                            if not info.is_dir() and info.filename.lower().endswith(".csv")
                        }

        disk_csvs = {
            p.relative_to(idir).as_posix(): p.stat().st_size
            for p in idir.rglob("*")
            if p.is_file() and p.suffix.lower() == ".csv"
        }

        if zip_csvs != disk_csvs:
            # Handle nested folder path differences (e.g. CSV/CSV/ in 2024-03/04) by comparing basenames + sizes
            zip_by_name = {pathlib.Path(k).name: v for k, v in zip_csvs.items()}
            disk_by_name = {pathlib.Path(k).name: v for k, v in disk_csvs.items()}
            if zip_by_name != disk_by_name:
                mismatches.append(f"{ym}: CSV mismatch zip vs disk")

    assert not mismatches, f"Raw ZIP vs interim CSV mismatches: {mismatches}"
    print(f"  [V1] Raw ZIP <-> interim CSV 1-to-1 verified across {len(months)} months (nested CSV.zip: {nested_months}).")


def _key_stats_from_str(s: pd.Series) -> dict[str, Any]:
    s_clean = s.astype(str).str.strip()
    lens = s_clean.str.len()
    num = pd.to_numeric(s_clean, errors="coerce")
    non_num = int(num.isna().sum())
    return {
        "min_len": int(lens.min()) if len(lens) else None,
        "max_len": int(lens.max()) if len(lens) else None,
        "num_min": float(num.min()) if non_num < len(num) else None,
        "num_max": float(num.max()) if non_num < len(num) else None,
        "non_numeric": non_num,
    }


def _dup_counts(df_str: pd.DataFrame, keys: list[str]) -> tuple[int, int, int, dict[str, Any]]:
    if not all(k in df_str.columns for k in keys):
        return -1, -1, -1, {}
    sub_str = pd.DataFrame({k: df_str[k].astype(str).str.strip() for k in keys})
    dup_str = int(sub_str.duplicated().sum())

    sub_num = pd.DataFrame({k: pd.to_numeric(sub_str[k], errors="coerce") for k in keys})
    dup_num = int(sub_num.duplicated().sum())

    sub_f32 = pd.DataFrame({k: sub_num[k].astype("float32") for k in keys})
    dup_f32 = int(sub_f32.duplicated().sum())

    dir_info: dict[str, Any] = {}
    if "DIRECTORIO" in keys and len(keys) == 3:
        raw_dir = sub_num["DIRECTORIO"]
        f32_dir = sub_f32["DIRECTORIO"]
        u_raw = int(raw_dir.nunique())
        u_f32 = int(f32_dir.nunique())
        dir_info = {
            "f32_dir_unique_raw": u_raw,
            "f32_dir_unique_f32": u_f32,
            "f32_dir_collisions": u_raw - u_f32,
            "f32_dir_max_abs_err": float((raw_dir.astype("float64") - f32_dir.astype("float64")).abs().max()),
        }
    return dup_str, dup_num, dup_f32, dir_info


def run_verificacion_1(months: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    print("\n" + "=" * 90)
    print("VERIFICACION 1: KEYS, SCHEMA, DUPLICATES, DIRECTORIO OVERLAP & MERGE DIAGNOSTICS")
    print("=" * 90)

    verify_raw_zips_vs_interim(months, check_sha=True)

    schema_rows: list[dict[str, Any]] = []
    merge_rows: list[dict[str, Any]] = []
    dir_sets_by_month: dict[str, set[str]] = {}
    dir_sets_by_year: dict[str, set[str]] = {"2024": set(), "2025": set(), "2026": set()}
    monthly_unique_sum_by_year: dict[str, int] = {"2024": 0, "2025": 0, "2026": 0}

    prev_cols: dict[str, list[str]] = {}
    prev_dtypes: dict[str, dict[str, str]] = {}
    prev_key_lens: dict[str, tuple[Any, ...]] = {}

    for ym in months:
        yr = ym[:4]
        mod_files = find_module_files(INTERIM_GEIH_DIR / ym)
        assert all(m in mod_files for m in MODULES), f"Missing modules in {ym}: {mod_files.keys()}"

        month_dfs_str: dict[str, pd.DataFrame] = {}
        for mod in MODULES:
            csv_path = mod_files[mod]
            df_str, enc, delim, _ = read_geih_csv_raw(csv_path, usecols=None, dtype_str=True)
            df_inf, _, _, _ = read_geih_csv_raw(csv_path, usecols=None, dtype_str=False)
            month_dfs_str[mod] = df_str

            cols = list(df_str.columns)
            dtypes_dict = {c: str(df_inf[c].dtype) for c in df_inf.columns}

            added, removed, dtype_changes = [], [], []
            if mod in prev_cols:
                added = [c for c in cols if c not in prev_cols[mod]]
                removed = [c for c in prev_cols[mod] if c not in cols]
                for c in cols:
                    if c in prev_dtypes[mod] and dtypes_dict[c] != prev_dtypes[mod][c]:
                        dtype_changes.append(f"{c}:{prev_dtypes[mod][c]}->{dtypes_dict[c]}")

            k_stats = {
                k: (_key_stats_from_str(df_str[k]) if k in df_str.columns else {
                    "min_len": None, "max_len": None, "num_min": None, "num_max": None, "non_numeric": None,
                })
                for k in KEY_4
            }
            cur_key_lens = tuple((k_stats[k]["min_len"], k_stats[k]["max_len"]) for k in KEY_4)
            key_len_changed = mod in prev_key_lens and cur_key_lens != prev_key_lens[mod]

            dup3_str, dup3_num, dup3_f32, dir_f32_info = _dup_counts(df_str, KEY_3)
            dup4_str, dup4_num, dup4_f32, _ = _dup_counts(df_str, KEY_4)

            change_flags = []
            if added:
                change_flags.append(f"added={added}")
            if removed:
                change_flags.append(f"removed={removed}")
            if dtype_changes:
                change_flags.append(f"dtype_changes={dtype_changes[:10]}")
            if key_len_changed:
                change_flags.append(f"key_len_changed:{prev_key_lens[mod]}->{cur_key_lens}")

            prev_cols[mod] = cols
            prev_dtypes[mod] = dtypes_dict
            prev_key_lens[mod] = cur_key_lens

            if mod == "caracter":
                dset = set(df_str["DIRECTORIO"].astype(str).str.strip())
                dir_sets_by_month[ym] = dset
                dir_sets_by_year[yr].update(dset)
                monthly_unique_sum_by_year[yr] += len(dset)

            schema_rows.append({
                "year_month": ym,
                "module": mod,
                "filename": csv_path.name,
                "rel_path": csv_path.relative_to(INTERIM_GEIH_DIR).as_posix(),
                "ext_case": csv_path.suffix,
                "encoding": enc,
                "delimiter": delim,
                "n_rows": len(df_str),
                "n_cols": len(cols),
                "cols_added_vs_prev": "|".join(added),
                "cols_removed_vs_prev": "|".join(removed),
                "dtype_changes_vs_prev": "|".join(dtype_changes),
                "key_len_changed_vs_prev": key_len_changed,
                "change_flag": "; ".join(change_flags),
                "has_PERIODO": "PERIODO" in cols,
                "has_MES": "MES" in cols,
                "has_PER": "PER" in cols,
                "has_REGIS": "REGIS" in cols,
                "has_DIRECTORIO": "DIRECTORIO" in cols,
                "has_SECUENCIA_P": "SECUENCIA_P" in cols,
                "has_ORDEN": "ORDEN" in cols,
                "has_HOGAR": "HOGAR" in cols,
                "dir_min_len": k_stats["DIRECTORIO"]["min_len"],
                "dir_max_len": k_stats["DIRECTORIO"]["max_len"],
                "dir_num_min": k_stats["DIRECTORIO"]["num_min"],
                "dir_num_max": k_stats["DIRECTORIO"]["num_max"],
                "dir_non_numeric": k_stats["DIRECTORIO"]["non_numeric"],
                "sec_min_len": k_stats["SECUENCIA_P"]["min_len"],
                "sec_max_len": k_stats["SECUENCIA_P"]["max_len"],
                "sec_num_min": k_stats["SECUENCIA_P"]["num_min"],
                "sec_num_max": k_stats["SECUENCIA_P"]["num_max"],
                "ord_min_len": k_stats["ORDEN"]["min_len"],
                "ord_max_len": k_stats["ORDEN"]["max_len"],
                "ord_num_min": k_stats["ORDEN"]["num_min"],
                "ord_num_max": k_stats["ORDEN"]["num_max"],
                "hog_min_len": k_stats["HOGAR"]["min_len"],
                "hog_max_len": k_stats["HOGAR"]["max_len"],
                "hog_num_min": k_stats["HOGAR"]["num_min"],
                "hog_num_max": k_stats["HOGAR"]["num_max"],
                "dup_3key_str": dup3_str,
                "dup_3key_num": dup3_num,
                "dup_3key_f32": dup3_f32,
                "dup_4key_str": dup4_str,
                "dup_4key_num": dup4_num,
                "dup_4key_f32": dup4_f32,
                "f32_dir_unique_raw": dir_f32_info.get("f32_dir_unique_raw"),
                "f32_dir_unique_f32": dir_f32_info.get("f32_dir_unique_f32"),
                "f32_dir_collisions": dir_f32_info.get("f32_dir_collisions"),
                "f32_dir_max_abs_err": dir_f32_info.get("f32_dir_max_abs_err"),
                "all_columns": "|".join(cols),
                "dtypes_json": json.dumps(dtypes_dict),
            })

        # Merge diagnostics & FEX_C18 consistency
        car = month_dfs_str["caracter"]
        car_keys = pd.DataFrame({k: pd.to_numeric(car[k].str.strip(), errors="coerce") for k in KEY_4 if k in car.columns})
        car_keys["FEX_C18_car"] = pd.to_numeric(car["FEX_C18"].str.strip().str.replace(",", ".", regex=False), errors="coerce")

        for rmod in ("ocupados", "no_ocupados", "fuerza_trabajo"):
            rm = month_dfs_str[rmod]
            has_hogar = "HOGAR" in rm.columns
            r_keys = pd.DataFrame({k: pd.to_numeric(rm[k].str.strip(), errors="coerce") for k in KEY_4 if k in rm.columns})
            fex_present_r = "FEX_C18" in rm.columns
            if fex_present_r:
                r_keys["FEX_C18_r"] = pd.to_numeric(rm["FEX_C18"].str.strip().str.replace(",", ".", regex=False), errors="coerce")

            m3 = car_keys.merge(r_keys, on=KEY_3, how="outer", indicator=True, suffixes=("_l", "_r"))
            vc = m3["_merge"].value_counts()
            n_both = int(vc.get("both", 0))
            n_left_only = int(vc.get("left_only", 0))
            n_right_only = int(vc.get("right_only", 0))

            l_dup = int(car_keys.duplicated(KEY_3).sum())
            r_dup = int(r_keys.duplicated(KEY_3).sum())
            mult = "1:1" if (l_dup == 0 and r_dup == 0) else ("1:m" if l_dup == 0 else ("m:1" if r_dup == 0 else "m:m"))

            hogar_differs = False
            if has_hogar:
                m4 = car_keys.merge(r_keys, on=KEY_4, how="outer", indicator=True, suffixes=("_l", "_r"))
                vc4 = m4["_merge"].value_counts()
                hogar_differs = (
                    int(vc4.get("both", 0)) != n_both
                    or int(vc4.get("left_only", 0)) != n_left_only
                    or int(vc4.get("right_only", 0)) != n_right_only
                )

            both_df = m3[m3["_merge"] == "both"]
            diffs = (both_df["FEX_C18_car"] - both_df["FEX_C18_r"]).abs() if fex_present_r else pd.Series(dtype=float)

            merge_rows.append({
                "year_month": ym,
                "pair": f"caracter_vs_{rmod}",
                "right_module": rmod,
                "n_left_caracter": len(car_keys),
                "n_right_module": len(r_keys),
                "n_both": n_both,
                "n_left_only": n_left_only,
                "n_right_only": n_right_only,
                "pct_right_matched_to_car": round(n_both / len(r_keys) * 100.0, 6) if len(r_keys) else None,
                "pct_car_matched": round(n_both / len(car_keys) * 100.0, 4) if len(car_keys) else None,
                "multiplicity": mult,
                "right_has_HOGAR": has_hogar,
                "hogar_4key_differs": hogar_differs,
                "fex_c18_present_right": fex_present_r,
                "fex_c18_max_abs_diff": float(diffs.max()) if len(diffs) else None,
                "fex_c18_n_diff_gt_1e9": int((diffs > 1e-9).sum()) if len(diffs) else None,
            })

    overlap_rows: list[dict[str, Any]] = []
    for i in range(len(months) - 1):
        ma, mb = months[i], months[i + 1]
        sa, sb = dir_sets_by_month[ma], dir_sets_by_month[mb]
        shared = len(sa & sb)
        overlap_rows.append({
            "period_type": "consecutive_month", "period_a": ma, "period_b": mb,
            "n_unique_a": len(sa), "n_unique_b": len(sb), "n_shared": shared,
            "pct_of_a_in_b": round(shared / len(sa) * 100.0, 4),
            "pct_of_b_in_a": round(shared / len(sb) * 100.0, 4),
            "jaccard_pct": round(shared / len(sa | sb) * 100.0, 4),
            "sum_monthly_unique": None, "within_year_unique_to_sum_ratio": None,
        })
    for yr in ("2024", "2025", "2026"):
        sy, sm = dir_sets_by_year[yr], monthly_unique_sum_by_year[yr]
        overlap_rows.append({
            "period_type": "within_year", "period_a": yr, "period_b": yr,
            "n_unique_a": len(sy), "n_unique_b": len(sy), "n_shared": len(sy),
            "pct_of_a_in_b": 100.0, "pct_of_b_in_a": 100.0, "jaccard_pct": 100.0,
            "sum_monthly_unique": sm, "within_year_unique_to_sum_ratio": round(len(sy) / sm, 6),
        })
    for ya, yb in [("2024", "2025"), ("2025", "2026"), ("2024", "2026")]:
        sa, sb = dir_sets_by_year[ya], dir_sets_by_year[yb]
        shared = len(sa & sb)
        overlap_rows.append({
            "period_type": "year_to_year", "period_a": ya, "period_b": yb,
            "n_unique_a": len(sa), "n_unique_b": len(sb), "n_shared": shared,
            "pct_of_a_in_b": round(shared / len(sa) * 100.0, 4),
            "pct_of_b_in_a": round(shared / len(sb) * 100.0, 4),
            "jaccard_pct": round(shared / len(sa | sb) * 100.0, 4),
            "sum_monthly_unique": None, "within_year_unique_to_sum_ratio": None,
        })

    schema_df = pd.DataFrame(schema_rows)
    overlap_df = pd.DataFrame(overlap_rows)
    merge_df = pd.DataFrame(merge_rows)

    schema_df.to_csv(OUT_TABLES / "08_v1_schema_keys_monthly.csv", index=False)
    overlap_df.to_csv(OUT_TABLES / "08_v1_directorio_overlap.csv", index=False)
    merge_df.to_csv(OUT_TABLES / "08_v1_merge_diagnostics.csv", index=False)

    # Audit parquet dtypes & precision
    pf = pq.ParquetFile(PANEL_PATH)
    pa_schema = pf.schema_arrow
    dir_pa_type = str(pa_schema.field(pa_schema.get_field_index("DIRECTORIO")).type)
    df_pq = pd.read_parquet(PANEL_PATH, columns=["YEAR_MONTH", "DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR"])

    assert int(schema_df["dup_3key_str"].max()) == 0
    assert int(schema_df["dup_3key_f32"].max()) == 0
    assert int(schema_df["f32_dir_collisions"].sum()) == 0
    assert int(merge_df["n_right_only"].max()) == 0
    assert (merge_df["multiplicity"] == "1:1").all()
    assert not merge_df["hogar_4key_differs"].any()
    assert float(merge_df["fex_c18_max_abs_diff"].max()) == 0.0
    assert int(overlap_df.loc[overlap_df["period_type"] == "consecutive_month", "n_shared"].max()) == 0
    assert dir_pa_type == "int64"
    assert int(df_pq.duplicated(["YEAR_MONTH", "DIRECTORIO", "SECUENCIA_P", "ORDEN"]).sum()) == 0

    print(
        f"  [V1] PASS: 132 files audited; DIRECTORIO len=7..7 ({int(schema_df['dir_num_min'].min()):,}..{int(schema_df['dir_num_max'].max()):,}), "
        f"parquet type={dir_pa_type}; 0 duplicates; 100% 1:1 merges; 0 cross-month DIRECTORIO overlap."
    )
    return schema_df, overlap_df, merge_df


# =============================================================================
# VERIFICACION 2: Raw Unmerged Education vs Panel, Pseudo-Cohorts & External
# =============================================================================

def compute_cine11_marco2018(df: pd.DataFrame) -> pd.Series:
    """
    Exact replication of DANE's official SAS syntax for CINE 11 (Marco 2018)
    from sheet 'Código_SAS' in data/external/anex-GEIHFLE-2025.xlsx.
    """
    p3042 = pd.to_numeric(df["P3042"], errors="coerce")
    p3042s1 = pd.to_numeric(df["P3042S1"], errors="coerce")
    p3043 = pd.to_numeric(df["P3043"], errors="coerce")
    educ = p3042 * 100.0 + p3042s1
    # In SAS, missing (.) is smaller than any number, so 'p3043 not > 1' includes NaN and <= 1.
    p3043_not_gt_1 = p3043.isna() | (p3043 <= 1)

    cine = pd.Series(98, index=df.index, dtype="int64")
    c1 = (educ >= 100) & (educ <= 304)
    c2 = (~c1) & (educ >= 305) & (educ <= 403)
    c3 = (~(c1 | c2)) & (educ >= 404) & (educ <= 705) & p3043_not_gt_1
    c4 = (~(c1 | c2 | c3)) & (
        ((educ >= 502) & (educ <= 1028) & (p3043 == 2))
        | ((educ >= 602) & (educ <= 1028) & (p3043 == 3))
        | ((educ >= 704) & (educ <= 1028) & (p3043 == 4))
    )
    c5 = (~(c1 | c2 | c3 | c4)) & (educ >= 802) & (educ <= 1028) & (p3043 == 5)
    c6 = (~(c1 | c2 | c3 | c4 | c5)) & (educ >= 904) & (educ <= 1028) & (p3043 == 6)
    c7 = (~(c1 | c2 | c3 | c4 | c5 | c6)) & (educ >= 1008) & (educ <= 1306) & (p3043 == 7)
    c8 = (~(c1 | c2 | c3 | c4 | c5 | c6 | c7)) & (
        ((educ >= 1102) & (educ <= 1306) & (p3043 == 8))
        | ((educ >= 1204) & (educ <= 1314) & (p3043 == 9))
        | ((educ >= 1306) & (p3043 == 10))
    )
    c99 = (~(c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8)) & ((educ >= 9900) | (p3043 == 99))

    cine.loc[c1] = 1
    cine.loc[c2] = 2
    cine.loc[c3] = 3
    cine.loc[c4] = 4
    cine.loc[c5] = 5
    cine.loc[c6] = 6
    cine.loc[c7] = 7
    cine.loc[c8] = 8
    cine.loc[c99] = 99
    cine.loc[educ.isna()] = -1
    return cine


def run_external_cine11_check_2025() -> pd.DataFrame | None:
    """
    Benchmarks raw unmerged Caracteristicas generales (CINE 11 via P3042, P3042S1, P3043)
    against DANE's official 'Fuerza laboral y educación 2025' annex (anex-GEIHFLE-2025.xlsx)
    for full-year 2024 and 2025 (PET 15+), and evaluates the 2024-2026 Jan-Sep CINE 11
    shift on PET 15+, PET 18+, and Adults 35-60.
    """
    ext_path = EXTERNAL_DIR / "anex-GEIHFLE-2025.xlsx"
    if not ext_path.exists():
        print("  [V2] External check: anex-GEIHFLE-2025.xlsx not found in data/external/ (pending download).")
        return None

    cine_cats = [
        "Ninguno",
        "Educación básica primaria",
        "Educación básica secundaria",
        "Educación media",
        "Educación técnica profesional y tecnológica",
        "Educación universitaria",
        "Postgrado",
        "No informa",
    ]
    map_lbl = {
        1: "Ninguno",
        2: "Educación básica primaria",
        3: "Educación básica secundaria",
        4: "Educación media",
        5: "Educación técnica profesional y tecnológica",
        6: "Educación técnica profesional y tecnológica",
        7: "Educación universitaria",
        8: "Postgrado",
        98: "No informa",
        99: "No informa",
        -1: "Missing",
    }

    # Read official DANE PET 15+ CINE 11 (sum of OCI + DSI + FFT) for 2024 and 2025
    wb = openpyxl.load_workbook(ext_path, read_only=True, data_only=True)
    ws = wb["Nivel CINE 11"]
    rows_xl = list(ws.iter_rows(min_row=1, max_row=45, values_only=True))
    wb.close()
    assert rows_xl[8][15] == 2024 and rows_xl[8][16] == 2025, f"Unexpected year headers: {rows_xl[8][12:18]}"
    dane = {yr: {c: 0.0 for c in cine_cats} for yr in (2024, 2025)}
    for r_idx in list(range(15, 23)) + list(range(25, 33)) + list(range(35, 43)):
        lbl = str(rows_xl[r_idx][0]).strip()
        dane[2024][lbl] += float(rows_xl[r_idx][15])
        dane[2025][lbl] += float(rows_xl[r_idx][16])

    # Load raw unmerged Caracteristicas generales 2024-01..2026-09 (P6040 >= 15)
    req = ["PER", "MES", "P6040", "P3271", "P3042", "P3042S1", "P3043", "FEX_C18"]
    frames = []
    for ym in get_months_2426():
        f_car = find_module_files(INTERIM_GEIH_DIR / ym)["caracter"]
        d, _, _, _ = read_geih_csv_raw(f_car, usecols=req, dtype_str=False)
        d = coerce_numeric_columns(d, req)
        d["PER"] = int(ym[:4])
        d["MES"] = int(ym[5:7])
        frames.append(d[d["P6040"] >= 15])
    raw = pd.concat(frames, ignore_index=True)
    raw["CINE11"] = compute_cine11_marco2018(raw)
    raw["CINE_GRP"] = raw["CINE11"].map(map_lbl)

    out_rows: list[dict[str, Any]] = []
    max_abs_diff_k = 0.0
    for yr in (2024, 2025):
        sub = raw[raw["PER"] == yr]
        tot_raw = float(sub["FEX_C18"].sum()) / 12.0 / 1000.0
        tot_dane = sum(dane[yr].values())
        out_rows.append({
            "block": "dane_benchmark_full_year",
            "universe": "PET_15_plus",
            "period": f"{yr}_Full",
            "cine11_group": "TOTAL_PET_15_plus",
            "raw_pet_k": round(tot_raw, 4),
            "dane_pet_k": round(tot_dane, 4),
            "diff_pet_k": round(tot_raw - tot_dane, 4),
            "raw_share_pct": 100.0,
            "dane_share_pct": 100.0,
            "diff_share_pp": 0.0,
        })
        for c in cine_cats:
            v_raw = float(sub.loc[sub["CINE_GRP"] == c, "FEX_C18"].sum()) / 12.0 / 1000.0
            v_dane = dane[yr][c]
            diff_k = v_raw - v_dane
            max_abs_diff_k = max(max_abs_diff_k, abs(diff_k))
            out_rows.append({
                "block": "dane_benchmark_full_year",
                "universe": "PET_15_plus",
                "period": f"{yr}_Full",
                "cine11_group": c,
                "raw_pet_k": round(v_raw, 4),
                "dane_pet_k": round(v_dane, 4),
                "diff_pet_k": round(diff_k, 4),
                "raw_share_pct": round(v_raw / tot_raw * 100.0, 4),
                "dane_share_pct": round(v_dane / tot_dane * 100.0, 4),
                "diff_share_pp": round(v_raw / tot_raw * 100.0 - v_dane / tot_dane * 100.0, 4),
            })

    assert max_abs_diff_k < 0.002, f"DANE CINE 11 benchmark mismatch: max_abs_diff_k={max_abs_diff_k}"

    # Check Jan-Sep 2024, 2025, 2026 official CINE 11 shift
    for uname, umask in [
        ("PET_15_plus", raw["P6040"] >= 15),
        ("PET_18_plus", raw["P6040"] >= 18),
        ("Adults_35_60", raw["P6040"].between(35, 60)),
    ]:
        for yr in (2024, 2025, 2026):
            s = raw[umask & (raw["PER"] == yr) & (raw["MES"] <= 9)]
            w_tot = float(s["FEX_C18"].sum())
            for glbl, mask_g in (
                [("<= Media (CINE 1-4)", s["CINE11"].isin([1, 2, 3, 4])),
                 ("Superior (CINE 5-8)", s["CINE11"].isin([5, 6, 7, 8]))]
                + [(c, s["CINE_GRP"] == c) for c in cine_cats]
            ):
                w_g = float(s.loc[mask_g, "FEX_C18"].sum())
                out_rows.append({
                    "block": "cine11_jansep_2024_2026",
                    "universe": uname,
                    "period": f"{yr}_Jan_Sep",
                    "cine11_group": glbl,
                    "raw_pet_k": round(w_g / 9.0 / 1000.0, 4),
                    "dane_pet_k": np.nan,
                    "diff_pet_k": np.nan,
                    "raw_share_pct": round(w_g / w_tot * 100.0, 4),
                    "dane_share_pct": np.nan,
                    "diff_share_pp": np.nan,
                })

    ext_df = pd.DataFrame(out_rows)
    ext_df.to_csv(OUT_TABLES / "08_v2_external_check_2025.csv", index=False)
    print(f"  [V2] External DANE CINE 11 check PASS: max |raw - DANE| = {max_abs_diff_k:.4f}k across all 8 categories in 2024 & 2025; saved 08_v2_external_check_2025.csv.")
    return ext_df


def _check_external_2025() -> None:
    run_external_cine11_check_2025()


def _compute_p3042_distribution(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["FEX_C18"] = d["FEX_C18"].astype(np.float64)
    p3042_num = pd.to_numeric(d["P3042"], errors="coerce")
    d["p3042_int"] = np.where(p3042_num.notna(), p3042_num, -1).astype(int)

    group_defs = [
        ("total", "TOTAL", "PET 18+ Total", lambda s: pd.Series(True, index=s.index)),
        ("edu_group4", "primaria", "Primaria (P3042 1-3)", lambda s: s.isin([1, 2, 3])),
        ("edu_group4", "bachillerato", "Bachillerato (P3042 4-6)", lambda s: s.isin([4, 5, 6])),
        ("edu_group4", "tecnica", "Técnica/Tecnológica (P3042 7-9)", lambda s: s.isin([7, 8, 9])),
        ("edu_group4", "universitaria", "Universitaria/Posgrado (P3042 10-13)", lambda s: s.isin([10, 11, 12, 13])),
        ("edu_broad", "le_bachillerato", "<= Bachillerato (P3042 1-6)", lambda s: s.isin([1, 2, 3, 4, 5, 6])),
        ("edu_broad", "superior", "Superior (P3042 7-13)", lambda s: s.isin([7, 8, 9, 10, 11, 12, 13])),
        ("edu_broad", "no_informa", "No informa (P3042 99)", lambda s: s == 99),
        ("edu_broad", "missing_other", "Missing/Other (not in 1-13, 99)", lambda s: ~s.isin(list(range(1, 14)) + [99])),
    ]
    for code in range(1, 14):
        group_defs.append(("p3042_code", f"code_{code:02d}", P3042_LABELS[code].split(". ", 1)[1], (lambda c: (lambda s: s == c))(code)))
    group_defs.append(("p3042_code", "code_99", P3042_LABELS[99].split(". ", 1)[1], lambda s: s == 99))
    group_defs.append(("p3042_code", "code_nan", "Missing / NaN", lambda s: ~s.isin(list(range(1, 14)) + [99])))

    rows: list[dict[str, Any]] = []
    for yr in (2024, 2025, 2026):
        dy = d[d["PER"] == yr]
        w_total = float(dy["FEX_C18"].sum())
        w_valid = float(dy.loc[dy["p3042_int"].isin(list(range(1, 14))), "FEX_C18"].sum())
        for sec, key, lbl, mask_fn in group_defs:
            sub = dy[mask_fn(dy["p3042_int"])]
            w_sum = float(sub["FEX_C18"].sum())
            share_excl99 = np.nan if key in ("TOTAL", "no_informa", "missing_other", "code_99", "code_nan") else (100.0 * w_sum / w_valid)
            rows.append({
                "section": sec, "key": key, "label": lbl, "year": yr,
                "n_unw": int(len(sub)), "pet_k": w_sum / 9.0 / 1000.0,
                "share_pct": 100.0 * w_sum / w_total, "share_excl99_pct": share_excl99,
            })
    return pd.DataFrame(rows)


def _assign_birth_band(birth_yr: pd.Series) -> tuple[pd.Series, pd.Series]:
    group = pd.Series(pd.NA, index=birth_yr.index, dtype="object")
    band = pd.Series(pd.NA, index=birth_yr.index, dtype="object")
    for lbl, lo, hi in ADULT_BANDS:
        m = (birth_yr >= lo) & (birth_yr <= hi)
        group.loc[m], band.loc[m] = "adultos_30plus", lbl
    for lbl, lo, hi in YOUTH_BANDS:
        m = (birth_yr >= lo) & (birth_yr <= hi)
        group.loc[m], band.loc[m] = "jovenes_18_28", lbl
    return group, band


def _merge_band_label(b1: str, b2: str) -> str:
    def bounds(b: str) -> tuple[int | None, int]:
        if b.startswith("<="):
            return (None, int(b[2:]))
        lo, hi = b.split("-")
        return (int(lo), int(hi))

    lo1, hi1 = bounds(b1)
    lo2, hi2 = bounds(b2)
    return f"<={max(hi1, hi2)}" if (lo1 is None or lo2 is None) else f"{min(lo1, lo2)}-{max(hi1, hi2)}"


def run_verificacion_2() -> tuple[pd.DataFrame, pd.DataFrame]:
    print("\n" + "=" * 90)
    print("VERIFICACION 2: RAW UNMERGED EDUCATION vs. PANEL & PSEUDO-COHORT RE-TEST")
    print("=" * 90)

    _check_external_2025()

    req_cols = ["P6040", "P3271", "P3042", "AREA", "CLASE", "FEX_C18", "PER", "MES"]
    raw_frames: list[pd.DataFrame] = []
    for yr in (2024, 2025, 2026):
        for mo in range(1, 10):
            ym = f"{yr}-{mo:02d}"
            f_car = find_module_files(INTERIM_GEIH_DIR / ym)["caracter"]
            df_m, _, _, _ = read_geih_csv_raw(f_car, usecols=req_cols, dtype_str=False)
            df_m = coerce_numeric_columns(df_m, req_cols)
            df_m["PER"] = df_m["PER"].fillna(yr).astype(int)
            df_m["MES"] = df_m["MES"].fillna(mo).astype(int)
            raw_frames.append(df_m[df_m["MES"].between(1, 9) & (df_m["P6040"] >= 18)])

    df_raw = pd.concat(raw_frames, ignore_index=True)

    panel_cols = ["YEAR_MONTH", "PER", "MES", "P6040", "P3271", "P3042", "AREA", "CLASE", "FEX_C18"]
    df_panel = pd.read_parquet(PANEL_PATH, columns=panel_cols)
    df_panel = df_panel[df_panel["PER"].isin([2024, 2025, 2026]) & df_panel["MES"].between(1, 9) & (df_panel["P6040"] >= 18)].copy()

    dist_raw = _compute_p3042_distribution(df_raw)
    dist_pan = _compute_p3042_distribution(df_panel)
    merged = dist_raw.merge(dist_pan, on=["section", "key", "label", "year"], suffixes=("_raw", "_panel"), how="outer")
    merged["diff_n_unw"] = merged["n_unw_raw"] - merged["n_unw_panel"]
    merged["diff_pet_k"] = merged["pet_k_raw"] - merged["pet_k_panel"]
    merged["diff_share_pp"] = merged["share_pct_raw"] - merged["share_pct_panel"]
    merged["diff_share_excl99_pp"] = merged["share_excl99_pct_raw"] - merged["share_excl99_pct_panel"]

    p25 = merged[merged["year"] == 2025].set_index(["section", "key"])
    p26 = merged[merged["year"] == 2026].set_index(["section", "key"])
    chg = pd.DataFrame(index=p26.index)
    chg["d25_26_n_unw_raw"] = p26["n_unw_raw"] - p25["n_unw_raw"]
    chg["d25_26_n_unw_panel"] = p26["n_unw_panel"] - p25["n_unw_panel"]
    chg["d25_26_pet_k_raw"] = p26["pet_k_raw"] - p25["pet_k_raw"]
    chg["d25_26_pet_k_panel"] = p26["pet_k_panel"] - p25["pet_k_panel"]
    chg["d25_26_pet_pct_raw"] = (p26["pet_k_raw"] / p25["pet_k_raw"] - 1.0) * 100.0
    chg["d25_26_pet_pct_panel"] = (p26["pet_k_panel"] / p25["pet_k_panel"] - 1.0) * 100.0
    chg["d25_26_share_pp_raw"] = p26["share_pct_raw"] - p25["share_pct_raw"]
    chg["d25_26_share_pp_panel"] = p26["share_pct_panel"] - p25["share_pct_panel"]
    chg["d25_26_share_excl99_pp_raw"] = p26["share_excl99_pct_raw"] - p25["share_excl99_pct_raw"]
    chg["d25_26_share_excl99_pp_panel"] = p26["share_excl99_pct_panel"] - p25["share_excl99_pct_panel"]
    chg = chg.reset_index()
    chg["year"] = 2026
    merged = merged.merge(chg, on=["section", "key", "year"], how="left")
    merged.to_csv(OUT_TABLES / "08_v2_p3042_raw_vs_panel.csv", index=False)

    assert int(merged["diff_n_unw"].abs().max()) == 0
    assert float(merged["diff_share_pp"].abs().max()) < 1e-12

    # Pseudo-cohort re-test on raw unmerged Caracteristicas 2022-01..2026-09 (Jan-Sep)
    verify_raw_zips_vs_interim([f"{yr}-{mo:02d}" for yr in (2022, 2023) for mo in range(1, 13)], check_sha=False)
    frames_2223: list[pd.DataFrame] = []
    for yr in (2022, 2023):
        for mo in range(1, 10):
            ym = f"{yr}-{mo:02d}"
            f_car = find_module_files(INTERIM_GEIH_DIR / ym)["caracter"]
            df_m, _, _, _ = read_geih_csv_raw(f_car, usecols=req_cols, dtype_str=False)
            df_m = coerce_numeric_columns(df_m, req_cols)
            df_m["PER"] = df_m["PER"].fillna(yr).astype(int)
            df_m["MES"] = df_m["MES"].fillna(mo).astype(int)
            frames_2223.append(df_m[df_m["MES"].between(1, 9) & (df_m["P6040"] >= 18)])

    sub = pd.concat(frames_2223 + [df_raw], ignore_index=True)
    sub["PER"] = sub["PER"].astype(int)
    sub["birth_yr"] = sub["PER"] - sub["P6040"].astype(int)
    sub["cohort_group"], sub["band0"] = _assign_birth_band(sub["birth_yr"])
    sub = sub[sub["cohort_group"].notna()].copy()
    sub["sex0"] = map_sex2(sub["P3271"])
    sub["dom0"] = map_domain3(sub["AREA"], sub["CLASE"])
    sub["is_hs_or_less"] = sub["P3042"].isin([1, 2, 3, 4, 5, 6]).astype(np.float64)

    years = [2022, 2023, 2024, 2025, 2026]
    cnt = (
        sub.groupby(["cohort_group", "band0", "sex0", "dom0", "PER"], sort=False)
        .size().unstack("PER", fill_value=0).reindex(columns=years, fill_value=0).reset_index()
    )
    cnt["band"], cnt["sex"], cnt["dom"], cnt["fusion_stage"] = cnt["band0"], cnt["sex0"], cnt["dom0"], "0_Sin_fusion"
    band_order = {lbl: idx for idx, (lbl, _, _) in enumerate(ADULT_BANDS + YOUTH_BANDS)}
    cnt["band_ord"] = cnt["band0"].map(band_order)

    def make_key(d: pd.DataFrame) -> pd.Series:
        return d["cohort_group"] + "|" + d["band"] + "|" + d["sex"] + "|" + d["dom"]

    def min_n_series(d: pd.DataFrame) -> pd.Series:
        keys = make_key(d)
        return keys.map(d.groupby(keys)[years].sum().min(axis=1)).astype(int)

    min_n_thresh = 250
    init_cells = int(make_key(cnt).nunique())
    for stage_fn in (
        lambda: None,
    ):
        pass
    # Stage 1: resto_urbano + rural -> resto_pais
    mn = min_n_series(cnt)
    gbs = cnt["cohort_group"] + "|" + cnt["band"] + "|" + cnt["sex"]
    s1 = (mn < min_n_thresh) & cnt["dom"].isin(["resto_urbano", "rural"])
    if s1.any():
        m1 = gbs.isin(set(gbs.loc[s1].unique())) & cnt["dom"].isin(["resto_urbano", "rural"])
        cnt.loc[m1, "dom"] = "resto_pais"
        cnt.loc[m1, "fusion_stage"] = "1_Dom_resto_pais"
    st1_cells = int(make_key(cnt).nunique())

    # Stage 2: H + M -> HM
    mn = min_n_series(cnt)
    gbd = cnt["cohort_group"] + "|" + cnt["band"] + "|" + cnt["dom"]
    s2 = mn < min_n_thresh
    if s2.any():
        m2 = gbd.isin(set(gbd.loc[s2].unique()))
        cnt.loc[m2, "sex"] = "HM"
        cnt.loc[m2, "fusion_stage"] = "2_Sexo_HM"
    st2_cells = int(make_key(cnt).nunique())

    # Stage 3: merge adjacent bands if < 250
    while True:
        mn = min_n_series(cnt)
        s3 = mn < min_n_thresh
        if not s3.any():
            break
        yr_sums = cnt.groupby(make_key(cnt))[years].sum().min(axis=1)
        worst_key = yr_sums.loc[make_key(cnt.loc[s3]).unique()].idxmin()
        cg, bd, sx, dm = worst_key.split("|")
        pool_mask = (cnt["cohort_group"] == cg) & (cnt["sex"] == sx) & (cnt["dom"] == dm)
        bip = cnt.loc[pool_mask].groupby("band", as_index=False)["band_ord"].min().sort_values("band_ord").reset_index(drop=True)
        pos = int(bip.index[bip["band"] == bd][0])
        nb_bd = bip.loc[pos + 1, "band"] if pos == 0 else bip.loc[pos - 1, "band"]
        cnt.loc[pool_mask & cnt["band"].isin([bd, nb_bd]), "band"] = _merge_band_label(bd, nb_bd)
        cnt.loc[pool_mask & cnt["band"].isin([bd, nb_bd]), "fusion_stage"] = "3_Band_adj"

    cnt["cohort_id"] = make_key(cnt)
    st3_cells = int(cnt["cohort_id"].nunique())

    sub = sub.merge(
        cnt[["cohort_group", "band0", "sex0", "dom0", "cohort_id", "band", "sex", "dom", "fusion_stage"]],
        on=["cohort_group", "band0", "sex0", "dom0"], how="left",
    )
    sub["w_pet"] = sub["FEX_C18"].astype(np.float64)
    sub["w_hs"] = sub["w_pet"] * sub["is_hs_or_less"]
    panel_2a = (
        sub.groupby(["cohort_id", "cohort_group", "band", "sex", "dom", "fusion_stage", "PER"], as_index=False)
        .agg(n_unw=("w_pet", "size"), w_pet_sum=("w_pet", "sum"), w_hs_sum=("w_hs", "sum"))
    )
    panel_2a["w_pet_mo"] = panel_2a["w_pet_sum"] / 9.0
    panel_2a["s_gt"] = 100.0 * panel_2a["w_hs_sum"] / panel_2a["w_pet_sum"]
    panel_2a["t_rel"] = panel_2a["PER"] - 2022
    panel_2a["is_2026"] = (panel_2a["PER"] == 2026).astype(np.float64)
    w22 = panel_2a[panel_2a["PER"] == 2022].set_index("cohort_id")["w_pet_mo"].rename("w_2022")
    panel_2a = panel_2a.merge(w22, on="cohort_id", how="left")

    def band_bounds(b: str) -> tuple[int, int]:
        if b.startswith("<="):
            return (1900, int(b[2:]))
        lo, hi = b.split("-")
        return (int(lo), int(hi))

    b_lh = panel_2a["band"].apply(band_bounds)
    panel_2a["band_birth_lo"] = [x[0] for x in b_lh]
    panel_2a["band_birth_hi"] = [x[1] for x in b_lh]

    reg_rows = []
    subsets = [
        ("adultos_30plus", "Adultos 30+ en 2022 (birth_yr <= 1992)", panel_2a[panel_2a["cohort_group"] == "adultos_30plus"].copy()),
        ("jovenes_18_28", "Jovenes 18-28 en 2022 (1994 <= birth_yr <= 2004)", panel_2a[panel_2a["cohort_group"] == "jovenes_18_28"].copy()),
        ("adultos_30_65", "Subgrupo adultos 30-65 en 2022 (1957 <= band <= 1992)",
         panel_2a[(panel_2a["cohort_group"] == "adultos_30plus") & (panel_2a["band_birth_lo"] >= 1957)].copy()),
        ("adultos_66plus", "Subgrupo adultos 66+ en 2022 (band <= 1956)",
         panel_2a[(panel_2a["cohort_group"] == "adultos_30plus") & (panel_2a["band_birth_hi"] <= 1956)].copy()),
    ]
    for sub_id, sub_lbl, df_sub in subsets:
        for wt_mode, w_arg in [("weighted_w2022", df_sub["w_2022"]), ("unweighted_OLS", None)]:
            if w_arg is not None:
                mod = smf.wls("s_gt ~ t_rel + is_2026 + C(cohort_id)", data=df_sub, weights=w_arg).fit(
                    cov_type="cluster", cov_kwds={"groups": df_sub["cohort_id"]}
                )
            else:
                mod = smf.ols("s_gt ~ t_rel + is_2026 + C(cohort_id)", data=df_sub).fit(
                    cov_type="cluster", cov_kwds={"groups": df_sub["cohort_id"]}
                )
            means = {
                yr: float(np.average(df_sub.loc[df_sub["PER"] == yr, "s_gt"], weights=df_sub.loc[df_sub["PER"] == yr, "w_2022"]))
                if w_arg is not None else float(df_sub.loc[df_sub["PER"] == yr, "s_gt"].mean())
                for yr in years
            }
            reg_rows.append({
                "subset": sub_id, "subset_label": sub_lbl, "weighting": wt_mode,
                "n_obs": int(mod.nobs), "n_cohorts": int(df_sub["cohort_id"].nunique()),
                "theta_trend_pp_yr": float(mod.params["t_rel"]), "se_theta": float(mod.bse["t_rel"]), "p_theta": float(mod.pvalues["t_rel"]),
                "beta_jump_2026_pp": float(mod.params["is_2026"]), "se_beta_2026": float(mod.bse["is_2026"]), "p_beta_2026": float(mod.pvalues["is_2026"]),
                "r2_full": float(mod.rsquared),
                "mean_s_2022_pct": means[2022], "mean_s_2023_pct": means[2023], "mean_s_2024_pct": means[2024],
                "mean_s_2025_pct": means[2025], "mean_s_2026_pct": means[2026],
                "diff_2026_minus_2025_pp": means[2026] - means[2025],
                "initial_cells_total": init_cells, "after_stage1_cells": st1_cells,
                "after_stage2_cells": st2_cells, "after_stage3_final_cohorts": st3_cells,
                "min_n_unw": int(df_sub["n_unw"].min()),
            })

    raw_reg = pd.DataFrame(reg_rows)
    ref_reg = pd.read_csv(REF_2A_REG_PATH)
    comp = raw_reg.merge(ref_reg, on=["subset", "subset_label", "weighting"], suffixes=("_raw", "_panel"), how="outer")
    for col in (
        "n_obs", "n_cohorts", "min_n_unw", "theta_trend_pp_yr", "se_theta", "p_theta",
        "beta_jump_2026_pp", "se_beta_2026", "p_beta_2026", "r2_full",
        "mean_s_2022_pct", "mean_s_2023_pct", "mean_s_2024_pct", "mean_s_2025_pct", "mean_s_2026_pct", "diff_2026_minus_2025_pp",
    ):
        comp[f"diff_{col}"] = comp[f"{col}_raw"] - comp[f"{col}_panel"]
    comp.to_csv(OUT_TABLES / "08_v2_pseudocohorts_raw_vs_panel.csv", index=False)

    assert float(comp["diff_beta_jump_2026_pp"].abs().max()) < 1e-10
    assert float(comp["diff_theta_trend_pp_yr"].abs().max()) < 1e-10
    b3065 = float(comp.loc[(comp["subset"] == "adultos_30_65") & (comp["weighting"] == "weighted_w2022"), "beta_jump_2026_pp_raw"].iloc[0])
    assert abs(b3065 - (-1.551014)) < 1e-4

    _plot_v2_chart(merged)
    print(f"  [V2] PASS: Raw vs Panel max |diff| = {float(merged['diff_share_pp'].abs().max()):.2e} pp; pseudo-cohort adultos_30_65 beta_2026 = {b3065:.4f} pp (exact match to Step 7).")
    return merged, comp


def _plot_v2_chart(p3042_df: pd.DataFrame) -> None:
    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(13.2, 6.2), facecolor=CREAM, gridspec_kw={"width_ratios": [1.0, 1.25]})
    fig.subplots_adjust(left=0.06, right=0.97, top=0.76, bottom=0.14, wspace=0.38)

    fig.text(0.06, 0.945, "VERIFICACIÓN 2 · AUDITORÍA DE COMPOSICIÓN EDUCATIVA (P3042)", fontsize=8.5, fontweight="bold", color=MUTED, ha="left", va="top")
    fig.text(0.06, 0.902, "Los CSV crudos sin empalme replican al panel con diferencia cero en PET 18+", fontsize=13.4, fontweight="bold", color=TEXT, ha="left", va="top")
    fig.text(0.06, 0.842, "Ene.–sep. 2024–2026, población de 18 años o más (FEX_C18). Izquierda: estructura por 4 grupos. Derecha: cambio 2025→2026 por código P3042.", fontsize=9.4, color=SUB, ha="left", va="top")
    fig.text(0.06, 0.032, "Fuente: DANE, microdatos GEIH (Características generales sin empalme vs. geih_panel.parquet, ene.–sep. 2024–2026). Diferencia máx. = 0,000000 pp.", fontsize=7.8, color=MUTED, ha="left", va="bottom")
    fig.text(0.97, 0.032, "@ordnungsrahmen", fontsize=8.4, fontweight="bold", color=MUTED, ha="right", va="bottom")

    clean_ax(ax_a, zero_line=False)
    grp_specs = [("bachillerato", "Bachillerato (4–6)", NAVY), ("primaria", "Primaria (1–3)", SLATE),
                 ("universitaria", "Universitaria (10–13)", TEAL), ("tecnica", "Técnica/Tecnol. (7–9)", AMBER)]
    x_pos = np.array([0, 1, 2], dtype=float)
    ax_a.axvspan(1.65, 2.35, color=SHADE, alpha=0.55, zorder=0)
    g4 = p3042_df[p3042_df["section"] == "edu_group4"].copy()
    for key, lbl, col in grp_specs:
        sub = g4[g4["key"] == key].sort_values("year")
        y_raw = sub["share_pct_raw"].to_numpy()
        y_pan = sub["share_pct_panel"].to_numpy()
        ax_a.plot(x_pos, y_raw, color=col, lw=2.3, marker="o", markersize=6.0, zorder=3)
        ax_a.plot(x_pos, y_pan, color=col, lw=1.3, ls="--", marker="o", markersize=9.2, markerfacecolor="none", markeredgewidth=1.4, zorder=4)
        dy_26 = y_raw[-1] - y_raw[-2]
        off_y = 0.5 if key == "primaria" else (-0.8 if key == "universitaria" else 0.0)
        ax_a.text(2.08, y_raw[-1] + off_y, f"{lbl}\n{fmt_es(y_raw[-1], 2)}% ({fmt_es(dy_26, 2, sign=True)} pp)", fontsize=8.0, fontweight="bold", color=col, va="center", ha="left")
        ax_a.text(-0.08, y_raw[0], f"{fmt_es(y_raw[0], 1)}%", fontsize=7.8, color=col, va="center", ha="right")

    ax_a.plot([], [], color=TEXT, lw=2.2, marker="o", markersize=5.5, label="CSV crudo (sin empalme)")
    ax_a.plot([], [], color=TEXT, lw=1.2, ls="--", marker="o", markersize=8.5, markerfacecolor="none", markeredgewidth=1.3, label="geih_panel.parquet")
    ax_a.legend(loc="upper left", frameon=False, fontsize=8.0, handlelength=2.2, labelcolor=SUB)
    ax_a.set_xticks(x_pos)
    ax_a.set_xticklabels(["Ene–Sep\n2024", "Ene–Sep\n2025", "Ene–Sep\n2026"])
    ax_a.set_xlim(-0.42, 3.38)
    ax_a.set_ylim(5, 48)
    ax_a.set_ylabel("Participación en PET 18+ (%)", fontsize=9.2, color=SUB)
    ax_a.set_title("A. Participación PET 18+ (2024–2026): crudo vs. panel", fontsize=10.3, fontweight="bold", color=TEXT, loc="left", pad=10)

    ax_b.set_facecolor(CREAM)
    for sp in ("top", "right", "bottom"):
        ax_b.spines[sp].set_visible(False)
    ax_b.spines["left"].set_color(GRID)
    ax_b.spines["left"].set_linewidth(0.9)
    ax_b.tick_params(axis="x", colors=SUB, labelsize=8.8, length=0, pad=5)
    ax_b.tick_params(axis="y", colors=TEXT, labelsize=8.2, length=0, pad=5)
    ax_b.xaxis.grid(True, color=GRID, linewidth=0.7, linestyle="-")
    ax_b.set_axisbelow(True)
    ax_b.axvline(0.0, color=SLATE, linewidth=0.95, zorder=2)

    codes_order = [f"code_{c:02d}" for c in range(1, 14)] + ["code_99"]
    c26 = p3042_df[(p3042_df["section"] == "p3042_code") & (p3042_df["year"] == 2026)].set_index("key").reindex(codes_order).dropna(subset=["d25_26_share_pp_raw"])
    y_idx = np.arange(len(c26))[::-1]
    vals_raw = c26["d25_26_share_pp_raw"].to_numpy()
    vals_pan = c26["d25_26_share_pp_panel"].to_numpy()
    ax_b.barh(y_idx, vals_raw, height=0.64, color=[NAVY if v >= 0 else RED for v in vals_raw], alpha=0.88, zorder=3, label="CSV crudo")
    ax_b.scatter(vals_pan, y_idx, color=TEXT, facecolors=CREAM, edgecolors=TEXT, s=26, linewidths=1.2, zorder=4, label="Panel (idéntico)")
    ax_b.set_yticks(y_idx)
    ax_b.set_yticklabels([P3042_SHORT_LABELS[int(k.split("_")[1])] for k in c26.index])
    for yi, vr in zip(y_idx, vals_raw):
        ha = "left" if vr >= 0 else "right"
        pad = 0.035 if vr >= 0 else -0.035
        ax_b.text(vr + pad, yi, fmt_es(vr, 2, sign=True, suffix=" pp"), va="center", ha=ha, fontsize=7.7, fontweight="bold", color=NAVY if vr >= 0 else RED)
    ax_b.set_xlim(min(float(vals_raw.min()), -0.8) - 0.35, max(float(vals_raw.max()), 0.8) + 0.38)
    ax_b.set_xlabel("Cambio en participación PET 18+ (puntos porcentuales, 2025 → 2026)", fontsize=9.0, color=SUB)
    ax_b.set_title("B. Cambio 2025→2026 por código P3042 (ene.–sep.)", fontsize=10.3, fontweight="bold", color=TEXT, loc="left", pad=10)
    ax_b.legend(loc="lower right", frameon=False, fontsize=8.0, labelcolor=SUB)
    fig.savefig(OUT_CHARTS / "08_v2_p3042_raw_vs_panel.png", dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)


# =============================================================================
# VERIFICACION 3: Monthly Series (Ages 35-60, Codes, Domains, 23 Cities, Scan)
# =============================================================================

def _compute_hs_stats(sub: pd.DataFrame) -> dict[str, Any]:
    w = sub["FEX_C18"].to_numpy(dtype=np.float64)
    p3042 = sub["P3042"].to_numpy(dtype=np.float64)
    valid_mask = np.isin(p3042, np.arange(1, 14))
    hs_mask = np.isin(p3042, np.arange(1, 7))
    n_total = int(len(sub))
    n_valid = int(valid_mask.sum())
    fex_total = float(w.sum())
    fex_valid = float(w[valid_mask].sum())
    fex_hs = float(w[hs_mask].sum())
    return {
        "n_total": n_total, "n_valid": n_valid, "n_99_na": int((~valid_mask).sum()),
        "fex_total": fex_total, "fex_valid": fex_valid, "fex_hs": fex_hs,
        "hs_w_pct": 100.0 * fex_hs / fex_total if fex_total > 0 else np.nan,
        "hs_w_excl99_pct": 100.0 * fex_hs / fex_valid if fex_valid > 0 else np.nan,
        "hs_unw_pct": 100.0 * float(hs_mask.sum()) / n_total if n_total > 0 else np.nan,
        "hs_unw_excl99_pct": 100.0 * float(hs_mask.sum()) / n_valid if n_valid > 0 else np.nan,
    }


def _scan_structural_breaks(df_m: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    d = df_m.sort_values("t").reset_index(drop=True).copy()
    d["qtr"] = ((d["MES"] - 1) // 3) + 1
    d["t2"] = d["t"] ** 2
    m_lin = smf.ols("raw_hs_w_pct ~ t", data=d).fit()
    m_quad = smf.ols("raw_hs_w_pct ~ t + t2", data=d).fit()
    m_lin_q = smf.ols("raw_hs_w_pct ~ t + C(qtr)", data=d).fit()
    m_lin_m = smf.ols("raw_hs_w_pct ~ t + C(MES)", data=d).fit()

    rows = []
    for t_star in d[(d["YEAR_MONTH"] >= "2024-07") & (d["YEAR_MONTH"] <= "2026-06")]["t"].tolist():
        ym_star = d.loc[d["t"] == t_star, "YEAR_MONTH"].iloc[0]
        d["step"] = (d["t"] >= t_star).astype(float)
        d["post_slope"] = d["step"] * (d["t"] - t_star)
        mA = smf.ols("raw_hs_w_pct ~ t + step", data=d).fit()
        mB = smf.ols("raw_hs_w_pct ~ t + step + C(qtr)", data=d).fit()
        mC = smf.ols("raw_hs_w_pct ~ t + step + C(MES)", data=d).fit()
        mE = smf.ols("raw_hs_w_pct ~ t + step + post_slope", data=d).fit()
        f_chow, p_chow, _ = mE.compare_f_test(m_lin)
        f_stepA, _, _ = mA.compare_f_test(m_lin)
        f_stepB, _, _ = mB.compare_f_test(m_lin_q)
        f_stepC, _, _ = mC.compare_f_test(m_lin_m)
        rows.append({
            "break_month": ym_star, "t_star": int(t_star),
            "A_d": float(mA.params["step"]), "A_se": float(mA.bse["step"]), "A_t": float(mA.tvalues["step"]),
            "A_p": float(mA.pvalues["step"]), "A_F": float(f_stepA), "A_slope": float(mA.params["t"]),
            "A_R2": float(mA.rsquared), "A_AIC": float(mA.aic), "A_BIC": float(mA.bic),
            "B_d": float(mB.params["step"]), "B_t": float(mB.tvalues["step"]), "B_p": float(mB.pvalues["step"]),
            "B_F": float(f_stepB), "B_R2": float(mB.rsquared), "B_AIC": float(mB.aic),
            "C_d": float(mC.params["step"]), "C_t": float(mC.tvalues["step"]), "C_p": float(mC.pvalues["step"]),
            "C_F": float(f_stepC), "C_R2": float(mC.rsquared), "C_AIC": float(mC.aic),
            "E_d1": float(mE.params["step"]), "E_d2": float(mE.params["post_slope"]),
            "E_Chow_F": float(f_chow), "E_Chow_p": float(p_chow), "E_R2": float(mE.rsquared),
        })

    d12 = d.dropna(subset=["raw_hs_w_yoy_pp"]).copy()
    d12_rows = []
    for t_star in d12[(d12["YEAR_MONTH"] >= "2025-04") & (d12["YEAR_MONTH"] <= "2026-06")]["t"].tolist():
        ym_star = d12.loc[d12["t"] == t_star, "YEAR_MONTH"].iloc[0]
        d12["step"] = (d12["t"] >= t_star).astype(float)
        mD0 = smf.ols("raw_hs_w_yoy_pp ~ step", data=d12).fit()
        mD1 = smf.ols("raw_hs_w_yoy_pp ~ t + step", data=d12).fit()
        d12_rows.append({
            "break_month": ym_star, "t_star": int(t_star),
            "D0_d": float(mD0.params["step"]), "D0_t": float(mD0.tvalues["step"]), "D0_p": float(mD0.pvalues["step"]),
            "D1_d": float(mD1.params["step"]), "D1_t": float(mD1.tvalues["step"]), "D1_p": float(mD1.pvalues["step"]),
        })

    return pd.DataFrame(rows), {
        "lin": {"slope": float(m_lin.params["t"]), "R2": float(m_lin.rsquared), "AIC": float(m_lin.aic), "BIC": float(m_lin.bic)},
        "quad": {"t2_p": float(m_quad.pvalues["t2"]), "R2": float(m_quad.rsquared), "AIC": float(m_quad.aic)},
        "d12_scan": pd.DataFrame(d12_rows),
    }


def run_verificacion_3(months: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    print("\n" + "=" * 90)
    print("VERIFICACION 3: MONTHLY SERIES 2024-01 TO 2026-09 (AGES 35-60, CODES, DOMAINS, 23 CITIES)")
    print("=" * 90)

    req = ["PER", "MES", "AREA", "CLASE", "FEX_C18", "P6040", "P3042"]
    panel_df = pd.read_parquet(PANEL_PATH, columns=["YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "FEX_C18", "P6040", "P3042"])
    panel_35_60 = panel_df[(panel_df["P6040"] >= 35) & (panel_df["P6040"] <= 60)].copy()

    hs_rows, code_rows, geo_rows, raw_35_60_all = [], [], [], []
    area_non_c1 = 0

    for t_idx, ym in enumerate(months):
        f_car = find_module_files(INTERIM_GEIH_DIR / ym)["caracter"]
        df_raw, _, _, _ = read_geih_csv_raw(f_car, usecols=req, dtype_str=False)
        df_raw = coerce_numeric_columns(df_raw, req)
        sub_raw = df_raw[(df_raw["P6040"] >= 35) & (df_raw["P6040"] <= 60)].copy()
        sub_raw["YEAR_MONTH"] = ym
        per_val, mes_val = int(ym[:4]), int(ym[5:7])
        area_non_c1 += int(((sub_raw["AREA"].isin(CITIES_23)) & (sub_raw["CLASE"] != 1)).sum())
        raw_35_60_all.append(sub_raw[["YEAR_MONTH", "PER", "MES", "AREA", "CLASE", "FEX_C18", "P3042"]])

        st_raw = _compute_hs_stats(sub_raw)
        st_pan = _compute_hs_stats(panel_35_60[panel_35_60["YEAR_MONTH"] == ym])
        hs_rows.append({
            "YEAR_MONTH": ym, "PER": per_val, "MES": mes_val, "t": t_idx,
            "raw_n_total": st_raw["n_total"], "raw_n_valid": st_raw["n_valid"], "raw_n_99_na": st_raw["n_99_na"],
            "raw_fex_total": st_raw["fex_total"], "raw_fex_hs": st_raw["fex_hs"],
            "raw_hs_w_pct": st_raw["hs_w_pct"], "raw_hs_w_excl99_pct": st_raw["hs_w_excl99_pct"],
            "raw_hs_unw_pct": st_raw["hs_unw_pct"], "raw_hs_unw_excl99_pct": st_raw["hs_unw_excl99_pct"],
            "panel_n_total": st_pan["n_total"], "panel_n_valid": st_pan["n_valid"], "panel_n_99_na": st_pan["n_99_na"],
            "panel_fex_total": st_pan["fex_total"], "panel_fex_hs": st_pan["fex_hs"],
            "panel_hs_w_pct": st_pan["hs_w_pct"], "panel_hs_w_excl99_pct": st_pan["hs_w_excl99_pct"],
            "panel_hs_unw_pct": st_pan["hs_unw_pct"], "panel_hs_unw_excl99_pct": st_pan["hs_unw_excl99_pct"],
            "diff_raw_minus_panel_pp": st_raw["hs_w_pct"] - st_pan["hs_w_pct"],
            "diff_n": st_raw["n_total"] - st_pan["n_total"],
        })

        tot_fex, tot_n = float(sub_raw["FEX_C18"].sum()), len(sub_raw)
        for code in list(range(1, 14)) + [99]:
            cmask = sub_raw["P3042"] == code
            c_n, c_fex = int(cmask.sum()), float(sub_raw.loc[cmask, "FEX_C18"].sum())
            code_rows.append({
                "YEAR_MONTH": ym, "PER": per_val, "MES": mes_val, "t": t_idx,
                "P3042": code, "label": P3042_SHORT_LABELS[code],
                "n_unweighted": c_n, "total_n": tot_n, "fex_sum": c_fex, "total_fex_sum": tot_fex,
                "share_w_pct": 100.0 * c_fex / tot_fex, "share_unw_pct": 100.0 * c_n / tot_n,
            })

        dom_masks = {
            ("domain", "23_ciudades", "23 Ciudades (Cabeceras)"): (sub_raw["CLASE"] == 1) & (sub_raw["AREA"].isin(CITIES_23)),
            ("domain", "resto_urbano", "Resto Urbano"): (sub_raw["CLASE"] == 1) & (~sub_raw["AREA"].isin(CITIES_23)),
            ("domain", "rural", "Rural"): sub_raw["CLASE"] == 2,
        }
        for (gtype, gcode, gname), msk in dom_masks.items():
            st = _compute_hs_stats(sub_raw[msk])
            geo_rows.append({
                "YEAR_MONTH": ym, "PER": per_val, "MES": mes_val, "t": t_idx,
                "geo_type": gtype, "geo_code": gcode, "geo_name": gname,
                "n_unweighted": st["n_total"], "fex_total": st["fex_total"], "fex_hs": st["fex_hs"],
                "hs_w_pct": st["hs_w_pct"], "hs_w_excl99_pct": st["hs_w_excl99_pct"], "hs_unw_pct": st["hs_unw_pct"],
            })
        for city_code, city_name in sorted(CITIES_23_NAMES.items()):
            st = _compute_hs_stats(sub_raw[(sub_raw["CLASE"] == 1) & (sub_raw["AREA"] == city_code)])
            geo_rows.append({
                "YEAR_MONTH": ym, "PER": per_val, "MES": mes_val, "t": t_idx,
                "geo_type": "city", "geo_code": str(city_code), "geo_name": city_name,
                "n_unweighted": st["n_total"], "fex_total": st["fex_total"], "fex_hs": st["fex_hs"],
                "hs_w_pct": st["hs_w_pct"], "hs_w_excl99_pct": st["hs_w_excl99_pct"], "hs_unw_pct": st["hs_unw_pct"],
            })

    assert area_non_c1 == 0
    hs_df = pd.DataFrame(hs_rows).sort_values("t").reset_index(drop=True)
    hs_df["raw_hs_w_mom_pp"] = hs_df["raw_hs_w_pct"].diff(1)
    hs_df["raw_hs_w_yoy_pp"] = hs_df["raw_hs_w_pct"].diff(12)
    hs_df["panel_hs_w_mom_pp"] = hs_df["panel_hs_w_pct"].diff(1)
    hs_df["panel_hs_w_yoy_pp"] = hs_df["panel_hs_w_pct"].diff(12)

    codes_df = pd.DataFrame(code_rows).sort_values(["t", "P3042"]).reset_index(drop=True)
    geo_df = pd.DataFrame(geo_rows).sort_values(["geo_type", "geo_code", "t"]).reset_index(drop=True)
    geo_df["mom_pp"] = geo_df.groupby(["geo_type", "geo_code"])["hs_w_pct"].diff(1)
    geo_df["yoy_pp"] = geo_df.groupby(["geo_type", "geo_code"])["hs_w_pct"].diff(12)

    hs_df.to_csv(OUT_TABLES / "08_v3_monthly_35_60_hs.csv", index=False, float_format="%.6f")
    codes_df.to_csv(OUT_TABLES / "08_v3_monthly_35_60_codes.csv", index=False, float_format="%.6f")
    geo_df.to_csv(OUT_TABLES / "08_v3_monthly_35_60_domains_cities.csv", index=False, float_format="%.6f")

    assert float(hs_df["diff_raw_minus_panel_pp"].abs().max()) < 1e-12
    assert int(hs_df["diff_n"].abs().max()) == 0

    scan_df, baselines = _scan_structural_breaks(hs_df)
    best_A = scan_df.loc[scan_df["A_t"].abs().idxmax()]
    break_ym = str(best_A["break_month"])
    break_t = int(best_A["t_star"])
    assert break_ym == "2026-01", f"Expected break at 2026-01, got {break_ym}"

    raw_all = pd.concat(raw_35_60_all, ignore_index=True)
    js25 = raw_all[(raw_all["PER"] == 2025) & (raw_all["MES"] <= 9)]
    js26 = raw_all[(raw_all["PER"] == 2026) & (raw_all["MES"] <= 9)]
    code_summary = pd.DataFrame({
        "P3042": list(range(1, 14)) + [99],
        "label": [P3042_SHORT_LABELS[c] for c in list(range(1, 14)) + [99]],
        "jansep25_pct": [100.0 * float(js25.loc[js25["P3042"] == c, "FEX_C18"].sum()) / float(js25["FEX_C18"].sum()) for c in list(range(1, 14)) + [99]],
        "jansep26_pct": [100.0 * float(js26.loc[js26["P3042"] == c, "FEX_C18"].sum()) / float(js26["FEX_C18"].sum()) for c in list(range(1, 14)) + [99]],
    })
    code_summary["diff_25_to_26_pp"] = code_summary["jansep26_pct"] - code_summary["jansep25_pct"]

    geo_sum_rows = []
    for (gtype, gcode, gname), grp in geo_df.groupby(["geo_type", "geo_code", "geo_name"], sort=False):
        j25 = grp[(grp["PER"] == 2025) & (grp["MES"] <= 9)]
        j26 = grp[(grp["PER"] == 2026) & (grp["MES"] <= 9)]
        p25 = 100.0 * j25["fex_hs"].sum() / j25["fex_total"].sum()
        p26 = 100.0 * j26["fex_hs"].sum() / j26["fex_total"].sum()
        geo_sum_rows.append({"geo_type": gtype, "geo_code": gcode, "geo_name": gname, "diff_25_to_26_pp": p26 - p25})
    geo_sum_df = pd.DataFrame(geo_sum_rows)

    _plot_v3_charts(hs_df, codes_df, code_summary, geo_df, geo_sum_df, best_A, baselines, break_ym, break_t)
    print(f"  [V3] PASS: Break at {break_ym} (d={best_A['A_d']:+.4f} pp, t={best_A['A_t']:+.3f}); max |raw - panel| = {hs_df['diff_raw_minus_panel_pp'].abs().max():.2e} pp.")
    return hs_df, codes_df, geo_df


def _plot_v3_charts(
    hs_df: pd.DataFrame,
    codes_df: pd.DataFrame,
    code_summary: pd.DataFrame,
    geo_df: pd.DataFrame,
    geo_sum_df: pd.DataFrame,
    best_A: pd.Series,
    baselines: dict[str, Any],
    break_ym: str,
    break_t: int,
) -> None:
    dates = pd.to_datetime(hs_df["YEAR_MONTH"] + "-01")
    break_dt = pd.to_datetime(break_ym + "-01")
    post_end_dt = dates.iloc[-1] + pd.Timedelta(days=15)

    # Chart 1: Monthly HS raw vs panel + MoM / YoY
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.5, 6.9), facecolor=CREAM, gridspec_kw={"height_ratios": [2.2, 1.15], "hspace": 0.34}, sharex=True)
    fig.subplots_adjust(left=0.08, right=0.96, top=0.78, bottom=0.11)
    fig.text(0.08, 0.955, "VERIFICACIÓN 3 · SERIE MENSUAL DE ESCOLARIDAD (35–60 AÑOS)", fontsize=8.3, fontweight="bold", color=MUTED, ha="left", va="top")
    fig.text(0.08, 0.922, f"Quiebre estructural en {break_ym}: adultos de 35–60 años con ≤ bachillerato", fontsize=13.2, fontweight="bold", color=TEXT, ha="left", va="top")
    fig.text(0.08, 0.866, "Participación mensual ponderada (FEX_C18) en Características generales crudas vs. panel unificado (2024-01 a 2026-09).", fontsize=9.5, color=SUB, ha="left", va="top")
    fig.text(0.08, 0.025, "Fuente: DANE GEIH (Características generales sin fusionar y geih_panel.parquet). Universo: personas de 35–60 años (P6040). P3042 ∈ {1..6}.", fontsize=7.6, color=MUTED, ha="left", va="bottom")
    fig.text(0.96, 0.025, "@ordnungsrahmen", fontsize=8.4, fontweight="bold", color=MUTED, ha="right", va="bottom")

    clean_ax(ax1, zero_line=False)
    ax1.axvspan(break_dt - pd.Timedelta(days=15), post_end_dt, color=SHADE, alpha=0.65, zorder=1)
    ax1.axvline(break_dt - pd.Timedelta(days=15), color=RED, linestyle="--", linewidth=1.35, zorder=2)
    ax1.plot(dates, hs_df["raw_hs_w_pct"], color=NAVY, lw=2.5, marker="o", markersize=4.2, label="Crudo (Características generales)", zorder=4)
    ax1.plot(dates, hs_df["panel_hs_w_pct"], color=AMBER, lw=1.6, linestyle=":", marker="x", markersize=4.5, label="Panel (geih_panel.parquet)", zorder=5)

    d_fit = hs_df.copy()
    d_fit["step"] = (d_fit["t"] >= break_t).astype(float)
    y_hat = smf.ols("raw_hs_w_pct ~ t + step", data=d_fit).fit().predict(d_fit)
    ax1.plot(dates[:break_t], y_hat.iloc[:break_t], color=SLATE, lw=1.3, linestyle="-.", alpha=0.85, label="Tendencia + escalón ajustado (MCO)", zorder=3)
    ax1.plot(dates[break_t:], y_hat.iloc[break_t:], color=SLATE, lw=1.3, linestyle="-.", alpha=0.85, zorder=3)
    ax1.set_title("A. Porcentaje de adultos (35–60) con ≤ bachillerato (crudo vs. panel)", fontsize=10.2, fontweight="bold", loc="left", pad=6, color=TEXT)
    ax1.set_ylabel("% con ≤ bachillerato", fontsize=9.0, color=SUB)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.1f}%"))
    ax1.legend(loc="lower left", frameon=True, facecolor=CREAM, edgecolor=GRID, fontsize=8.3)
    ax1.text(
        0.985, 0.94,
        f"Quiebre sup-Wald: {break_ym}\nEscalón d = {fmt_es(best_A['A_d'], 2, sign=True)} pp (t = {fmt_es(best_A['A_t'], 2)})\n"
        f"Pendiente lineal: {fmt_es(best_A['A_slope'], 3, sign=True)} pp/mes\nR² escalón = {best_A['A_R2']:.3f} vs. lineal = {baselines['lin']['R2']:.3f}",
        transform=ax1.transAxes, ha="right", va="top", fontsize=8.1,
        bbox=dict(boxstyle="round,pad=0.38", facecolor=CREAM, edgecolor=RED, lw=0.9), zorder=6,
    )

    clean_ax(ax2, zero_line=True)
    ax2.axvspan(break_dt - pd.Timedelta(days=15), post_end_dt, color=SHADE, alpha=0.65, zorder=1)
    ax2.axvline(break_dt - pd.Timedelta(days=15), color=RED, linestyle="--", linewidth=1.35, zorder=2)
    ax2.bar(dates, hs_df["raw_hs_w_mom_pp"].fillna(0), width=18, color=[RED if ym == break_ym else PALE for ym in hs_df["YEAR_MONTH"]], alpha=0.88, label="Variación mensual (Δm, pp)", zorder=3)
    valid_yoy = hs_df["raw_hs_w_yoy_pp"].notna()
    ax2.plot(dates[valid_yoy], hs_df.loc[valid_yoy, "raw_hs_w_yoy_pp"], color=NAVY, lw=2.0, marker="o", markersize=3.5, label="Variación interanual (Δ₁₂, pp)", zorder=4)
    jump_mom = float(hs_df.loc[hs_df["YEAR_MONTH"] == break_ym, "raw_hs_w_mom_pp"].iloc[0])
    ax2.annotate(f"{break_ym}: {fmt_es(jump_mom, 2, sign=True)} pp", xy=(break_dt, jump_mom), xytext=(break_dt - pd.Timedelta(days=190), -3.35),
                 fontsize=8.2, fontweight="bold", color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=1.0),
                 bbox=dict(boxstyle="round,pad=0.2", facecolor=CREAM, edgecolor="none", alpha=0.85), zorder=6)
    ax2.set_title("B. Variación mensual (Δm) e interanual (Δ₁₂) en puntos porcentuales", fontsize=10.2, fontweight="bold", loc="left", pad=6, color=TEXT)
    ax2.set_ylabel("Cambio (pp)", fontsize=9.0, color=SUB)
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt_es(x, 1, sign=True)))
    ax2.legend(loc="lower left", frameon=True, facecolor=CREAM, edgecolor=GRID, fontsize=8.3, ncol=2)
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax2.set_xlim(dates.iloc[0] - pd.Timedelta(days=20), post_end_dt)
    fig.savefig(OUT_CHARTS / "08_v3_monthly_hs_raw_vs_panel.png", dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)

    # Chart 2: Code-by-code evolution & shifts
    wide_codes = codes_df.pivot(index="YEAR_MONTH", columns="P3042", values="share_w_pct")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 5.6), facecolor=CREAM, gridspec_kw={"width_ratios": [1.35, 1.0], "wspace": 0.34})
    fig.subplots_adjust(left=0.06, right=0.97, top=0.75, bottom=0.14)
    fig.text(0.06, 0.945, "VERIFICACIÓN 3 · COMPOSICIÓN POR CÓDIGO P3042 (35–60 AÑOS)", fontsize=8.3, fontweight="bold", color=MUTED, ha="left", va="top")
    fig.text(0.06, 0.905, "Desplazamiento intra-educativo: qué códigos P3042 pierden y cuáles ganan", fontsize=13.0, fontweight="bold", color=TEXT, ha="left", va="top")
    fig.text(0.06, 0.848, "Evolución mensual de los códigos con mayor movimiento (Panel A) y cambio Ene–Sep 2025 → 2026 por código (Panel B).", fontsize=9.4, color=SUB, ha="left", va="top")
    fig.text(0.06, 0.025, "Fuente: DANE GEIH Características generales crudas (2024-01 a 2026-09), adultos de 35–60 años ponderados con FEX_C18.", fontsize=7.6, color=MUTED, ha="left", va="bottom")
    fig.text(0.97, 0.025, "@ordnungsrahmen", fontsize=8.4, fontweight="bold", color=MUTED, ha="right", va="bottom")

    clean_ax(ax1, zero_line=True)
    ax1.axvspan(break_dt - pd.Timedelta(days=15), post_end_dt, color=SHADE, alpha=0.65, zorder=1)
    ax1.axvline(break_dt - pd.Timedelta(days=15), color=RED, linestyle="--", linewidth=1.25, zorder=2)
    top_codes = code_summary.assign(abs_d=code_summary["diff_25_to_26_pp"].abs()).sort_values("abs_d", ascending=False).head(6)["P3042"].tolist()
    palette_codes = {3: RED, 4: AMBER, 5: "#8E44AD", 8: TEAL, 9: PALE, 10: NAVY, 11: SLATE, 12: "#2C3E50", 1: "#7F8C8D"}
    for c in top_codes:
        s = wide_codes[c]
        diff_s = s - s.loc[s.index < break_ym].mean()
        d2526 = float(code_summary.loc[code_summary["P3042"] == c, "diff_25_to_26_pp"].iloc[0])
        ax1.plot(dates, diff_s.values, lw=2.0, marker="o", markersize=2.8, color=palette_codes.get(c, SLATE),
                 label=f"{P3042_SHORT_LABELS[c]} ({fmt_es(d2526, 2, sign=True)} pp)", zorder=4)
    ax1.set_title(f"A. Desviación mensual respecto al promedio pre-{break_ym} (pp)", fontsize=10.0, fontweight="bold", loc="left", pad=7, color=TEXT)
    ax1.set_ylabel("Cambio vs. promedio pre-quiebre (pp)", fontsize=8.8, color=SUB)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt_es(x, 1, sign=True)))
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax1.set_xlim(dates.iloc[0] - pd.Timedelta(days=15), post_end_dt)
    ax1.legend(loc="lower left", frameon=True, facecolor=CREAM, edgecolor=GRID, fontsize=7.6, ncol=1)

    clean_ax(ax2, zero_line=False, y_grid=False)
    ax2.axvline(0, color=SLATE, linewidth=0.95, zorder=2)
    ax2.xaxis.grid(True, color=GRID, linewidth=0.7, linestyle="-")
    ax2.set_axisbelow(True)
    cs_plot = code_summary.sort_values("P3042", ascending=False).reset_index(drop=True)
    y_pos = np.arange(len(cs_plot))
    ax2.barh(y_pos, cs_plot["diff_25_to_26_pp"], height=0.68, color=[RED if v < -0.05 else (NAVY if v > 0.05 else MUTED) for v in cs_plot["diff_25_to_26_pp"]], alpha=0.9, zorder=3)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(cs_plot["label"], fontsize=8.0, color=TEXT)
    ax2.set_xlabel("Cambio Ene–Sep 2025 → 2026 (pp)", fontsize=8.8, color=SUB)
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt_es(x, 1, sign=True)))
    ax2.set_title("B. Cambio por código P3042 (Ene–Sep 25→26)", fontsize=10.0, fontweight="bold", loc="left", pad=7, color=TEXT)
    xmin, xmax = ax2.get_xlim()
    pad_x = (xmax - xmin) * 0.03
    ax2.set_xlim(xmin - pad_x * 4.5, xmax + pad_x * 4.5)
    for idx, row in cs_plot.iterrows():
        v = row["diff_25_to_26_pp"]
        ax2.text(v + (-pad_x * 0.5 if v < 0 else pad_x * 0.5), idx, fmt_es(v, 2, sign=True), va="center", ha="right" if v < 0 else "left", fontsize=7.5, color=TEXT)
    fig.savefig(OUT_CHARTS / "08_v3_monthly_p3042_codes.png", dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)

    # Chart 3: Domains & 23 Cities
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 6.2), facecolor=CREAM, gridspec_kw={"width_ratios": [1.15, 1.05], "wspace": 0.36})
    fig.subplots_adjust(left=0.06, right=0.97, top=0.76, bottom=0.12)
    fig.text(0.06, 0.950, "VERIFICACIÓN 3 · COBERTURA GEOGRÁFICA DEL QUIEBRE (35–60 AÑOS)", fontsize=8.3, fontweight="bold", color=MUTED, ha="left", va="top")
    fig.text(0.06, 0.912, "Distribución geográfica del cambio: 3 dominios y 23 áreas metropolitanas", fontsize=13.0, fontweight="bold", color=TEXT, ha="left", va="top")
    fig.text(0.06, 0.858, "Series mensuales de % ≤ bachillerato por dominio (Panel A) y variación Ene–Sep 2025 → 2026 en las 23 áreas metropolitanas (Panel B).", fontsize=9.4, color=SUB, ha="left", va="top")
    fig.text(0.06, 0.022, "Fuente: DANE GEIH Características generales crudas (2024-01 a 2026-09), adultos 35–60 años (FEX_C18). 23 ciudades con CLASE=1 y AREA ∈ CITIES_23.", fontsize=7.6, color=MUTED, ha="left", va="bottom")
    fig.text(0.97, 0.022, "@ordnungsrahmen", fontsize=8.4, fontweight="bold", color=MUTED, ha="right", va="bottom")

    clean_ax(ax1, zero_line=False)
    ax1.axvspan(break_dt - pd.Timedelta(days=15), post_end_dt, color=SHADE, alpha=0.65, zorder=1)
    ax1.axvline(break_dt - pd.Timedelta(days=15), color=RED, linestyle="--", linewidth=1.25, zorder=2)
    for dcode, dlabel, dcol in [("23_ciudades", "23 Ciudades (Cabeceras)", NAVY), ("resto_urbano", "Resto Urbano", TEAL), ("rural", "Rural", AMBER)]:
        sub_d = geo_df[(geo_df["geo_type"] == "domain") & (geo_df["geo_code"] == dcode)].sort_values("t")
        d_diff = float(geo_sum_df.loc[(geo_sum_df["geo_type"] == "domain") & (geo_sum_df["geo_code"] == dcode), "diff_25_to_26_pp"].iloc[0])
        ax1.plot(dates, sub_d["hs_w_pct"].values, color=dcol, lw=2.2, marker="o", markersize=3.2, label=f"{dlabel} ({fmt_es(d_diff, 2, sign=True)} pp)", zorder=4)
    ax1.set_title("A. % con ≤ bachillerato por dominio (2024-01 a 2026-09)", fontsize=10.0, fontweight="bold", loc="left", pad=7, color=TEXT)
    ax1.set_ylabel("% con ≤ bachillerato", fontsize=8.8, color=SUB)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax1.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax1.set_ylim(52, 97)
    ax1.set_xlim(dates.iloc[0] - pd.Timedelta(days=15), post_end_dt)
    ax1.legend(loc=(0.02, 0.62), frameon=True, facecolor=CREAM, edgecolor=GRID, fontsize=8.2)

    clean_ax(ax2, zero_line=False, y_grid=False)
    ax2.axvline(0, color=SLATE, linewidth=0.95, zorder=2)
    ax2.xaxis.grid(True, color=GRID, linewidth=0.7, linestyle="-")
    ax2.set_axisbelow(True)
    c_plot = geo_sum_df[geo_sum_df["geo_type"] == "city"].sort_values("diff_25_to_26_pp", ascending=True).reset_index(drop=True)
    y_c = np.arange(len(c_plot))
    ax2.barh(y_c, c_plot["diff_25_to_26_pp"], height=0.72, color=[RED if v < 0 else NAVY for v in c_plot["diff_25_to_26_pp"]], alpha=0.88, zorder=3)
    ax2.set_yticks(y_c)
    ax2.set_yticklabels([f"{r['geo_name']} ({r['geo_code']})" for _, r in c_plot.iterrows()], fontsize=7.8, color=TEXT)
    ax2.set_xlabel("Cambio Ene–Sep 2025 → 2026 (pp)", fontsize=8.8, color=SUB)
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda x, _: fmt_es(x, 1, sign=True)))
    ax2.set_title("B. Cambio Ene–Sep 25→26 por ciudad (23 áreas)", fontsize=10.0, fontweight="bold", loc="left", pad=7, color=TEXT)
    xmin, xmax = ax2.get_xlim()
    pad_x = (xmax - xmin) * 0.04
    ax2.set_xlim(xmin - pad_x * 4.0, xmax + pad_x * 4.0)
    for idx, row in c_plot.iterrows():
        v = row["diff_25_to_26_pp"]
        ax2.text(v + (-pad_x * 0.4 if v < 0 else pad_x * 0.4), idx, fmt_es(v, 2, sign=True), va="center", ha="right" if v < 0 else "left", fontsize=7.2, color=TEXT)
    fig.savefig(OUT_CHARTS / "08_v3_monthly_domains_cities.png", dpi=200, bbox_inches="tight", pad_inches=0.22, facecolor=CREAM)
    plt.close(fig)


# =============================================================================
# VERIFICACION 4: Informant (P6016) Audit & Kitagawa Decomposition
# =============================================================================

def _compute_inf_subgroup_stats(d: pd.DataFrame, weighted: bool = True) -> dict[str, float]:
    n = len(d)
    w = d["FEX_C18"].to_numpy(dtype=np.float64) if weighted else np.ones(n, dtype=np.float64)
    w_sum = float(np.sum(w))
    self_m = d["self_report"].to_numpy(dtype=bool)
    proxy_m = d["proxy_report"].to_numpy(dtype=bool)
    hs_m = d["hs_or_less"].to_numpy(dtype=np.float64)
    return {
        "n_unw": n, "pop_w": w_sum,
        "p_self": float(np.sum(w[self_m]) / w_sum),
        "p_proxy": float(np.sum(w[proxy_m]) / w_sum),
        "s_total": float(np.sum(w * hs_m) / w_sum),
        "s_self": float(np.sum(w[self_m] * hs_m[self_m]) / np.sum(w[self_m])) if np.sum(w[self_m]) > 0 else np.nan,
        "s_proxy": float(np.sum(w[proxy_m] * hs_m[proxy_m]) / np.sum(w[proxy_m])) if np.sum(w[proxy_m]) > 0 else np.nan,
    }


def _kitagawa_decomp(d0: pd.DataFrame, d1: pd.DataFrame, weighted: bool = True) -> dict[str, float]:
    st0 = _compute_inf_subgroup_stats(d0, weighted=weighted)
    st1 = _compute_inf_subgroup_stats(d1, weighted=weighted)
    p0, q0 = st0["p_self"], st0["p_proxy"]
    p1, q1 = st1["p_self"], st1["p_proxy"]
    ss0, sp0, stot0 = st0["s_self"], st0["s_proxy"], st0["s_total"]
    ss1, sp1, stot1 = st1["s_self"], st1["s_proxy"], st1["s_total"]
    delta = stot1 - stot0
    mix_sym = (p1 - p0) * 0.5 * ((ss0 + ss1) - (sp0 + sp1))
    within_sym = 0.5 * (p0 + p1) * (ss1 - ss0) + 0.5 * (q0 + q1) * (sp1 - sp0)
    assert abs((mix_sym + within_sym) - delta) < 1e-10
    mix_b0 = (p1 - p0) * (ss0 - sp0)
    within_b0 = p0 * (ss1 - ss0) + q0 * (sp1 - sp0)
    inter = (p1 - p0) * ((ss1 - ss0) - (sp1 - sp0))
    assert abs((mix_b0 + within_b0 + inter) - delta) < 1e-10
    d_pp = delta * 100.0
    return {
        "n_unw_t0": st0["n_unw"], "n_unw_t1": st1["n_unw"], "pop_w_t0": st0["pop_w"], "pop_w_t1": st1["pop_w"],
        "p_self_t0_pct": p0 * 100.0, "p_self_t1_pct": p1 * 100.0, "delta_p_self_pp": (p1 - p0) * 100.0,
        "s_self_t0_pct": ss0 * 100.0, "s_self_t1_pct": ss1 * 100.0, "delta_s_self_pp": (ss1 - ss0) * 100.0,
        "s_proxy_t0_pct": sp0 * 100.0, "s_proxy_t1_pct": sp1 * 100.0, "delta_s_proxy_pp": (sp1 - sp0) * 100.0,
        "s_total_t0_pct": stot0 * 100.0, "s_total_t1_pct": stot1 * 100.0, "delta_s_total_pp": d_pp,
        "kitagawa_informant_mix_pp": mix_sym * 100.0, "kitagawa_within_group_pp": within_sym * 100.0,
        "kitagawa_mix_share_pct": (mix_sym * 100.0 / d_pp * 100.0),
        "base_t0_informant_mix_pp": mix_b0 * 100.0, "base_t0_within_group_pp": within_b0 * 100.0,
        "base_t0_interaction_pp": inter * 100.0, "base_t0_within_plus_inter_pp": (within_b0 + inter) * 100.0,
        "base_t0_mix_share_pct": (mix_b0 * 100.0 / d_pp * 100.0),
    }


def run_verificacion_4(months: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    print("\n" + "=" * 90)
    print("VERIFICACION 4: INFORMANT (P6016) KEY VALIDATION & KITAGAWA DECOMPOSITION")
    print("=" * 90)

    req = ["DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR", "P6016", "P6040", "P3271", "P3042", "AREA", "CLASE", "FEX_C18"]
    key_rows, monthly_rows, adults_frames = [], [], []

    for ym in months:
        f_car = find_module_files(INTERIM_GEIH_DIR / ym)["caracter"]
        df, enc, delim, _ = read_geih_csv_raw(f_car, usecols=req, dtype_str=True)
        n_rows = len(df)
        for c in df.columns:
            df[c] = df[c].astype(str).str.strip()
            df.loc[df[c].isin(["", "nan", "None", "NA", "NaN"]), c] = np.nan
        for c in ("DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR", "P6016"):
            df[f"{c}_str"] = df[c]
            df[f"{c}_num"] = pd.to_numeric(df[c], errors="coerce")

        p6016_miss = int(df["P6016_num"].isna().sum())
        orden_miss = int(df["ORDEN_num"].isna().sum())
        valid_both = df["P6016_num"].notna() & df["ORDEN_num"].notna()
        n_str_diff = int(((df.loc[valid_both, "P6016_str"] == df.loc[valid_both, "ORDEN_str"]) !=
                          (df.loc[valid_both, "P6016_num"].astype("int64") == df.loc[valid_both, "ORDEN_num"].astype("int64"))).sum())
        p6016_vals = df["P6016_num"].dropna()
        orden_vals = df["ORDEN_num"].dropna()
        n_sec_ne_hog = int((df["SECUENCIA_P_num"] != df["HOGAR_num"]).sum())

        hh_sec = df[["DIRECTORIO_num", "SECUENCIA_P_num", "ORDEN_num"]].drop_duplicates().assign(_ms=1)
        hh_sh = df[["DIRECTORIO_num", "SECUENCIA_P_num", "HOGAR_num", "ORDEN_num"]].drop_duplicates().assign(_msh=1)
        m_sec = df[["DIRECTORIO_num", "SECUENCIA_P_num", "P6016_num"]].merge(
            hh_sec, left_on=["DIRECTORIO_num", "SECUENCIA_P_num", "P6016_num"],
            right_on=["DIRECTORIO_num", "SECUENCIA_P_num", "ORDEN_num"], how="left",
        )["_ms"].fillna(0).astype(int)
        m_sh = df[["DIRECTORIO_num", "SECUENCIA_P_num", "HOGAR_num", "P6016_num"]].merge(
            hh_sh, left_on=["DIRECTORIO_num", "SECUENCIA_P_num", "HOGAR_num", "P6016_num"],
            right_on=["DIRECTORIO_num", "SECUENCIA_P_num", "HOGAR_num", "ORDEN_num"], how="left",
        )["_msh"].fillna(0).astype(int)

        df = coerce_numeric_columns(df, ["P6040", "P3271", "P3042", "AREA", "CLASE", "FEX_C18"])
        df["self_report"] = (df["P6016_num"] == df["ORDEN_num"]) & valid_both
        df["proxy_report"] = (df["P6016_num"] != df["ORDEN_num"]) & valid_both
        df["invalid_informant"] = ~valid_both
        df["p6016_in_hh_sec"] = m_sec.to_numpy() == 1

        w_all = df["FEX_C18"].to_numpy(dtype=np.float64)
        key_rows.append({
            "year_month": ym, "filename": f_car.name, "encoding": enc, "delimiter": delim, "n_rows": n_rows,
            "n_p6016_missing": p6016_miss, "pct_p6016_missing": round(p6016_miss / n_rows * 100.0, 6),
            "n_orden_missing": orden_miss, "pct_orden_missing": round(orden_miss / n_rows * 100.0, 6),
            "n_p6016_non_int": int((p6016_vals % 1 != 0).sum()), "n_orden_non_int": int((orden_vals % 1 != 0).sum()),
            "p6016_min": int(p6016_vals.min()), "p6016_max": int(p6016_vals.max()),
            "orden_min": int(orden_vals.min()), "orden_max": int(orden_vals.max()),
            "p6016_n_le_0": int((p6016_vals <= 0).sum()), "p6016_n_ge_90": int((p6016_vals >= 90).sum()),
            "p6016_special_vals": "",
            "n_sec_ne_hogar": n_sec_ne_hog, "pct_sec_ne_hogar": round(n_sec_ne_hog / n_rows * 100.0, 6),
            "n_unique_dir": int(df["DIRECTORIO_num"].nunique()),
            "n_unique_dir_sec": int(df[["DIRECTORIO_num", "SECUENCIA_P_num"]].drop_duplicates().shape[0]),
            "n_unique_dir_sec_hog": int(df[["DIRECTORIO_num", "SECUENCIA_P_num", "HOGAR_num"]].drop_duplicates().shape[0]),
            "n_dir_multi_sec": int((df.groupby("DIRECTORIO_num")["SECUENCIA_P_num"].nunique() > 1).sum()),
            "n_dir_multi_hog": int((df.groupby("DIRECTORIO_num")["HOGAR_num"].nunique() > 1).sum()),
            "dup_dir_sec_ord": int(df.duplicated(["DIRECTORIO_num", "SECUENCIA_P_num", "ORDEN_num"]).sum()),
            "dup_dir_sec_hog_ord": int(df.duplicated(["DIRECTORIO_num", "SECUENCIA_P_num", "HOGAR_num", "ORDEN_num"]).sum()),
            "n_match_dir_sec": int(m_sec.sum()), "pct_match_dir_sec": round(int(m_sec.sum()) / n_rows * 100.0, 6),
            "n_match_dir_sec_hog": int(m_sh.sum()), "pct_match_dir_sec_hog": round(int(m_sh.sum()) / n_rows * 100.0, 6),
            "n_match_diff_sec_vs_sechog": int((m_sec != m_sh).sum()), "n_str_vs_int_eq_diff": n_str_diff,
            "n_self_all": int(df["self_report"].sum()), "n_proxy_all": int(df["proxy_report"].sum()),
            "n_invalid_all": int(df["invalid_informant"].sum()),
            "pct_self_all_unw": round(float(df["self_report"].mean()) * 100.0, 4),
            "pct_self_all_w": round(float(np.sum(df["self_report"].to_numpy(dtype=np.float64) * w_all) / np.sum(w_all)) * 100.0, 4),
        })

        ad = df[(df["P6040"] >= 35) & (df["P6040"] <= 60)].copy()
        ad["year_month"], ad["year"], ad["month"] = ym, int(ym[:4]), int(ym[5:7])
        ad["sex"] = ad["P3271"].map({1: "Male", 2: "Female"})
        ad["domain"] = map_domain3(ad["AREA"], ad["CLASE"])
        ad["hs_or_less"] = ad["P3042"].isin([1, 2, 3, 4, 5, 6]).astype(np.float64)

        st_w, st_u = _compute_inf_subgroup_stats(ad, True), _compute_inf_subgroup_stats(ad, False)
        sx_s = {sx: (_compute_inf_subgroup_stats(ad[ad["sex"] == sx], True), _compute_inf_subgroup_stats(ad[ad["sex"] == sx], False)) for sx in ("Male", "Female")}
        dm_s = {dm: (_compute_inf_subgroup_stats(ad[ad["domain"] == dm], True), _compute_inf_subgroup_stats(ad[ad["domain"] == dm], False)) for dm in ("23_ciudades", "resto_urbano", "rural")}

        monthly_rows.append({
            "year_month": ym, "year": int(ym[:4]), "month": int(ym[5:7]),
            "n_unw": st_w["n_unw"], "n_self_unw": int(ad["self_report"].sum()), "n_proxy_unw": int(ad["proxy_report"].sum()),
            "n_invalid_unw": int(ad["invalid_informant"].sum()), "n_p6016_unmatched_hh_sec": int((~ad["p6016_in_hh_sec"]).sum()),
            "pop_w": round(st_w["pop_w"], 2),
            "pop_self_w": round(float(ad.loc[ad["self_report"], "FEX_C18"].sum()), 2),
            "pop_proxy_w": round(float(ad.loc[ad["proxy_report"], "FEX_C18"].sum()), 2),
            "self_report_pct_w": round(st_w["p_self"] * 100.0, 4), "self_report_pct_unw": round(st_u["p_self"] * 100.0, 4),
            "proxy_report_pct_w": round(st_w["p_proxy"] * 100.0, 4), "proxy_report_pct_unw": round(st_u["p_proxy"] * 100.0, 4),
            "self_report_pct_w_male": round(sx_s["Male"][0]["p_self"] * 100.0, 4), "self_report_pct_unw_male": round(sx_s["Male"][1]["p_self"] * 100.0, 4), "n_male_unw": sx_s["Male"][0]["n_unw"],
            "self_report_pct_w_female": round(sx_s["Female"][0]["p_self"] * 100.0, 4), "self_report_pct_unw_female": round(sx_s["Female"][1]["p_self"] * 100.0, 4), "n_female_unw": sx_s["Female"][0]["n_unw"],
            "self_report_pct_w_23ciudades": round(dm_s["23_ciudades"][0]["p_self"] * 100.0, 4), "self_report_pct_unw_23ciudades": round(dm_s["23_ciudades"][1]["p_self"] * 100.0, 4), "n_23ciudades_unw": dm_s["23_ciudades"][0]["n_unw"],
            "self_report_pct_w_restourbano": round(dm_s["resto_urbano"][0]["p_self"] * 100.0, 4), "self_report_pct_unw_restourbano": round(dm_s["resto_urbano"][1]["p_self"] * 100.0, 4), "n_restourbano_unw": dm_s["resto_urbano"][0]["n_unw"],
            "self_report_pct_w_rural": round(dm_s["rural"][0]["p_self"] * 100.0, 4), "self_report_pct_unw_rural": round(dm_s["rural"][1]["p_self"] * 100.0, 4), "n_rural_unw": dm_s["rural"][0]["n_unw"],
            "hs_or_less_total_pct_w": round(st_w["s_total"] * 100.0, 4), "hs_or_less_total_pct_unw": round(st_u["s_total"] * 100.0, 4),
            "hs_or_less_self_pct_w": round(st_w["s_self"] * 100.0, 4), "hs_or_less_self_pct_unw": round(st_u["s_self"] * 100.0, 4),
            "hs_or_less_proxy_pct_w": round(st_w["s_proxy"] * 100.0, 4), "hs_or_less_proxy_pct_unw": round(st_u["s_proxy"] * 100.0, 4),
            "hs_or_less_gap_self_minus_proxy_w_pp": round((st_w["s_self"] - st_w["s_proxy"]) * 100.0, 4),
            "hs_or_less_gap_self_minus_proxy_unw_pp": round((st_u["s_self"] - st_u["s_proxy"]) * 100.0, 4),
            "hs_or_less_total_pct_w_male": round(sx_s["Male"][0]["s_total"] * 100.0, 4), "hs_or_less_total_pct_w_female": round(sx_s["Female"][0]["s_total"] * 100.0, 4),
            "hs_or_less_total_pct_w_23ciudades": round(dm_s["23_ciudades"][0]["s_total"] * 100.0, 4),
            "hs_or_less_total_pct_w_restourbano": round(dm_s["resto_urbano"][0]["s_total"] * 100.0, 4),
            "hs_or_less_total_pct_w_rural": round(dm_s["rural"][0]["s_total"] * 100.0, 4),
        })
        adults_frames.append(ad[["year_month", "year", "month", "sex", "domain", "FEX_C18", "self_report", "proxy_report", "hs_or_less", "P3042"]])

    key_df = pd.DataFrame(key_rows)
    monthly_df = pd.DataFrame(monthly_rows)
    ad_all = pd.concat(adults_frames, ignore_index=True)

    key_df.to_csv(OUT_TABLES / "08_v4_informant_key_validation.csv", index=False)
    monthly_df.to_csv(OUT_TABLES / "08_v4_informant_monthly_35_60.csv", index=False)

    periods = {
        "2024_Jan_Sep": ("2024-01", "2024-09"), "2025_Jan_Sep": ("2025-01", "2025-09"),
        "2026_Jan_Sep": ("2026-01", "2026-09"), "2024_Full": ("2024-01", "2024-12"), "2025_Full": ("2025-01", "2025-12"),
    }
    subgroups = [
        ("All 35-60", lambda d: d), ("Male", lambda d: d[d["sex"] == "Male"]), ("Female", lambda d: d[d["sex"] == "Female"]),
        ("23_ciudades", lambda d: d[d["domain"] == "23_ciudades"]), ("resto_urbano", lambda d: d[d["domain"] == "resto_urbano"]), ("rural", lambda d: d[d["domain"] == "rural"]),
    ]

    ann_rows: list[dict[str, Any]] = []
    for pname, (ym0, ym1) in periods.items():
        dper = ad_all[ad_all["year_month"].between(ym0, ym1)]
        for sg_name, fn in subgroups:
            sub = fn(dper)
            sw, su = _compute_inf_subgroup_stats(sub, True), _compute_inf_subgroup_stats(sub, False)
            ann_rows.append({
                "row_type": "period_summary", "subgroup": sg_name, "period": pname, "weighting": "FEX_C18",
                "n_unw": sw["n_unw"], "pop_w_avg_monthly": round(sw["pop_w"] / sub["year_month"].nunique(), 2),
                "self_report_pct": round(sw["p_self"] * 100.0, 4), "proxy_report_pct": round(sw["p_proxy"] * 100.0, 4),
                "hs_or_less_self_pct": round(sw["s_self"] * 100.0, 4), "hs_or_less_proxy_pct": round(sw["s_proxy"] * 100.0, 4),
                "hs_or_less_total_pct": round(sw["s_total"] * 100.0, 4),
                "self_report_pct_unw": round(su["p_self"] * 100.0, 4),
                "hs_or_less_self_pct_unw": round(su["s_self"] * 100.0, 4), "hs_or_less_proxy_pct_unw": round(su["s_proxy"] * 100.0, 4),
                "hs_or_less_total_pct_unw": round(su["s_total"] * 100.0, 4),
            })

    k_all_w_main: dict[str, float] = {}
    for comp_name, (a0, a1), (b0, b1) in [("2025_Jan_Sep_to_2026_Jan_Sep", ("2025-01", "2025-09"), ("2026-01", "2026-09")),
                                         ("2024_Jan_Sep_to_2025_Jan_Sep", ("2024-01", "2024-09"), ("2025-01", "2025-09"))]:
        d0_all = ad_all[ad_all["year_month"].between(a0, a1)]
        d1_all = ad_all[ad_all["year_month"].between(b0, b1)]
        for sg_name, fn in subgroups:
            d0, d1 = fn(d0_all), fn(d1_all)
            for wt_flag, wt_lbl in ((True, "FEX_C18"), (False, "Unweighted")):
                kd = _kitagawa_decomp(d0, d1, weighted=wt_flag)
                row = {"row_type": "kitagawa_decomp", "subgroup": sg_name, "period": comp_name, "weighting": wt_lbl}
                for k, v in kd.items():
                    row[k] = round(v, 4) if isinstance(v, float) else v
                ann_rows.append(row)
                if comp_name == "2025_Jan_Sep_to_2026_Jan_Sep" and sg_name == "All 35-60" and wt_flag:
                    k_all_w_main = dict(kd)

    k_all_w_main["p_self_24_pct"] = _compute_inf_subgroup_stats(ad_all[ad_all["year_month"].between("2024-01", "2024-09")], True)["p_self"] * 100.0
    ann_df = pd.DataFrame(ann_rows)
    ann_df.to_csv(OUT_TABLES / "08_v4_informant_annual_decomp.csv", index=False)

    assert float(key_df["pct_match_dir_sec"].min()) == 100.0
    assert int(key_df["n_p6016_missing"].max()) == 0
    assert k_all_w_main["kitagawa_informant_mix_pp"] > 0  # +0.0284 pp (wrong sign!)

    _plot_v4_chart(monthly_df, k_all_w_main)
    print(f"  [V4] PASS: P6016 match = 100.0% all 33 months; Kitagawa mix = {k_all_w_main['kitagawa_informant_mix_pp']:+.4f} pp ({k_all_w_main['kitagawa_mix_share_pct']:.2f}%) of {k_all_w_main['delta_s_total_pp']:+.4f} pp.")
    return key_df, monthly_df, ann_df


def _plot_v4_chart(monthly_df: pd.DataFrame, k_all_w: dict[str, float]) -> None:
    df = monthly_df.sort_values("year_month").reset_index(drop=True)
    x = np.arange(len(df))
    idx_jan25 = int(df.index[df["year_month"] == "2025-01"][0])
    idx_jan26 = int(df.index[df["year_month"] == "2026-01"][0])
    tick_idx = [i for i, ym in enumerate(df["year_month"]) if ym.endswith(("-01", "-05", "-09"))]
    mes_es = {"01": "Ene", "05": "May", "09": "Sep"}
    tick_lbl = [f"{mes_es[df.loc[i, 'year_month'][5:7]]}\n{df.loc[i, 'year_month'][:4]}" for i in tick_idx]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.9), facecolor=CREAM, gridspec_kw={"wspace": 0.20})
    fig.subplots_adjust(left=0.06, right=0.97, top=0.745, bottom=0.17)
    for ax in (ax1, ax2):
        clean_ax(ax, zero_line=False)
        ax.axvspan(idx_jan26, x[-1] + 0.35, color=SHADE, alpha=0.58, zorder=0)
        ax.axvline(idx_jan26, color=SLATE, lw=1.2, ls=":", zorder=2)
        ax.set_xticks(tick_idx)
        ax.set_xticklabels(tick_lbl)
        ax.set_xlim(-0.5, x[-1] + 0.7)

    ax1.plot(x, df["self_report_pct_w"], color=NAVY, lw=2.4, marker="o", ms=3.4, zorder=3, label="Ponderado (FEX_C18)")
    ax1.plot(x, df["self_report_pct_unw"], color=SLATE, lw=1.5, ls="--", zorder=2.5, label="Sin ponderar (muestral)")
    p24, p25, p26, dp = k_all_w["p_self_24_pct"], k_all_w["p_self_t0_pct"], k_all_w["p_self_t1_pct"], k_all_w["delta_p_self_pp"]
    ymin_a = max(0, np.floor(min(df["self_report_pct_w"].min(), df["self_report_pct_unw"].min()) - 4))
    ymax_a = min(100, np.ceil(max(df["self_report_pct_w"].max(), df["self_report_pct_unw"].max()) + 4))
    ax1.set_ylim(ymin_a, ymax_a)
    ax1.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax1.hlines(p25, idx_jan25, idx_jan25 + 8, color=PALE, lw=1.8, alpha=0.85, zorder=2)
    ax1.hlines(p26, idx_jan26, idx_jan26 + 8, color=RED, lw=1.8, alpha=0.85, zorder=2)
    ax1.text(idx_jan26 + 0.3, ymax_a - 0.6, "Ene. 2026", color=SUB, fontsize=8.2, fontweight="bold", va="top")
    ax1.text(0.0, 1.03, "A. Autoreporte (P6016 == ORDEN), adultos 35–60 años", transform=ax1.transAxes, fontsize=10.4, fontweight="bold", color=TEXT, ha="left", va="bottom")
    ax1.text(0.03, 0.05, f"Prom. ene.–sep. (ponderado):\n• 2024: {p24:.2f}%\n• 2025: {p25:.2f}%\n• 2026: {p26:.2f}% ({dp:+.2f} pp vs. 2025)".replace("-", MINUS),
             transform=ax1.transAxes, fontsize=8.3, color=TEXT, va="bottom", ha="left", bbox=dict(boxstyle="round,pad=0.4", facecolor=CREAM, edgecolor=GRID, alpha=0.95))
    ax1.legend(loc="upper left", frameon=False, fontsize=8.3)

    ax2.plot(x, df["hs_or_less_proxy_pct_w"], color=AMBER, lw=2.3, marker="s", ms=3.2, zorder=3, label="Proxy-report (tercero responde)")
    ax2.plot(x, df["hs_or_less_self_pct_w"], color=NAVY, lw=2.3, marker="o", ms=3.2, zorder=3, label="Autoreporte (P6016 == ORDEN)")
    ax2.plot(x, df["hs_or_less_total_pct_w"], color=SLATE, lw=1.6, ls="--", zorder=2.5, label="Total adultos 35–60")
    all_b = pd.concat([df["hs_or_less_proxy_pct_w"], df["hs_or_less_self_pct_w"], df["hs_or_less_total_pct_w"]])
    ymin_b, ymax_b = max(0, np.floor(all_b.min() - 7.5)), min(100, np.ceil(all_b.max() + 6.0))
    ax2.set_ylim(ymin_b, ymax_b)
    ax2.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax2.text(idx_jan26 + 0.3, ymax_b - 0.8, "Ene. 2026", color=SUB, fontsize=8.2, fontweight="bold", va="top")
    ax2.text(0.0, 1.03, "B. Educación ≤ bachillerato según tipo de informante", transform=ax2.transAxes, fontsize=10.4, fontweight="bold", color=TEXT, ha="left", va="bottom")
    box_b = (
        f"Descomp. Kitagawa (ene.–sep. 2025 → 2026):\n• Cambio total ≤ bach.: {k_all_w['delta_s_total_pp']:+.2f} pp\n"
        f"• Efecto mezcla informante: {k_all_w['kitagawa_informant_mix_pp']:+.3f} pp ({k_all_w['kitagawa_mix_share_pct']:.1f}%)\n"
        f"• Efecto intra-grupo: {k_all_w['kitagawa_within_group_pp']:+.3f} pp"
    ).replace("-", MINUS)
    ax2.text(0.03, 0.04, box_b, transform=ax2.transAxes, fontsize=8.2, color=TEXT, va="bottom", ha="left", bbox=dict(boxstyle="round,pad=0.4", facecolor=CREAM, edgecolor=GRID, alpha=0.95))
    ax2.legend(loc="upper left", frameon=False, fontsize=8.2)

    fig.text(0.06, 0.945, "VERIFICACIÓN 4 · AUDITORÍA DE INFORMANTE IDÓNEO (P6016) EN GEIH (2024–2026)", fontsize=8.4, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.06, 0.902, "¿Un cambio en quién responde la encuesta explica la caída educativa de adultos 35–60 en 2026?", fontsize=13.2, fontweight="bold", color=TEXT, ha="left", va="top")
    fig.text(0.06, 0.848, "Módulo Características Generales (ene. 2024 – sep. 2026): proporción de autoreporte (P6016 == ORDEN) y % con ≤ bachillerato (P3042 ∈ 1..6).", fontsize=9.4, color=SUB, ha="left", va="top")
    fig.text(0.06, 0.035, "Fuente: DANE, microdatos crudos GEIH Características generales (33 meses). Ponderación oficial FEX_C18. Kitagawa simétrico evalúa efectos con promedios 2025–2026.", fontsize=7.7, color=MUTED, ha="left", va="bottom")
    fig.text(0.97, 0.035, "@ordnungsrahmen", fontsize=8.4, fontweight="bold", color=MUTED, ha="right", va="bottom")
    fig.savefig(OUT_CHARTS / "08_v4_informant_analysis.png", dpi=200, bbox_inches="tight", pad_inches=0.20, facecolor=CREAM)
    plt.close(fig)


# =============================================================================
# Main Orchestrator & Cross-Verification Assertions
# =============================================================================

def main() -> None:
    months = get_months_2426()
    assert len(months) == 33 and months[0] == "2024-01" and months[-1] == "2026-09"

    run_verificacion_1(months)
    run_verificacion_2()
    hs_df, _, _ = run_verificacion_3(months)
    _, _, ann_df = run_verificacion_4(months)

    # Cross-check V3 vs V4 on Jan-Sep 2025 -> 2026 total 35-60 drop
    j25_v3 = hs_df[(hs_df["PER"] == 2025) & (hs_df["MES"] <= 9)]
    j26_v3 = hs_df[(hs_df["PER"] == 2026) & (hs_df["MES"] <= 9)]
    tot25_v3 = 100.0 * float(j25_v3["raw_fex_hs"].sum()) / float(j25_v3["raw_fex_total"].sum())
    tot26_v3 = 100.0 * float(j26_v3["raw_fex_hs"].sum()) / float(j26_v3["raw_fex_total"].sum())
    kd_row = ann_df[(ann_df["row_type"] == "kitagawa_decomp") & (ann_df["subgroup"] == "All 35-60") &
                    (ann_df["period"] == "2025_Jan_Sep_to_2026_Jan_Sep") & (ann_df["weighting"] == "FEX_C18")].iloc[0]
    assert abs((tot26_v3 - tot25_v3) - float(kd_row["delta_s_total_pp"])) < 1e-3

    print("\n" + "=" * 90)
    print("ALL STEP 8 AUDIT VERIFICATIONS COMPLETED & CROSS-CHECKED SUCCESSFULLY.")
    print("=" * 90)


if __name__ == "__main__":
    if "--external-only" in sys.argv:
        run_external_cine11_check_2025()
    else:
        main()
