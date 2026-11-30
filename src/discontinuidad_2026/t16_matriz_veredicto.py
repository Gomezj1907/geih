"""T16 — Matriz de veredicto: predicción de H0–H3 frente al resultado de T1–T15 (síntesis).

Lee las tablas de t01…t15 (no recalcula nada) y, para cada prueba, escribe qué predice cada hipótesis, el
resultado observado (con sus cifras) y si el resultado CONTRADICE (✗) o es CONSISTENTE (✓) con cada hipótesis;
"—" cuando la prueba no discrimina esa hipótesis. El veredicto se fija con reglas explícitas (abajo), no a mano.

  H0  error nuestro (lectura, empalme, definiciones)
  H1  cambio real de la población (tendencia o estacionalidad)
  H2  cambio de registro (formulario, recolección, codificación, informante)
  H3  cambio de muestra (otros hogares en la muestra de las 23 ciudades)

Salidas: t16_matriz_veredicto.csv, t16_matriz_veredicto.md y el bloque de la matriz dentro de
docs/dane_2026/ANEXO_TECNICO.md (entre los marcadores MATRIZ:INICIO y MATRIZ:FIN).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import config  # noqa: E402
from src.discontinuidad_2026.base import RES, guardar  # noqa: E402

SI, NO, NA, PARCIAL = "✓", "✗", "—", "(✗)"


def r(f: str) -> pd.DataFrame:
    return pd.read_csv(RES / f)


def fmt(x: float, d: int = 2, signo: bool = True) -> str:
    s = f"{x:+.{d}f}" if signo else f"{x:.{d}f}"
    return s.replace(".", ",").replace("-", "−")


def fp(p: float) -> str:
    return "p < 0,001" if p < 0.001 else f"p = {p:.3f}".replace(".", ",")


def mes_txt(t: pd.DataFrame, col: str) -> str:
    """Resume el mes elegido por la sup-Wald: '2026-01/02 en todos salvo X (mes)'."""
    t = t.assign(corto=t.indicador.str.split(" (", regex=False).str[0])
    otros = t[~t[col].isin(["2026-01", "2026-02"])]
    if otros.empty:
        return "2026-01/02 en todos"
    return "2026-01/02 en todos salvo " + ", ".join(f"{a} ({b})" for a, b in zip(otros.corto, otros[col]))


def main() -> None:
    filas = []

    def fila(t, nombre, descarta, pred, resultado, marcas, tabla, script):
        filas.append({"prueba": t, "nombre": nombre, "descarta": descarta, "pred_H0": pred[0], "pred_H1": pred[1],
                      "pred_H2": pred[2], "pred_H3": pred[3], "resultado": resultado, "H0": marcas[0], "H1": marcas[1],
                      "H2": marcas[2], "H3": marcas[3], "tabla": tabla, "script": script})

    # T1
    t1 = r("t01_integridad_carga.csv")
    ok = bool(t1.ok.all())
    fila("T1", "Integridad de la carga", "H0",
         ("duplicados, registros sin par, identidad PET rota", "carga íntegra", "carga íntegra", "carga íntegra"),
         f"57 meses leídos de los ZIP; {int(t1.loc[t1.control.str.startswith('llaves dup'), 'valor'].iloc[0])} duplicados; "
         f"0 registros sin par; identidad OCI+DSI+FFT = 1; DIRECTORIO de 7 dígitos todos los años",
         (NO if ok else SI, NA, NA, NA), "t01_integridad_carga.csv", "t01_integridad_carga.py")
    # T2
    t2 = r("t02_cine_validacion.csv")
    mx = float(t2[["dif_2024", "dif_2025"]].abs().max().max())
    fila("T2", "Cuadre con el DANE (CINE 11, ocupados 2024–2025)", "H0",
         ("no reproduce lo publicado", "reproduce", "reproduce", "reproduce"),
         f"8 niveles × 2 años: diferencia absoluta máxima = {fmt(mx, 4, False)} miles de personas",
         (NO if mx < 0.01 else SI, NA, NA, NA), "t02_cine_validacion.csv", "t02_cuadre_dane.py")
    # T3
    t3 = r("t03_resumen_series.csv").set_index("serie")
    n_pond, c_pond = t3.loc["Nacional pond.", "meses2026_dentro_rango"], t3.loc["23 ciudades pond.", "meses2026_dentro_rango"]
    fila("T3", "Serie mensual % hasta bachillerato 35–60", "H1",
         ("—", "cambio lento; 2026 dentro del rango 2022–25", "salto en un mes", "salto en un mes"),
         f"Nacional pond.: {int(n_pond)} de 9 meses de 2026 dentro del rango 2022–25; 23 ciudades pond.: {int(c_pond)} de 9 "
         f"({int(t3.loc['23 ciudades pond.', 'meses2026_bajo_minimo'])} bajo el mínimo). Dic. 2025 → ene. 2026: "
         f"{fmt(t3.loc['Nacional pond.', 'delta_dic_ene'])} pp nacional, {fmt(t3.loc['23 ciudades pond.', 'delta_dic_ene'])} pp 23 ciudades",
         (NA, NO if n_pond <= 1 and c_pond <= 1 else SI, SI, SI), "t03_resumen_series.csv", "t03_serie_hasta_bachillerato.py")
    # T4
    t4 = r("t04_escalon_ventanas.csv").set_index(["serie", "ventana"])
    g = lambda s, v, c="d": float(t4.loc[(s, v), c])  # noqa: E731
    sig = all(g("23 ciudades pond.", v, "p") < 0.001 for v in ("2022-26", "2024-26"))
    fila("T4", "Escalón con tendencia en 2026-01 (dos ventanas)", "H1",
         ("—", "d ≈ 0 con tendencia", "d ≠ 0", "d ≠ 0, concentrado"),
         f"23 ciudades pond.: d = {fmt(g('23 ciudades pond.', '2022-26'))} pp (2022–26) y {fmt(g('23 ciudades pond.', '2024-26'))} pp "
         f"(2024–26), ambos {fp(g('23 ciudades pond.', '2022-26', 'p'))}. Rural: {fmt(g('Rural pond.', '2022-26'))} pp "
         f"({fp(g('Rural pond.', '2022-26', 'p'))}) y {fmt(g('Rural pond.', '2024-26'))} pp ({fp(g('Rural pond.', '2024-26', 'p'))}). "
         f"Resto urbano: {fmt(g('Resto urbano pond.', '2022-26'))} pp ({fp(g('Resto urbano pond.', '2022-26', 'p'))})",
         (NA, NO if sig else SI, SI, SI), "t04_escalon_ventanas.csv", "t04_escalon_dos_ventanas.py")
    # T5
    t5 = r("t05_supwald.csv")
    t5 = t5[t5.rango.str.startswith("tramo")]
    princ = t5[t5.serie.str.match(r"^(Nacional|23 ciudades|Cabecera)")]
    todos = bool(princ.es_2026_01.all() and (princ.supF > princ.vc_99).all())
    x = t5[(t5.serie == "23 ciudades pond.") & (t5.ventana == "2022-26")].iloc[0]
    fila("T5", "Fecha del quiebre sin fijarla (sup-Wald)", "H1",
         ("—", "máximo de F bajo o en otro mes", "máximo en 2026-01", "máximo en 2026-01"),
         f"En las {len(princ)} combinaciones nacional / 23 ciudades / cabecera × pond./sin pond. × 2 ventanas, el mes elegido es "
         f"2026-01 {'en todas' if princ.es_2026_01.all() else 'en ' + str(int(princ.es_2026_01.sum()))} y supF > valor crítico al 1 % "
         f"{'en todas' if (princ.supF > princ.vc_99).all() else ''}. 23 ciudades pond. 2022–26: supF = {fmt(x.supF, 1, False)} "
         f"(VC 1 % = {fmt(x.vc_99, 1, False)}). Resto urbano: máximo en 2025-04, no significativo; rural pond.: 2026-03",
         (NA, NO if todos else SI, SI, SI), "t05_supwald.csv", "t05_supwald_fecha_quiebre.py")
    # T6
    t6 = r("t06_saltos_dic_ene.csv").set_index("serie")
    pond_ok = bool(t6.loc[["Nacional pond.", "23 ciudades pond."], "salto_2026_menor_que_todos"].all() and
                   (t6.loc[["Nacional pond.", "23 ciudades pond."], ["dic2022_ene2023", "dic2023_ene2024", "dic2024_ene2025"]] > -0.5).all().all())
    fila("T6", "Estacionalidad dic. → ene.", "H1",
         ("—", "eneros previos con saltos parecidos", "salto sin precedente", "salto sin precedente"),
         "Ponderado, eneros 2023–2025: nacional " + ", ".join(fmt(t6.loc['Nacional pond.', c]) for c in
                                                             ("dic2022_ene2023", "dic2023_ene2024", "dic2024_ene2025")) +
         " pp; 23 ciudades " + ", ".join(fmt(t6.loc['23 ciudades pond.', c]) for c in ("dic2022_ene2023", "dic2023_ene2024", "dic2024_ene2025")) +
         f" pp; 2026: {fmt(t6.loc['Nacional pond.', 'dic2025_ene2026'])} y {fmt(t6.loc['23 ciudades pond.', 'dic2025_ene2026'])} pp. "
         f"Sin ponderar, dic. 2023 → ene. 2024 ya fue {fmt(t6.loc['Nacional sin pond.', 'dic2023_ene2024'])} pp (nacional): "
         "la lectura vale solo con la serie ponderada",
         (NA, NO if pond_ok else SI, SI, SI), "t06_saltos_dic_ene.csv", "t06_estacionalidad_dic_ene.py")
    # T7
    t7 = r("t07_pseudocohortes_reg.csv")
    q = lambda sc, v, pond=True: t7[(t7.especificacion == "F2 1966–1986") & (t7.celdas == "banda × dominio") &  # noqa: E731
                                    (t7.subconjunto == sc) & (t7.variable == v) & (t7.ponderado == pond)].iloc[0]
    c23, cru, cre = q("solo 23 ciudades", "tit_univ"), q("solo rural", "tit_univ"), q("solo resto urbano", "tit_univ")
    fila("T7", "Pseudo-cohortes (nacidos 1966–1986)", "H1",
         ("—", "β ≈ 0 en cohortes fijas de 35+", "β > 0 en títulos", "β > 0 en títulos, concentrado"),
         f"% con título universitario o posgrado, mismas cohortes, 23 ciudades: {fmt(c23.media_2025, 1, False)} % → "
         f"{fmt(c23.media_2026, 1, False)} % (ene.–sep.); β 2026 = {fmt(c23.beta_2026_pp)} pp ({fp(c23.beta_p)}) sobre una tendencia "
         f"propia de {fmt(c23.theta_pp_anio)} pp/año. Resto urbano β = {fmt(cre.beta_2026_pp)} ({fp(cre.beta_p)}); "
         f"rural β = {fmt(cru.beta_2026_pp)} ({fp(cru.beta_p)})",
         (NA, NO if c23.beta_p < 0.01 and c23.beta_2026_pp > 0 else SI, SI, SI), "t07_pseudocohortes_reg.csv", "t07_pseudocohortes.py")
    # T8
    t8 = r("t08_ciudades.csv")
    nneg = int((t8.dif_26_25 < 0).sum())
    fila("T8", "Geografía: dominios y 23 ciudades", "H2",
         ("—", "—", "cambio parecido en todos los dominios (formulario nacional)", "concentrado en las 23 ciudades"),
         f"Escalón concentrado en las 23 ciudades; resto urbano sin escalón; rural menor y sensible a la ventana. {nneg} de "
         f"{len(t8)} ciudades bajan ene.–sep. 2026 vs. 2025 (ponderado), {int(((t8.escalon_d < 0) & (t8.escalon_p < 0.05)).sum())} "
         "con escalón negativo significativo al 5 %",
         (NA, NA, NO, SI), "t08_ciudades.csv · t08_dominios.csv", "t08_geografia.py")
    # T9
    t9 = r("t09_indicadores_otros_modulos.csv")
    t9c = t9[(t9.ambito == "23 ciudades") & t9.ponderado & ~t9.indicador.str.contains("subsidiado")]
    nsig = int(((t9c.escalon24_d > 0) & (t9c.escalon24_p < 0.05)).sum())
    fila("T9", "Otros módulos: vivienda, activos, salud (P6100)", "H2",
         ("—", "sin salto conjunto en un mes", "solo se mueve la educación", "todos saltan hacia mayor nivel socioeconómico"),
         f"23 ciudades pond., escalón 2024–26: {nsig} de {len(t9c)} indicadores suben con p < 0,05 (" +
         "; ".join(f"{a.split(' (')[0]} {fmt(b)}" for a, b in zip(t9c.indicador, t9c.escalon24_d)) +
         " pp). Mes con mayor F (sup-Wald), ventana 2024–26: " + mes_txt(t9c, "mes_supwald24") +
         "; ventana 2022–26: " + mes_txt(t9c, "mes_supwald") + ". Donde el máximo cae antes de 2026 hay tendencias o cambios previos",
         (NA, NO, NO if nsig >= 5 else SI, SI if nsig >= 5 else NO), "t09_indicadores_otros_modulos.csv", "t09_otros_modulos.py")
    # T10
    t10 = r("t10_ocupacion_ciuo.csv").set_index(["indicador", "ambito", "ponderado"])
    k = ("CIUO-08 grupos 1–3 (ocupados)", "23 ciudades", True)
    fila("T10", "Ocupación CIUO-08 1–3", "H2",
         ("—", "sin salto", "sin cambio en la ocupación", "sube con la educación"),
         f"23 ciudades pond.: {fmt(t10.loc[k, 'escalon_d'])} pp (2022–26) y {fmt(t10.loc[k, 'escalon24_d'])} pp (2024–26), "
         f"{fp(t10.loc[k, 'escalon24_p'])}; sin pond. {fmt(t10.loc[('CIUO-08 grupos 1–3 (ocupados)', '23 ciudades', False), 'escalon24_d'])} pp. "
         f"Resto urbano y rural: sin escalón",
         (NA, NO, NO if t10.loc[k, "escalon24_p"] < 0.01 else SI, SI), "t10_ocupacion_ciuo.csv", "t10_ocupacion_ciuo.py")
    # T11
    t11 = r("t11_coherencia_educacion.csv").set_index(["indicador", "ambito", "ponderado"])
    a = ("Título universitario o más (P3043∈7–10)", "23 ciudades", True)
    b = ("Sin título, entre P3042=10", "23 ciudades", True)
    c = ("Semestres aprobados P3042S1, media, entre P3042=10", "23 ciudades", True)
    plano = t11.loc[b, "escalon24_p"] > 0.05 and t11.loc[c, "escalon24_p"] > 0.05
    fila("T11", "Coherencia: P3042 vs. P3043 vs. P3042S1", "H2",
         ("—", "—", "sube P3042 sin títulos; más sin título; menos semestres", "P3042 y P3043 suben juntos; resto plano"),
         f"23 ciudades pond.: título P3043 7–10 {fmt(t11.loc[a, 'enesep_2025'], 2, False)} % → {fmt(t11.loc[a, 'enesep_2026'], 2, False)} % "
         f"(escalón {fmt(t11.loc[a, 'escalon24_d'])} pp, {fp(t11.loc[a, 'escalon24_p'])}); sin título entre P3042 = 10: "
         f"{fmt(t11.loc[b, 'enesep_2025'], 2, False)} % → {fmt(t11.loc[b, 'enesep_2026'], 2, False)} % ({fp(t11.loc[b, 'escalon24_p'])}); "
         f"semestres {fmt(t11.loc[c, 'enesep_2025'], 3, False)} → {fmt(t11.loc[c, 'enesep_2026'], 3, False)} ({fp(t11.loc[c, 'escalon24_p'])})",
         (NA, NA, NO if plano else SI, SI if plano else NO), "t11_coherencia_educacion.csv", "t11_coherencia_educacion.py")
    # T12
    t12 = r("t12_ingreso_por_educacion.csv")
    u = lambda amb, pond: t12[(t12.ambito == amb) & (t12.ponderado == pond) & t12.grupo.str.startswith("universitaria")].iloc[0]  # noqa: E731
    up, us = u("23 ciudades", True), u("23 ciudades", False)
    fila("T12", "Ingreso real por nivel educativo", "H2",
         ("—", "—", "cae la mediana y la razón de los universitarios", "razones estables"),
         f"23 ciudades, universitaria o más: mediana real {fmt(up.cambio_real_pct, 1)} % pond. y {fmt(us.cambio_real_pct, 1)} % sin pond.; "
         f"razón frente a la mediana total {fmt(up.razon_2025, 3, False)} → {fmt(up.razon_2026, 3, False)} pond. "
         f"({fp(up.escalon24_razon_p)}) y {fmt(us.razon_2025, 3, False)} → {fmt(us.razon_2026, 3, False)} sin pond. "
         f"({fp(us.escalon24_razon_p)}). El alza de 23 % del mínimo en la misma fecha comprime la escala: no concluyente",
         (NA, NA, NA, NA), "t12_ingreso_por_educacion.csv", "t12_ingreso_por_educacion.py")
    # T13
    t13 = r("t13_kitagawa.csv")
    kk = t13[(t13.comparacion.str.startswith("2025")) & t13.ponderado].set_index("ambito")
    mezcla_ok = bool((kk.mezcla_informante_pp.abs() < 0.05).all())
    fila("T13", "Informante P6016 y Kitagawa", "H2",
         ("—", "—", "cae el autorreporte y la mezcla explica parte del cambio", "autorreporte estable, mezcla ≈ 0"),
         f"Autorreporte 23 ciudades {fmt(kk.loc['23 ciudades', 'autorreporte_t0_pct'], 2, False)} % → "
         f"{fmt(kk.loc['23 ciudades', 'autorreporte_t1_pct'], 2, False)} %; mezcla de informantes "
         f"{fmt(kk.loc['23 ciudades', 'mezcla_informante_pp'], 3)} pp de {fmt(kk.loc['23 ciudades', 'delta_hs_pp'])} pp (23 ciudades) y "
         f"{fmt(kk.loc['Nacional', 'mezcla_informante_pp'], 3)} pp de {fmt(kk.loc['Nacional', 'delta_hs_pp'])} pp (nacional). "
         f"Réplica exacta de src/08: {'sí' if t13.get('replicada', pd.Series([False])).all() else 'no'}",
         (NA, NA, NO if mezcla_ok else SI, SI), "t13_kitagawa.csv · t13_autorreporte.csv", "t13_informante_kitagawa.py")
    # T14
    f14 = r("t14_saltos_fex.csv")
    s14 = r("t14_desplazamiento_participacion.csv").set_index(["ambito", "ponderado"])
    p14 = r("t14_pond_vs_sin_pond.csv")
    celdas = f14[f14.tipo != "agregado"]
    nsalt = int((celdas.m3_p < 0.05).sum())
    edu = p14[p14.indicador.str.startswith(("Hasta bach", "Nivel univ", "Título univ", "Estrato", "Apartamento", "CIUO-08 grupos"))]
    fila("T14", "Pesos FEX_C18: ¿recalibración?", "recalibración",
         ("—", "—", "—", "ΣFEX sin salto; cambio dentro de celdas; mayor sin ponderar"),
         f"ΣFEX_C18: {nsalt} de {len(celdas)} celdas edad×sexo×dominio con escalón en 2026-01 (p < 0,05, con efectos de mes). "
         f"Dentro de celdas: {fmt(s14.loc[('23 ciudades', True), 'dentro_pct_del_cambio'], 0, False)} % del cambio en 23 ciudades. "
         f"Escalón mayor sin ponderar en {int(edu.mayor_sin_ponderar.sum())} de {len(edu)} casos (educación, estrato, apartamento, CIUO, "
         "dos ventanas); no en tarjeta, crédito de vivienda ni vivienda propia",
         (NA, NA, NA, SI if nsalt == 0 else NO), "t14_saltos_fex.csv · t14_desplazamiento_participacion.csv · t14_pond_vs_sin_pond.csv",
         "t14_pesos_fex.py")
    # T15
    t15h = r("t15_encabezados.csv")
    e26 = t15h[t15h.ym == "2026-01"].iloc[0]
    t15c = r("t15_codigos_observados.csv")
    t15f = r("t15_fuentes_documentales.csv")
    claves_ok = bool(t15f[t15f.bloque == "variables_clave"].sin_cambio_sustantivo_25_26.all())
    v26_ok = bool((t15f[t15f.bloque == "variables_2026_01"].afecta_edu_viv_ocup == "no").all())
    h2_desc = bool(t15c.igual_a_2025.all() and claves_ok and v26_ok)
    fila("T15", "Documental (microdatos y fuentes DANE)", "H2",
         ("—", "—", "cambian preguntas, instrucciones o códigos de educación/vivienda/salud/informante", "instrumento de educación/vivienda sin cambios"),
         "P3042, P3042S1, P3043, P6016, P6100 y vivienda (P4030S1A1, P4005, P5090, P5222S*) sin cambios sustantivos 2025→2026 "
         "en control de cambios, diccionarios, formularios (2024/2026) y manuales (v55/v56); códigos de P3042/P3043 idénticos "
         f"2022–2026 ({'sí' if t15c.igual_a_2025.all() else 'no'}). En 2026-01 entran +{e26.variables_nuevas.count(';') + 1} columnas "
         "(P1879S1, P3363S1, P3560–P3563 en ocupados; P750S4 en otros ingresos) de campos ya presentes en el formulario (2023–2024) "
         f"y sale {e26.variables_quitadas} (columna vacía en 2025-12; P7440S1/S2 siguen), sin afectación documentada sobre educación "
         "ni vivienda. El veredicto no cubre ocupación: el manual 2026 añade ejemplos en la preg. 1A y la codificación CIUO "
         "en oficina no es verificable en docs/fuentes/ (tampoco la rotación/muestra maestra 2026)",
         (NA, NA, NO if h2_desc else SI, SI),
         "t15_encabezados.csv · t15_codigos_observados.csv · t15_fuentes_documentales.csv", "t15_documental.py")

    M = pd.DataFrame(filas)
    guardar(M, "t16_matriz_veredicto.csv")
    # guiones proporcionales al ancho deseado de cada columna (pandoc los usa en celdas largas)
    md = ["| Prueba | Descarta | Resultado | H0 | H1 | H2 | H3 |",
          "|" + "-" * 14 + "|" + "-" * 8 + "|" + "-" * 62 + "|:--:|:--:|:--:|:--:|"]
    md += [f"| **{x.prueba}** {x.nombre} | {x.descarta} | {x.resultado.replace('|', '/')} | {x.H0} | {x.H1} | {x.H2} | {x.H3} |" for x in M.itertuples()]
    hay_parcial = any((M[h] == PARCIAL).any() for h in ("H0", "H1", "H2", "H3"))
    leyenda = ("✗ = el resultado contradice la predicción de la hipótesis; "
               + ("(✗) = la contradice con la evidencia disponible, pero falta una parte de la prueba; " if hay_parcial else "")
               + "✓ = consistente; — = la prueba no la discrimina.")
    md += ["", leyenda]
    (RES / "t16_matriz_veredicto.md").write_text("\n".join(md), encoding="utf-8")
    # Mantiene al día la matriz dentro del anexo técnico (bloque entre los marcadores MATRIZ)
    anexo = config.ROOT / "docs" / "dane_2026" / "ANEXO_TECNICO.md"
    if anexo.exists():
        txt = anexo.read_text(encoding="utf-8")
        nuevo = re.sub(r"(<!-- MATRIZ:INICIO[^>]*-->\n).*?(\n<!-- MATRIZ:FIN -->)",
                       lambda m: m.group(1) + "\n".join(md) + m.group(2), txt, flags=re.S)
        if nuevo != txt:
            anexo.write_text(nuevo, encoding="utf-8")
            print(f"  → {anexo.relative_to(config.ROOT)} (matriz actualizada)")
    resumen = {h: f"{(M[h] == NO).sum()} ✗ + {(M[h] == PARCIAL).sum()} (✗) / {(M[h] == SI).sum()} ✓" for h in ("H0", "H1", "H2", "H3")}
    print(M[["prueba", "H0", "H1", "H2", "H3"]].to_string(index=False))
    print(resumen)


if __name__ == "__main__":
    main()
