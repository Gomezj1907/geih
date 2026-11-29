"""
Step 3: Disaggregated Labor Market Breakdown, RELAB Sectoral Minimum-Wage Exposure
(BanRep RML-38 Criterion), and Independent Contributors Recomposition (2024-2026).

1. Breaks down monthly employment, real wages (constant Dec 2025 COP), usual weekly hours,
   and pension-contribution formality (P6920 == 1) by firm size, occupational position,
   age, education, and broad sector.
2. Parses all sheets of data/external/anex-RELAB-empleo-ago2026.xlsx, including the 14-branch
   CIIU sectoral sheet ('RL dep sector'), classifies branches into High vs. Low SMMLV exposure
   following BanRep RML-38 (2025 share of formal salaried workers near 1 SMMLV above vs. below
   average), compares Jul-Aug 2026 YoY growth in RELAB, and extends the exact same sectoral
   exposure comparison in GEIH through September 2026.
3. Decomposes the +10.8% growth of independent pension contributors (Jan-Sep 2026 vs. 2025)
   by 2-digit CIIU (RAMA2D_R4), 14-branch CIIU, education, age, and work modality (P6765),
   cross-referencing against formal private salaried employment changes to test OPS substitution.
"""

from __future__ import annotations

import pathlib
import numpy as np
import openpyxl
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = pathlib.Path(__file__).resolve().parents[1]
PANEL_PATH = ROOT / "outputs" / "processed" / "geih_panel.parquet"
CPI_CSV = ROOT / "outputs" / "tables" / "02_cpi_monthly_2003_2026.csv"
RELAB_PATH = ROOT / "data" / "external" / "anex-RELAB-empleo-ago2026.xlsx"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_CHARTS = ROOT / "outputs" / "charts"
OUT_TABLES.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

SMMLV_2025 = 1_423_500.0
SMMLV_2026 = 1_750_905.0

plt.rcParams.update({
    "figure.dpi": 150,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "font.size": 9.5,
})

# Exact mapping between RELAB 'RL dep sector' 14 headers and CIIU Rev. 4 A.C. 2-digit codes
RELAB_CIIU14_SPEC = [
    ("Agricultura. ganadería. caza. silvicultura y pesca", "Agricultura, ganadería y pesca", "A (01-03)", 1, 3),
    ("Explotación de minas y canteras", "Explotación de minas y canteras", "B (05-09)", 5, 9),
    ("Industrias manufactureras", "Industrias manufactureras", "C (10-33)", 10, 33),
    ("Suministro de electricidad. gas. agua y gestión de desechos", "Electricidad, gas, agua y desechos", "D-E (35-39)", 35, 39),
    ("Construcción", "Construcción", "F (41-43)", 41, 43),
    ("Comercio y reparación de vehículos", "Comercio y reparación de vehículos", "G (45-47)", 45, 47),
    ("Transporte y almacenamiento", "Transporte y almacenamiento", "H (49-53)", 49, 53),
    ("Alojamiento y servicios de comida", "Alojamiento y servicios de comida", "I (55-56)", 55, 56),
    ("Información y comunicaciones", "Información y comunicaciones", "J (58-63)", 58, 63),
    ("Actividades financieras y de seguros", "Actividades financieras y de seguros", "K (64-66)", 64, 66),
    ("Actividades inmobiliarias", "Actividades inmobiliarias", "L (68)", 68, 68),
    ("Actividades profesionales. científicas. técnicas y servicios administrativos", "Actividades profesionales y admin.", "M-N (69-82)", 69, 82),
    ("Administración pública y defensa. educación y atención de la salud humana", "Admin. pública, educación y salud", "O-Q (84-88)", 84, 88),
    ("Actividades artísticas. entretenimiento. recreación y otras actividades de servicios", "Actividades artísticas y otros serv.", "R-U (90-99)", 90, 99),
]

RAMA2D_LABELS = {
    "01": "Agropecuaria y caza", "02": "Silvicultura", "03": "Pesca y acuicultura",
    "05": "Carbón", "06": "Petróleo y gas", "07": "Minerales metálicos", "08": "Otras minas", "09": "Serv. apoyo minería",
    "10": "Alimentos", "11": "Bebidas", "13": "Textiles", "14": "Confecciones", "15": "Cuero y calzado",
    "16": "Madera", "18": "Impresión", "20": "Químicos", "21": "Farmacéuticos", "22": "Caucho y plástico",
    "23": "Minerales no metálicos", "24": "Metalurgia", "25": "Productos metálicos", "27": "Equipo eléctrico",
    "28": "Maquinaria y equipo", "29": "Vehículos automotores", "31": "Muebles", "32": "Otras manufacturas",
    "33": "Instalación/mantenimiento maq.", "35": "Suministro electricidad/gas", "36": "Captación y dist. agua",
    "38": "Recolección/reciclaje desechos", "41": "Construcción edificaciones", "42": "Obras ingeniería civil",
    "43": "Actividades especializadas constr.", "45": "Comercio/mant. vehículos", "46": "Comercio al por mayor",
    "47": "Comercio al por menor", "49": "Transporte terrestre", "51": "Transporte aéreo",
    "52": "Almacenamiento y apoyo transp.", "53": "Correo y mensajería", "55": "Alojamiento",
    "56": "Servicios de comida y bebida", "58": "Edición", "59": "Cine, video y TV", "60": "Radio y programación",
    "61": "Telecomunicaciones", "62": "Desarrollo sistemas informáticos", "63": "Servicios de información",
    "64": "Servicios financieros", "65": "Seguros y fondos pensiones", "66": "Auxiliares financieros",
    "68": "Actividades inmobiliarias", "69": "Actividades jurídicas y contables",
    "70": "Consultoría de gestión empresarial", "71": "Arquitectura e ingeniería", "72": "Investigación y desarrollo",
    "73": "Publicidad y estudios de mercado", "74": "Otras profesionales y científicas", "75": "Veterinaria",
    "77": "Alquiler y arrendamiento", "78": "Actividades de empleo (temporales)", "79": "Agencias de viaje y turismo",
    "80": "Vigilancia y seguridad privada", "81": "Servicios a edificios y paisajismo",
    "82": "Apoyo a oficinas / BPO / call centers", "84": "Administración pública y defensa",
    "85": "Educación", "86": "Atención de la salud humana", "87": "Atención residencial medicalizada",
    "88": "Asistencia social sin alojamiento", "90": "Actividades creativas y artísticas",
    "91": "Bibliotecas y museos", "92": "Juegos de azar", "93": "Deportivas y recreativas",
    "94": "Asociaciones y sindicatos", "95": "Mantenimiento computadores/enseres",
    "96": "Otras actividades servicios personales", "97": "Hogares empleadores servicio doméstico",
    "99": "Organizaciones extraterritoriales",
}


def map_firm_size(p3069: pd.Series) -> pd.Series:
    out = pd.Series("Unknown", index=p3069.index, dtype="object")
    out.loc[p3069.isin([1, 2, 3, 4])] = "Micro (1-10)"
    out.loc[p3069.isin([5, 6, 7])] = "Small (11-50)"
    out.loc[p3069.isin([8, 9])] = "Medium (51-200)"
    out.loc[p3069 == 10] = "Large (201+)"
    return out


def map_occ_pos(p6430: pd.Series) -> pd.Series:
    out = pd.Series("Other", index=p6430.index, dtype="object")
    out.loc[p6430 == 1] = "Private Salaried"
    out.loc[p6430 == 2] = "Public Salaried"
    out.loc[p6430 == 4] = "Self-Employed"
    return out


def map_age_group(p6040: pd.Series) -> pd.Series:
    out = pd.Series("Under 18", index=p6040.index, dtype="object")
    out.loc[(p6040 >= 18) & (p6040 <= 28)] = "Youth (18-28)"
    out.loc[p6040 >= 29] = "Adult (29+)"
    return out


def map_edu_group(p3042: pd.Series) -> pd.Series:
    out = pd.Series("Unknown", index=p3042.index, dtype="object")
    out.loc[p3042.isin([1, 2, 3, 4, 5, 6])] = "Low Edu (<=HS)"
    out.loc[p3042.isin([7, 8, 9, 10, 11, 12, 13])] = "Higher Edu (Tech/Univ+)"
    return out


def map_sector(rama2d: pd.Series) -> pd.Series:
    r = pd.to_numeric(rama2d, errors="coerce")
    out = pd.Series("Unknown", index=r.index, dtype="object")
    out.loc[(r >= 1) & (r <= 3)] = "Agriculture"
    out.loc[(r >= 10) & (r <= 33)] = "Manufacturing"
    out.loc[(r >= 45) & (r <= 47)] = "Retail/Wholesale"
    out.loc[(r >= 55) & (r <= 56)] = "Accommodation/Food"
    out.loc[((r >= 49) & (r <= 53)) | ((r >= 58) & (r <= 99))] = "Services"
    out.loc[((r >= 5) & (r <= 9)) | ((r >= 35) & (r <= 43))] = "Mining/Util/Constr"
    return out


def map_ciiu14(rama2d: pd.Series) -> pd.Series:
    r = pd.to_numeric(rama2d, errors="coerce")
    out = pd.Series("No informa", index=r.index, dtype="object")
    for _, clean_name, _, lo, hi in RELAB_CIIU14_SPEC:
        out.loc[(r >= lo) & (r <= hi)] = clean_name
    return out


def prepare_psu_index(df_sub: pd.DataFrame, pre_months: list[str], post_months: list[str]) -> dict[str, object]:
    """Pre-indexes PSU codes once per period for fast vectorized PSU variance calculation."""
    sub = df_sub[df_sub["YEAR_MONTH"].isin(pre_months + post_months)].copy()
    is_pre = sub["YEAR_MONTH"].isin(pre_months).to_numpy()
    ym_codes, ym_uniques = pd.factorize(sub["YEAR_MONTH"], sort=True)
    psu_key = ym_codes.astype("int64") * 1_000_000_000 + sub["DIRECTORIO"].astype("int64").to_numpy()
    psu_codes, psu_uniques = pd.factorize(psu_key, sort=False)
    psu_ym = (psu_uniques // 1_000_000_000).astype(int)
    pre_ym_set = {i for i, m in enumerate(ym_uniques) if m in pre_months}
    psu_is_pre = np.array([ y in pre_ym_set for y in psu_ym ], dtype=bool)
    return {
        "index": sub.index,
        "is_pre": is_pre,
        "fex": sub["FEX_C18"].to_numpy(dtype=np.float64),
        "psu_codes": psu_codes,
        "n_psu": len(psu_uniques),
        "psu_ym": psu_ym,
        "psu_is_pre": psu_is_pre,
        "n_ym": len(ym_uniques),
        "n_pre_m": float(len(pre_months)),
        "n_post_m": float(len(post_months)),
    }


def fast_psu_total_diff(
    idx_cache: dict[str, object], hit_series: pd.Series
) -> tuple[float, float, float, float, int, int, float]:
    """Vectorized exact stratified-by-month PSU standard error for Δk = post_k - pre_k."""
    hit = hit_series.loc[idx_cache["index"]].to_numpy(dtype=bool)
    is_pre = idx_cache["is_pre"]
    fex = idx_cache["fex"]
    psu_codes = idx_cache["psu_codes"]
    n_psu = idx_cache["n_psu"]
    psu_ym = idx_cache["psu_ym"]
    psu_is_pre = idx_cache["psu_is_pre"]
    n_ym = idx_cache["n_ym"]
    n_pre_m = idx_cache["n_pre_m"]
    n_post_m = idx_cache["n_post_m"]

    n0 = int(np.sum(hit & is_pre))
    n1 = int(np.sum(hit & (~is_pre)))

    w_hit = np.where(hit, fex, 0.0)
    psu_w = np.bincount(psu_codes, weights=w_hit, minlength=n_psu)
    psu_sk = np.where(psu_is_pre, psu_w / n_pre_m / 1000.0, psu_w / n_post_m / 1000.0)

    k_pre = float(np.sum(psu_sk[psu_is_pre]))
    k_post = float(np.sum(psu_sk[~psu_is_pre]))
    dk = k_post - k_pre

    var_tot = 0.0
    for m_idx in range(n_ym):
        m_mask = psu_ym == m_idx
        g_cnt = int(np.sum(m_mask))
        if g_cnt > 1:
            s = psu_sk[m_mask]
            var_tot += (g_cnt / (g_cnt - 1.0)) * float(np.sum((s - np.mean(s)) ** 2))

    se_dk = float(np.sqrt(max(var_tot, 0.0)))
    t_stat = dk / se_dk if se_dk > 0 else 0.0
    p_val = float(2.0 * stats.t.sf(abs(t_stat), df=max(n_psu - n_ym, 1)))
    return k_pre, k_post, dk, se_dk, n0, n1, p_val


def aggregate_by_dimension(occ: pd.DataFrame, dim_col: str, dim_name: str) -> pd.DataFrame:
    rows = []
    for (ym, grp_val), g in occ.groupby(["YEAR_MONTH", dim_col], sort=True):
        if grp_val in ("Unknown", "Under 18"):
            continue
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        w_sum = float(np.sum(w))
        if w_sum <= 0:
            continue

        p_cot = (g["PENSION_COTIZ"] == 1).to_numpy()
        f_dane = (g["FORMAL_DANE"] == 1).to_numpy()

        ing = g["REAL_INGLABO"].to_numpy(dtype=np.float64)
        m_ing = np.isfinite(ing) & (ing > 0)
        mean_rw = float(np.sum(ing[m_ing] * w[m_ing]) / np.sum(w[m_ing])) if np.any(m_ing) else np.nan

        hrs = g["P6800"].to_numpy(dtype=np.float64)
        m_h = np.isfinite(hrs) & (hrs > 0)
        mean_h = float(np.sum(hrs[m_h] * w[m_h]) / np.sum(w[m_h])) if np.any(m_h) else np.nan

        rows.append({
            "dimension": dim_name,
            "group": grp_val,
            "YEAR_MONTH": ym,
            "n_unweighted": len(g),
            "emp_k": round(w_sum / 1000.0, 2),
            "pension_formal_k": round(float(np.sum(w[p_cot]) / 1000.0), 2),
            "pension_formal_pct": round(float(np.sum(w[p_cot]) / w_sum * 100.0), 2),
            "dane_formal_pct": round(float(np.sum(w[f_dane]) / w_sum * 100.0), 2),
            "real_mean_wage": round(mean_rw, 0) if np.isfinite(mean_rw) else np.nan,
            "mean_usual_hours": round(mean_h, 2) if np.isfinite(mean_h) else np.nan,
        })

    res = pd.DataFrame(rows).sort_values(["group", "YEAR_MONTH"]).reset_index(drop=True)
    res["emp_yoy_pct"] = res.groupby("group")["emp_k"].transform(lambda s: (s / s.shift(12) - 1) * 100)
    res["pension_formal_yoy_pct"] = res.groupby("group")["pension_formal_k"].transform(lambda s: (s / s.shift(12) - 1) * 100)
    res["pension_rate_yoy_pp"] = res.groupby("group")["pension_formal_pct"].transform(lambda s: s - s.shift(12))
    res["real_wage_yoy_pct"] = res.groupby("group")["real_mean_wage"].transform(lambda s: (s / s.shift(12) - 1) * 100)
    res["hours_yoy_diff"] = res.groupby("group")["mean_usual_hours"].transform(lambda s: s - s.shift(12))
    return res


def safe_float(val) -> float:
    if val is None:
        return np.nan
    try:
        return float(val)
    except (ValueError, TypeError):
        return np.nan


def parse_relab() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    wb = openpyxl.load_workbook(RELAB_PATH, read_only=True, data_only=True)
    sheet_names = list(wb.sheetnames)

    # Sheet: RL dep - ind
    ws1 = wb["RL dep - ind"]
    rec1 = []
    for row in ws1.iter_rows(values_only=True):
        if len(row) >= 6 and hasattr(row[1], "strftime"):
            ym = row[1].strftime("%Y-%m")
            rec1.append({
                "YEAR_MONTH": ym,
                "relab_dep_obs": safe_float(row[2]),
                "relab_ind_obs": safe_float(row[3]),
                "relab_dep_act1m": safe_float(row[4]),
                "relab_ind_act1m": safe_float(row[5]),
                "relab_dep_est12m": safe_float(row[6]) if len(row) > 6 else np.nan,
                "relab_ind_est12m": safe_float(row[7]) if len(row) > 7 else np.nan,
            })
    df1 = pd.DataFrame(rec1)

    # Sheet: RL dep público-privado
    ws2 = wb["RL dep público-privado"]
    rec2 = []
    for row in ws2.iter_rows(values_only=True):
        if len(row) >= 8 and hasattr(row[1], "strftime"):
            ym = row[1].strftime("%Y-%m")
            rec2.append({
                "YEAR_MONTH": ym,
                "relab_dep_public": safe_float(row[4]),
                "relab_dep_private": safe_float(row[7]),
            })
    df2 = pd.DataFrame(rec2)

    # Sheet: RL dep sector (14 CIIU Rev. 4 macro-branches)
    ws_sec = wb["RL dep sector"]
    sec_rows_raw = list(ws_sec.iter_rows(values_only=True))
    wb.close()

    hdr_idx = None
    for idx, r in enumerate(sec_rows_raw[:20]):
        if r and len(r) > 2 and str(r[1]).strip().lower().startswith("mes"):
            hdr_idx = idx
            break
    if hdr_idx is None:
        raise ValueError("Could not locate 'Mes / Sector' header in 'RL dep sector'")

    raw_to_clean = {raw_h: (clean_h, code_lbl) for raw_h, clean_h, code_lbl, _, _ in RELAB_CIIU14_SPEC}
    col_map = {}
    for j, cell in enumerate(sec_rows_raw[hdr_idx]):
        if j >= 2 and cell is not None and str(cell).strip() in raw_to_clean:
            col_map[j] = raw_to_clean[str(cell).strip()]

    sec_records = []
    for r in sec_rows_raw[hdr_idx + 1 :]:
        if len(r) > 2 and hasattr(r[1], "strftime"):
            ym = r[1].strftime("%Y-%m")
            for j, (clean_h, code_lbl) in col_map.items():
                val = safe_float(r[j]) if j < len(r) else np.nan
                if np.isfinite(val):
                    sec_records.append({
                        "YEAR_MONTH": ym,
                        "ciiu14": clean_h,
                        "ciiu_code": code_lbl,
                        "relab_dep": val,
                    })
    relab_sec = pd.DataFrame(sec_records)

    relab = df1.merge(df2, on="YEAR_MONTH", how="outer").sort_values("YEAR_MONTH").reset_index(drop=True)
    relab = relab[relab["YEAR_MONTH"] >= "2023-01"].copy().reset_index(drop=True)
    for col in ["relab_dep_obs", "relab_dep_act1m", "relab_dep_private", "relab_dep_public", "relab_ind_obs", "relab_ind_act1m"]:
        relab[f"{col}_yoy_pct"] = (relab[col] / relab[col].shift(12) - 1) * 100.0

    return relab, relab_sec, sheet_names


def run_relab_and_geih_exposure(occ: pd.DataFrame, relab_sec: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Implements Block 3.1:
      - Computes 2025 SMMLV exposure per CIIU-14 branch using BanRep RML-38 criterion
        (share of formal salaried workers near the 2025 minimum wage above vs. below average).
      - Compares RELAB dependent employment YoY growth in H1-2026, Jul 2026, Aug 2026, and
        Jul-Aug 2026 between High-Exposure and Low-Exposure branches (both All 14 and
        13 Private-Dominated branches excluding O-Q Public Admin/Education/Health).
      - Extends the exact same High vs. Low exposure comparison in GEIH formal salaried
        workers through September 2026 (Jul-Aug 2026 and Jul-Sep 2026).
    """
    occ_c = occ.copy()
    occ_c["CIIU14"] = map_ciiu14(occ_c["RAMA2D_R4"])
    occ_c["IS_FORMAL_DEP"] = occ_c["P6430"].isin([1, 2]) & (occ_c["PENSION_COTIZ"] == 1)
    occ_c["IS_PRIV_FORMAL_SAL"] = (occ_c["P6430"] == 1) & (occ_c["PENSION_COTIZ"] == 1)

    # 2025 Private Formal Salaried Exposure (BanRep RML-38: share of formal private salaried near 2025 SMMLV)
    # Also retain all-formal-salaried (P6430 in {1,2}) exposure for robustness
    f25 = occ_c[(occ_c["PER"] == 2025) & occ_c["IS_PRIV_FORMAL_SAL"] & (occ_c["INGLABO"] > 0)].copy()
    f25["near_mw_095_105"] = ((f25["INGLABO"] >= 0.95 * SMMLV_2025) & (f25["INGLABO"] <= 1.05 * SMMLV_2025)).astype(float)
    f25["near_mw_090_115"] = ((f25["INGLABO"] >= 0.90 * SMMLV_2025) & (f25["INGLABO"] <= 1.15 * SMMLV_2025)).astype(float)
    f25["bite_095_123"] = ((f25["INGLABO"] >= 0.95 * SMMLV_2025) & (f25["INGLABO"] < SMMLV_2026)).astype(float)

    f25_alldep = occ_c[(occ_c["PER"] == 2025) & occ_c["IS_FORMAL_DEP"] & (occ_c["INGLABO"] > 0)].copy()
    f25_alldep["near_mw_095_105"] = ((f25_alldep["INGLABO"] >= 0.95 * SMMLV_2025) & (f25_alldep["INGLABO"] <= 1.05 * SMMLV_2025)).astype(float)
    nat_avg_alldep = float(np.average(f25_alldep["near_mw_095_105"], weights=f25_alldep["FEX_C18"]) * 100.0)

    nat_avg_095_105 = float(np.average(f25["near_mw_095_105"], weights=f25["FEX_C18"]) * 100.0)
    nat_avg_090_115 = float(np.average(f25["near_mw_090_115"], weights=f25["FEX_C18"]) * 100.0)
    nat_avg_bite = float(np.average(f25["bite_095_123"], weights=f25["FEX_C18"]) * 100.0)

    exp_meta = {}
    exp_alldep_grp = {}
    for _, clean_name, code_lbl, _, _ in RELAB_CIIU14_SPEC:
        g = f25[f25["CIIU14"] == clean_name]
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        s_105 = float(np.average(g["near_mw_095_105"], weights=w) * 100.0)
        s_115 = float(np.average(g["near_mw_090_115"], weights=w) * 100.0)
        s_bite = float(np.average(g["bite_095_123"], weights=w) * 100.0)

        ga = f25_alldep[f25_alldep["CIIU14"] == clean_name]
        sa_105 = float(np.average(ga["near_mw_095_105"], weights=ga["FEX_C18"]) * 100.0)
        exp_alldep_grp[clean_name] = "Alta exposición" if sa_105 > nat_avg_alldep else "Baja exposición"

        exp_meta[clean_name] = {
            "ciiu_code": code_lbl,
            "n_2025_formal_sal": len(g),
            "mw_share_095_105_pct": s_105,
            "mw_share_090_115_pct": s_115,
            "mw_bite_095_123_pct": s_bite,
            "exposure_group": "Alta exposición" if s_105 > nat_avg_095_105 else "Baja exposición",
        }

    rs = relab_sec[relab_sec["YEAR_MONTH"] >= "2024-01"].copy()
    rs["exposure_group"] = rs["ciiu14"].map(lambda s: exp_meta[s]["exposure_group"])

    def relab_period_stats(sub_r: pd.DataFrame) -> dict[str, float]:
        m = sub_r.groupby("YEAR_MONTH")["relab_dep"].sum()
        h1_25 = float(m.loc["2025-01":"2025-06"].mean() / 1000.0)
        h1_26 = float(m.loc["2026-01":"2026-06"].mean() / 1000.0)
        jul_25, jul_26 = float(m.loc["2025-07"] / 1000.0), float(m.loc["2026-07"] / 1000.0)
        aug_25, aug_26 = float(m.loc["2025-08"] / 1000.0), float(m.loc["2026-08"] / 1000.0)
        ja_25 = 0.5 * (jul_25 + aug_25)
        ja_26 = 0.5 * (jul_26 + aug_26)
        return {
            "relab_h1_2025_k": round(h1_25, 2),
            "relab_h1_2026_k": round(h1_26, 2),
            "relab_h1_yoy_pct": round((h1_26 / h1_25 - 1.0) * 100.0, 2),
            "relab_jul26_yoy_pct": round((jul_26 / jul_25 - 1.0) * 100.0, 2),
            "relab_aug26_yoy_pct": round((aug_26 / aug_25 - 1.0) * 100.0, 2),
            "relab_jul_aug_2025_k": round(ja_25, 2),
            "relab_jul_aug_2026_k": round(ja_26, 2),
            "relab_jul_aug_diff_k": round(ja_26 - ja_25, 2),
            "relab_jul_aug_yoy_pct": round((ja_26 / ja_25 - 1.0) * 100.0, 2),
        }

    h1_25_m = ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06"]
    h1_26_m = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]
    ja_25_m = ["2025-07", "2025-08"]
    ja_26_m = ["2026-07", "2026-08"]
    q3_25_m = ["2025-07", "2025-08", "2025-09"]
    q3_26_m = ["2026-07", "2026-08", "2026-09"]

    idx_h1 = prepare_psu_index(occ_c, h1_25_m, h1_26_m)
    idx_ja = prepare_psu_index(occ_c, ja_25_m, ja_26_m)
    idx_q3 = prepare_psu_index(occ_c, q3_25_m, q3_26_m)

    rows_out = []

    # Individual 14 branches
    for _, clean_name, code_lbl, _, _ in RELAB_CIIU14_SPEC:
        em = exp_meta[clean_name]
        r_st = relab_period_stats(rs[rs["ciiu14"] == clean_name])

        hit_s = (occ_c["CIIU14"] == clean_name) & occ_c["IS_FORMAL_DEP"]
        gh1_25, gh1_26, _, _, _, _, _ = fast_psu_total_diff(idx_h1, hit_s)
        gja_25, gja_26, _, _, _, _, _ = fast_psu_total_diff(idx_ja, hit_s)
        gq3_25, gq3_26, gq3_dk, gq3_se, n_q3_25, n_q3_26, gq3_p = fast_psu_total_diff(idx_q3, hit_s)

        rows_out.append({
            "row_type": "branch_ciiu14",
            "sector_or_group": clean_name,
            "ciiu_code": code_lbl,
            "exposure_group": em["exposure_group"],
            "n_2025_geih_formal": em["n_2025_formal_sal"],
            "mw_share_095_105_pct": round(em["mw_share_095_105_pct"], 2),
            "mw_share_090_115_pct": round(em["mw_share_090_115_pct"], 2),
            "mw_bite_095_123_pct": round(em["mw_bite_095_123_pct"], 2),
            **r_st,
            "geih_h1_yoy_pct": round((gh1_26 / gh1_25 - 1.0) * 100.0, 2),
            "geih_jul_aug_yoy_pct": round((gja_26 / gja_25 - 1.0) * 100.0, 2),
            "geih_q3_jul_sep_2025_k": round(gq3_25, 2),
            "geih_q3_jul_sep_2026_k": round(gq3_26, 2),
            "geih_q3_diff_k": round(gq3_dk, 2),
            "geih_q3_se_diff_k": round(gq3_se, 2),
            "geih_q3_p_diff": round(gq3_p, 4),
            "geih_q3_yoy_pct": round((gq3_26 / gq3_25 - 1.0) * 100.0, 2),
            "n_geih_q3_25_26": n_q3_25 + n_q3_26,
        })

    # Aggregated High vs Low exposure (7 vs 7 under private formal salaried avg 34.07%, + 9 vs 5 under all-formal avg 31.03%)
    high_branches = [k for k, v in exp_meta.items() if v["exposure_group"] == "Alta exposición"]
    low_branches_all = [k for k, v in exp_meta.items() if v["exposure_group"] == "Baja exposición"]
    low_branches_priv = [k for k in low_branches_all if k != "Admin. pública, educación y salud"]

    high_alldep = [k for k, grp in exp_alldep_grp.items() if grp == "Alta exposición"]
    low_alldep = [k for k, grp in exp_alldep_grp.items() if grp == "Baja exposición"]

    agg_defs = [
        ("summary_group", f"Alta exposición ({len(high_branches)} ramas > prom. priv. {nat_avg_095_105:.2f}%)", f"{len(high_branches)} ramas CIIU", "Alta exposición", high_branches, occ_c["IS_FORMAL_DEP"]),
        ("summary_group", f"Baja exposición — Total ({len(low_branches_all)} ramas <= prom. priv. {nat_avg_095_105:.2f}%)", f"{len(low_branches_all)} ramas CIIU", "Baja exposición", low_branches_all, occ_c["IS_FORMAL_DEP"]),
        ("summary_group", f"Baja exposición — Sin Admin. Pública/Educ./Salud ({len(low_branches_priv)} ramas)", f"{len(low_branches_priv)} ramas CIIU (sin O-Q)", "Baja exposición (priv.)", low_branches_priv, occ_c["IS_FORMAL_DEP"]),
        ("summary_robustness_alldep", f"Robustez umbral total dep. ({nat_avg_alldep:.2f}%): Alta ({len(high_alldep)} ramas, incl. Constr./Transp.)", f"{len(high_alldep)} ramas CIIU", "Alta (umbral dep.)", high_alldep, occ_c["IS_FORMAL_DEP"]),
        ("summary_robustness_alldep", f"Robustez umbral total dep. ({nat_avg_alldep:.2f}%): Baja ({len(low_alldep)} ramas)", f"{len(low_alldep)} ramas CIIU", "Baja (umbral dep.)", low_alldep, occ_c["IS_FORMAL_DEP"]),
        ("summary_geih_priv_only", f"GEIH Asal. Priv. Formal — Alta exposición ({len(high_branches)} ramas)", f"{len(high_branches)} ramas CIIU (P6430=1)", "Alta exposición", high_branches, occ_c["IS_PRIV_FORMAL_SAL"]),
        ("summary_geih_priv_only", f"GEIH Asal. Priv. Formal — Baja exposición ({len(low_branches_priv)} ramas sin O-Q)", f"{len(low_branches_priv)} ramas CIIU (P6430=1)", "Baja exposición (priv.)", low_branches_priv, occ_c["IS_PRIV_FORMAL_SAL"]),
    ]

    for r_type, lbl, c_code, exp_g, b_list, dep_mask in agg_defs:
        f_sub = f25[f25["CIIU14"].isin(b_list)]
        w_f = f_sub["FEX_C18"].to_numpy(dtype=np.float64)
        r_st = relab_period_stats(rs[rs["ciiu14"].isin(b_list)])

        hit_s = occ_c["CIIU14"].isin(b_list) & dep_mask
        gh1_25, gh1_26, _, _, _, _, _ = fast_psu_total_diff(idx_h1, hit_s)
        gja_25, gja_26, _, _, _, _, _ = fast_psu_total_diff(idx_ja, hit_s)
        gq3_25, gq3_26, gq3_dk, gq3_se, n_q3_25, n_q3_26, gq3_p = fast_psu_total_diff(idx_q3, hit_s)

        rows_out.append({
            "row_type": r_type,
            "sector_or_group": lbl,
            "ciiu_code": c_code,
            "exposure_group": exp_g,
            "n_2025_geih_formal": len(f_sub),
            "mw_share_095_105_pct": round(float(np.average(f_sub["near_mw_095_105"], weights=w_f) * 100.0), 2),
            "mw_share_090_115_pct": round(float(np.average(f_sub["near_mw_090_115"], weights=w_f) * 100.0), 2),
            "mw_bite_095_123_pct": round(float(np.average(f_sub["bite_095_123"], weights=w_f) * 100.0), 2),
            **r_st,
            "geih_h1_yoy_pct": round((gh1_26 / gh1_25 - 1.0) * 100.0, 2),
            "geih_jul_aug_yoy_pct": round((gja_26 / gja_25 - 1.0) * 100.0, 2),
            "geih_q3_jul_sep_2025_k": round(gq3_25, 2),
            "geih_q3_jul_sep_2026_k": round(gq3_26, 2),
            "geih_q3_diff_k": round(gq3_dk, 2),
            "geih_q3_se_diff_k": round(gq3_se, 2),
            "geih_q3_p_diff": round(gq3_p, 4),
            "geih_q3_yoy_pct": round((gq3_26 / gq3_25 - 1.0) * 100.0, 2),
            "n_geih_q3_25_26": n_q3_25 + n_q3_26,
        })

    # Cross-branch WLS regression test across the 14 RELAB sectors (weighted by Jul-Aug 2025 RELAB size)
    br_df = pd.DataFrame([r for r in rows_out if r["row_type"] == "branch_ciiu14"])
    for sample_tag, sub_b in [("all_14_branches", br_df), ("excl_pub_13_branches", br_df[br_df["ciiu_code"] != "O-Q (84-88)"])]:
        x_hi = (sub_b["exposure_group"] == "Alta exposición").astype(float).to_numpy()
        X = sm.add_constant(x_hi)
        y = sub_b["relab_jul_aug_yoy_pct"].to_numpy(dtype=np.float64)
        w = sub_b["relab_jul_aug_2025_k"].to_numpy(dtype=np.float64)
        fit = sm.WLS(y, X, weights=w).fit(cov_type="HC1")
        rows_out.append({
            "row_type": "wls_cross_branch_test",
            "sector_or_group": f"Diferencia Alta - Baja exposición RELAB Jul-Ago ({sample_tag}, N={len(sub_b)})",
            "ciiu_code": f"beta={fit.params[1]:+.2f}pp, SE={fit.bse[1]:.2f}, p={fit.pvalues[1]:.4f}",
            "exposure_group": "Diff (Alta - Baja)",
            "n_2025_geih_formal": len(sub_b),
            "mw_share_095_105_pct": round(nat_avg_095_105, 2),
            "mw_share_090_115_pct": round(nat_avg_090_115, 2),
            "mw_bite_095_123_pct": round(nat_avg_bite, 2),
            "relab_h1_2025_k": np.nan,
            "relab_h1_2026_k": np.nan,
            "relab_h1_yoy_pct": np.nan,
            "relab_jul26_yoy_pct": np.nan,
            "relab_aug26_yoy_pct": np.nan,
            "relab_jul_aug_2025_k": np.nan,
            "relab_jul_aug_2026_k": np.nan,
            "relab_jul_aug_diff_k": round(float(fit.bse[1]), 3),  # stores HC1 SE
            "relab_jul_aug_yoy_pct": round(float(fit.params[1]), 2),
            "geih_h1_yoy_pct": np.nan,
            "geih_jul_aug_yoy_pct": np.nan,
            "geih_q3_jul_sep_2025_k": np.nan,
            "geih_q3_jul_sep_2026_k": np.nan,
            "geih_q3_diff_k": np.nan,
            "geih_q3_se_diff_k": round(float(fit.bse[1]), 3),
            "geih_q3_p_diff": round(float(fit.pvalues[1]), 4),
            "geih_q3_yoy_pct": np.nan,
            "n_geih_q3_25_26": len(sub_b),
        })

    exp_out_df = pd.DataFrame(rows_out)
    exp_out_df.to_csv(OUT_TABLES / "03_relab_high_low_exposure.csv", index=False)

    # Monthly RELAB High vs Low series for plotting
    rs_m = (
        rs.groupby(["YEAR_MONTH", "exposure_group"])["relab_dep"]
        .sum()
        .unstack("exposure_group")
        .sort_index()
    )
    rs_priv = (
        rs[rs["ciiu14"] != "Admin. pública, educación y salud"]
        .groupby(["YEAR_MONTH", "exposure_group"])["relab_dep"]
        .sum()
        .unstack("exposure_group")
        .sort_index()
    )
    rs_m["Baja_sin_OQ"] = rs_priv["Baja exposición"]
    rs_yoy = (rs_m / rs_m.shift(12) - 1.0) * 100.0
    return exp_out_df, rs_yoy


def run_independent_recomposition(occ: pd.DataFrame) -> pd.DataFrame:
    """
    Implements Block 3.2:
      Decomposes Jan-Sep 2025 vs. Jan-Sep 2026 growth of independent pension contributors
      (P6430 in {4, 5} & PENSION_COTIZ == 1, plus self-employed P6430 == 4) by:
        - RAMA2D_R4 (2-digit CIIU)
        - CIIU14 (14 macro-sectors)
        - Education (broad <=HS vs. Higher, and 6 detailed DANE categories)
        - Age group (18-28, 29-44, 45-59, 60+)
        - Work modality P6765
      Crossed directly against changes in formal private salaried employment (P6430 == 1 & PENSION_COTIZ == 1).
    """
    m25 = [f"2025-{m:02d}" for m in range(1, 10)]
    m26 = [f"2026-{m:02d}" for m in range(1, 10)]
    js = occ[occ["YEAR_MONTH"].isin(m25 + m26)].copy()

    js["RAMA2D"] = js["RAMA2D_R4"].astype(str).str.replace(r"\.0$", "", regex=True).str.strip().str.zfill(2)
    js["CIIU14"] = map_ciiu14(js["RAMA2D"])

    js["EDU_BROAD"] = np.where(js["P3042"].isin([1, 2, 3, 4, 5, 6]), "Educación <= Bachillerato", "Educación Superior (Téc./Univ./Posg.)")
    js["EDU_DETAIL"] = "No informa"
    js.loc[js["P3042"].isin([1, 2, 3]), "EDU_DETAIL"] = "1. Ninguno / Básica primaria"
    js.loc[js["P3042"] == 4, "EDU_DETAIL"] = "2. Básica secundaria"
    js.loc[js["P3042"].isin([5, 6, 7]), "EDU_DETAIL"] = "3. Educación media (Bachillerato)"
    js.loc[js["P3042"].isin([8, 9]), "EDU_DETAIL"] = "4. Técnica / Tecnológica"
    js.loc[js["P3042"] == 10, "EDU_DETAIL"] = "5. Universitaria"
    js.loc[js["P3042"].isin([11, 12, 13]), "EDU_DETAIL"] = "6. Posgrado"

    js["AGE_DETAIL"] = pd.cut(
        js["P6040"],
        bins=[-1, 17, 28, 44, 59, 130],
        labels=["<18", "18-28 (Jóvenes)", "29-44 (Adultos jóvenes)", "45-59 (Adultos maduros)", "60+ (Mayores)"],
    ).astype(str)

    p6765_labels = {
        1: "P6765=1: Trabaja solo / prestación servicios sin negocio",
        2: "P6765=2: Socio / familiar sin negocio establecido",
        3: "P6765=3: Contratista subcontratado / destajo",
        4: "P6765=4: Otra modalidad independiente sin local",
        5: "P6765=5: Agropecuario cuenta propia",
        6: "P6765=6: Oficio ambulante / domicilio",
        7: "P6765=7: Con negocio / empresa establecida",
        8: "P6765=8: Otro",
    }
    js["MODALITY_P6765"] = js["P6765"].map(lambda x: p6765_labels.get(int(x), "No aplica / asalariado") if pd.notna(x) else "No aplica / asalariado")

    js["IND_COTIZ"] = js["P6430"].isin([4, 5]) & (js["PENSION_COTIZ"] == 1)
    js["SELF_COTIZ"] = (js["P6430"] == 4) & (js["PENSION_COTIZ"] == 1)
    js["PRIV_SAL_FORMAL"] = (js["P6430"] == 1) & (js["PENSION_COTIZ"] == 1)

    idx_js = prepare_psu_index(js, m25, m26)
    rec_rows = []

    # Overall totals first
    i25_tot, i26_tot, total_ind_dk, _, _, _, _ = fast_psu_total_diff(idx_js, js["IND_COTIZ"])
    for tot_code, tot_lbl, ind_col in [
        ("TOTAL_INDEP_4_5", "Total independientes cotizantes (P6430 en {4,5})", "IND_COTIZ"),
        ("TOTAL_CUENTA_PROPIA_4", "Total cuenta propia cotizantes (P6430 == 4)", "SELF_COTIZ"),
    ]:
        i25, i26, idk, ise, ni25, ni26, ip = fast_psu_total_diff(idx_js, js[ind_col])
        s25, s26, sdk, sse, ns25, ns26, sp = fast_psu_total_diff(idx_js, js["PRIV_SAL_FORMAL"])
        rec_rows.append({
            "dimension": "total",
            "category_code": tot_code,
            "category_label": tot_lbl,
            "n_ind_25_26": ni25 + ni26,
            "ind_cotiz_2025_k": round(i25, 2),
            "ind_cotiz_2026_k": round(i26, 2),
            "ind_diff_k": round(idk, 2),
            "ind_se_diff_k": round(ise, 2),
            "ind_p_diff": round(ip, 4),
            "ind_yoy_pct": round((i26 / i25 - 1.0) * 100.0, 2),
            "share_of_total_ind_growth_pct": round(idk / total_ind_dk * 100.0, 2),
            "n_priv_sal_25_26": ns25 + ns26,
            "priv_sal_formal_2025_k": round(s25, 2),
            "priv_sal_formal_2026_k": round(s26, 2),
            "priv_sal_diff_k": round(sdk, 2),
            "priv_sal_se_diff_k": round(sse, 2),
            "priv_sal_p_diff": round(sp, 4),
            "priv_sal_yoy_pct": round((s26 / s25 - 1.0) * 100.0, 2),
            "ops_substitution_flag": "Referencia agregada",
        })

    js["EDU_X_CIIU14"] = js["EDU_BROAD"] + " | " + js["CIIU14"]

    dim_configs = [
        ("education_broad", "EDU_BROAD", None),
        ("education_detail", "EDU_DETAIL", None),
        ("age_group", "AGE_DETAIL", {"<18"}),
        ("modality_p6765", "MODALITY_P6765", {"No aplica / asalariado"}),
        ("ciiu14", "CIIU14", {"No informa"}),
        ("edu_x_ciiu14", "EDU_X_CIIU14", {"Educación <= Bachillerato | No informa", "Educación Superior (Téc./Univ./Posg.) | No informa"}),
    ]

    for dim_name, col_name, skip_vals in dim_configs:
        cats = sorted(js[col_name].dropna().unique())
        for cat in cats:
            if skip_vals and cat in skip_vals:
                continue
            i25, i26, idk, ise, ni25, ni26, ip = fast_psu_total_diff(idx_js, (js[col_name] == cat) & js["IND_COTIZ"])
            s25, s26, sdk, sse, ns25, ns26, sp = fast_psu_total_diff(idx_js, (js[col_name] == cat) & js["PRIV_SAL_FORMAL"])
            if i25 < 0.2 and i26 < 0.2 and s25 < 0.2:
                continue

            flag = "Co-expansión" if (idk > 1.0 and sdk > 1.0) else (
                "Posible sustitución OPS (indep sube, asal. cae/estanca)" if (idk > 2.0 and sdk <= 1.0) else (
                    "Contracción indep." if idk < -1.0 else "Estable / menor"
                )
            )
            rec_rows.append({
                "dimension": dim_name,
                "category_code": str(cat),
                "category_label": str(cat),
                "n_ind_25_26": ni25 + ni26,
                "ind_cotiz_2025_k": round(i25, 2),
                "ind_cotiz_2026_k": round(i26, 2),
                "ind_diff_k": round(idk, 2),
                "ind_se_diff_k": round(ise, 2),
                "ind_p_diff": round(ip, 4),
                "ind_yoy_pct": round((i26 / i25 - 1.0) * 100.0, 2) if i25 > 0 else np.nan,
                "share_of_total_ind_growth_pct": round(idk / total_ind_dk * 100.0, 2),
                "n_priv_sal_25_26": ns25 + ns26,
                "priv_sal_formal_2025_k": round(s25, 2),
                "priv_sal_formal_2026_k": round(s26, 2),
                "priv_sal_diff_k": round(sdk, 2),
                "priv_sal_se_diff_k": round(sse, 2),
                "priv_sal_p_diff": round(sp, 4),
                "priv_sal_yoy_pct": round((s26 / s25 - 1.0) * 100.0, 2) if s25 > 0 else np.nan,
                "ops_substitution_flag": flag,
            })

    # Detailed 2-digit RAMA2D_R4 decomposition (all branches with >= 1.5k indep or >= 5k formal salaried in 2025)
    rama_rows_tmp = []
    for r_code in sorted(js["RAMA2D"].dropna().unique()):
        if r_code == "00":
            continue
        i_sub = js[(js["RAMA2D"] == r_code) & js["IND_COTIZ"]]
        s_sub = js[(js["RAMA2D"] == r_code) & js["PRIV_SAL_FORMAL"]]
        i25_chk = float(i_sub[i_sub["YEAR_MONTH"].isin(m25)]["FEX_C18"].sum() / 9000.0)
        s25_chk = float(s_sub[s_sub["YEAR_MONTH"].isin(m25)]["FEX_C18"].sum() / 9000.0)
        if i25_chk < 1.0 and s25_chk < 5.0:
            continue

        i25, i26, idk, ise, ni25, ni26, ip = fast_psu_total_diff(idx_js, (js["RAMA2D"] == r_code) & js["IND_COTIZ"])
        s25, s26, sdk, sse, ns25, ns26, sp = fast_psu_total_diff(idx_js, (js["RAMA2D"] == r_code) & js["PRIV_SAL_FORMAL"])
        lbl = f"CIIU {r_code}: {RAMA2D_LABELS.get(r_code, 'Rama ' + r_code)}"

        if r_code == "84":
            flag = "OPS sector público (Rama 84 Admin. Pública)"
        elif idk > 2.0 and sdk <= 0.5:
            flag = "Bolsón sustitución (indep sube, asal. priv. cae/estanca)"
        elif idk > 2.0 and sdk > 0.5:
            flag = "Co-expansión sectorial"
        elif idk < -1.0 and sdk > 1.0:
            flag = "Formalización asalariada (indep cae, asal. sube)"
        else:
            flag = "Variación menor / mixta"

        row_r = {
            "dimension": "rama2d_r4",
            "category_code": r_code,
            "category_label": lbl,
            "n_ind_25_26": ni25 + ni26,
            "ind_cotiz_2025_k": round(i25, 2),
            "ind_cotiz_2026_k": round(i26, 2),
            "ind_diff_k": round(idk, 2),
            "ind_se_diff_k": round(ise, 2),
            "ind_p_diff": round(ip, 4),
            "ind_yoy_pct": round((i26 / i25 - 1.0) * 100.0, 2) if i25 > 0 else np.nan,
            "share_of_total_ind_growth_pct": round(idk / total_ind_dk * 100.0, 2),
            "n_priv_sal_25_26": ns25 + ns26,
            "priv_sal_formal_2025_k": round(s25, 2),
            "priv_sal_formal_2026_k": round(s26, 2),
            "priv_sal_diff_k": round(sdk, 2),
            "priv_sal_se_diff_k": round(sse, 2),
            "priv_sal_p_diff": round(sp, 4),
            "priv_sal_yoy_pct": round((s26 / s25 - 1.0) * 100.0, 2) if s25 > 0 else np.nan,
            "ops_substitution_flag": flag,
        }
        rama_rows_tmp.append(row_r)

    rama_rows_tmp.sort(key=lambda d: d["ind_diff_k"], reverse=True)
    rec_rows.extend(rama_rows_tmp)

    # Cross-sector correlation summary across valid RAMA2D branches (excluding Rama 84 Public Admin & including all)
    rdf = pd.DataFrame(rama_rows_tmp)
    valid_all = rdf[(rdf["ind_cotiz_2025_k"] >= 1.0) & (rdf["priv_sal_formal_2025_k"] >= 5.0)].dropna(subset=["ind_yoy_pct", "priv_sal_yoy_pct"])
    valid_priv = valid_all[valid_all["category_code"] != "84"]
    for tag, vdf in [("Corr_RAMA2D_All", valid_all), ("Corr_RAMA2D_Excl84", valid_priv)]:
        r_lvl, p_lvl = stats.pearsonr(vdf["ind_diff_k"], vdf["priv_sal_diff_k"])
        r_pct, p_pct = stats.pearsonr(vdf["ind_yoy_pct"], vdf["priv_sal_yoy_pct"])
        rec_rows.append({
            "dimension": "cross_sector_correlation",
            "category_code": tag,
            "category_label": f"Correlación entre ΔIndep y ΔAsalPrivFormal ({tag}, N={len(vdf)} ramas 2D)",
            "n_ind_25_26": len(vdf),
            "ind_cotiz_2025_k": np.nan,
            "ind_cotiz_2026_k": np.nan,
            "ind_diff_k": round(float(r_lvl), 4),
            "ind_se_diff_k": np.nan,
            "ind_p_diff": round(float(p_lvl), 4),
            "ind_yoy_pct": round(float(r_pct), 4),
            "share_of_total_ind_growth_pct": np.nan,
            "n_priv_sal_25_26": len(vdf),
            "priv_sal_formal_2025_k": np.nan,
            "priv_sal_formal_2026_k": np.nan,
            "priv_sal_diff_k": np.nan,
            "priv_sal_se_diff_k": np.nan,
            "priv_sal_p_diff": round(float(p_pct), 4),
            "priv_sal_yoy_pct": np.nan,
            "ops_substitution_flag": f"r_niveles={r_lvl:+.3f} (p={p_lvl:.3f}); r_tasas={r_pct:+.3f} (p={p_pct:.3f})",
        })

    rec_df = pd.DataFrame(rec_rows)
    rec_df.to_csv(OUT_TABLES / "03_independientes_recomposicion.csv", index=False)
    return rec_df


def main() -> None:
    print("=" * 85)
    print("STEP 3: DISAGGREGATED BREAKDOWN, RELAB EXPOSURE & INDEPENDENT RECOMPOSITION")
    print("=" * 85)

    cpi = pd.read_csv(CPI_CSV)
    cpi_map = dict(zip(cpi["YEAR_MONTH"], cpi["CPI_DEC2025"]))

    cols = [
        "YEAR_MONTH", "PER", "MES", "DIRECTORIO", "FEX_C18", "OCI", "INGLABO",
        "P6430", "P6765", "P3069", "P6800", "P6920", "P6040", "P3042",
        "RAMA2D_R4", "FORMAL_DANE", "PENSION_COTIZ",
    ]
    df = pd.read_parquet(PANEL_PATH, columns=cols)
    occ = df[df["OCI"] == 1].copy()
    del df

    occ["CPI_DEC2025"] = occ["YEAR_MONTH"].map(cpi_map)
    occ["REAL_INGLABO"] = occ["INGLABO"] / (occ["CPI_DEC2025"] / 100.0)

    occ["FIRM_SIZE"] = map_firm_size(occ["P3069"])
    occ["OCC_POS"] = map_occ_pos(occ["P6430"])
    occ["AGE_GRP"] = map_age_group(occ["P6040"])
    occ["EDU_GRP"] = map_edu_group(occ["P3042"])
    occ["SECTOR"] = map_sector(occ["RAMA2D_R4"])

    dims = [
        ("FIRM_SIZE", "firm_size"),
        ("OCC_POS", "occ_pos"),
        ("AGE_GRP", "age"),
        ("EDU_GRP", "education"),
        ("SECTOR", "sector"),
    ]
    all_disagg = [aggregate_by_dimension(occ, col, name) for col, name in dims]
    disagg_df = pd.concat(all_disagg, ignore_index=True)
    disagg_df.to_csv(OUT_TABLES / "03_disagg_monthly_2024_2026.csv", index=False)

    s25 = disagg_df[(disagg_df["YEAR_MONTH"] >= "2025-01") & (disagg_df["YEAR_MONTH"] <= "2025-09")]
    s26 = disagg_df[(disagg_df["YEAR_MONTH"] >= "2026-01") & (disagg_df["YEAR_MONTH"] <= "2026-09")]

    agg_cols = ["emp_k", "pension_formal_k", "pension_formal_pct", "real_mean_wage", "mean_usual_hours"]
    m25 = s25.groupby(["dimension", "group"], as_index=False)[agg_cols].mean()
    m26 = s26.groupby(["dimension", "group"], as_index=False)[agg_cols].mean()
    comp = m25.merge(m26, on=["dimension", "group"], suffixes=("_25", "_26"))
    comp["emp_yoy_pct"] = ((comp["emp_k_26"] / comp["emp_k_25"] - 1) * 100).round(2)
    comp["emp_diff_k"] = (comp["emp_k_26"] - comp["emp_k_25"]).round(1)
    comp["formal_yoy_pct"] = ((comp["pension_formal_k_26"] / comp["pension_formal_k_25"] - 1) * 100).round(2)
    comp["formal_rate_pp"] = (comp["pension_formal_pct_26"] - comp["pension_formal_pct_25"]).round(2)
    comp["real_wage_yoy_pct"] = ((comp["real_mean_wage_26"] / comp["real_mean_wage_25"] - 1) * 100).round(2)
    comp["hours_diff"] = (comp["mean_usual_hours_26"] - comp["mean_usual_hours_25"]).round(2)
    comp.to_csv(OUT_TABLES / "03_disagg_jansep_2025_vs_2026.csv", index=False)

    # RELAB & PILA Cross-Check + Sectoral Exposure
    relab, relab_sec, sheet_names = parse_relab()
    print(f"\nRELAB Workbook Sheets ({len(sheet_names)}): {sheet_names}")

    geih_pila_rows = []
    for ym, g in occ.groupby("YEAR_MONTH", sort=True):
        w = g["FEX_C18"].to_numpy(dtype=np.float64)
        p_cot = (g["PENSION_COTIZ"] == 1).to_numpy()
        f_dane = (g["FORMAL_DANE"] == 1).to_numpy()
        p6430 = g["P6430"].to_numpy()

        geih_pila_rows.append({
            "YEAR_MONTH": ym,
            "geih_priv_sal_pension": float(np.sum(w[(p6430 == 1) & p_cot])),
            "geih_priv_sal_dane": float(np.sum(w[(p6430 == 1) & f_dane])),
            "geih_all_sal_pension": float(np.sum(w[np.isin(p6430, [1, 2, 3]) & p_cot])),
            "geih_pub_sal_pension": float(np.sum(w[(p6430 == 2) & p_cot])),
            "geih_ind_pension": float(np.sum(w[np.isin(p6430, [4, 5]) & p_cot])),
            "geih_all_pension": float(np.sum(w[p_cot])),
        })
    gp = pd.DataFrame(geih_pila_rows).sort_values("YEAR_MONTH").reset_index(drop=True)
    for c in ["geih_priv_sal_pension", "geih_priv_sal_dane", "geih_all_sal_pension", "geih_pub_sal_pension", "geih_ind_pension", "geih_all_pension"]:
        gp[f"{c}_yoy_pct"] = (gp[c] / gp[c].shift(12) - 1) * 100.0

    pila_comp = gp.merge(relab, on="YEAR_MONTH", how="left")
    pila_comp.to_csv(OUT_TABLES / "03_geih_vs_relab_pila.csv", index=False)

    exp_out_df, rs_yoy = run_relab_and_geih_exposure(occ, relab_sec)
    print("\n--- Block 3.1: RELAB & GEIH by SMMLV Exposure (BanRep RML-38 Criterion) ---")
    print(exp_out_df[[
        "row_type", "sector_or_group", "exposure_group", "mw_share_095_105_pct",
        "relab_h1_yoy_pct", "relab_jul26_yoy_pct", "relab_aug26_yoy_pct",
        "relab_jul_aug_yoy_pct", "geih_q3_yoy_pct", "geih_q3_p_diff",
    ]].to_string(index=False))

    rec_df = run_independent_recomposition(occ)
    print("\n--- Block 3.2: Independent Contributors Recomposition (Summary & Top Sectors) ---")
    sub_show = rec_df[rec_df["dimension"].isin(["total", "education_broad", "education_detail", "age_group", "modality_p6765", "ciiu14", "cross_sector_correlation"])]
    print(sub_show[[
        "dimension", "category_label", "ind_cotiz_2025_k", "ind_cotiz_2026_k",
        "ind_diff_k", "ind_se_diff_k", "ind_p_diff", "ind_yoy_pct",
        "share_of_total_ind_growth_pct", "priv_sal_diff_k", "priv_sal_yoy_pct",
    ]].to_string(index=False))

    # -------------------------------------------------------------------------
    # CHARTS
    # -------------------------------------------------------------------------
    mw_shock = pd.Timestamp("2026-01-01")

    # Chart 1: GEIH vs RELAB
    p25_26 = pila_comp[(pila_comp["YEAR_MONTH"] >= "2025-01") & (pila_comp["YEAR_MONTH"] <= "2026-08")].copy()
    d_pila = pd.to_datetime(p25_26["YEAR_MONTH"] + "-01")

    fig, axes = plt.subplots(2, 1, figsize=(11, 8.0), sharex=True)
    ax = axes[0]
    ax.plot(d_pila, p25_26["geih_priv_sal_pension_yoy_pct"], label="GEIH Private Salaried Pension Contributors (YoY %)", color="#2980b9", lw=2.3, marker="o", ms=4)
    ax.plot(d_pila, p25_26["relab_dep_private_yoy_pct"], label="RELAB/PILA Private Dependent Contributors (YoY %)", color="#c0392b", lw=2.3, marker="s", ms=4)
    ax.plot(d_pila, p25_26["relab_dep_act1m_yoy_pct"], label="RELAB/PILA Total Dependent — 1m Updated (YoY %)", color="#16a085", lw=1.8, ls="--")
    ax.axhline(0, color="gray", lw=1)
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3, label="Jan 2026 (+23% SMMLV)")
    ax.set_ylabel("Year-over-Year Growth (%)")
    ax.set_title("A. Formal Salaried Employment YoY Growth: GEIH Survey vs. RELAB/PILA Administrative Records")
    ax.legend(fontsize=8.5, frameon=False)

    ax = axes[1]
    ax.plot(d_pila, p25_26["geih_priv_sal_pension"] / 1e6, label="GEIH Private Salaried Pension Contributors (M)", color="#2980b9", lw=2.2)
    ax.plot(d_pila, p25_26["relab_dep_private"] / 1e6, label="RELAB/PILA Private Dependent Contributors (M)", color="#c0392b", lw=2.2)
    ax.plot(d_pila, p25_26["geih_all_sal_pension"] / 1e6, label="GEIH All Salaried Pension Contributors (M)", color="#8e44ad", lw=1.7, ls="--")
    ax.plot(d_pila, p25_26["relab_dep_obs"] / 1e6, label="RELAB/PILA Total Dependent Contributors (M)", color="#e67e22", lw=1.7, ls="--")
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3)
    ax.set_ylabel("Workers / Labor Relations (Millions)")
    ax.set_title("B. Monthly Levels: GEIH vs. RELAB/PILA (2025-01 to 2026-08)")
    ax.legend(ncol=2, fontsize=8.5, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "03_geih_vs_relab_pila.png")
    plt.close(fig)

    # Chart 2: Disaggregated Summary
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 6.8), sharey=True)
    comp_plot = comp.copy()
    comp_plot["label"] = comp_plot["dimension"].str.upper() + ": " + comp_plot["group"]
    comp_plot = comp_plot.iloc[::-1].reset_index(drop=True)
    y_pos = np.arange(len(comp_plot))

    colors_emp = ["#27ae60" if v >= 0 else "#c0392b" for v in comp_plot["emp_yoy_pct"]]
    axes[0].barh(y_pos, comp_plot["emp_yoy_pct"], color=colors_emp, alpha=0.85)
    axes[0].axvline(0, color="black", lw=1)
    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels(comp_plot["label"], fontsize=8.5)
    axes[0].set_xlabel("Employment YoY Change (%)")
    axes[0].set_title("A. Total Employment YoY % (Jan–Sep 2026 vs. Jan–Sep 2025)")

    colors_w = ["#2980b9" if v >= 0 else "#e67e22" for v in comp_plot["real_wage_yoy_pct"]]
    axes[1].barh(y_pos, comp_plot["real_wage_yoy_pct"], color=colors_w, alpha=0.85)
    axes[1].axvline(0, color="black", lw=1)
    axes[1].set_xlabel("Real Mean Wage YoY Change (%)")
    axes[1].set_title("B. Real Mean Labor Income YoY % (Constant Dec 2025 COP)")

    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "03_disagg_yoy_summary.png")
    plt.close(fig)

    # Chart 3: Firm size & Occ pos YoY
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for ax, dim_name, title in [
        (axes[0], "firm_size", "A. Employment YoY % by Firm Size"),
        (axes[1], "occ_pos", "B. Employment YoY % by Occupational Position"),
    ]:
        sub = disagg_df[(disagg_df["dimension"] == dim_name) & (disagg_df["YEAR_MONTH"] >= "2025-01")]
        for grp_val, g in sub.groupby("group"):
            ax.plot(pd.to_datetime(g["YEAR_MONTH"] + "-01"), g["emp_yoy_pct"], label=grp_val, lw=2)
        ax.axhline(0, color="gray", lw=1)
        ax.axvline(mw_shock, color="black", ls=":", lw=1.2)
        ax.set_title(title)
        ax.set_ylabel("Employment YoY Growth (%)")
        ax.legend(fontsize=8, frameon=False)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        for tick in ax.get_xticklabels():
            tick.set_rotation(45)

    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "03_disagg_firmsize_occpos_yoy.png")
    plt.close(fig)

    # Chart 4 (New): RELAB High vs Low Exposure & Independent Contributors Recomposition
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4))
    ax = axes[0]
    rs_sub = rs_yoy.loc["2025-01":"2026-08"]
    d_rs = pd.to_datetime(rs_sub.index + "-01")
    ax.plot(d_rs, rs_sub["Alta exposición"], label="RELAB Alta exposición al SMMLV (7 ramas)", color="#c0392b", lw=2.2, marker="o", ms=4)
    ax.plot(d_rs, rs_sub["Baja exposición"], label="RELAB Baja exposición — Total (7 ramas)", color="#2980b9", lw=2.2, marker="s", ms=4)
    ax.plot(d_rs, rs_sub["Baja_sin_OQ"], label="RELAB Baja exposición — Sin Admin. Púb./Educ./Salud", color="#16a085", lw=1.9, ls="--")
    ax.axhline(0, color="gray", lw=1)
    ax.axvline(mw_shock, color="black", ls=":", lw=1.3, label="Ene 2026 (+23% SMMLV)")
    ax.set_ylabel("Variación anual RELAB dependientes (%)")
    ax.set_title("A. RELAB por Exposición al SMMLV (Criterio RML-38 BanRep)")
    ax.legend(fontsize=7.8, frameon=False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    for tick in ax.get_xticklabels():
        tick.set_rotation(45)

    ax = axes[1]
    edu_sub = rec_df[rec_df["dimension"] == "education_detail"].copy()
    y_e = np.arange(len(edu_sub))
    h_bar = 0.36
    ax.barh(y_e - h_bar / 2, edu_sub["ind_diff_k"], h_bar, label="Δ Independientes cotizantes (miles)", color="#8e44ad", alpha=0.88)
    ax.barh(y_e + h_bar / 2, edu_sub["priv_sal_diff_k"], h_bar, label="Δ Asalariados privados formales (miles)", color="#2980b9", alpha=0.85)
    ax.axvline(0, color="black", lw=0.9)
    ax.set_yticks(y_e)
    ax.set_yticklabels(edu_sub["category_label"], fontsize=8.3)
    ax.set_xlabel("Cambio ene.–sep. 2026 vs. ene.–sep. 2025 (miles de ocupados)")
    ax.set_title("B. Δ Independientes Cotizantes vs. Asal. Priv. Formal", fontsize=9.8)
    ax.legend(fontsize=8, frameon=False)

    fig.tight_layout()
    fig.savefig(OUT_CHARTS / "03_relab_exposure_and_indep_recomp.png")
    plt.close(fig)

    print("\nStep 3 complete. Saved exposure & recomposition tables and 4 charts.")


if __name__ == "__main__":
    main()
