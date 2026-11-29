"""
Step 0 & 1: Data Inventory, Schema Audit, and Consolidated GEIH Panel (2024-01 to 2026-09).

Reads extracted DANE GEIH CSV modules (Caracteristicas generales, Ocupados, No ocupados)
from data/interim/GEIH/ (corresponding 1-to-1 with ZIPs in data/raw/GEIH/), logs all raw
and external files, merges on (DIRECTORIO, SECUENCIA_P, ORDEN) per month, computes exact
DANE official informality (per Código_STATA in anex-GEIHEISS-jul-sep2026.xlsx) and
pension-contribution informality, saves outputs/processed/geih_panel.parquet, and prints
the monthly validation gate summary table.
"""

from __future__ import annotations

import json
import pathlib
import sys
import warnings
from typing import Any

import numpy as np
import openpyxl
import pandas as pd

warnings.filterwarnings("ignore", category=pd.errors.DtypeWarning)

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW_GEIH_DIR = ROOT / "data" / "raw" / "GEIH"
INTERIM_GEIH_DIR = ROOT / "data" / "interim" / "GEIH"
EXTERNAL_DIR = ROOT / "data" / "external"
OUT_PROCESSED = ROOT / "outputs" / "processed"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"

for d in (OUT_PROCESSED, OUT_TABLES, OUT_CHARTS):
    d.mkdir(parents=True, exist_ok=True)

MERGE_KEYS = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]

# Columns to retain from each module
CARACTER_COLS = [
    "PERIODO", "MES", "PER", "DIRECTORIO", "SECUENCIA_P", "ORDEN", "HOGAR",
    "AREA", "CLASE", "DPTO", "FEX_C18", "PT",
    "P3271",    # Sex at birth (1=Male, 2=Female)
    "P6040",    # Age in completed years
    "P3042",    # Highest education level reached
    "P3042S1",  # Grade / semester
    "P3043",    # Highest diploma/degree
    "P6170",    # Currently studying
    "P6090",    # Affiliated to health social security (1=Yes, 2=No, 9=DK)
    "P6100",    # Health regime (1=Contributivo, 2=Especial, 3=Subsidiado, 9=DK)
    "P6110",    # Who pays health affiliation
]

OCUPADOS_COLS = [
    "DIRECTORIO", "SECUENCIA_P", "ORDEN",
    "OCI", "FT",
    # Labor income & wage components
    "INGLABO",      # DANE constructed monthly labor income
    "P6500",        # Gross monthly salary before deductions (salaried)
    "P6750",        # Net monthly earnings/profit (independent/employer)
    "P6585S2",      # Received transport allowance (1=Yes, 2=No)
    "P6585S2A1",    # Transport allowance amount
    "P6585S2A2",    # Was transport allowance included in P6500? (1=Yes, 2=No)
    "P6510", "P6510S1",     # Overtime received & amount
    "P6590", "P6590S1",     # Food in kind
    "P6600", "P6600S1",     # Housing in kind
    # Hours worked
    "P6800",        # Usual weekly hours in main job
    "P6850",        # Actual weekly hours worked last week in main job
    "P7040",        # Has secondary job
    "P7045",        # Hours in secondary job
    # Occupational position, contract, tenure, firm size
    "P6430",        # Occupational position (1=private, 2=public, 3=domestic, 4=self-emp, 5=employer, 6=unpaid fam, 7=unpaid other, 8=day laborer, 9=other)
    "P6440",        # Has contract
    "P6450",        # Contract type (1=verbal, 2=written)
    "P6460",        # Contract duration (1=indefinite, 2=fixed)
    "P6426",        # Tenure in months
    "P6765",        # Form of work (independents)
    "P3069",        # Firm size (1=alone, 2=2-3, 3=4-5, 4=6-10, 5=11-19, 6=20-30, 7=31-50, 8=51-100, 9=101-200, 10=201+)
    # Pension, ARL, CCF
    "P6920",        # Contributing to pension fund (1=Yes, 2=No, 3=Already pensioned)
    "P6930",        # Type of pension fund
    "P6940",        # Who pays pension contribution
    "P6990",        # Affiliated to ARL (occupational risk)
    "P9450",        # Affiliated to Caja de Compensacion Familiar
    # Enterprise formality variables (required for exact DANE EI syntax)
    "P3045S1", "P3046",
    "P3065", "P3066", "P3067", "P3067S1", "P3067S2", "P6775", "P3068",
    # Industry & occupation
    "RAMA2D_R4", "RAMA4D_R4", "OFICIO_C8",
]

NO_OCUPADOS_COLS = [
    "DIRECTORIO", "SECUENCIA_P", "ORDEN",
    "DSI", "FFT",
    "P7250",  # Weeks looking for work
    "P7280",  # Activity before looking for work
    "P7350",  # Last occupational position
    "RAMA2D_D_R4",
]

STRING_CODE_COLS = {"RAMA2D_R4", "RAMA4D_R4", "OFICIO_C8", "RAMA2D_D_R4"}


def detect_encoding_and_delim(csv_path: pathlib.Path) -> tuple[str, str, list[str]]:
    raw = csv_path.read_bytes()[:32768]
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


def find_module_file(month_dir: pathlib.Path, module: str) -> pathlib.Path | None:
    csvs = sorted(month_dir.rglob("*.[cC][sS][vV]"))
    for f in csvs:
        low = f.name.lower()
        if module == "caracter":
            if "caracter" in low:
                return f
        elif module == "ocupados":
            if "ocupado" in low and "no ocupado" not in low and "no_ocupado" not in low:
                return f
        elif module == "no_ocupados":
            if "no ocupado" in low or "no_ocupado" in low:
                return f
    return None


def read_geih_csv(csv_path: pathlib.Path, keep_cols: list[str]) -> tuple[pd.DataFrame, dict[str, Any]]:
    enc, delim, header_cols = detect_encoding_and_delim(csv_path)
    header_map = {c.strip(): c for c in header_cols}
    present = [header_map[c] for c in keep_cols if c in header_map]
    missing = [c for c in keep_cols if c not in header_map]

    dtype_map = {c: str for c in present if c in STRING_CODE_COLS}
    # Read with fallback if encoding fails later in file
    try:
        df = pd.read_csv(
            csv_path,
            sep=delim,
            encoding=enc,
            usecols=present,
            dtype=dtype_map,
            low_memory=False,
        )
    except UnicodeDecodeError:
        enc = "cp1252"
        df = pd.read_csv(
            csv_path,
            sep=delim,
            encoding=enc,
            usecols=present,
            dtype=dtype_map,
            low_memory=False,
        )

    df.columns = [c.strip().strip('"').strip("\ufeff") for c in df.columns]

    # Ensure numeric conversion for non-string columns (handling decimal commas if any)
    for c in df.columns:
        if c in STRING_CODE_COLS:
            df[c] = df[c].astype(str).str.strip().replace({"nan": np.nan, "None": np.nan, "": np.nan})
        else:
            if df[c].dtype == object or str(df[c].dtype) == "str":
                s = df[c].astype(str).str.strip().str.replace(",", ".", regex=False)
                df[c] = pd.to_numeric(s, errors="coerce")
            else:
                df[c] = pd.to_numeric(df[c], errors="coerce")

    meta = {
        "file": str(csv_path.relative_to(ROOT)),
        "filename": csv_path.name,
        "encoding": enc,
        "delimiter": delim,
        "total_cols": len(header_cols),
        "missing_requested_cols": missing,
        "rows": len(df),
    }
    return df, meta


def compute_dane_informality(df: pd.DataFrame) -> pd.Series:
    """
    Exact replication of DANE's official STATA syntax ('Código_STATA' sheet in
    anex-GEIHEISS-jul-sep2026.xlsx) for GEIH Marco 2018 (19th ICLS).
    Returns Int8 series (1 = Formal [EI=1], 0 = Informal [EI=0], NaN for non-occupied).
    """
    occ = df["OCI"] == 1
    n = len(df)
    anios = df["PER"] - 1

    # OFICIO_C8_2D: first 2 chars of zero-padded 4-digit OFICIO_C8
    oficio_str = (
        df["OFICIO_C8"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
        .str.zfill(4)
    )
    oficio_2d = pd.to_numeric(oficio_str.str[:2], errors="coerce")

    # RAMA2D_R4 as 2-digit zero-padded string
    rama2d = (
        df["RAMA2D_R4"]
        .astype(str)
        .str.replace(r"\.0$", "", regex=True)
        .str.strip()
        .str.zfill(2)
    )

    p6430 = df["P6430"]
    p3045s1 = df["P3045S1"]
    p3046 = df["P3046"]
    p3069 = df["P3069"]
    p6765 = df["P6765"]
    p3065 = df["P3065"]
    p3066 = df["P3066"]
    p3067 = df["P3067"]
    p3067s1 = df["P3067S1"]
    p3067s2 = df["P3067S2"]
    p6775 = df["P6775"]
    p3068 = df["P3068"]
    p6100 = df["P6100"]
    p6110 = df["P6110"]
    p6450 = df["P6450"]
    p6920 = df["P6920"]
    p6930 = df["P6930"]
    p6940 = df["P6940"]

    # /*SECTOR INFORMAL*/
    formal = pd.Series(np.nan, index=df.index, dtype="float64")
    formal.loc[p6430 == 6] = 0.0
    formal.loc[(rama2d == "84") | (rama2d == "99")] = 1.0
    formal.loc[p6430 == 8] = 0.0

    # /*ASALARIADOS*/
    formal.loc[p6430 == 2] = 1.0
    sal17 = p6430.isin([1, 7])
    formal.loc[sal17 & (p3045s1 == 1)] = 1.0
    formal.loc[sal17 & p3045s1.isin([2, 9]) & (p3046 == 1)] = 1.0
    formal.loc[sal17 & p3045s1.isin([2, 9]) & (p3046 == 2)] = 0.0
    formal.loc[sal17 & p3045s1.isin([2, 9]) & (p3046 == 9) & (p3069 >= 4)] = 1.0
    formal.loc[sal17 & p3045s1.isin([2, 9]) & (p3046 == 9) & (p3069 <= 3)] = 0.0

    # /*INDEPENDIENTES - SIN NEGOCIO*/
    ind45 = p6430.isin([4, 5])
    sin_neg = p6765.isin([1, 2, 3, 4, 5, 6, 8])
    formal.loc[ind45 & sin_neg & (p3065 == 1)] = 1.0
    formal.loc[ind45 & sin_neg & p3065.isin([2, 9]) & (p3066 == 1)] = 1.0
    formal.loc[ind45 & sin_neg & p3065.isin([2, 9]) & (p3066 == 2)] = 0.0
    formal.loc[(p6430 == 5) & sin_neg & p3065.isin([2, 9]) & (p3066 == 9) & (p3069 >= 4)] = 1.0
    formal.loc[(p6430 == 5) & sin_neg & p3065.isin([2, 9]) & (p3066 == 9) & (p3069 <= 3)] = 0.0
    formal.loc[(p6430 == 4) & sin_neg & p3065.isin([2, 9]) & (p3066 == 9) & (oficio_2d >= 0) & (oficio_2d <= 20)] = 1.0
    formal.loc[(p6430 == 4) & sin_neg & p3065.isin([2, 9]) & (p3066 == 9) & (oficio_2d >= 21)] = 0.0

    # /*CON NEGOCIO - CON REGISTRO MERCANTIL*/
    con_neg = p6765 == 7
    rm_si = ind45 & con_neg & (p3067 == 1)
    formal.loc[rm_si & (p3067s1 == 1) & (p3067s2 >= anios)] = 1.0
    formal.loc[rm_si & (p3067s1 == 1) & (p3067s2 < anios)] = 0.0
    formal.loc[rm_si & (p3067s1 == 2) & (p6775 == 1)] = 1.0
    formal.loc[rm_si & (p3067s1 == 2) & (p6775 == 3) & (oficio_2d >= 0) & (oficio_2d <= 20)] = 1.0
    formal.loc[rm_si & (p3067s1 == 2) & (p6775 == 3) & (oficio_2d >= 21)] = 0.0
    formal.loc[rm_si & (p3067s1 == 2) & (p6775 == 2)] = 0.0
    formal.loc[(p6430 == 4) & con_neg & (p3067 == 1) & (p3067s1 == 2) & (p6775 == 9) & (oficio_2d >= 0) & (oficio_2d <= 20)] = 1.0
    formal.loc[(p6430 == 4) & con_neg & (p3067 == 1) & (p3067s1 == 2) & (p6775 == 9) & (oficio_2d >= 21)] = 0.0
    formal.loc[(p6430 == 5) & con_neg & (p3067 == 1) & (p3067s1 == 2) & (p6775 == 9) & (p3069 >= 4)] = 1.0
    formal.loc[(p6430 == 5) & con_neg & (p3067 == 1) & (p3067s1 == 2) & (p6775 == 9) & (p3069 <= 3)] = 0.0

    # /*SIN REGISTRO MERCANTIL*/
    rm_no = ind45 & con_neg & (p3067 == 2)
    formal.loc[rm_no & (p6775 == 1) & (p3068 == 1)] = 1.0
    formal.loc[rm_no & (p6775 == 1) & (p3068 == 2)] = 0.0
    formal.loc[rm_no & (p6775 == 3) & (oficio_2d >= 0) & (oficio_2d <= 20)] = 1.0
    formal.loc[rm_no & (p6775 == 3) & (oficio_2d >= 21)] = 0.0
    formal.loc[rm_no & (p6775 == 1) & p3068.isin([3, 9])] = 0.0
    formal.loc[rm_no & (p6775 == 2)] = 0.0
    formal.loc[(p6430 == 5) & con_neg & (p3067 == 2) & (p6775 == 9) & (p3069 >= 4)] = 1.0
    formal.loc[(p6430 == 5) & con_neg & (p3067 == 2) & (p6775 == 9) & (p3069 <= 3)] = 0.0
    formal.loc[(p6430 == 4) & con_neg & (p3067 == 2) & (p6775 == 9) & (oficio_2d >= 0) & (oficio_2d <= 20)] = 1.0
    formal.loc[(p6430 == 4) & con_neg & (p3067 == 2) & (p6775 == 9) & (oficio_2d >= 21)] = 0.0

    # /*SALUD*/
    sal137 = p6430.isin([1, 3, 7])
    salud = (
        (sal137 & p6100.isin([1, 2]) & p6110.isin([1, 2, 4]))
        | (sal137 & (p6100 == 9) & (p6450 == 2))
        | (sal137 & (p6110 == 9) & (p6450 == 2))
    )

    # /*PENSIÓN*/
    pension = (
        (sal137 & (p6920 == 3))
        | (sal137 & (p6920 == 1) & p6930.isin([1, 2, 3]) & p6940.isin([1, 3]))
    )

    # /*OCUPACIÓN INFORMAL*/ (EI = 1 Formal, EI = 0 Informal)
    ei = pd.Series(0.0, index=df.index, dtype="float64")
    ei.loc[p6430 == 2] = 1.0
    ei.loc[ind45] = formal.loc[ind45].fillna(0.0)
    ei.loc[p6430.isin([1, 2, 3, 7]) & salud & pension] = 1.0
    ei.loc[p6430.isin([1, 2, 3, 4, 5, 7]) & ((rama2d == "84") | (rama2d == "99"))] = 1.0
    ei.loc[~occ] = np.nan
    return ei.astype("Int8")


def step0_inventory() -> None:
    print("=" * 80)
    print("STEP 0: DATA INVENTORY (data/raw/GEIH & data/external)")
    print("=" * 80)

    raw_rows = []
    for p in sorted(RAW_GEIH_DIR.rglob("*")):
        if p.is_file():
            raw_rows.append({
                "source": "raw_GEIH",
                "rel_path": str(p.relative_to(ROOT)),
                "folder": p.parent.name,
                "filename": p.name,
                "size_bytes": p.stat().st_size,
            })

    ext_rows = []
    for p in sorted(EXTERNAL_DIR.glob("*")):
        if p.is_file():
            sheets = ""
            if p.suffix.lower() == ".xlsx":
                wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
                sheets = " | ".join(wb.sheetnames)
                wb.close()
            ext_rows.append({
                "source": "external",
                "rel_path": str(p.relative_to(ROOT)),
                "folder": p.parent.name,
                "filename": p.name,
                "size_bytes": p.stat().st_size,
                "sheets": sheets,
            })

    inv_df = pd.DataFrame(raw_rows + ext_rows)
    inv_df.to_csv(OUT_TABLES / "00_data_inventory.csv", index=False)

    # Summarize raw GEIH by folder
    raw_df = pd.DataFrame(raw_rows)
    print("\nRaw GEIH files by folder:")
    for folder, grp in raw_df.groupby("folder"):
        zips = grp[grp["filename"].str.endswith(".zip")]
        if len(zips) > 0:
            print(f"  {folder:16s}: {len(zips):2d} ZIPs ({zips['filename'].iloc[0]} .. {zips['filename'].iloc[-1]})")
        else:
            print(f"  {folder:16s}: {list(grp['filename'])}")

    print("\nExternal files in data/external/:")
    for r in ext_rows:
        print(f"  {r['filename']} ({r['size_bytes']/1024:.1f} KB) | sheets: {r['sheets']}")


def step1_build_panel() -> pd.DataFrame:
    print("\n" + "=" * 80)
    print("STEP 1: BUILDING CONSOLIDATED GEIH PANEL (2024-01 to 2026-09)")
    print("=" * 80)

    months = sorted(
        p.name for p in INTERIM_GEIH_DIR.iterdir()
        if p.is_dir() and p.name[:4] in ("2024", "2025", "2026")
    )
    print(f"Processing {len(months)} months: {months[0]} to {months[-1]}")

    schema_log: list[dict[str, Any]] = []
    monthly_frames: list[pd.DataFrame] = []
    validation_rows: list[dict[str, Any]] = []

    for ym in months:
        mdir = INTERIM_GEIH_DIR / ym
        f_car = find_module_file(mdir, "caracter")
        f_ocu = find_module_file(mdir, "ocupados")
        f_noc = find_module_file(mdir, "no_ocupados")

        if f_car is None or f_ocu is None:
            raise FileNotFoundError(f"Missing required module in {ym}: car={f_car}, ocu={f_ocu}")

        df_car, meta_car = read_geih_csv(f_car, CARACTER_COLS)
        df_ocu, meta_ocu = read_geih_csv(f_ocu, OCUPADOS_COLS)

        # Verify unique keys
        dup_car = int(df_car.duplicated(MERGE_KEYS).sum())
        dup_ocu = int(df_ocu.duplicated(MERGE_KEYS).sum())
        if dup_car > 0 or dup_ocu > 0:
            raise ValueError(f"Duplicate merge keys in {ym}: car={dup_car}, ocu={dup_ocu}")

        # Merge Caracteristicas generales + Ocupados
        df = df_car.merge(df_ocu, on=MERGE_KEYS, how="left", validate="one_to_one")
        matched_ocu = int((df["OCI"] == 1).sum())
        if matched_ocu != len(df_ocu):
            print(f"  WARNING {ym}: Ocupados rows={len(df_ocu)}, matched OCI==1={matched_ocu}")

        meta_noc: dict[str, Any] = {}
        if f_noc is not None:
            df_noc, meta_noc = read_geih_csv(f_noc, NO_OCUPADOS_COLS)
            dup_noc = int(df_noc.duplicated(MERGE_KEYS).sum())
            if dup_noc > 0:
                raise ValueError(f"Duplicate merge keys in No ocupados {ym}: {dup_noc}")
            df = df.merge(df_noc, on=MERGE_KEYS, how="left", validate="one_to_one")
        else:
            for c in ["DSI", "FFT", "P7250", "P7280", "P7350", "RAMA2D_D_R4"]:
                df[c] = np.nan

        df["YEAR_MONTH"] = ym
        # Ensure PER / MES are cleanly populated from directory if any NaNs
        yr, mo = int(ym[:4]), int(ym[5:7])
        df["PER"] = df["PER"].fillna(yr).astype("int16")
        df["MES"] = df["MES"].fillna(mo).astype("int8")

        # Compute informality definitions on occupied workers
        df["FORMAL_DANE"] = compute_dane_informality(df)
        df["INFORMAL_DANE"] = (1 - df["FORMAL_DANE"]).astype("Int8")

        # Pension-contribution definitions
        occ_mask = df["OCI"] == 1
        df["PENSION_COTIZ"] = pd.Series(pd.NA, index=df.index, dtype="Int8")
        df.loc[occ_mask, "PENSION_COTIZ"] = (df.loc[occ_mask, "P6920"] == 1).astype("Int8")

        df["PENSION_COTIZ_OR_PENS"] = pd.Series(pd.NA, index=df.index, dtype="Int8")
        df.loc[occ_mask, "PENSION_COTIZ_OR_PENS"] = df.loc[occ_mask, "P6920"].isin([1, 3]).astype("Int8")

        # Monthly validation gate stats (on OCI == 1)
        occ = df.loc[occ_mask]
        w = occ["FEX_C18"].to_numpy(dtype=np.float64)
        w_sum = float(np.nansum(w))

        ing_na_unw = float(occ["INGLABO"].isna().mean() * 100.0)
        ing_na_w = float(np.nansum(w[occ["INGLABO"].isna().to_numpy()]) / w_sum * 100.0)
        ing_zero_w = float(np.nansum(w[(occ["INGLABO"] == 0).to_numpy()]) / w_sum * 100.0)

        inf_dane = float(np.nansum(w[(occ["INFORMAL_DANE"] == 1).to_numpy()]) / w_sum * 100.0)
        inf_pens_strict = float(np.nansum(w[(occ["PENSION_COTIZ"] == 0).to_numpy()]) / w_sum * 100.0)
        inf_pens_incl = float(np.nansum(w[(occ["PENSION_COTIZ_OR_PENS"] == 0).to_numpy()]) / w_sum * 100.0)

        # Also check unemployed count (DSI == 1) for sanity
        w_unemp = float(df.loc[df["DSI"] == 1, "FEX_C18"].sum())
        td_pct = w_unemp / (w_sum + w_unemp) * 100.0 if (w_sum + w_unemp) > 0 else np.nan

        validation_rows.append({
            "YEAR_MONTH": ym,
            "unweighted_n_total": len(df),
            "unweighted_n_occ": len(occ),
            "weighted_occ": round(w_sum, 1),
            "weighted_occ_k": round(w_sum / 1000.0, 2),
            "td_pct": round(td_pct, 2),
            "pct_missing_inglabo_unw": round(ing_na_unw, 2),
            "pct_missing_inglabo_w": round(ing_na_w, 2),
            "pct_zero_inglabo_w": round(ing_zero_w, 2),
            "informality_dane_pct": round(inf_dane, 2),
            "informality_pension_strict_pct": round(inf_pens_strict, 2),
            "informality_pension_incl_ret_pct": round(inf_pens_incl, 2),
        })

        schema_log.append({
            "year_month": ym,
            "caracter": meta_car,
            "ocupados": meta_ocu,
            "no_ocupados": meta_noc,
        })

        monthly_frames.append(df)

    # Save schema log
    (OUT_TABLES / "00_module_schemas.json").write_text(
        json.dumps(schema_log, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Concatenate and optimize dtypes before saving parquet
    panel = pd.concat(monthly_frames, ignore_index=True)

    # Downcast float64 -> float32 for non-key, non-weight, non-income columns to keep parquet crisp
    keep_float64 = {"FEX_C18", "INGLABO", "P6500", "P6750", "P6585S2A1", "P6510S1", "P6590S1", "P6600S1"}
    for c in panel.columns:
        if c in keep_float64 or c in STRING_CODE_COLS or c == "YEAR_MONTH":
            continue
        if panel[c].dtype == "float64":
            panel[c] = panel[c].astype("float32")

    out_parquet = OUT_PROCESSED / "geih_panel.parquet"
    panel.to_parquet(out_parquet, index=False, compression="snappy")
    size_mb = out_parquet.stat().st_size / (1024 * 1024)
    print(f"\nSaved consolidated panel: {out_parquet} ({len(panel):,} rows, {panel.shape[1]} cols, {size_mb:.1f} MB)")

    val_df = pd.DataFrame(validation_rows)
    val_df.to_csv(OUT_TABLES / "01_validation_gate_monthly.csv", index=False)

    # Print full validation gate table
    print("\n" + "=" * 120)
    print("VALIDATION GATE: MONTHLY GEIH SUMMARY (2024-01 to 2026-09)")
    print("Note: informality_pension_strict = P6920 != 1 (not currently contributing to pension);")
    print("      informality_pension_incl_ret = P6920 not in {1, 3} (excluding already pensioned).")
    print("=" * 120)
    cols_show = [
        "YEAR_MONTH", "unweighted_n_occ", "weighted_occ_k", "td_pct",
        "pct_missing_inglabo_unw", "pct_missing_inglabo_w", "pct_zero_inglabo_w",
        "informality_dane_pct", "informality_pension_strict_pct", "informality_pension_incl_ret_pct"
    ]
    print(val_df[cols_show].to_string(index=False))

    # Cross-check rolling quarter Jul-Sep 2026 against anex-GEIHEISS-jul-sep2026.xlsx
    q3_26 = panel[(panel["YEAR_MONTH"].isin(["2026-07", "2026-08", "2026-09"])) & (panel["OCI"] == 1)]
    w_q3 = q3_26["FEX_C18"].to_numpy(dtype=np.float64)
    inf_q3 = float(np.nansum(w_q3[(q3_26["INFORMAL_DANE"] == 1).to_numpy()]) / np.nansum(w_q3) * 100.0)
    occ_q3_avg = float(np.nansum(w_q3) / 3.0 / 1000.0)
    print(f"\nRolling Quarter Check (Jul-Sep 2026): Avg Occupied = {occ_q3_avg:,.2f}k | DANE Informality = {inf_q3:.2f}%")

    # Also print wage variable diagnostics (INGLABO vs P6500 vs P6750 vs P6585S2A1)
    occ_all = panel[panel["OCI"] == 1]
    print("\nIncome Variable Coverage on Occupied Workers (2024-2026 pooled):")
    for v in ["INGLABO", "P6500", "P6750", "P6585S2A1"]:
        non_na = occ_all[v].notna().mean() * 100
        gt0 = (occ_all[v] > 0).mean() * 100
        med = occ_all.loc[occ_all[v] > 0, v].median()
        print(f"  {v:10s}: non-missing={non_na:5.1f}%, >0={gt0:5.1f}%, median(>0)=COP {med:,.0f}")

    # Check salaried (P6430 in {1,2,3}) relationship between INGLABO and P6500
    sal = occ_all[occ_all["P6430"].isin([1, 2, 3]) & occ_all["INGLABO"].notna() & occ_all["P6500"].notna()]
    eq_share = (sal["INGLABO"] == sal["P6500"]).mean() * 100
    gt_share = (sal["INGLABO"] > sal["P6500"]).mean() * 100
    lt_share = (sal["INGLABO"] < sal["P6500"]).mean() * 100
    print(f"  Salaried (P6430 in 1,2,3) with both INGLABO & P6500 (n={len(sal):,}):")
    print(f"    INGLABO == P6500: {eq_share:.1f}% | INGLABO > P6500: {gt_share:.1f}% | INGLABO < P6500: {lt_share:.1f}%")

    return val_df


def verify_existing_panel() -> dict[str, Any]:
    """
    Verifies that outputs/processed/geih_panel.parquet already contains OFICIO_C8
    (CIUO-08) and RAMA2D_R4 (2-digit CIIU Rev. 4) with full coverage on occupied
    workers, and reproduces the official DANE Sep 2026 bulletin figures
    (Jul-Sep 2026 rolling quarter: 24,160.50k occupied and 54.51% informality).
    Returns False in 'ok' if any required column is missing so the caller can rebuild.
    """
    out_parquet = OUT_PROCESSED / "geih_panel.parquet"
    if not out_parquet.exists():
        print(f"Panel not found at {out_parquet}; full build required.")
        return {"ok": False, "reason": "missing_file"}

    import pyarrow.parquet as pq
    schema_cols = set(pq.ParquetFile(out_parquet).schema.names)
    required_cols = {"OFICIO_C8", "RAMA2D_R4", "YEAR_MONTH", "OCI", "FEX_C18", "INFORMAL_DANE"}
    missing = sorted(required_cols - schema_cols)
    if missing:
        print(f"Panel missing required columns {missing}; rebuilding geih_panel.parquet...")
        return {"ok": False, "reason": f"missing_cols:{missing}"}

    df = pd.read_parquet(out_parquet, columns=list(required_cols))
    occ = df[df["OCI"] == 1]
    oficio_cov = float(occ["OFICIO_C8"].notna().mean() * 100.0)
    rama2d_cov = float(occ["RAMA2D_R4"].notna().mean() * 100.0)

    q3_26 = occ[occ["YEAR_MONTH"].isin(["2026-07", "2026-08", "2026-09"])]
    w_q3 = q3_26["FEX_C18"].to_numpy(dtype=np.float64)
    occ_q3_avg_k = float(np.nansum(w_q3) / 3.0 / 1000.0)
    inf_q3_pct = float(np.nansum(w_q3[(q3_26["INFORMAL_DANE"] == 1).to_numpy()]) / np.nansum(w_q3) * 100.0)

    print("=" * 85)
    print("STEP 1 VERIFICATION: outputs/processed/geih_panel.parquet")
    print("=" * 85)
    print(f"  Total rows: {len(df):,} | Occupied rows (OCI==1): {len(occ):,} | Total schema cols: {len(schema_cols)}")
    print(f"  OFICIO_C8 (CIUO-08) non-null on OCI==1 : {oficio_cov:.2f}% ({int(occ['OFICIO_C8'].notna().sum()):,}/{len(occ):,})")
    print(f"  RAMA2D_R4 (CIIU 2D) non-null on OCI==1 : {rama2d_cov:.2f}% ({int(occ['RAMA2D_R4'].notna().sum()):,}/{len(occ):,})")
    print(f"  DANE Bulletin Check (Jul-Sep 2026)     : Occupied = {occ_q3_avg_k:,.2f}k (target 24,160.50k) | Informality = {inf_q3_pct:.2f}% (target 54.51%)")

    ok = (
        oficio_cov > 99.9
        and rama2d_cov > 99.9
        and round(occ_q3_avg_k, 2) == 24160.50
        and round(inf_q3_pct, 2) == 54.51
    )
    if not ok:
        raise AssertionError("Panel verification failed against DANE Jul-Sep 2026 validation gate!")
    print("  STATUS: PASS — OFICIO_C8 and RAMA2D_R4 present at 100% coverage; DANE validation intact.")
    return {
        "ok": True,
        "total_rows": len(df),
        "occupied_rows": len(occ),
        "total_cols": len(schema_cols),
        "oficio_c8_cov_pct": oficio_cov,
        "rama2d_r4_cov_pct": rama2d_cov,
        "jul_sep_2026_occ_k": round(occ_q3_avg_k, 2),
        "jul_sep_2026_inf_pct": round(inf_q3_pct, 2),
    }


if __name__ == "__main__":
    if "--verify-only" in sys.argv:
        res = verify_existing_panel()
        if not res["ok"]:
            step0_inventory()
            step1_build_panel()
    else:
        step0_inventory()
        step1_build_panel()
        verify_existing_panel()
