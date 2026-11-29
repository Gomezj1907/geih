"""Fragmento de cifras del paquete DANE: resultados/discontinuidad_2026/cifras_dane.csv.

Una fila por cifra que usan la nota al DANE (docs/dane_2026/NOTA_DANE_2026.md) o el anexo técnico, con las
mismas columnas que resultados/cifras.csv. src/brief/cifras.py (F5) une este fragmento con el del brief.
- valor_replicado: se lee de las tablas que escriben t01…t15 (nada se escribe a mano).
- valor_previo / fuente_previa: la ficha previa (outputs/09_muestra_vs_registro.md §5, §6, §9) o las tablas
  outputs/tables/07_*, 08_*, 09_* (config.TABLAS_V0). Vacío si la cifra es nueva.
- coincide: misma regla que src/brief/cifras.py (pp y %: |dif| < 0,05; p: misma conclusión al 5 %;
  coef, razón y pesos: |dif| relativa < 0,5 %; conteo: igualdad).
- ids D01…; las que antes estaban duplicadas en el brief como E01–E09 lo dicen en `nota` ("antes E0x").
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from src.discontinuidad_2026.base import RES  # noqa: E402

F9 = "09_muestra_vs_registro.md"


def r(f: str) -> pd.DataFrame:
    return pd.read_csv(RES / f)


def prev(f: str) -> pd.DataFrame | None:
    p = config.TABLAS_V0 / f
    return pd.read_csv(p) if p.exists() else None


def main() -> None:
    t03 = r("t03_resumen_series.csv").set_index("serie")
    t04 = r("t04_escalon_ventanas.csv").set_index(["serie", "ventana"])
    t05 = r("t05_supwald.csv")
    t05 = t05[t05.rango.str.startswith("tramo")].set_index(["serie", "ventana"])
    t06 = r("t06_saltos_dic_ene.csv").set_index("serie")
    t07 = r("t07_pseudocohortes_reg.csv")
    t08 = r("t08_ciudades.csv")
    t09 = r("t09_indicadores_otros_modulos.csv").set_index(["indicador", "ambito", "ponderado"])
    t10 = r("t10_ocupacion_ciuo.csv").set_index(["indicador", "ambito", "ponderado"])
    t11 = r("t11_coherencia_educacion.csv").set_index(["indicador", "ambito", "ponderado"])
    t12 = r("t12_ingreso_por_educacion.csv")
    t13 = r("t13_kitagawa.csv")
    t13a = r("t13_autorreporte.csv").set_index(["ambito", "ponderado"])
    t14f = r("t14_saltos_fex.csv")
    t14s = r("t14_desplazamiento_participacion.csv").set_index(["ambito", "ponderado"])
    t15 = r("t15_encabezados.csv").set_index("ym")
    t02 = r("t02_cine_validacion.csv")
    cine = r("t02_cine_35_60.csv").set_index("nivel")
    t01 = r("t01_integridad_carga.csv").set_index("control")

    p07 = prev("07_test2a_pseudocohorts_reg.csv")
    p07v = (float(p07[(p07.subset == "adultos_30_65") & (p07.weighting == "weighted_w2022")].beta_jump_2026_pp.iloc[0])
            if p07 is not None else np.nan)
    p07c = prev("07_test2c_fex_jumps.csv")
    p07cv = (float((p07c[p07c.series_type == "stratum_24"].m3_seas_step_jan26_p < 0.05).sum()) if p07c is not None else np.nan)

    q7 = lambda sc, v, col, pond=True, esp="F2 1966–1986": float(t07[(t07.especificacion == esp) & (t07.subconjunto == sc) &  # noqa: E731
                                                                    (t07.variable == v) & (t07.ponderado == pond) &
                                                                    (t07.celdas == "banda × dominio")][col].iloc[0])
    u12 = lambda amb, pond, col: float(t12[(t12.ambito == amb) & (t12.ponderado == pond) &  # noqa: E731
                                           t12.grupo.str.startswith("universitaria")][col].iloc[0])
    k13 = lambda amb, col: float(t13[t13.comparacion.str.startswith("2025") & (t13.ambito == amb) & t13.ponderado][col].iloc[0])  # noqa: E731
    I9 = lambda ind, col, pond=True: float(t09.loc[(ind, "23 ciudades", pond), col])  # noqa: E731
    E = "Estrato 4–6 (P4030S1A1)"
    A = "Apartamento (P4005=2)"
    V = "Vivienda propia (P5090∈{1,2})"
    CV = "Crédito de vivienda (P5222S4)"
    TC = "Tarjeta de crédito (P5222S6)"
    SA = "Salud: régimen contributivo o especial (P6100∈{1,2})"
    C13 = ("CIUO-08 grupos 1–3 (ocupados)", "23 ciudades")
    TIT = "Título universitario o más (P3043∈7–10)"
    NIV = "Nivel universitario o más (P3042∈10–13)"
    ST = "Sin título, entre P3042=10"
    SEM = "Semestres aprobados P3042S1, media, entre P3042=10"

    # (id, cifra, unidad, previo, fuente, replicado, script, tabla, en_ficha, aprobada, nota)
    S = "t03_serie_hasta_bachillerato.py"
    filas = [
        ("D01", "Integridad: llaves duplicadas en 57 meses × 5 módulos", "conteo", 0, F9 + " §9", float(t01.loc["llaves duplicadas (5 módulos, todos los meses)", "valor"]),
         "t01_integridad_carga.py", "t01_integridad_carga.csv", True, "si", ""),
        ("D02", "Cuadre CINE 11 ocupados 2024–2025: máx. |dif| con el DANE (miles)", "abs_miles", 0.0006, F9 + " §9",
         float(t02[["dif_2024", "dif_2025"]].abs().max().max()), "t02_cuadre_dane.py", "t02_cine_validacion.csv", True, "si",
         "La ficha decía 0,0006; la réplica da 0,0004. Ambos < 0,001 miles."),
        ("D03", "% ≤ bachillerato 35–60, nacional pond., dic. 2025", "%", 70.69, F9 + " §9", t03.loc["Nacional pond.", "dic2025"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D04", "% ≤ bachillerato 35–60, nacional pond., ene. 2026", "%", 67.88, F9 + " §9", t03.loc["Nacional pond.", "ene2026"], S, "t03_resumen_series.csv", True, "si", "Antes E01."),
        ("D05", "Δ dic. 2025 → ene. 2026, nacional pond. (pp)", "pp", -2.82, F9 + " §9", t03.loc["Nacional pond.", "delta_dic_ene"], S, "t03_resumen_series.csv", True, "si", "Antes E02."),
        ("D06", "Δ dic. 2025 → ene. 2026, nacional sin pond. (pp)", "pp", -3.67, F9 + " §9", t03.loc["Nacional sin pond.", "delta_dic_ene"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D07", "% ≤ bachillerato 35–60, 23 ciudades pond., dic. 2025", "%", 60.57, F9 + " §9", t03.loc["23 ciudades pond.", "dic2025"], S, "t03_resumen_series.csv", True, "si",
         "23 ciudades = CLASE == 1 y AREA ∈ 23 ciudades (la ficha decía solo CLASE == 1)."),
        ("D08", "% ≤ bachillerato 35–60, 23 ciudades pond., ene. 2026", "%", 57.52, F9 + " §9", t03.loc["23 ciudades pond.", "ene2026"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D09", "Δ dic. 2025 → ene. 2026, 23 ciudades pond. (pp)", "pp", -3.05, F9 + " §9", t03.loc["23 ciudades pond.", "delta_dic_ene"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D10", "Δ dic. 2025 → ene. 2026, 23 ciudades sin pond. (pp)", "pp", -4.92, F9 + " §9", t03.loc["23 ciudades sin pond.", "delta_dic_ene"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D11", "Meses de 2026 dentro del rango 2022–2025, nacional pond.", "conteo", 0, F9 + " §9", t03.loc["Nacional pond.", "meses2026_dentro_rango"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D12", "Meses de 2026 bajo el mínimo 2022–2025, 23 ciudades pond.", "conteo", 8, F9 + " §1", t03.loc["23 ciudades pond.", "meses2026_bajo_minimo"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D79", "% ≤ bachillerato 35–60, nacional pond.: mínimo mensual 2022–2025", "%", 69.29, F9 + " §9", t03.loc["Nacional pond.", "rango_min_22_25"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D80", "% ≤ bachillerato 35–60, nacional pond.: máximo mensual 2022–2025", "%", 73.56, F9 + " §9", t03.loc["Nacional pond.", "rango_max_22_25"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D81", "% ≤ bachillerato 35–60, nacional pond.: mínimo mensual 2026 (ene.–sep.)", "%", 66.93, F9 + " §9", t03.loc["Nacional pond.", "min_2026"], S, "t03_resumen_series.csv", True, "si", ""),
        ("D82", "% ≤ bachillerato 35–60, nacional pond.: máximo mensual 2026 (ene.–sep.)", "%", 68.93, F9 + " §9", t03.loc["Nacional pond.", "max_2026"], S, "t03_resumen_series.csv", True, "si", ""),
    ]
    S = "t04_escalon_dos_ventanas.py"
    T = "t04_escalon_ventanas.csv"
    g4 = lambda s, v, c="d": float(t04.loc[(s, v), c])  # noqa: E731
    filas += [
        ("D13", "Escalón 23 ciudades pond., ventana 2024–26 (pp)", "pp", -3.91, F9 + " §9", g4("23 ciudades pond.", "2024-26"), S, T, True, "si", "Antes E03. Declarar la ventana."),
        ("D14", "Escalón 23 ciudades pond., ventana 2022–26 (pp)", "pp", np.nan, "—", g4("23 ciudades pond.", "2022-26"), S, T, False, "si", "Antes E04."),
        ("D15", "Escalón 23 ciudades sin pond., ventana 2024–26 (pp)", "pp", np.nan, "—", g4("23 ciudades sin pond.", "2024-26"), S, T, False, "si", ""),
        ("D16", "Escalón 23 ciudades sin pond., ventana 2022–26 (pp)", "pp", np.nan, "—", g4("23 ciudades sin pond.", "2022-26"), S, T, False, "si", ""),
        ("D17", "Escalón rural pond., ventana 2024–26 (pp)", "pp", -1.13, F9 + " §9", g4("Rural pond.", "2024-26"), S, T, True, "si", ""),
        ("D18", "Escalón rural pond., ventana 2024–26, p", "p", 0.052, F9 + " §9", g4("Rural pond.", "2024-26", "p"), S, T, True, "si", ""),
        ("D19", "Escalón rural pond., ventana 2022–26 (pp)", "pp", np.nan, "—", g4("Rural pond.", "2022-26"), S, T, False, "si",
         "Corrección obligatoria 2: con la serie larga el rural es significativo; no decir que es nulo."),
        ("D20", "Escalón rural pond., ventana 2022–26, p", "p", np.nan, "—", g4("Rural pond.", "2022-26", "p"), S, T, False, "si", ""),
        ("D21", "Escalón resto urbano pond., ventana 2024–26 (pp)", "pp", -0.27, F9 + " §9", g4("Resto urbano pond.", "2024-26"), S, T, True, "si", ""),
        ("D22", "Escalón resto urbano pond., ventana 2024–26, p", "p", 0.815, F9 + " §9", g4("Resto urbano pond.", "2024-26", "p"), S, T, True, "si", ""),
        ("D23", "Escalón resto urbano pond., ventana 2022–26 (pp)", "pp", np.nan, "—", g4("Resto urbano pond.", "2022-26"), S, T, False, "si", ""),
    ]
    S, T = "t05_supwald_fecha_quiebre.py", "t05_supwald.csv"
    princ = t05.reset_index()
    princ = princ[princ.serie.str.match(r"^(Nacional|23 ciudades|Cabecera)")]
    filas += [
        ("D24", "sup-Wald: combinaciones (nacional/23 ciudades/cabecera × pond. × 2 ventanas) cuyo mes elegido es 2026-01", "conteo",
         np.nan, "—", float(princ.es_2026_01.sum()), S, T, False, "si", f"de {len(princ)}; tramo mínimo de 6 meses a cada lado."),
        ("D25", "sup-Wald 23 ciudades pond., ventana 2022–26: supF", "coef", np.nan, "—", float(t05.loc[("23 ciudades pond.", "2022-26"), "supF"]),
         S, T, False, "si", "src/09 solo reportaba el mes (2026-01) y el t del escalón."),
        ("D26", "sup-Wald, ventana 2022–26: valor crítico simulado al 1 %", "coef", np.nan, "—", float(t05.loc[("23 ciudades pond.", "2022-26"), "vc_99"]),
         S, T, False, "si", "Simulado con ruido iid; orientativo si hay autocorrelación."),
    ]
    S, T = "t06_estacionalidad_dic_ene.py", "t06_saltos_dic_ene.csv"
    for i, (a, pv) in enumerate(zip((2022, 2023, 2024), (0.44, 0.55, -0.20))):
        filas.append((f"D{27 + i}", f"Salto dic. {a} → ene. {a + 1}, nacional pond. (pp)", "pp", pv, F9 + " §1",
                      t06.loc["Nacional pond.", f"dic{a}_ene{a + 1}"], S, T, True, "si", "Solo vale con la serie ponderada."))
    for i, (a, pv) in enumerate(zip((2022, 2023, 2024), (0.94, 1.17, 0.44))):
        filas.append((f"D{30 + i}", f"Salto dic. {a} → ene. {a + 1}, 23 ciudades pond. (pp)", "pp", pv, F9 + " §1",
                      t06.loc["23 ciudades pond.", f"dic{a}_ene{a + 1}"], S, T, True, "si", ""))
    filas.append(("D33", "Salto dic. 2023 → ene. 2024, nacional SIN pond. (pp)", "pp", -1.57, "HANDOFF_2 §2.3",
                  t06.loc["Nacional sin pond.", "dic2023_ene2024"], S, T, False, "si",
                  "Corrección obligatoria 3: sin ponderar ya hubo un enero negativo; 'positivos o ≈ 0' solo vale ponderado."))
    S, T = "t07_pseudocohortes.py", "t07_pseudocohortes_reg.csv"
    filas += [
        ("D34", "Pseudo-cohortes 1966–1986, 23 ciudades pond.: β 2026 en % con título universitario o posgrado (pp)", "pp", np.nan, "—",
         q7("solo 23 ciudades", "tit_univ", "beta_2026_pp"), S, T, False, "si", "Nueva. src/07 solo medía % hasta bachillerato."),
        ("D35", "Pseudo-cohortes 1966–1986, 23 ciudades pond.: p de β", "p", np.nan, "—", q7("solo 23 ciudades", "tit_univ", "beta_p"), S, T, False, "si", ""),
        ("D36", "Pseudo-cohortes, 23 ciudades pond.: % con título ene.–sep. 2025", "%", np.nan, "—", q7("solo 23 ciudades", "tit_univ", "media_2025"), S, T, False, "si", ""),
        ("D37", "Pseudo-cohortes, 23 ciudades pond.: % con título ene.–sep. 2026", "%", np.nan, "—", q7("solo 23 ciudades", "tit_univ", "media_2026"), S, T, False, "si", ""),
        ("D38", "Pseudo-cohortes, 23 ciudades pond.: tendencia propia θ (pp/año)", "pp", np.nan, "—", q7("solo 23 ciudades", "tit_univ", "theta_pp_anio"), S, T, False, "si", ""),
        ("D39", "Pseudo-cohortes, resto urbano pond.: β 2026 título (pp)", "pp", np.nan, "—", q7("solo resto urbano", "tit_univ", "beta_2026_pp"), S, T, False, "si", ""),
        ("D40", "Pseudo-cohortes, rural pond.: β 2026 título (pp)", "pp", np.nan, "—", q7("solo rural", "tit_univ", "beta_2026_pp"), S, T, False, "si", ""),
        ("D41", "Pseudo-cohortes, especificación de src/07 (nacidos 1957–1992): β 2026 % ≤ bachillerato (pp)", "pp", p07v,
         "07_test2a_pseudocohorts_reg.csv (adultos_30_65)", q7("todas", "hs", "beta_2026_pp", True, "como src/07 (1957–1992)"), S, T, True, "no",
         "Control de réplica: sin la dimensión de sexo ni las fusiones de src/07. No va a la nota."),
    ]
    filas.append(("D42", "Ciudades (de 23) con descenso del % ≤ bachillerato, ene.–sep. 2026 vs. 2025, pond.", "conteo", 19, F9 + " §9",
                  float((t08.dif_26_25 < 0).sum()), "t08_geografia.py", "t08_ciudades.csv", True, "si", ""))
    filas.append(("D83", "Ciudades (de 23) con escalón negativo significativo al 5 % (ventana 2022–26, pond.)", "conteo", np.nan, "—",
                  float(((t08.escalon_d < 0) & (t08.escalon_p < 0.05)).sum()), "t08_geografia.py", "t08_ciudades.csv", False, "si", ""))
    S, T = "t09_otros_modulos.py", "t09_indicadores_otros_modulos.csv"
    filas += [
        ("D43", "Estrato 4–6, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 3.28, F9 + " §9", I9(E, "escalon24_d"), S, T, True, "si",
         "Antes E05. src/09 usaba como denominador los estratos válidos 1–6; aquí, todas las personas."),
        ("D44", "Estrato 4–6, 23 ciudades sin pond., escalón 2024–26 (pp)", "pp", 4.21, F9 + " §9", I9(E, "escalon24_d", False), S, T, True, "si", ""),
        ("D45", "Estrato 4–6, 23 ciudades pond., escalón 2022–26 (pp)", "pp", np.nan, "—", I9(E, "escalon_d"), S, T, False, "si", ""),
        ("D46", "Apartamento, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 2.53, F9 + " §9", I9(A, "escalon24_d"), S, T, True, "si", "Antes E08."),
        ("D47", "Apartamento, 23 ciudades sin pond., escalón 2024–26 (pp)", "pp", 4.24, F9 + " §9", I9(A, "escalon24_d", False), S, T, True, "si", ""),
        ("D48", "Apartamento, 23 ciudades pond., escalón 2022–26, p", "p", np.nan, "—", I9(A, "escalon_p"), S, T, False, "condicional",
         "Con la ventana larga el escalón ponderado de apartamento no es significativo al 5 %."),
        ("D49", "Vivienda propia, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 2.26, F9 + " §9", I9(V, "escalon24_d"), S, T, True, "si", ""),
        ("D50", "Crédito de vivienda, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 2.20, F9 + " §9", I9(CV, "escalon24_d"), S, T, True, "si", ""),
        ("D51", "Tarjeta de crédito, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 2.07, F9 + " §9", I9(TC, "escalon24_d"), S, T, True, "si", "Antes E07."),
        ("D52", "Régimen contributivo o especial (P6100∈{1,2}), 23 ciudades pond., escalón 2024–26 (pp)", "pp", np.nan,
         "09_p2a_socioecon_breaks.csv (contributivo +1,02, especial +0,35 por separado)", I9(SA, "escalon24_d"), S, T, False, "si",
         "Nueva definición (contributivo + especial entre quienes informan P6100)."),
        ("D53", "Régimen contributivo o especial, 23 ciudades sin pond., escalón 2024–26 (pp)", "pp", np.nan, "—", I9(SA, "escalon24_d", False), S, T, False, "si", ""),
    ]
    S, T = "t10_ocupacion_ciuo.py", "t10_ocupacion_ciuo.csv"
    filas += [
        ("D54", "CIUO-08 1–3, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 3.33, F9 + " §9", float(t10.loc[(*C13, True), "escalon24_d"]), S, T, True, "si", "Antes E06."),
        ("D55", "CIUO-08 1–3, 23 ciudades sin pond., escalón 2024–26 (pp)", "pp", 4.22, F9 + " §9", float(t10.loc[(*C13, False), "escalon24_d"]), S, T, True, "si", ""),
        ("D56", "CIUO-08 1–3, 23 ciudades pond., escalón 2022–26 (pp)", "pp", np.nan, "—", float(t10.loc[(*C13, True), "escalon_d"]), S, T, False, "si", ""),
    ]
    S, T = "t11_coherencia_educacion.py", "t11_coherencia_educacion.csv"
    g11 = lambda ind, col, pond=True: float(t11.loc[(ind, "23 ciudades", pond), col])  # noqa: E731
    filas += [
        ("D57", "Nivel P3042 10–13, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 3.655, F9 + " §5", g11(NIV, "escalon24_d"), S, T, True, "si", ""),
        ("D58", "Título P3043 7–10, 23 ciudades pond., escalón 2024–26 (pp)", "pp", 3.516, F9 + " §5", g11(TIT, "escalon24_d"), S, T, True, "si", ""),
        ("D59", "Título P3043 7–10, 23 ciudades pond., ene.–sep. 2025 (%)", "%", 23.77, F9 + " §5", g11(TIT, "enesep_2025"), S, T, True, "si", ""),
        ("D60", "Título P3043 7–10, 23 ciudades pond., ene.–sep. 2026 (%)", "%", 26.82, F9 + " §5", g11(TIT, "enesep_2026"), S, T, True, "si", ""),
        ("D61", "% sin título entre P3042 = 10, 23 ciudades pond., ene.–sep. 2025", "%", 11.98, F9 + " §5", g11(ST, "enesep_2025"), S, T, True, "si", ""),
        ("D62", "% sin título entre P3042 = 10, 23 ciudades pond., ene.–sep. 2026", "%", 11.86, F9 + " §5", g11(ST, "enesep_2026"), S, T, True, "si", ""),
        ("D63", "Semestres P3042S1 (media) entre P3042 = 10, 23 ciudades pond., ene.–sep. 2025", "coef", 9.455, F9 + " §5", g11(SEM, "enesep_2025"), S, T, True, "si", ""),
        ("D64", "Semestres P3042S1 (media) entre P3042 = 10, 23 ciudades pond., ene.–sep. 2026", "coef", 9.460, F9 + " §5", g11(SEM, "enesep_2026"), S, T, True, "si", ""),
        ("D65", "CINE 8 posgrado, 35–60 nacional, cambio ene.–sep. 2026 vs. 2025 (pp)", "pp", 1.01, F9 + " §9", float(cine.loc["Postgrado", "dif"]),
         "t02_cuadre_dane.py", "t02_cine_35_60.csv", True, "si", "Antes E09."),
        ("D66", "CINE 7 universitaria, 35–60 nacional, cambio ene.–sep. 2026 vs. 2025 (pp)", "pp", 0.74, F9 + " §9", float(cine.loc["Educación universitaria", "dif"]),
         "t02_cuadre_dane.py", "t02_cine_35_60.csv", True, "si", ""),
    ]
    S, T = "t12_ingreso_por_educacion.py", "t12_ingreso_por_educacion.csv"
    filas += [
        ("D67", "Mediana real universitaria+ (ocupados 35–60), 23 ciudades pond., cambio ene.–sep. (%)", "%", -0.56, F9 + " §6",
         u12("23 ciudades", True, "cambio_real_pct"), S, T, False, "no", "Solo en el anexo: confundido con el alza del mínimo. No concluyente."),
        ("D68", "Mediana real universitaria+, 23 ciudades sin pond., cambio ene.–sep. (%)", "%", 13.71, F9 + " §6",
         u12("23 ciudades", False, "cambio_real_pct"), S, T, False, "no", ""),
        ("D69", "Razón mediana universitaria+/total, 23 ciudades pond., 2026", "coef", 2.041, F9 + " §6", u12("23 ciudades", True, "razon_2026"), S, T, False, "no", ""),
    ]
    S, T = "t13_informante_kitagawa.py", "t13_kitagawa.csv"
    filas += [
        ("D70", "Autorreporte P6016 = ORDEN, 23 ciudades pond., ene.–sep. 2025 (%)", "%", 98.3, F9 + " §9", k13("23 ciudades", "autorreporte_t0_pct"), S, T, True, "si", "La ficha redondeaba a un decimal."),
        ("D71", "Autorreporte P6016 = ORDEN, 23 ciudades pond., ene.–sep. 2026 (%)", "%", 98.4, F9 + " §9", k13("23 ciudades", "autorreporte_t1_pct"), S, T, True, "si", ""),
        ("D72", "Kitagawa: mezcla de informantes, nacional pond. (pp)", "pp", 0.028, F9 + " §9", k13("Nacional", "mezcla_informante_pp"), S, T, True, "si",
         "Corrección obligatoria 4: Kitagawa replicada exactamente con la especificación de src/08 → se mantiene."),
        ("D73", "Kitagawa: mezcla como % del cambio, nacional pond.", "%", -1.17, F9 + " §9", k13("Nacional", "mezcla_pct_del_cambio"), S, T, True, "si", ""),
        ("D74", "Kitagawa: mezcla de informantes, 23 ciudades pond. (pp)", "pp", -0.0038, "08_v4_informant_annual_decomp.csv", k13("23 ciudades", "mezcla_informante_pp"), S, T, False, "si", ""),
        ("D75", "Escalón del autorreporte, 23 ciudades pond., 2024–26 (pp)", "pp", np.nan, "—", float(t13a.loc[("23 ciudades", True), "escalon24_d"]),
         S, "t13_autorreporte.csv", False, "si", ""),
    ]
    S = "t14_pesos_fex.py"
    cel = t14f[t14f.tipo != "agregado"]
    filas += [
        ("D76", "Celdas edad×sexo×dominio (de 24) con escalón en log ΣFEX_C18 en 2026-01 (p < 0,05, efectos de mes)", "conteo", p07cv,
         "07_test2c_fex_jumps.csv", float((cel.m3_p < 0.05).sum()), S, "t14_saltos_fex.csv", False, "si", ""),
        ("D77", "Parte del cambio del % ≤ bachillerato dentro de celdas, 23 ciudades pond. (%)", "%", np.nan, "—",
         float(t14s.loc[("23 ciudades", True), "dentro_pct_del_cambio"]), S, "t14_desplazamiento_participacion.csv", False, "si", "Nueva."),
    ]
    e26 = t15.loc["2026-01"]
    filas.append(("D78", "Variables nuevas en los CSV de 2026-01 frente a 2025-12 (todas fuera de educación y vivienda)", "conteo", np.nan, "—",
                  float(e26.variables_nuevas.count(";") + 1), "t15_documental.py", "t15_encabezados.csv", False, "si",
                  "Nuevas: " + e26.variables_nuevas + " (campos ya existentes en formulario 2023–2024: texto '¿Cuál?' en P1879/P3363, "
                  "RUT/Personería Jurídica en 46B/47E y NS/NI en 4c1). Quitada: " + str(e26.variables_quitadas)
                  + " (columna vacía en 2025-12; P7440S1/S2 siguen). Ver t15_fuentes_documentales.csv."))

    filas.sort(key=lambda f: int(f[0][1:]))
    df = pd.DataFrame(filas, columns=["id", "cifra", "unidad", "valor_previo", "fuente_previa", "valor_replicado", "script_replica",
                                      "tabla_replica", "en_brief_o_ficha", "aprobada_brief", "nota"])
    df["valor_previo"] = df.valor_previo.astype(float)
    df["valor_replicado"] = df.valor_replicado.astype(float)
    d = df.valor_replicado - df.valor_previo
    rel = d.abs() / df.valor_previo.abs().replace(0, np.nan)
    df["dif"] = d
    df["coincide"] = np.select(
        [df.valor_previo.isna(),
         (df.unidad == "abs_miles") & (df[["valor_previo", "valor_replicado"]].abs().max(axis=1) < 0.01),
         df.unidad.isin(["pp", "%"]) & (d.abs() < 0.05),
         (df.unidad == "coef") & ((rel < 0.005) | (d.abs() < 0.001)),
         (df.unidad == "conteo") & (d == 0),
         (df.unidad == "p") & ((df.valor_previo < 0.05) == (df.valor_replicado < 0.05))],
        ["sin_previo", "si", "si", "si", "si", "misma_conclusion"], "no")
    df["veredicto"] = np.select([df.coincide == "sin_previo", df.coincide.isin(["si", "misma_conclusion"])], ["nueva", "confirmada"], "difiere")
    cols = ["id", "cifra", "unidad", "valor_previo", "fuente_previa", "valor_replicado", "script_replica", "tabla_replica",
            "en_brief_o_ficha", "dif", "coincide", "veredicto", "aprobada_brief", "nota"]
    df = df[cols]
    df["script_replica"] = "src/discontinuidad_2026/" + df.script_replica
    p = RES / "cifras_dane.csv"
    df.to_csv(p, index=False)
    print(f"  → {p.relative_to(config.ROOT)}  ({len(df)} cifras)")
    print(df.groupby(["veredicto", "coincide"]).size().to_string())
    with pd.option_context("display.width", 250, "display.max_colwidth", 70):
        print(df[["id", "cifra", "valor_previo", "valor_replicado", "dif", "coincide"]].round(4).to_string(index=False))
    if (df.veredicto == "difiere").any():
        print("ATENCIÓN: hay cifras que difieren de la ficha previa (ver columna nota).")


if __name__ == "__main__":
    main()
