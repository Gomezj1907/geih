"""Registro de cifras: último paso del pipeline. Escribe resultados/cifras.csv y falla si una cifra aprobada cambió.

Tres pasos:
1. Fragmento del brief → resultados/brief/cifras_brief.csv. Una fila por cifra (id), con su valor replicado,
   el script y la tabla de donde sale, el valor del pipeline previo (config.TABLAS_V0, src v0) para comparar,
   y el veredicto de la auditoría (VEREDICTOS: aprobada_brief = si / condicional / no, y la nota de redacción).
   Coincidencia con el valor previo: |dif| < 0,05 pp en tasas/pp, < 0,5 % relativo en niveles, < 5 % en coeficientes.
2. Unión de fragmentos → resultados/cifras.csv: config.FRAGMENTOS_CIFRAS más cualquier resultados/*/cifras_*.csv.
   Un fragmento esperado que no exista se omite con un aviso; un id repetido entre fragmentos es un error.
3. Chequeo: compara cada cifra con aprobada_brief = si contra la versión commiteada (git HEAD) de
   resultados/cifras.csv, con las tolerancias de config.TOLERANCIA_CIFRAS. Si alguna se sale, o desaparece,
   o deja de estar aprobada, escribe igual cifras.csv (para ver el diff con git) y termina con código 1.

Las cifras de la discontinuidad de 2026 viven solo en el fragmento DANE (ids D…). Las antiguas E01–E09 se
retiraron por duplicadas; RENOMBRADAS permite que el chequeo las compare con su id nuevo.
"""
from __future__ import annotations

import io
import subprocess
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import (CIFRAS, FRAGMENTOS_CIFRAS, RES_BRIEF, RES_DANE, RESULTADOS, ROOT, TABLAS_BRIEF,  # noqa: E402
                    TABLAS_V0, TOLERANCIA_CIFRAS)

T = TABLAS_V0

# Ids retirados por duplicados → id vigente con el mismo valor (fragmento DANE).
RENOMBRADAS = {"E01": "D04", "E02": "D05", "E03": "D13", "E04": "D14", "E05": "D43", "E06": "D54", "E07": "D51",
               "E08": "D46", "E09": "D65"}
FRAGMENTO = RES_BRIEF / "cifras_brief.csv"
COLS_MIN = {"id", "cifra", "unidad", "valor_replicado", "script_replica", "tabla_replica", "aprobada_brief"}


VEREDICTO_DEF = ("confirmada", "si", "")
VEREDICTOS = {
    "V03": ("confirmada", "si", "Sintaxis STATA del DANE; jul.–sep. 2026 = 54,5129 % (DANE idéntico)."),
    "I11": ("confirmada", "no", "Diferencia de convención (promedio de meses vs. agrupado). No va al brief."),
    "BPp2.15M": ("confirmada", "si", ""), "BPp2.30M": ("confirmada", "si", ""),
    "BP2.50M": ("confirmada", "condicional", "Presentar solo dentro del rango; su p va de 0,009 a 0,126 según la definición de formal y el EE."),
    "BPp2.50M": ("confirmada (p distinto)", "condicional", "p = 0,016 (src) vs. 0,037 (réplica). No llamarlo 'significativo' sin matiz."),
    "BPp2.80M": ("confirmada (p distinto)", "no", "p = 0,006 (src) vs. 0,018 (réplica)."),
    "BR2.80M": ("confirmada", "si", "0,7 % por las bandas de edad; con las bandas de src/09 replica exacto."),
    "B2.50M": ("confirmada", "si", "Extremo bajo del rango con los pesos originales."),
    "B2.80M": ("confirmada", "condicional", "n.s. con los pesos originales, pero −235k (p = 0,033) con el raking ampliado."),
    "R01": ("confirmada", "si", "Redactar: 'el frenazo no se concentra en las ramas expuestas'."),
    "R02": ("confirmada", "si", "Brecha alta − baja +0,98 pp, p = 0,38 (N = 14): no decir que las expuestas 'cayeron menos' como hallazgo."),
    "C_occ_pet": ("no replicada exacta (inmaterial)", "si", "+4,57 vs. +4,25; n.s. en ambas. Diferencia no explicada."),
    "C_log_mean_hw": ("confirmada", "no", "Primera etapa n.s. en celdas sin educación; usar F01/F02."),
    "Cp_log_mean_hw": ("confirmada", "no", ""),
    "Cpre_occ_pet": ("confirmada", "si", "Fallan las pre-tendencias → 'no detectamos', no 'no hubo'."),
    "Cpre_asal_pet": ("confirmada", "si", ""),
    "Cpre_log_mean_hw": ("confirmada", "no", ""),
    "Cx_log_hw": ("nueva (sensibilidad)", "no", "Significativa pero con pre-tendencias p = 0,0002."),
    "Cxp_log_hw": ("nueva (sensibilidad)", "no", ""),
    "C_indcot_pet": ("confirmada", "no", "Antecedente del descartado mecanismo IBC; no va al brief."),
    "Cp_indcot_pet": ("confirmada", "no", ""),
    "C_log_pet": ("confirmada", "no", "Diagnóstico (la PET de las celdas se mueve)."),
    "Cp_log_pet": ("confirmada", "no", ""),
    "S01": ("corregida", "si", "Antes +12,34 con las líneas medias $1.449.169/$1.684.446. Valor nuevo: +15,1."),
    "S02": ("corregida", "si", "Antes −14,55. Valor nuevo: −11,4."),
    "S03": ("corregida", "si", "Antes −2,20 (contradecía el +3,7 del brief). Valor nuevo: +3,71."),
    "S04": ("nueva", "si", ""), "S05": ("nueva", "si", ""),
    "I12": ("nueva", "si", "Raking ampliado: retiene el 83 % del efecto original."),
    "BA2.15M": ("nueva", "si", "Extremo alto del rango ampliado [−725k ; −137k]."),
    "BA2.50M": ("nueva", "condicional", ""), "BA2.80M": ("nueva", "condicional", ""), "BAp2.80M": ("nueva", "condicional", ""),
    "F01": ("confirmada", "si", "Réplica exacta de src/06; pre-tendencias p = 0,48; aguanta el raking."),
    "F02": ("confirmada", "si", ""), "F03": ("nueva", "si", ""), "F04": ("nueva", "si", ""),
    "F05": ("confirmada", "si", "n.s. (p = 0,099)."),
    "P01": ("nueva", "si", "exp(0,0527) − 1 = +5,4 %."), "P02": ("nueva", "si", "exp(0,0808) − 1 = +8,4 %."),
    "X01": ("eliminada", "no", "Artefacto del cambio de muestra: con raking ≈ 0 %."),
    "X02": ("eliminada", "no", "Artefacto del cambio de muestra: con raking ≈ 0 %."),
    "X03": ("eliminada", "no", ""), "X04": ("eliminada", "no", ""),
    "Z01": ("fuente externa (no verificable con GEIH)", "condicional", "Citar como contribución estimada por modelo, no proyección. No confundir con '17,2 pp'."),
    # ---- Brief v2: cifras nuevas reproducibles (redondeo en la casilla, IPC de servicios y SMMLV real a oct. 2026)
    "M03": ("nueva", "si", "SMMLV 2026 en pesos constantes de dic. 2025 a oct. 2026 (≈ $1,65 M): sigue debajo de $1,8 M."),
    "M04": ("nueva", "si", ""), "M05": ("nueva", "si", ""),
    "Q01": ("nueva", "si", "Ocupados (INGLABO > 0) que reportan exactamente $1.750.000; caen bajo el corte estricto por $905."),
    "Q02": ("nueva", "si", ""), "Q03": ("nueva", "si", ""),
    "Q04": ("nueva", "si", "Solo n = 1 observación en ene.–sep. 2026 (≈ 80 personas): desmiente que cientos de miles reporten $1.610.833."),
    "Q05": ("nueva", "si", "Coincide con SMMLV 2026 ($1.750.905) + auxilio de transporte ($249.095)."),
    "Q06": ("nueva", "si", ""), "Q07": ("nueva", "si", ""),
    "Q08": ("nueva", "si", "Tolerando redondeo al millar inferior (< $1.750.000 vs. < $1.423.000), el alza aparente desaparece."),
    "Q09": ("nueva", "si", "Ídem con repesado raking educación + estrato."),
    "Q10": ("nueva", "si", ""), "Q11": ("nueva", "si", ""),
    "Q12": ("nueva", "si", ""), "Q13": ("nueva", "si", ""),
    "K01": ("nueva", "si", "Descriptivo (evolución paralela); no afirmar causalidad desde el salario mínimo."),
    "K02": ("nueva", "si", "Descriptivo (evolución paralela); no afirmar causalidad desde el salario mínimo."),
    "K03": ("nueva", "si", "Descriptivo (evolución paralela); no afirmar causalidad desde el salario mínimo."),
    "K04": ("nueva", "si", "Descriptivo (evolución paralela); no afirmar causalidad desde el salario mínimo."),
    "K05": ("nueva", "si", "Descriptivo (evolución paralela); no afirmar causalidad desde el salario mínimo."),
    "K06": ("nueva", "si", "Descriptivo (evolución paralela); no afirmar causalidad desde el salario mínimo."),
}


def prev(f):
    return pd.read_csv(T / f)


def ubicar(f: str):
    """Ruta de una tabla de la réplica: primero las del brief, luego las del frente DANE."""
    for base in (TABLAS_BRIEF, RES_DANE, RES_DANE / "tablas"):
        if (base / f).exists():
            return base / f
    raise FileNotFoundError(f)


def rep(f):
    return pd.read_csv(ubicar(f))


def rel(p) -> str:
    return p.relative_to(ROOT).as_posix()


def unir_fragmentos() -> pd.DataFrame:
    extra = sorted(set(RESULTADOS.glob("*/cifras_*.csv")) - set(FRAGMENTOS_CIFRAS))
    partes = []
    for ruta in [*FRAGMENTOS_CIFRAS, *extra]:
        if not ruta.exists():
            print(f"AVISO: no existe el fragmento {rel(ruta)}; se omite.")
            continue
        f = pd.read_csv(ruta)
        faltan = COLS_MIN - set(f.columns)
        if faltan:
            sys.exit(f"ERROR: al fragmento {rel(ruta)} le faltan columnas: {sorted(faltan)}")
        print(f"Fragmento {rel(ruta)}: {len(f)} cifras")
        partes.append(f)
    t = pd.concat(partes, ignore_index=True)
    dup = sorted(t.id[t.id.duplicated()].unique())
    if dup:
        sys.exit(f"ERROR: ids repetidos entre fragmentos: {dup}. Cada cifra debe salir de un solo fragmento.")
    return t


def referencia() -> tuple[pd.DataFrame | None, str]:
    """Versión commiteada de resultados/cifras.csv (git HEAD); si no hay git, la que está en disco."""
    try:
        r = subprocess.run(["git", "show", f"HEAD:{rel(CIFRAS)}"], cwd=ROOT, capture_output=True, check=True)
        return pd.read_csv(io.BytesIO(r.stdout)), f"git HEAD:{rel(CIFRAS)}"
    except (OSError, subprocess.CalledProcessError):
        if CIFRAS.exists():
            return pd.read_csv(CIFRAS), f"{rel(CIFRAS)} (en disco; sin git)"
        return None, ""


def chequear(nueva: pd.DataFrame, ref: pd.DataFrame) -> tuple[list[str], int, float]:
    """Errores en las cifras aprobadas (aprobada_brief = si de la referencia), n revisadas y máx. dif relativa a la tolerancia."""
    errores, peor = [], 0.0
    n = nueva.set_index("id")
    r = ref[ref.aprobada_brief == "si"].set_index("id")
    for i, x in r.iterrows():
        j = RENOMBRADAS.get(i, i) if i not in n.index else i
        if j not in n.index:
            errores.append(f"{i}: ya no está en cifras.csv")
            continue
        y = n.loc[j]
        if y.aprobada_brief != "si":
            errores.append(f"{i}: aprobada_brief pasó de 'si' a '{y.aprobada_brief}'")
        tipo, tol = TOLERANCIA_CIFRAS.get(x.unidad, ("rel", 0.005))
        a, b = float(x.valor_replicado), float(y.valor_replicado)
        if np.isnan(a) and np.isnan(b):
            continue
        dif = abs(b - a)
        lim = tol if tipo == "abs" else tol * abs(a)
        ok = dif <= lim + 1e-12
        if x.unidad == "p":
            ok = ok and ((a < 0.05) == (b < 0.05))
        if lim > 0:
            peor = max(peor, dif / lim)
        elif dif > 0:
            peor = np.inf
        if not ok:
            errores.append(f"{i} ({x.unidad}): {a:.6g} → {b:.6g}; |dif| = {dif:.3g}, tolerancia {lim:.3g} — {x.cifra}")
    return errores, len(r), peor


def main() -> None:
    br = prev("09_p3_reweighting_brief_results.csv")
    b = lambda rid, w="FEX_C18", col="diff_or_beta": float(br[(br.result_id == rid) & (br.weight == w)][col].iloc[0])  # noqa: E731
    vm = rep("vara_fija_mediana_repesado.csv")
    v = lambda txt, w="FEX_C18", col="dif": float(vm[vm.cifra.str.startswith(txt) & (vm.peso == w)][col].iloc[0])  # noqa: E731
    bu = rep("bunching.csv")
    bp = prev("04_bunching_sensitivity.csv")
    bun = lambda tope, col, w="FEX_C18", seg="Formales (P6920=1)": float(bu[(bu.peso == w) & (bu.segmento == seg) & (bu.tope == tope)][col].iloc[0])  # noqa: E731
    bpv = lambda tope, col, seg="formal_pension": float(bp[(bp.segment == seg) & (bp.upper_cap_cop == tope)][col].iloc[0])  # noqa: E731
    mn = rep("minimo_real.csv").set_index("cifra").valor
    cons = prev("02_deflactor_and_smmlv_consistency.csv").set_index("metric_id")
    inf = rep("validacion_informalidad.csv").set_index("cifra")
    val = rep("validacion_mensual.csv")
    vg = prev("01_validation_gate_monthly.csv")
    rl = rep("relab_grupos.csv").set_index("grupo")
    rlp = prev("03_relab_high_low_exposure.csv")
    ce = rep("celdas_sin_edu_twfe.csv")
    cp = prev("09_p3_cells_no_edu_twfe.csv")
    c = lambda y, w="FEX_C18", col="beta_bite_post", den="ocupados": float(ce[(ce.resultado == y) & (ce.peso == w) & (ce.bite_denominador == den)][col].iloc[0])  # noqa: E731
    cpv = lambda y, col: float(cp[(cp.outcome == y) & (cp.weight == "FEX_C18")][col].iloc[0])  # noqa: E731

    filas = [
        # id, cifra, unidad, previo, fuente previa, replicado, script, tabla réplica, en_brief
        ("V01", "Ocupados mensuales vs. DANE, máx. |dif| 2024–2026 (miles)", "abs_miles",
         float((vg.set_index("YEAR_MONTH").weighted_occ_k - val.set_index("YM").OCU_dane.reindex(vg.YEAR_MONTH)).abs().max()),
         "01_validation_gate_monthly.csv", float((val.OCU_mio - val.OCU_dane).abs().max()), "src/brief/validacion_dane.py", "validacion_mensual.csv", True),
        ("V02", "TD jul.–sep. 2026 promedio (%)", "pp", float(vg.td_pct.tail(3).mean()), "01_validation_gate_monthly.csv",
         float(val.TD_mio.tail(3).mean()), "src/brief/validacion_dane.py", "validacion_mensual.csv", True),
        ("V03", "Informalidad DANE jul.–sep. 2026 (%)", "pp", 54.51, "summary_report.md (54,51 %)",
         float(inf.loc["Tasa informalidad jul-sep 2026 (%)", "mio"]), "src/brief/validacion_dane.py", "validacion_informalidad.csv", True),
        ("M01", "Aumento real SMMLV ex ante (%)", "pp", float(cons.loc["conv_a_ipc_dic2025_510", "real_increase_pct"]),
         "02_deflactor_and_smmlv_consistency.csv", float(mn["Aumento real SMMLV ex ante, deflactado por IPC anual dic. 2025 (%)"]), "src/brief/minimo_real.py", "minimo_real.csv", True),
        ("M02", "Aumento real SMMLV a oct. 2026 (%)", "pp", float(cons.loc["conv_c_oct2026_yoy_ipc630", "real_increase_pct"]),
         "02_deflactor_and_smmlv_consistency.csv", float(mn["Aumento real SMMLV a oct. 2026, deflactado por IPC anual oct. 2026 (%)"]), "src/brief/minimo_real.py", "minimo_real.csv", True),
        ("I01", "Vara fija 2025 (%)", "pp", b("1_vara_fija", col="val_2025"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", col="v2025"), "src/brief/vara_fija_mediana.py", "vara_fija_mediana.csv", True),
        ("I02", "Vara fija 2026 (%)", "pp", b("1_vara_fija", col="val_2026"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", col="v2026"), "src/brief/vara_fija_mediana.py", "vara_fija_mediana.csv", True),
        ("I03", "Vara fija, cambio (pp)", "pp", b("1_vara_fija"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %"), "src/brief/vara_fija_mediana.py", "vara_fija_mediana.csv", True),
        ("I04", "Vara fija, cambio en personas (miles)", "nivel", float(cons.loc["YoY_Diff_JanSep_2026_vs_2025", "count_bar_1423k_k"]),
         "02_deflactor_and_smmlv_consistency.csv", v("Vara fija: %", col="dif_k"), "src/brief/vara_fija_mediana.py", "vara_fija_mediana.csv", True),
        ("I05", "Vara fija, cambio repesado DFL-edu (pp)", "pp", b("1_vara_fija", "FEX_DFL_EDU3"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", "FEX_DFL_EDU"), "src/brief/repesado.py", "vara_fija_mediana_repesado.csv", True),
        ("I06", "Vara fija, cambio repesado raking edu+estrato (pp)", "pp", b("1_vara_fija", "FEX_RAKE_EDU_EST"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", "FEX_RAKE_EE"), "src/brief/repesado.py", "vara_fija_mediana_repesado.csv", True),
        ("I07", "Mediana real, cambio ($)", "nivel", b("2a_mediana_real_mensual"), "09_p3_reweighting_brief_results.csv", v("Mediana ingreso laboral real (prom"), "src/brief/vara_fija_mediana.py", "vara_fija_mediana.csv", True),
        ("I08", "Mediana real repesada raking, cambio ($)", "nivel", b("2a_mediana_real_mensual", "FEX_RAKE_EDU_EST"), "09_p3_reweighting_brief_results.csv", v("Mediana ingreso laboral real (prom", "FEX_RAKE_EE"), "src/brief/repesado.py", "vara_fija_mediana_repesado.csv", True),
        ("I09", "% bajo SMMLV vigente, cambio (pp)", "pp", b("3a_bajo_smmlv_strict"), "09_p3_reweighting_brief_results.csv", v("% ocupados INGLABO>0 bajo el SMMLV"), "src/brief/vara_fija_mediana.py", "vara_fija_mediana.csv", True),
        ("I10", "% bajo SMMLV vigente, cambio repesado raking (pp)", "pp", b("3a_bajo_smmlv_strict", "FEX_RAKE_EDU_EST"), "09_p3_reweighting_brief_results.csv", v("% ocupados INGLABO>0 bajo el SMMLV", "FEX_RAKE_EE"), "src/brief/repesado.py", "vara_fija_mediana_repesado.csv", True),
        ("I11", "% bajo 95% SMMLV 2025 (%)", "pp", b("3c_bajo_95_smmlv", col="val_2025"), "09_p3_reweighting_brief_results.csv", v("% ocupados INGLABO>0 bajo 95%", col="v2025"), "src/brief/vara_fija_mediana.py", "vara_fija_mediana.csv", False),
    ]
    for tope in (2_150_000, 2_300_000, 2_500_000, 2_800_000):
        t = f"{tope/1e6:.2f}M"
        filas.append((f"B{t}", f"Bunching formal neto, tope {t} (miles)", "nivel", bpv(tope, "net_change_k"), "04_bunching_sensitivity.csv",
                      bun(tope, "neto_k"), "src/brief/bunching.py", "bunching.csv", True))
        filas.append((f"BP{t}", f"Bunching formal neto, tope {t} (pp PET)", "pp", bpv(tope, "net_change_epop_pp"), "04_bunching_sensitivity.csv",
                      bun(tope, "neto_pp_pet"), "src/brief/bunching.py", "bunching.csv", tope == 2_500_000))
        filas.append((f"BPp{t}", f"Bunching formal neto, tope {t}, p-valor pp PET", "p", bpv(tope, "p_net_epop_pp"), "04_bunching_sensitivity.csv",
                      bun(tope, "neto_pp_p"), "src/brief/bunching.py", "bunching.csv", tope == 2_500_000))
    for tope, rid in ((2_150_000, "4_bunching_formal_pension_2.15M_k"), (2_500_000, "4_bunching_formal_pension_2.50M_k"), (2_800_000, "4_bunching_formal_pension_2.80M_k")):
        filas.append((f"BR{tope/1e6:.2f}M", f"Bunching formal neto repesado raking, tope {tope/1e6:.2f}M (miles)", "nivel", b(rid, "FEX_RAKE_EDU_EST"),
                      "09_p3_reweighting_brief_results.csv", bun(tope, "neto_k", "FEX_RAKE_EE"), "src/brief/bunching.py", "bunching.csv", True))
    filas.append(("BPL", "Placebo $3,0–4,5M formal (pp PET)", "pp", float(bp[bp.segment == "formal_pension"].placebo_3000k_4500k_epop_pp.iloc[0]),
                  "04_bunching_sensitivity.csv", bun(2_150_000, "placebo_pp_pet"), "src/brief/bunching.py", "bunching.csv", True))
    alta = rlp[rlp.sector_or_group.str.startswith("Alta exposición (7")].iloc[0]
    baja = rlp[rlp.sector_or_group.str.startswith("Baja exposición — Total")].iloc[0]
    filas += [
        ("R01", "RELAB jul.–ago. 2026 YoY, alta exposición (%)", "pp", float(alta.relab_jul_aug_yoy_pct), "03_relab_high_low_exposure.csv",
         float(rl.loc["Alta", "relab_julago_yoy_pct"]), "src/brief/relab.py", "relab_grupos.csv", True),
        ("R02", "RELAB jul.–ago. 2026 YoY, baja exposición (%)", "pp", float(baja.relab_jul_aug_yoy_pct), "03_relab_high_low_exposure.csv",
         float(rl.loc["Baja", "relab_julago_yoy_pct"]), "src/brief/relab.py", "relab_grupos.csv", True),
    ]
    for y_prev, y_rep, en in (("occ_pet_pp", "occ_pet", True), ("asal_priv_pet_pp", "asal_pet", True),
                              ("indep_pens_cotiz_pet_pp", "indcot_pet", False), ("log_pet", "log_pet", False),
                              ("log_real_hw_oci", "log_mean_hw", True)):
        filas.append((f"C_{y_rep}", f"Celdas sin educación, β Bite×Post, {y_prev}", "coef", cpv(y_prev, "beta_2026_total"),
                      "09_p3_cells_no_edu_twfe.csv", c(y_rep), "src/brief/celdas_sin_educacion.py", "celdas_sin_edu_twfe.csv", en))
        filas.append((f"Cp_{y_rep}", f"Celdas sin educación, p-valor, {y_prev}", "p", cpv(y_prev, "p_cell_2026"),
                      "09_p3_cells_no_edu_twfe.csv", c(y_rep, col="p"), "src/brief/celdas_sin_educacion.py", "celdas_sin_edu_twfe.csv", en))
    for y_prev, y_rep in (("occ_pet_pp", "occ_pet"), ("asal_priv_pet_pp", "asal_pet"), ("log_real_hw_oci", "log_mean_hw")):
        filas.append((f"Cpre_{y_rep}", f"Celdas sin educación, p pre-tendencias, {y_prev}", "p", cpv(y_prev, "pretrend_p"),
                      "09_p3_cells_no_edu_twfe.csv", c(y_rep, col="pretend_p"), "src/brief/celdas_sin_educacion.py", "celdas_sin_edu_twfe.csv", True))
    filas.append(("Cx_log_hw", "Celdas sin educación, β salario/hora como MEDIA DE LOGS (variante propia)", "coef", np.nan, "—",
                  c("log_hw", den="ocupados"), "src/brief/celdas_sin_educacion.py", "celdas_sin_edu_twfe.csv", True))
    filas.append(("Cxp_log_hw", "Celdas sin educación, p pre-tendencias, media de logs (variante propia)", "p", np.nan, "—",
                  c("log_hw", den="ocupados", col="pretend_p"), "src/brief/celdas_sin_educacion.py", "celdas_sin_edu_twfe.csv", True))
    # ---- Tarea 5.3: cifras nuevas o corregidas
    sh = rep("shapley.csv")
    s = lambda conv, w, col: float(sh[(sh.convencion == conv) & (sh.peso == w)][col].iloc[0])  # noqa: E731
    sp = prev("02_mechanical_vs_real_decomposition.csv").set_index("metric").value
    ce10 = rep("celdas_con_edu_twfe.csv")
    c10 = lambda y, col, w="FEX_C18": float(ce10[(ce10.resultado == y) & (ce10.peso == w)][col].iloc[0])  # noqa: E731
    t6 = prev("06_demo_cells_twfe_main.csv")
    t6v = lambda y: float(t6[(t6.grid == "base_dom3") & (t6.exposure == "bite_2025_emp") & (t6.outcome == y)].beta_2026_total.iloc[0])  # noqa: E731
    mg = rep("magnitudes_p75_p25.csv")
    m = lambda g, y: float(mg[(mg.grilla == g) & (mg.resultado == y)].efecto_p75_vs_p25.iloc[0])  # noqa: E731
    esc = rep("descarte_escalera_educativa.csv")
    e = lambda niv, w: float(esc[(esc.nivel == niv) & (esc.peso == w)].var_pct.iloc[0])  # noqa: E731
    filas += [
        ("S01", "Shapley: componente línea (pp), convención mínimo vigente", "pp", float(sp["Mechanical threshold shift component (pp)"]),
         "02_mechanical_vs_real_decomposition.csv", s("A", "FEX_C18", "componente_linea_pp"), "src/brief/shapley.py", "shapley.csv", True),
        ("S02", "Shapley: componente ingresos (pp), convención mínimo vigente", "pp", float(sp["Real wage distribution shift component (pp)"]),
         "02_mechanical_vs_real_decomposition.csv", s("A", "FEX_C18", "componente_distribucion_pp"), "src/brief/shapley.py", "shapley.csv", True),
        ("S03", "Shapley: cambio observado (pp)", "pp", float(sp["Observed shift in <1 SMMLV (pp)"]),
         "02_mechanical_vs_real_decomposition.csv", s("A", "FEX_C18", "cambio_observado_pp"), "src/brief/shapley.py", "shapley.csv", True),
        ("S04", "Shapley repesado raking: componente línea (pp)", "pp", np.nan, "—", s("A", "FEX_RAKE_EE", "componente_linea_pp"), "src/brief/shapley.py", "shapley.csv", True),
        ("S05", "Shapley repesado raking: componente ingresos (pp)", "pp", np.nan, "—", s("A", "FEX_RAKE_EE", "componente_distribucion_pp"), "src/brief/shapley.py", "shapley.csv", True),
        ("I12", "Vara fija, cambio repesado raking AMPLIADO (pp)", "pp", np.nan, "—", v("Vara fija: %", "FEX_RAKE_AMP"), "src/brief/repesado.py", "vara_fija_mediana_repesado.csv", True),
        ("BA2.15M", "Bunching formal neto, raking ampliado, tope 2.15M (miles)", "nivel", np.nan, "—", bun(2_150_000, "neto_k", "FEX_RAKE_AMP"), "src/brief/bunching.py", "bunching.csv", True),
        ("BA2.50M", "Bunching formal neto, raking ampliado, tope 2.50M (miles)", "nivel", np.nan, "—", bun(2_500_000, "neto_k", "FEX_RAKE_AMP"), "src/brief/bunching.py", "bunching.csv", True),
        ("BA2.80M", "Bunching formal neto, raking ampliado, tope 2.80M (miles)", "nivel", np.nan, "—", bun(2_800_000, "neto_k", "FEX_RAKE_AMP"), "src/brief/bunching.py", "bunching.csv", True),
        ("BAp2.80M", "Bunching formal neto, raking ampliado, tope 2.80M, p-valor", "p", np.nan, "—", bun(2_800_000, "neto_p", "FEX_RAKE_AMP"), "src/brief/bunching.py", "bunching.csv", True),
        ("F01", "Primera etapa, celdas con educación (93): β log salario/hora ocupados", "coef", t6v("log_real_hw_oci"),
         "06_demo_cells_twfe_main.csv", c10("log_hw", "beta"), "src/brief/celdas_con_educacion.py", "celdas_con_edu_twfe.csv", True),
        ("F02", "Primera etapa, celdas con educación (93): β log salario/hora asalariados", "coef", t6v("log_real_hw_asal"),
         "06_demo_cells_twfe_main.csv", c10("log_hw_asal", "beta"), "src/brief/celdas_con_educacion.py", "celdas_con_edu_twfe.csv", True),
        ("F03", "Primera etapa, celdas con educación: p pre-tendencias (ocupados)", "p", np.nan, "—", c10("log_hw", "pretend_p"), "src/brief/celdas_con_educacion.py", "celdas_con_edu_twfe.csv", True),
        ("F04", "Primera etapa, celdas con educación, raking: β ocupados", "coef", np.nan, "—", c10("log_hw", "beta", "FEX_RAKE_EE"), "src/brief/celdas_con_educacion.py", "celdas_con_edu_twfe.csv", True),
        ("F05", "Celdas con educación (93): β ocupados/PET", "coef", t6v("occ_pet_pp"), "06_demo_cells_twfe_main.csv", c10("occ_pet", "beta"), "src/brief/celdas_con_educacion.py", "celdas_con_edu_twfe.csv", True),
        ("P01", "Efecto p75 vs p25 de Bite: salario/hora ocupados (log, celdas con educación)", "coef", np.nan, "—", m("93 con educación", "log_hw"), "src/brief/exposicion_bite.py", "magnitudes_p75_p25.csv", True),
        ("P02", "Efecto p75 vs p25 de Bite: salario/hora asalariados (log, celdas con educación)", "coef", np.nan, "—", m("93 con educación", "log_hw_asal"), "src/brief/exposicion_bite.py", "magnitudes_p75_p25.csv", True),
        ("X01", "Escalera asalariados: primaria o menos (%), original", "pp", -7.46, "revision_horas_celdas_resultados.md:136", e("prim", "FEX_C18"), "src/brief/descarte_escalera_educativa.py", "descarte_escalera_educativa.csv", False),
        ("X02", "Escalera asalariados: universitaria (%), original", "pp", 8.80, "revision_horas_celdas_resultados.md:139", e("univ", "FEX_C18"), "src/brief/descarte_escalera_educativa.py", "descarte_escalera_educativa.csv", False),
        ("X03", "Escalera asalariados: primaria (%), raking", "pp", np.nan, "—", e("prim", "FEX_RAKE_EE"), "src/brief/descarte_escalera_educativa.py", "descarte_escalera_educativa.csv", False),
        ("X04", "Escalera asalariados: universitaria (%), raking", "pp", np.nan, "—", e("univ", "FEX_RAKE_EE"), "src/brief/descarte_escalera_educativa.py", "descarte_escalera_educativa.csv", False),
        ("Z01", "Contribución del aumento del mínimo a la inflación 2026 (pb), BanRep IPM ene-2026 Recuadro 1 p.45", "fuente_externa",
         200.0, "Recuadro_1.pdf (BanRep)", 200.0, "lectura del PDF", "—", True),
    ]
    # ---- Brief v2: cifras nuevas (redondeo en casilla, IPC de servicios, SMMLV real a oct. 2026)
    rd = rep("redondeo_casilla.csv")
    rv = lambda clave, col, w="FEX_C18": float(rd[(rd.peso == w) & (rd.clave == clave)][col].iloc[0])  # noqa: E731
    ip = rep("ipc_servicios.csv").set_index("clave").valor
    filas += [
        ("M03", "SMMLV 2026 a oct. 2026 en pesos de dic. 2025 (miles $)", "nivel", np.nan, "—",
         float(mn["SMMLV 2026 en pesos de oct. 2026 → pesos dic. 2025"]) / 1e3, "src/brief/minimo_real.py", "minimo_real.csv", True),
        ("M04", "IPC anual dic. 2025 (%)", "pp", np.nan, "—",
         float(mn["IPC anual dic. 2025 (%)"]), "src/brief/minimo_real.py", "minimo_real.csv", True),
        ("M05", "IPC anual oct. 2026 (%)", "pp", np.nan, "—",
         float(mn["IPC anual oct. 2026 (%)"]), "src/brief/minimo_real.py", "minimo_real.csv", True),
        ("Q01", "Ocupados (INGLABO>0) que reportan exactamente $1.750.000, ene.–sep. 2026 (miles)", "nivel", np.nan, "—",
         rv("1750000", "k_2026"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q02", "% ocupados (INGLABO>0) que reportan exactamente $1.750.000, ene.–sep. 2026", "%", np.nan, "—",
         rv("1750000", "pct_2026"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q03", "Ocupados (INGLABO>0) que reportan exactamente $1.750.905, ene.–sep. 2026 (miles)", "nivel", np.nan, "—",
         rv("1750905", "k_2026"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q04", "Ocupados (INGLABO>0) que reportan exactamente $1.610.833, ene.–sep. 2026 (miles)", "nivel", np.nan, "—",
         rv("1610833", "k_2026"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q05", "Ocupados (INGLABO>0) que reportan exactamente $2.000.000, ene.–sep. 2026 (miles)", "nivel", np.nan, "—",
         rv("2000000", "k_2026"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q06", "% ocupados (INGLABO>0) que reportan exactamente $2.000.000, ene.–sep. 2026", "%", np.nan, "—",
         rv("2000000", "pct_2026"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q07", "% ocupados (INGLABO>0) que reportan exactamente $2.000.000, ene.–sep. 2025", "%", np.nan, "—",
         rv("2000000", "pct_2025"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q08", "% bajo SMMLV vigente tolerando redondeo al millar (<$1.750k vs. <$1.423k), cambio (pp)", "pp", np.nan, "—",
         rv("bajo_sin_redondeo_mil", "dif_pp"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q09", "% bajo SMMLV vigente tolerando redondeo al millar, cambio repesado raking (pp)", "pp", np.nan, "—",
         rv("bajo_sin_redondeo_mil", "dif_pp", "FEX_RAKE_EE"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q10", "% ocupados (INGLABO>0) bajo SMMLV vigente estricto, ene.–sep. 2025", "%", np.nan, "—",
         rv("bajo_estricto", "pct_2025"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q11", "% ocupados (INGLABO>0) bajo SMMLV vigente estricto, ene.–sep. 2026", "%", np.nan, "—",
         rv("bajo_estricto", "pct_2026"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q12", "Ocupados (INGLABO>0) que reportan exactamente $1.423.000, ene.–sep. 2025 (miles)", "nivel", np.nan, "—",
         rv("1423000", "k_2025"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("Q13", "Ocupados (INGLABO>0) que reportan exactamente $1.423.500, ene.–sep. 2025 (miles)", "nivel", np.nan, "—",
         rv("1423500", "k_2025"), "src/brief/redondeo_casilla.py", "redondeo_casilla.csv", True),
        ("K01", "IPC servicios variación anual dic. 2025 (%)", "%", np.nan, "—",
         float(ip["ipc_servicios_anual_dic2025"]), "src/brief/ipc_servicios.py", "ipc_servicios.csv", True),
        ("K02", "IPC servicios variación anual ene. 2026 (%)", "%", np.nan, "—",
         float(ip["ipc_servicios_anual_ene2026"]), "src/brief/ipc_servicios.py", "ipc_servicios.csv", True),
        ("K03", "IPC servicios variación anual oct. 2026 (%)", "%", np.nan, "—",
         float(ip["ipc_servicios_anual_oct2026"]), "src/brief/ipc_servicios.py", "ipc_servicios.csv", True),
        ("K04", "IPC servicios cambio anual dic. 2025 → oct. 2026 (pp)", "pp", np.nan, "—",
         float(ip["ipc_servicios_cambio_dic25_oct26"]), "src/brief/ipc_servicios.py", "ipc_servicios.csv", True),
        ("K05", "IPC bienes durables variación anual oct. 2026 (%)", "%", np.nan, "—",
         float(ip["ipc_bienes_durables_anual_oct2026"]), "src/brief/ipc_servicios.py", "ipc_servicios.csv", True),
        ("K06", "IPC bienes no durables variación anual oct. 2026 (%)", "%", np.nan, "—",
         float(ip["ipc_bienes_no_durables_anual_oct2026"]), "src/brief/ipc_servicios.py", "ipc_servicios.csv", True),
    ]
    df = pd.DataFrame(filas, columns=["id", "cifra", "unidad", "valor_previo", "fuente_previa", "valor_replicado",
                                      "script_replica", "tabla_replica", "en_brief_o_ficha"])
    df["tabla_replica"] = df.tabla_replica.map(lambda t: t if t == "—" else rel(ubicar(t)))
    d = (df.valor_replicado - df.valor_previo)
    drel = d.abs() / df.valor_previo.abs().replace(0, np.nan)
    df["dif"] = d
    df["coincide"] = np.select(
        [df.valor_previo.isna(), (df.unidad == "abs_miles") & (df[["valor_previo", "valor_replicado"]].abs().max(axis=1) < 0.01),
         (df.unidad == "pp") & (d.abs() < 0.05), (df.unidad == "coef") & (drel < 0.05), (df.unidad == "nivel") & (drel < 0.005),
         (df.unidad == "p") & (((df.valor_previo < 0.05) == (df.valor_replicado < 0.05)))],
        ["sin_previo", "si", "si", "si", "si", "misma_conclusion"], "no")
    df.loc[df.unidad == "fuente_externa", "coincide"] = "si"
    df["veredicto"], df["aprobada_brief"], df["nota"] = zip(*df.id.map(lambda i: VEREDICTOS.get(i, VEREDICTO_DEF)))

    # 1. Fragmento del brief
    df.to_csv(FRAGMENTO, index=False)
    print(df.groupby(["veredicto", "aprobada_brief"]).size().to_string())
    with pd.option_context("display.width", 250, "display.max_colwidth", 60):
        print(df[["id", "cifra", "valor_previo", "valor_replicado", "dif", "coincide"]].round(4).to_string(index=False))

    # 2. Unión de fragmentos → resultados/cifras.csv (la referencia se lee antes de sobrescribir)
    ref, origen = referencia()
    todas = unir_fragmentos()
    todas.to_csv(CIFRAS, index=False)
    print(f"\n{rel(CIFRAS)}: {len(todas)} cifras ({(todas.aprobada_brief == 'si').sum()} aprobadas)")

    # 3. Chequeo contra la versión commiteada
    if ref is None:
        print("AVISO: no hay versión de referencia de cifras.csv; se omite el chequeo.")
        return
    errores, n, peor = chequear(todas, ref)
    if errores:
        print(f"\nCHEQUEO FALLIDO vs. {origen}: {len(errores)} de {n} cifras aprobadas cambiaron más allá de la tolerancia:")
        print("\n".join(f"  - {e}" for e in errores))
        sys.exit(1)
    print(f"Chequeo OK vs. {origen}: las {n} cifras aprobadas están dentro de la tolerancia "
          f"(mayor cambio = {100 * peor:.1f} % de su tolerancia).")


if __name__ == "__main__":
    main()
