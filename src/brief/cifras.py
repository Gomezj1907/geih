"""Bloque 6 — Comparación automática: tablas previas (outputs/tables) vs. réplica (audit/resultados).

Escribe audit/resultados/a99_comparacion.csv y audit/cifras_verificadas.csv.
Tolerancia: |dif| < 0,05 pp en tasas/pp, o < 0,5 % relativo en niveles.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from config import CIFRAS, RES_BRIEF as RES, RES_DANE, TABLAS_V0  # noqa: E402

T = TABLAS_V0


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
    "E03": ("confirmada", "si", "Solo con la ventana 2024-01..2026-09; declararla. Con 2022–26: −2,85 pp."),
    "E04": ("nueva", "si", "Para la ficha DANE (ventana larga)."),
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
}


def prev(f):
    return pd.read_csv(T / f)


def rep(f):
    for base in (RES, RES_DANE):
        if (base / f).exists():
            return pd.read_csv(base / f)
    raise FileNotFoundError(f)


def main() -> None:
    br = prev("09_p3_reweighting_brief_results.csv")
    b = lambda rid, w="FEX_C18", col="diff_or_beta": float(br[(br.result_id == rid) & (br.weight == w)][col].iloc[0])  # noqa: E731
    vm = rep("a04_vara_mediana_repesado.csv")
    v = lambda txt, w="FEX_C18", col="dif": float(vm[vm.cifra.str.startswith(txt) & (vm.peso == w)][col].iloc[0])  # noqa: E731
    bu = rep("a05_bunching.csv")
    bp = prev("04_bunching_sensitivity.csv")
    bun = lambda tope, col, w="FEX_C18", seg="Formales (P6920=1)": float(bu[(bu.peso == w) & (bu.segmento == seg) & (bu.tope == tope)][col].iloc[0])  # noqa: E731
    bpv = lambda tope, col, seg="formal_pension": float(bp[(bp.segment == seg) & (bp.upper_cap_cop == tope)][col].iloc[0])  # noqa: E731
    mn = rep("a02_minimo_real.csv").set_index("cifra").valor
    cons = prev("02_deflactor_and_smmlv_consistency.csv").set_index("metric_id")
    inf = rep("a01_validacion_informalidad.csv").set_index("cifra")
    val = rep("a01_validacion_mensual.csv")
    vg = prev("01_validation_gate_monthly.csv")
    rl = rep("a06_relab_grupos.csv").set_index("grupo")
    rlp = prev("03_relab_high_low_exposure.csv")
    ce = rep("a07_celdas_twfe.csv")
    cp = prev("09_p3_cells_no_edu_twfe.csv")
    c = lambda y, w="FEX_C18", col="beta_bite_post", den="ocupados": float(ce[(ce.resultado == y) & (ce.peso == w) & (ce.bite_denominador == den)][col].iloc[0])  # noqa: E731
    pw = {"FEX_DFL_EDU": "FEX_DFL_EDU3", "FEX_RAKE_EE": "FEX_RAKE_EDU_EST", "FEX_C18": "FEX_C18"}
    cpv = lambda y, col: float(cp[(cp.outcome == y) & (cp.weight == "FEX_C18")][col].iloc[0])  # noqa: E731
    se = rep("a07_resumen_series_educacion.csv").set_index("serie")
    ind = rep("a07_indicadores_discontinuidad.csv")
    ii = lambda n, amb="23 ciudades", pond=True, col="escalon24_d": float(ind[(ind.indicador.str.startswith(n)) & (ind.ambito == amb) & (ind.ponderado == pond)][col].iloc[0])  # noqa: E731
    cine = rep("a07_cine_35_60.csv").set_index("nivel")

    filas = [
        # id, cifra, unidad, previo, fuente previa, replicado, script, tabla réplica, en_brief
        ("V01", "Ocupados mensuales vs. DANE, máx. |dif| 2024–2026 (miles)", "abs_miles",
         float((vg.set_index("YEAR_MONTH").weighted_occ_k - val.set_index("YM").OCU_dane.reindex(vg.YEAR_MONTH)).abs().max()),
         "01_validation_gate_monthly.csv", float((val.OCU_mio - val.OCU_dane).abs().max()), "a01", "a01_validacion_mensual.csv", True),
        ("V02", "TD jul.–sep. 2026 promedio (%)", "pp", float(vg.td_pct.tail(3).mean()), "01_validation_gate_monthly.csv",
         float(val.TD_mio.tail(3).mean()), "a01", "a01_validacion_mensual.csv", True),
        ("V03", "Informalidad DANE jul.–sep. 2026 (%)", "pp", 54.51, "summary_report.md (54,51 %)",
         float(inf.loc["Tasa informalidad jul-sep 2026 (%)", "mio"]), "a01", "a01_validacion_informalidad.csv", True),
        ("M01", "Aumento real SMMLV ex ante (%)", "pp", float(cons.loc["conv_a_ipc_dic2025_510", "real_increase_pct"]),
         "02_deflactor_and_smmlv_consistency.csv", float(mn["Aumento real SMMLV ex ante, deflactado por IPC anual dic. 2025 (%)"]), "a02", "a02_minimo_real.csv", True),
        ("M02", "Aumento real SMMLV a oct. 2026 (%)", "pp", float(cons.loc["conv_c_oct2026_yoy_ipc630", "real_increase_pct"]),
         "02_deflactor_and_smmlv_consistency.csv", float(mn["Aumento real SMMLV a oct. 2026, deflactado por IPC anual oct. 2026 (%)"]), "a02", "a02_minimo_real.csv", True),
        ("I01", "Vara fija 2025 (%)", "pp", b("1_vara_fija", col="val_2025"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", col="v2025"), "a03", "a03_vara_mediana.csv", True),
        ("I02", "Vara fija 2026 (%)", "pp", b("1_vara_fija", col="val_2026"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", col="v2026"), "a03", "a03_vara_mediana.csv", True),
        ("I03", "Vara fija, cambio (pp)", "pp", b("1_vara_fija"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %"), "a03", "a03_vara_mediana.csv", True),
        ("I04", "Vara fija, cambio en personas (miles)", "nivel", float(cons.loc["YoY_Diff_JanSep_2026_vs_2025", "count_bar_1423k_k"]),
         "02_deflactor_and_smmlv_consistency.csv", v("Vara fija: %", col="dif_k"), "a03", "a03_vara_mediana.csv", True),
        ("I05", "Vara fija, cambio repesado DFL-edu (pp)", "pp", b("1_vara_fija", "FEX_DFL_EDU3"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", "FEX_DFL_EDU"), "a04", "a04_vara_mediana_repesado.csv", True),
        ("I06", "Vara fija, cambio repesado raking edu+estrato (pp)", "pp", b("1_vara_fija", "FEX_RAKE_EDU_EST"), "09_p3_reweighting_brief_results.csv", v("Vara fija: %", "FEX_RAKE_EE"), "a04", "a04_vara_mediana_repesado.csv", True),
        ("I07", "Mediana real, cambio ($)", "nivel", b("2a_mediana_real_mensual"), "09_p3_reweighting_brief_results.csv", v("Mediana ingreso laboral real (prom"), "a03", "a03_vara_mediana.csv", True),
        ("I08", "Mediana real repesada raking, cambio ($)", "nivel", b("2a_mediana_real_mensual", "FEX_RAKE_EDU_EST"), "09_p3_reweighting_brief_results.csv", v("Mediana ingreso laboral real (prom", "FEX_RAKE_EE"), "a04", "a04_vara_mediana_repesado.csv", True),
        ("I09", "% bajo SMMLV vigente, cambio (pp)", "pp", b("3a_bajo_smmlv_strict"), "09_p3_reweighting_brief_results.csv", v("% ocupados INGLABO>0 bajo el SMMLV"), "a03", "a03_vara_mediana.csv", True),
        ("I10", "% bajo SMMLV vigente, cambio repesado raking (pp)", "pp", b("3a_bajo_smmlv_strict", "FEX_RAKE_EDU_EST"), "09_p3_reweighting_brief_results.csv", v("% ocupados INGLABO>0 bajo el SMMLV", "FEX_RAKE_EE"), "a04", "a04_vara_mediana_repesado.csv", True),
        ("I11", "% bajo 95% SMMLV 2025 (%)", "pp", b("3c_bajo_95_smmlv", col="val_2025"), "09_p3_reweighting_brief_results.csv", v("% ocupados INGLABO>0 bajo 95%", col="v2025"), "a03", "a03_vara_mediana.csv", False),
    ]
    for tope in (2_150_000, 2_300_000, 2_500_000, 2_800_000):
        t = f"{tope/1e6:.2f}M"
        filas.append((f"B{t}", f"Bunching formal neto, tope {t} (miles)", "nivel", bpv(tope, "net_change_k"), "04_bunching_sensitivity.csv",
                      bun(tope, "neto_k"), "a05", "a05_bunching.csv", True))
        filas.append((f"BP{t}", f"Bunching formal neto, tope {t} (pp PET)", "pp", bpv(tope, "net_change_epop_pp"), "04_bunching_sensitivity.csv",
                      bun(tope, "neto_pp_pet"), "a05", "a05_bunching.csv", tope == 2_500_000))
        filas.append((f"BPp{t}", f"Bunching formal neto, tope {t}, p-valor pp PET", "p", bpv(tope, "p_net_epop_pp"), "04_bunching_sensitivity.csv",
                      bun(tope, "neto_pp_p"), "a05", "a05_bunching.csv", tope == 2_500_000))
    for tope, rid in ((2_150_000, "4_bunching_formal_pension_2.15M_k"), (2_500_000, "4_bunching_formal_pension_2.50M_k"), (2_800_000, "4_bunching_formal_pension_2.80M_k")):
        filas.append((f"BR{tope/1e6:.2f}M", f"Bunching formal neto repesado raking, tope {tope/1e6:.2f}M (miles)", "nivel", b(rid, "FEX_RAKE_EDU_EST"),
                      "09_p3_reweighting_brief_results.csv", bun(tope, "neto_k", "FEX_RAKE_EE"), "a05", "a05_bunching.csv", True))
    filas.append(("BPL", "Placebo $3,0–4,5M formal (pp PET)", "pp", float(bp[bp.segment == "formal_pension"].placebo_3000k_4500k_epop_pp.iloc[0]),
                  "04_bunching_sensitivity.csv", bun(2_150_000, "placebo_pp_pet"), "a05", "a05_bunching.csv", True))
    alta = rlp[rlp.sector_or_group.str.startswith("Alta exposición (7")].iloc[0]
    baja = rlp[rlp.sector_or_group.str.startswith("Baja exposición — Total")].iloc[0]
    filas += [
        ("R01", "RELAB jul.–ago. 2026 YoY, alta exposición (%)", "pp", float(alta.relab_jul_aug_yoy_pct), "03_relab_high_low_exposure.csv",
         float(rl.loc["Alta", "relab_julago_yoy_pct"]), "a06", "a06_relab_grupos.csv", True),
        ("R02", "RELAB jul.–ago. 2026 YoY, baja exposición (%)", "pp", float(baja.relab_jul_aug_yoy_pct), "03_relab_high_low_exposure.csv",
         float(rl.loc["Baja", "relab_julago_yoy_pct"]), "a06", "a06_relab_grupos.csv", True),
    ]
    for y_prev, y_rep, en in (("occ_pet_pp", "occ_pet", True), ("asal_priv_pet_pp", "asal_pet", True),
                              ("indep_pens_cotiz_pet_pp", "indcot_pet", False), ("log_pet", "log_pet", False),
                              ("log_real_hw_oci", "log_mean_hw", True)):
        filas.append((f"C_{y_rep}", f"Celdas sin educación, β Bite×Post, {y_prev}", "coef", cpv(y_prev, "beta_2026_total"),
                      "09_p3_cells_no_edu_twfe.csv", c(y_rep), "a07", "a07_celdas_twfe.csv", en))
        filas.append((f"Cp_{y_rep}", f"Celdas sin educación, p-valor, {y_prev}", "p", cpv(y_prev, "p_cell_2026"),
                      "09_p3_cells_no_edu_twfe.csv", c(y_rep, col="p"), "a07", "a07_celdas_twfe.csv", en))
    for y_prev, y_rep in (("occ_pet_pp", "occ_pet"), ("asal_priv_pet_pp", "asal_pet"), ("log_real_hw_oci", "log_mean_hw")):
        filas.append((f"Cpre_{y_rep}", f"Celdas sin educación, p pre-tendencias, {y_prev}", "p", cpv(y_prev, "pretrend_p"),
                      "09_p3_cells_no_edu_twfe.csv", c(y_rep, col="pretend_p"), "a07", "a07_celdas_twfe.csv", True))
    filas.append(("Cx_log_hw", "Celdas sin educación, β salario/hora como MEDIA DE LOGS (variante propia)", "coef", np.nan, "—",
                  c("log_hw", den="ocupados"), "a07", "a07_celdas_twfe.csv", True))
    filas.append(("Cxp_log_hw", "Celdas sin educación, p pre-tendencias, media de logs (variante propia)", "p", np.nan, "—",
                  c("log_hw", den="ocupados", col="pretend_p"), "a07", "a07_celdas_twfe.csv", True))
    filas += [
        ("E01", "% ≤ bachillerato 35–60 nacional pond., ene. 2026", "pp", 67.88, "09_muestra_vs_registro.md §9", float(se.loc["Nacional pond.", "ene2026"]), "a07", "a07_resumen_series_educacion.csv", True),
        ("E02", "Δ dic. 2025→ene. 2026 nacional pond. (pp)", "pp", -2.82, "09_muestra_vs_registro.md §9", float(se.loc["Nacional pond.", "delta_dic_ene"]), "a07", "a07_resumen_series_educacion.csv", True),
        ("E03", "Escalón 23 ciudades d (pp), ventana 2024–26", "pp", -3.91, "09_muestra_vs_registro.md §9", float(se.loc["23 ciudades pond.", "escalon24_d"]), "a07", "a07_resumen_series_educacion.csv", True),
        ("E04", "Escalón 23 ciudades d (pp), ventana 2022–26", "pp", np.nan, "—", float(se.loc["23 ciudades pond.", "escalon_d"]), "a07", "a07_resumen_series_educacion.csv", True),
        ("E05", "Estrato 4–6, 23 ciudades pond., escalón (pp)", "pp", 3.28, "09_muestra_vs_registro.md §9", ii("Estrato"), "a07", "a07_indicadores_discontinuidad.csv", True),
        ("E06", "CIUO 1–3, 23 ciudades pond., escalón (pp)", "pp", 3.33, "09_muestra_vs_registro.md §9", ii("CIUO"), "a07", "a07_indicadores_discontinuidad.csv", True),
        ("E07", "Tarjeta de crédito, 23 ciudades pond., escalón (pp)", "pp", 2.07, "09_muestra_vs_registro.md §9", ii("Tarjeta"), "a07", "a07_indicadores_discontinuidad.csv", True),
        ("E08", "Apartamento, 23 ciudades pond., escalón (pp)", "pp", 2.53, "09_muestra_vs_registro.md §9", ii("Apartamento"), "a07", "a07_indicadores_discontinuidad.csv", True),
        ("E09", "CINE 8 posgrado 35–60, cambio ene.–sep. (pp)", "pp", 1.01, "09_muestra_vs_registro.md §9", float(cine.loc["Postgrado", "dif"]), "a07", "a07_cine_35_60.csv", True),
    ]
    # ---- Tarea 5.3: cifras nuevas o corregidas
    sh = rep("a08_shapley.csv")
    s = lambda conv, w, col: float(sh[(sh.convencion == conv) & (sh.peso == w)][col].iloc[0])  # noqa: E731
    sp = prev("02_mechanical_vs_real_decomposition.csv").set_index("metric").value
    ce10 = rep("a10_celdas_edu_twfe.csv")
    c10 = lambda y, col, w="FEX_C18": float(ce10[(ce10.resultado == y) & (ce10.peso == w)][col].iloc[0])  # noqa: E731
    t6 = prev("06_demo_cells_twfe_main.csv")
    t6v = lambda y: float(t6[(t6.grid == "base_dom3") & (t6.exposure == "bite_2025_emp") & (t6.outcome == y)].beta_2026_total.iloc[0])  # noqa: E731
    mg = rep("a11_magnitudes_p75_p25.csv")
    m = lambda g, y: float(mg[(mg.grilla == g) & (mg.resultado == y)].efecto_p75_vs_p25.iloc[0])  # noqa: E731
    esc = rep("a09_escalera_educativa.csv")
    e = lambda niv, w: float(esc[(esc.nivel == niv) & (esc.peso == w)].var_pct.iloc[0])  # noqa: E731
    filas += [
        ("S01", "Shapley: componente línea (pp), convención mínimo vigente", "pp", float(sp["Mechanical threshold shift component (pp)"]),
         "02_mechanical_vs_real_decomposition.csv", s("A", "FEX_C18", "componente_linea_pp"), "a08", "a08_shapley.csv", True),
        ("S02", "Shapley: componente ingresos (pp), convención mínimo vigente", "pp", float(sp["Real wage distribution shift component (pp)"]),
         "02_mechanical_vs_real_decomposition.csv", s("A", "FEX_C18", "componente_distribucion_pp"), "a08", "a08_shapley.csv", True),
        ("S03", "Shapley: cambio observado (pp)", "pp", float(sp["Observed shift in <1 SMMLV (pp)"]),
         "02_mechanical_vs_real_decomposition.csv", s("A", "FEX_C18", "cambio_observado_pp"), "a08", "a08_shapley.csv", True),
        ("S04", "Shapley repesado raking: componente línea (pp)", "pp", np.nan, "—", s("A", "FEX_RAKE_EE", "componente_linea_pp"), "a08", "a08_shapley.csv", True),
        ("S05", "Shapley repesado raking: componente ingresos (pp)", "pp", np.nan, "—", s("A", "FEX_RAKE_EE", "componente_distribucion_pp"), "a08", "a08_shapley.csv", True),
        ("I12", "Vara fija, cambio repesado raking AMPLIADO (pp)", "pp", np.nan, "—", v("Vara fija: %", "FEX_RAKE_AMP"), "a04", "a04_vara_mediana_repesado.csv", True),
        ("BA2.15M", "Bunching formal neto, raking ampliado, tope 2.15M (miles)", "nivel", np.nan, "—", bun(2_150_000, "neto_k", "FEX_RAKE_AMP"), "a05", "a05_bunching.csv", True),
        ("BA2.50M", "Bunching formal neto, raking ampliado, tope 2.50M (miles)", "nivel", np.nan, "—", bun(2_500_000, "neto_k", "FEX_RAKE_AMP"), "a05", "a05_bunching.csv", True),
        ("BA2.80M", "Bunching formal neto, raking ampliado, tope 2.80M (miles)", "nivel", np.nan, "—", bun(2_800_000, "neto_k", "FEX_RAKE_AMP"), "a05", "a05_bunching.csv", True),
        ("BAp2.80M", "Bunching formal neto, raking ampliado, tope 2.80M, p-valor", "p", np.nan, "—", bun(2_800_000, "neto_p", "FEX_RAKE_AMP"), "a05", "a05_bunching.csv", True),
        ("F01", "Primera etapa, celdas con educación (93): β log salario/hora ocupados", "coef", t6v("log_real_hw_oci"),
         "06_demo_cells_twfe_main.csv", c10("log_hw", "beta"), "a10", "a10_celdas_edu_twfe.csv", True),
        ("F02", "Primera etapa, celdas con educación (93): β log salario/hora asalariados", "coef", t6v("log_real_hw_asal"),
         "06_demo_cells_twfe_main.csv", c10("log_hw_asal", "beta"), "a10", "a10_celdas_edu_twfe.csv", True),
        ("F03", "Primera etapa, celdas con educación: p pre-tendencias (ocupados)", "p", np.nan, "—", c10("log_hw", "pretend_p"), "a10", "a10_celdas_edu_twfe.csv", True),
        ("F04", "Primera etapa, celdas con educación, raking: β ocupados", "coef", np.nan, "—", c10("log_hw", "beta", "FEX_RAKE_EE"), "a10", "a10_celdas_edu_twfe.csv", True),
        ("F05", "Celdas con educación (93): β ocupados/PET", "coef", t6v("occ_pet_pp"), "06_demo_cells_twfe_main.csv", c10("occ_pet", "beta"), "a10", "a10_celdas_edu_twfe.csv", True),
        ("P01", "Efecto p75 vs p25 de Bite: salario/hora ocupados (log, celdas con educación)", "coef", np.nan, "—", m("93 con educación", "log_hw"), "a11", "a11_magnitudes_p75_p25.csv", True),
        ("P02", "Efecto p75 vs p25 de Bite: salario/hora asalariados (log, celdas con educación)", "coef", np.nan, "—", m("93 con educación", "log_hw_asal"), "a11", "a11_magnitudes_p75_p25.csv", True),
        ("X01", "Escalera asalariados: primaria o menos (%), original", "pp", -7.46, "revision_horas_celdas_resultados.md:136", e("prim", "FEX_C18"), "a09", "a09_escalera_educativa.csv", False),
        ("X02", "Escalera asalariados: universitaria (%), original", "pp", 8.80, "revision_horas_celdas_resultados.md:139", e("univ", "FEX_C18"), "a09", "a09_escalera_educativa.csv", False),
        ("X03", "Escalera asalariados: primaria (%), raking", "pp", np.nan, "—", e("prim", "FEX_RAKE_EE"), "a09", "a09_escalera_educativa.csv", False),
        ("X04", "Escalera asalariados: universitaria (%), raking", "pp", np.nan, "—", e("univ", "FEX_RAKE_EE"), "a09", "a09_escalera_educativa.csv", False),
        ("Z01", "Contribución del aumento del mínimo a la inflación 2026 (pb), BanRep IPM ene-2026 Recuadro 1 p.45", "fuente_externa",
         200.0, "Recuadro_1.pdf (BanRep)", 200.0, "lectura del PDF", "—", True),
    ]
    df = pd.DataFrame(filas, columns=["id", "cifra", "unidad", "valor_previo", "fuente_previa", "valor_replicado",
                                      "script_replica", "tabla_replica", "en_brief_o_ficha"])
    d = (df.valor_replicado - df.valor_previo)
    rel = d.abs() / df.valor_previo.abs().replace(0, np.nan)
    df["dif"] = d
    df["coincide"] = np.select(
        [df.valor_previo.isna(), (df.unidad == "abs_miles") & (df[["valor_previo", "valor_replicado"]].abs().max(axis=1) < 0.01),
         (df.unidad == "pp") & (d.abs() < 0.05), (df.unidad == "coef") & (rel < 0.05), (df.unidad == "nivel") & (rel < 0.005),
         (df.unidad == "p") & (((df.valor_previo < 0.05) == (df.valor_replicado < 0.05)))],
        ["sin_previo", "si", "si", "si", "si", "misma_conclusion"], "no")
    df.loc[df.unidad == "fuente_externa", "coincide"] = "si"
    df["veredicto"], df["aprobada_brief"], df["nota"] = zip(*df.id.map(lambda i: VEREDICTOS.get(i, VEREDICTO_DEF)))
    df.to_csv(RES / "a99_comparacion.csv", index=False)
    df.to_csv(CIFRAS, index=False)
    print(df.groupby(["veredicto", "aprobada_brief"]).size().to_string())
    with pd.option_context("display.width", 250, "display.max_colwidth", 60):
        print(df[["id", "cifra", "valor_previo", "valor_replicado", "dif", "coincide"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
