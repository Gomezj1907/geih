---
title: "Anexo técnico: discontinuidad de la GEIH en enero de 2026"
subtitle: "Pruebas T1–T16: hipótesis, predicciones, resultados, tablas y código"
lang: es
---

## 0. Cómo leer este anexo

**Hipótesis que se contrastan.** La lógica no es probar que la muestra cambió, sino ver si fallan las explicaciones alternativas.

| | Hipótesis | Qué significaría |
|---|---|---|
| **H0** | Error nuestro | Lectura de archivos, empalme de módulos o definiciones |
| **H1** | Cambio real de la población | Tendencia, reemplazo de cohortes o estacionalidad |
| **H2** | Cambio de registro | Formulario, recolección, codificación o informante |
| **H3** | Cambio de muestra | Los hogares encuestados en las 23 ciudades son otros desde 2026-01 |

T14 contrasta además una variante: **solo pesos**, es decir, una recalibración de los factores de expansión sin cambio en los hogares encuestados.

**Datos.**
- Microdatos mensuales de la GEIH publicados por el DANE en ANDA (archivos ZIP con CSV), 2022-01 a 2026-09: 57 meses.
- Se leen directamente con `src/comun/cargar_microdatos.py`, que une 5 módulos: características generales, fuerza de trabajo, ocupados, no ocupados y datos del hogar y la vivienda.
- No se usan archivos intermedios de otros procesos.

**Convenciones** (parámetros en `config.py`, bloque `# --- F2`).
- **Población:** personas de 35–60 años (`P6040`), salvo que se indique otra cosa.
- **Dominios:**
  - 23 ciudades = `CLASE == 1` y `AREA` ∈ las 23 áreas (`config.CIUDADES23`);
  - rural = `CLASE == 2`;
  - resto urbano = lo demás.
  - "Cabecera" (`CLASE == 1`) se reporta aparte.
- **Ponderación:** con `FEX_C18` y sin ponderar, siempre las dos.
- **Escalón:** `y_t = a + b·t + d·I(t ≥ 2026-01) + e_t` por MCO sobre la serie mensual, con dos ventanas: 2022-01…2026-09 y 2024-01…2026-09.
  - Se reportan el p clásico y el de Newey-West con 3 rezagos.
  - El tamaño de `d` depende de la ventana, porque la pendiente `b` se estima con meses distintos.
- **Comparaciones anuales:** enero–septiembre de cada año, con los 9 meses agrupados, no como promedio de porcentajes mensuales.

**Cómo reproducir.**
- Con los ZIP en `$GEIH_DATA/raw/GEIH/AAAA/GEIH_AAAA-MM.zip`, correr:
  - `python src/comun/cargar_microdatos.py` (crea la caché parquet);
  - luego los `src/discontinuidad_2026/tNN_*.py` en orden, y `cifras_dane.py`.
- Cada script escribe sus tablas en `resultados/discontinuidad_2026/` y sus figuras en `resultados/discontinuidad_2026/figuras/`.
- Las cifras de la nota están en `resultados/discontinuidad_2026/cifras_dane.csv`, con su valor previo, script y tabla.

**Cautelas generales.**
1. Los errores estándar **no incorporan el diseño muestral**, porque la GEIH pública no trae las UPM ni los estratos de diseño. Los p-valores son aproximados y probablemente optimistas; por eso se privilegian el signo, el tamaño, la coincidencia entre pruebas y el mes del quiebre.
2. No hay corrección por pruebas múltiples.
3. El año de nacimiento se aproxima como `ANIO − P6040`, con un error de ±1 año.
4. El valor crítico del sup-Wald se simula con ruido iid; si los residuos están autocorrelacionados, es orientativo.

## 1. Matriz de veredicto (T16)

<!-- MATRIZ:INICIO (se regenera desde resultados/discontinuidad_2026/t16_matriz_veredicto.md al empaquetar) -->
| Prueba | Descarta | Resultado | H0 | H1 | H2 | H3 |
|--------------|--------|--------------------------------------------------------------|:--:|:--:|:--:|:--:|
| **T1** Integridad de la carga | H0 | 57 meses leídos de los ZIP; 0 duplicados; 0 registros sin par; identidad OCI+DSI+FFT = 1; DIRECTORIO de 7 dígitos todos los años | ✗ | — | — | — |
| **T2** Cuadre con el DANE (CINE 11, ocupados 2024–2025) | H0 | 8 niveles × 2 años: diferencia absoluta máxima = 0,0004 miles de personas | ✗ | — | — | — |
| **T3** Serie mensual % hasta bachillerato 35–60 | H1 | Nacional pond.: 0 de 9 meses de 2026 dentro del rango 2022–25; 23 ciudades pond.: 1 de 9 (8 bajo el mínimo). Dic. 2025 → ene. 2026: −2,82 pp nacional, −3,05 pp 23 ciudades | — | ✗ | ✓ | ✓ |
| **T4** Escalón con tendencia en 2026-01 (dos ventanas) | H1 | 23 ciudades pond.: d = −2,85 pp (2022–26) y −3,91 pp (2024–26), ambos p < 0,001. Rural: −1,28 pp (p = 0,001) y −1,13 pp (p = 0,052). Resto urbano: −0,54 pp (p = 0,559) | — | ✗ | ✓ | ✓ |
| **T5** Fecha del quiebre sin fijarla (sup-Wald) | H1 | En las 12 combinaciones nacional / 23 ciudades / cabecera × pond./sin pond. × 2 ventanas, el mes elegido es 2026-01 en todas y supF > valor crítico al 1 % en todas. 23 ciudades pond. 2022–26: supF = 27,6 (VC 1 % = 14,7). Resto urbano: máximo en 2025-04, no significativo; rural pond.: 2026-03 | — | ✗ | ✓ | ✓ |
| **T6** Estacionalidad dic. → ene. | H1 | Ponderado, eneros 2023–2025: nacional +0,44, +0,55, −0,20 pp; 23 ciudades +0,94, +1,17, +0,44 pp; 2026: −2,82 y −3,05 pp. Sin ponderar, dic. 2023 → ene. 2024 ya fue −1,57 pp (nacional): la lectura vale solo con la serie ponderada | — | ✗ | ✓ | ✓ |
| **T7** Pseudo-cohortes (nacidos 1966–1986) | H1 | % con título universitario o posgrado, mismas cohortes, 23 ciudades: 23,0 % → 25,3 % (ene.–sep.); β 2026 = +2,36 pp (p < 0,001) sobre una tendencia propia de −0,38 pp/año. Resto urbano β = +0,00 (p = 0,999); rural β = +0,80 (p < 0,001) | — | ✗ | ✓ | ✓ |
| **T8** Geografía: dominios y 23 ciudades | H2 | Escalón concentrado en las 23 ciudades; resto urbano sin escalón; rural menor y sensible a la ventana. 19 de 23 ciudades bajan ene.–sep. 2026 vs. 2025 (ponderado), 12 con escalón negativo significativo al 5 % | — | — | ✗ | ✓ |
| **T9** Otros módulos: vivienda, activos, salud (P6100) | H2 | 23 ciudades pond., escalón 2024–26: 6 de 6 indicadores suben con p < 0,05 (Estrato 4–6 +3,30; Apartamento +2,53; Vivienda propia +2,26; Crédito de vivienda +2,20; Tarjeta de crédito +2,07; Salud: régimen contributivo o especial +1,35 pp). Mes con mayor F (sup-Wald), ventana 2024–26: 2026-01/02 en todos salvo Apartamento (2024-12); ventana 2022–26: 2026-01/02 en todos salvo Apartamento (2022-09), Crédito de vivienda (2024-04), Tarjeta de crédito (2024-02). Donde el máximo cae antes de 2026 hay tendencias o cambios previos | — | ✗ | ✗ | ✓ |
| **T10** Ocupación CIUO-08 1–3 | H2 | 23 ciudades pond.: +3,19 pp (2022–26) y +3,33 pp (2024–26), p < 0,001; sin pond. +4,22 pp. Resto urbano y rural: sin escalón | — | ✗ | ✗ | ✓ |
| **T11** Coherencia: P3042 vs. P3043 vs. P3042S1 | H2 | 23 ciudades pond.: título P3043 7–10 23,77 % → 26,82 % (escalón +3,52 pp, p < 0,001); sin título entre P3042 = 10: 11,98 % → 11,86 % (p = 0,711); semestres 9,455 → 9,460 (p = 0,634) | — | — | ✗ | ✓ |
| **T12** Ingreso real por nivel educativo | H2 | 23 ciudades, universitaria o más: mediana real −0,6 % pond. y +13,7 % sin pond.; razón frente a la mediana total 2,426 → 2,041 pond. (p < 0,001) y 2,119 → 2,031 sin pond. (p = 0,102). El alza de 23 % del mínimo en la misma fecha comprime la escala: no concluyente | — | — | — | — |
| **T13** Informante P6016 y Kitagawa | H2 | Autorreporte 23 ciudades 98,33 % → 98,36 %; mezcla de informantes −0,004 pp de −3,52 pp (23 ciudades) y +0,028 pp de −2,42 pp (nacional). Réplica exacta de src/08: sí | — | — | ✗ | ✓ |
| **T14** Pesos FEX_C18: ¿recalibración? | recalibración | ΣFEX_C18: 0 de 24 celdas edad×sexo×dominio con escalón en 2026-01 (p < 0,05, con efectos de mes). Dentro de celdas: 96 % del cambio en 23 ciudades. Escalón mayor sin ponderar en 13 de 14 casos (educación, estrato, apartamento, CIUO, dos ventanas); no en tarjeta, crédito de vivienda ni vivienda propia | — | — | — | ✓ |
| **T15** Documental (archivos públicos) | H2 | P3042, P3042S1, P3043, P6016, P6100 y las de vivienda siguen en los mismos módulos; códigos de P3042/P3043 idénticos 2022–2026 (sí). En 2026-01 sí cambian otros módulos: +7 variables (ocupados:P1879S1; ocupados:P3363S1; ocupados:P3560; ocupados:P3561; ocupados:P3562; ocupados:P3563; otros ingresos e impuestos:P750S4); −no ocupados:P7440. Los .DTA no traen diccionario. Pendiente: formulario y manual 2025 vs. 2026 con páginas | — | — | (✗) | ✓ |

✗ = el resultado contradice la predicción de la hipótesis; (✗) = la contradice con la evidencia disponible, pero falta una parte de la prueba; ✓ = consistente; — = la prueba no la discrimina.
<!-- MATRIZ:FIN -->

**Resumen.**

| Hipótesis | Resultado |
|---|---|
| H0 | La contradicen las dos pruebas que la discriminan (T1, T2) |
| H1 | La contradicen las 7 pruebas que la discriminan (T3–T7, T9, T10) |
| H2 | La contradicen 5 pruebas (T8–T11, T13) y, en parte, T15. Es consistente con T3–T7, que no distinguen registro de muestra |
| H3 | Ninguna prueba la contradice |
| "Solo pesos" | La contradice T14 |
| T12 | No concluyente: el alza de 23 % del salario mínimo en la misma fecha confunde el ingreso por nivel |

**Cómo se marca la matriz.**
- ✗ = el resultado contradice la predicción de la hipótesis.
- (✗) = la contradice con la evidencia disponible, pero falta una parte de la prueba.
- ✓ = consistente.
- — = la prueba no discrimina esa hipótesis.

Las marcas las asigna `t16_matriz_veredicto.py` con reglas explícitas, sobre las tablas de cada prueba.

## 2. Fichas por prueba

### T1 — Integridad de la carga

| | |
|---|---|
| Descarta | H0 |
| Script | `src/discontinuidad_2026/t01_integridad_carga.py`, que resume el diagnóstico de `src/comun/cargar_microdatos.py` |
| Tabla | `t01_integridad_carga.csv` (el diagnóstico mes a mes está en `a00_diagnostico_carga.csv`) |

**Predicción.**
- H0: duplicados, registros sin par, identidad PET rota o llaves con otro formato en 2026.
- H1–H3: carga íntegra.

**Resultado.**
- Se leyeron 57 de 57 meses desde los ZIP; 11 meses traen un ZIP anidado.
- 0 llaves duplicadas en los 5 módulos; 0 registros sin par; 0 personas sin hogar.
- `OCI + DSI + FFT = 1` en toda la PET de todos los meses; 0 `FEX_C18` faltantes.
- `DIRECTORIO` tiene 7 dígitos en todos los años; en 2026 va de 8.473.909 a 8.744.302. `HOGAR` tiene 1 dígito.
- **Veredicto:** H0 descartada en la carga.

### T2 — Cuadre con lo publicado por el DANE

| | |
|---|---|
| Descarta | H0 |
| Script | `t02_cuadre_dane.py` |
| Tablas | `t02_cine_validacion.csv`, `t02_cine_35_60.csv` |

**Qué se hace.** Se aplica a los ocupados la sintaxis CINE 11 (Código SAS de `anex-GEIHFLE-2025.xlsx`, hoja "Nivel CINE 11", que combina `P3042`, `P3042S1` y `P3043`) y se compara con el anexo 2024 y 2025. El cuadre de ocupados, TD e informalidad está en `src/brief/validacion_dane.py`, del pipeline del brief.

**Predicción.**
- H0: no reproduce lo publicado.
- H1–H3: reproduce.

**Resultado.**
- 8 niveles × 2 años; diferencia máxima de 0,0004 miles de personas <!-- D02 -->.
- Distribución CINE de 35–60, enero–septiembre 2025 → 2026: posgrado +1,01 pp <!-- D65 -->, universitaria +0,74 pp <!-- D66 -->, básica primaria −1,19 pp.
- **Veredicto:** H0 descartada en las definiciones educativas.

### T3 — Serie mensual del % con hasta bachillerato (35–60)

| | |
|---|---|
| Descarta | H1 |
| Script | `t03_serie_hasta_bachillerato.py` |
| Tablas | `t03_serie_hasta_bachillerato_35_60.csv`, `t03_resumen_series.csv`, `t03_codigos_p3042.csv` |
| Figura | `t03_serie_hasta_bachillerato.png` |

**Indicador.** `P3042 ∈ 1–6` entre las personas con `P3042` informado (incluye el código 99 en el denominador).

**Predicción.**
- H1: cambio lento (reemplazo de cohortes), sin saltos de un mes a otro, con 2026 dentro del rango 2022–2025.
- H2/H3: salto persistente en un mes.

**Resultado.**
- Nacional ponderado: 70,69 % → 67,88 % de diciembre de 2025 a enero de 2026 <!-- D03 --> <!-- D04 -->.
- Ninguno de los 9 meses de 2026 cae dentro del rango 2022–25 <!-- D11 -->.
- 23 ciudades ponderado: 8 de 9 meses quedan bajo el mínimo previo <!-- D12 -->.
- Por código de P3042 (enero–septiembre, nacional), los que pierden peso:
  - básica primaria (3), −1,60 pp;
  - secundaria (4), −0,43 pp;
  - ninguno (1), −0,30 pp.
- Los que ganan:
  - universitaria (10), +0,83 pp;
  - especialización (11), +0,58 pp;
  - maestría (12), +0,47 pp;
  - tecnológica (9), +0,40 pp.
- **Veredicto:** contradice H1.

### T4 — Escalón con tendencia, dos ventanas

| | |
|---|---|
| Descarta | H1 |
| Script | `t04_escalon_dos_ventanas.py` |
| Tablas | `t04_escalon_ventanas.csv`; `a07_resumen_series_educacion.csv` es una copia de compatibilidad para `src/brief/cifras.py` |

**Predicción.**
- H1: `d ≈ 0` una vez que se controla la tendencia.
- H2/H3: `d ≠ 0`.

**Resultado** (ponderado).

| Dominio | 2022–26 | 2024–26 |
|---|---|---|
| 23 ciudades | −2,85 pp <!-- D14 --> | −3,91 pp <!-- D13 --> |
| 23 ciudades, sin ponderar | −3,39 pp <!-- D16 --> | −4,58 pp <!-- D15 --> |
| Rural | −1,28 pp, p = 0,001 <!-- D19 --> <!-- D20 --> | −1,13 pp, p = 0,052 <!-- D17 --> <!-- D18 --> |
| Resto urbano | −0,54 pp <!-- D23 --> | −0,27 pp, p = 0,815 <!-- D21 --> <!-- D22 --> |

- Los p de Newey-West dan la misma lectura (columna `p_hac`).
- **Veredicto:** contradice H1. Hay que **declarar siempre la ventana**: el rural no es nulo.

### T5 — Fecha del quiebre sin fijarla (sup-Wald)

| | |
|---|---|
| Descarta | H1 |
| Script | `t05_supwald_fecha_quiebre.py` (nuevo; réplica desde cero de `src/09:481–517`) |
| Tablas | `t05_supwald.csv`, `t05_perfil_F.csv` |
| Figura | `t05_perfil_F.png` |

**Método.**
- Para cada mes candidato `k`, con al menos 6 meses antes y después, se estima el escalón en `k` y se toma el `k` con el mayor F (Andrews 1993).
- No se usa el recorte habitual del 15 %: en la ventana 2022–26, de 57 meses, deja 2026-01 como el **último** candidato, y la búsqueda no podría elegir un mes posterior. Eso la sesgaría a favor de 2026-01.
- Los valores críticos se simulan (4.000 réplicas) con los mismos candidatos.
- Se repite el barrido de `src/09`, restringido a 2024-07…2026-06, para comparar.

**Predicción.**
- H1: máximo bajo o en un mes cualquiera.
- H2/H3: máximo en 2026-01.

**Resultado.**
- En las 12 combinaciones (nacional, 23 ciudades y cabecera × ponderado y sin ponderar × 2 ventanas), el mes elegido es 2026-01 <!-- D24 -->, y siempre supera el valor crítico al 1 %.
- 23 ciudades, ponderado, 2022–26: supF = 27,6 <!-- D25 -->, frente a 14,7 al 1 % <!-- D26 -->.
- Resto urbano: el máximo cae en 2025-04 y no es significativo.
- Rural ponderado: el máximo cae en 2026-03, con un perfil plano entre 2026-01 y 2026-03.
- **Veredicto:** contradice H1.

### T6 — Estacionalidad diciembre → enero

| | |
|---|---|
| Descarta | H1 |
| Script | `t06_estacionalidad_dic_ene.py` |
| Tabla | `t06_saltos_dic_ene.csv` (con z frente a la desviación de los 47 cambios mensuales de 2022–2025) |

**Predicción.**
- H1: los eneros anteriores muestran saltos parecidos.
- H2/H3: salto sin precedente.

**Resultado.** Saltos ponderados de diciembre a enero:

| Ámbito | 2022→23 | 2023→24 | 2024→25 | 2025→26 |
|---|---|---|---|---|
| Nacional | +0,44 <!-- D27 --> | +0,55 <!-- D28 --> | −0,20 pp <!-- D29 --> | −2,82 |
| 23 ciudades | +0,94 <!-- D30 --> | +1,17 <!-- D31 --> | +0,44 pp <!-- D32 --> | −3,05 |

- **Sin ponderar,** de diciembre de 2023 a enero de 2024 hubo −1,57 pp en el total nacional <!-- D33 -->. Por eso la afirmación "los eneros previos fueron positivos o ≈ 0" **vale solo para la serie ponderada**.
- **Veredicto:** contradice H1, con esa salvedad.

### T7 — Pseudo-cohortes de nacimiento

| | |
|---|---|
| Descarta | H1 |
| Script | `t07_pseudocohortes.py` (nuevo; réplica desde cero de la idea de `src/07`, test 2a) |
| Tablas | `t07_pseudocohortes_panel.csv`, `t07_pseudocohortes_reg.csv` |
| Figura | `t07_pseudocohortes.png` |

**Método.**
- Personas nacidas entre 1966 y 1986 (`ANIO − P6040`), que tienen 35–60 años en todo 2022–2026, en 7 bandas de 3 años × dominio: 21 celdas con al menos 2.728 observaciones por celda y año.
- Enero–septiembre de cada año.
- Modelo: `s_ct = α_c + θ·(t − 2022) + β·I(t = 2026)`, ponderado por la población de la celda en 2022, con errores estándar agrupados por cohorte.
- Variables:
  - título universitario o posgrado, `P3043 ∈ 7–10`;
  - nivel `P3042 ∈ 10–13`;
  - hasta bachillerato.

**Predicción.**
- H1: en cohortes fijas de más de 35 años, `β ≈ 0`; el reemplazo de cohortes queda fuera por construcción.
- H2/H3: `β > 0` en títulos.

**Resultado.**
- 23 ciudades: el % con título pasa de 22,95 % a 25,28 % <!-- D36 --> <!-- D37 -->.
- β = +2,36 pp (p < 0,001) <!-- D34 --> <!-- D35 -->, frente a una tendencia propia de −0,38 pp por año <!-- D38 -->.
- Resto urbano: β = +0,00 <!-- D39 -->. Rural: β = +0,80 <!-- D40 -->.
- Nacional (7 bandas): β = +1,39 pp. Para hasta bachillerato, β = −1,56 pp.
- **Control de réplica:** con cohortes nacidas en 1957–1992 y el % hasta bachillerato (la especificación de `src/07` sin sexo ni fusiones), β = −1,550 frente a −1,551 en `src/07` <!-- D41 -->.
- **Veredicto:** contradice H1. Es la prueba más directa.

### T8 — Geografía

| | |
|---|---|
| Descarta | H2 (un formulario nacional) |
| Script | `t08_geografia.py` |
| Tablas | `t08_dominios.csv`, `t08_ciudades.csv` |
| Figura | `t08_ciudades.png` |

**Predicción.**
- H2: el cambio aparece en todos los dominios.
- H3: se concentra donde cambió la muestra.

**Resultado.**
- El escalón está en las 23 ciudades (T4).
- Bajan 19 de las 23 ciudades <!-- D42 -->, y 12 tienen un escalón negativo significativo al 5 % <!-- D83 -->.
- Las caídas más grandes, en enero–septiembre ponderado, son Popayán (−8,9 pp), Bucaramanga (−8,0), Armenia (−7,3), Neiva (−7,2) y Tunja (−7,1).
- Suben Florencia, Santa Marta, Sincelejo y Valledupar, sin escalones significativos.
- **Veredicto:** contradice un cambio de registro nacional.

### T9 — Otros módulos: vivienda, activos financieros y régimen de salud

| | |
|---|---|
| Descarta | H2 (registro de la educación) |
| Script | `t09_otros_modulos.py` |
| Tablas | `t09_indicadores_otros_modulos.csv`, `t09_series_mensuales.csv` |
| Figura | `t09_indicadores_23c.png` |

**Indicadores.**
- Estrato 4–6, `P4030S1A1`.
- Apartamento, `P4005 = 2` (`P4000` en 2022–2024).
- Vivienda propia, `P5090 ∈ {1, 2}`.
- Crédito de vivienda, `P5222S4`, y tarjeta de crédito, `P5222S6`.
- Régimen contributivo o especial, `P6100 ∈ {1, 2}`, entre quienes informan `P6100`.

**Predicción.**
- H2: solo se mueve la educación.
- H3: todos saltan hacia un mayor nivel socioeconómico.

**Resultado** (23 ciudades, ponderado, escalón 2024–26).

| Indicador | Escalón |
|---|---|
| Estrato 4–6 | +3,30 pp <!-- D43 --> |
| Apartamento | +2,53 pp <!-- D46 --> |
| Vivienda propia | +2,26 pp <!-- D49 --> |
| Crédito de vivienda | +2,20 pp <!-- D50 --> |
| Tarjeta de crédito | +2,07 pp <!-- D51 --> |
| Régimen contributivo o especial | +1,35 pp <!-- D52 --> |

- Con la ventana 2022–26 los escalones son menores, por ejemplo +2,43 pp en estrato <!-- D45 -->. En apartamento ponderado, el p es 0,078 <!-- D48 -->.
- **sup-Wald:** con la ventana 2024–26, el mes elegido es 2026-01 o 2026-02 en todos los indicadores salvo apartamento (2024-12). Con la ventana 2022–26, el máximo cae antes de 2026 en apartamento, crédito y tarjeta (ponderados): estas series tienen tendencias o cambios previos.
- **Veredicto:** contradice H2.

### T10 — Ocupación CIUO-08 1–3

| | |
|---|---|
| Descarta | H2 |
| Script | `t10_ocupacion_ciuo.py` |
| Tablas | `t10_ocupacion_ciuo.csv`, `t10_series_mensuales.csv` |

**Indicador.** Primer dígito de `OFICIO_C8` ∈ {1, 2, 3} entre los ocupados de 35–60.

**Predicción.**
- H2: la ocupación no cambia.
- H3: sube junto con la educación.

**Resultado.**
- 23 ciudades, ponderado: +3,33 pp con la ventana 2024–26 <!-- D54 --> y +3,19 pp con la de 2022–26 <!-- D56 -->. Sin ponderar: +4,22 pp <!-- D55 -->.
- Resto urbano y rural: sin escalón.
- Profesionales (grupo 2): +2,09 pp con la ventana 2022–26.
- **Veredicto:** contradice H2.

### T11 — Coherencia interna de la educación

| | |
|---|---|
| Descarta | H2 |
| Script | `t11_coherencia_educacion.py` |
| Tablas | `t11_coherencia_educacion.csv`, `t11_series_mensuales.csv` |
| Figura | `t11_nivel_titulo_23c.png` |

**Predicción.**
- H2 (se anota como universitaria a quien solo cursó algunos semestres): sube `P3042` sin que suba `P3043`, sube el % sin título y bajan los semestres.
- H3: `P3042` y `P3043` suben juntos, y el resto se mantiene.

**Resultado** (23 ciudades, ponderado).
- Nivel `P3042 ∈ 10–13`: +3,66 pp <!-- D57 -->.
- Título `P3043 ∈ 7–10`: +3,52 pp <!-- D58 -->, de 23,77 % a 26,82 % <!-- D59 --> <!-- D60 -->. Suben juntos el universitario (`P3043 = 7`) y el posgrado (`8–10`).
- Entre quienes tienen `P3042 = 10`:
  - el % sin título pasa de 11,98 % a 11,86 % <!-- D61 --> <!-- D62 --> (sin escalón);
  - los semestres, de 9,455 a 9,460 <!-- D63 --> <!-- D64 -->;
  - el % con 0–4 y con 9–10 semestres no cambia.
- La sup-Wald de estos indicadores "planos" no elige 2026.
- **Veredicto:** contradice H2.

### T12 — Ingreso laboral real por nivel educativo

| | |
|---|---|
| Descarta | H2 (complementaria) |
| Script | `t12_ingreso_por_educacion.py` (réplica desde cero de `src/09`, parte 2d) |
| Tablas | `t12_ingreso_por_educacion.csv`, `t12_series_mensuales.csv` |
| Figura | `t12_razon_ingreso_23c.png` |

**Método.**
- Ocupados de 35–60 con `INGLABO > 0`, deflactados a pesos de diciembre de 2025 con el IPC del DANE.
- Medianas por grupo de `P3042` y razón frente a la mediana total.

**Predicción.**
- H2: caen la mediana y la razón de los "universitarios".
- H3: las razones se mantienen.

**Resultado.**
- 23 ciudades, universitaria o más: mediana real −0,56 % ponderada <!-- D67 --> y +13,71 % sin ponderar <!-- D68 -->.
- Razón ponderada: 2,426 → 2,041 <!-- D69 -->.
- La de hasta bachillerato también baja (0,887 → 0,871).
- El alza nominal de 23 % del salario mínimo en enero de 2026 comprime la escala salarial en la misma fecha, y las series ponderada y sin ponderar dan señales opuestas.
- **Veredicto:** no concluyente. Se reporta, pero no se usa para el veredicto ni en la nota.

### T13 — Informante (`P6016`) y descomposición de Kitagawa

| | |
|---|---|
| Descarta | H2 (cambio en quién responde) |
| Script | `t13_informante_kitagawa.py` |
| Tablas | `t13_autorreporte.csv`, `t13_kitagawa.csv` |

**Método.**
- Autorreporte = `P6016 == ORDEN`.
- Kitagawa simétrica con dos grupos (autorreporte y proxy):
  `Δs = Δp·½[(s_a0+s_a1) − (s_p0+s_p1)] + [½(p0+p1)·Δs_a + ½(q0+q1)·Δs_p]`.
- Es la especificación de `src/08` (V4). El script compara automáticamente con su tabla.

**Predicción.**
- H2: cae el autorreporte y la mezcla explica parte del cambio.
- H3: el autorreporte se mantiene y la mezcla es ≈ 0.

**Resultado.**
- Autorreporte en las 23 ciudades: 98,33 % → 98,36 % <!-- D70 --> <!-- D71 -->.
- Mezcla de informantes: +0,028 pp del cambio nacional (−1,17 %) <!-- D72 --> <!-- D73 --> y −0,004 pp en las 23 ciudades <!-- D74 -->.
- La réplica coincide exactamente con `src/08` en los 16 casos (4 ámbitos × 2 ponderaciones × 2 comparaciones).
- **Veredicto:** contradice H2. **Kitagawa se mantiene**, porque se replicó.

### T14 — Factores de expansión (`FEX_C18`)

| | |
|---|---|
| Descarta | "Solo pesos" (recalibración) |
| Script | `t14_pesos_fex.py` |
| Tablas | `t14_saltos_fex.csv`, `t14_desplazamiento_participacion.csv`, `t14_pond_vs_sin_pond.csv` |

**Predicción.**
- "Solo pesos": ΣFEX salta, el cambio viene de cambios entre celdas y es mayor ponderado.
- H3: ΣFEX sigue su tendencia, el cambio ocurre dentro de las celdas y es mayor sin ponderar.

**Resultado.**
- 0 de las 24 celdas de edad × sexo × dominio (18+) tienen un escalón significativo en log ΣFEX con efectos de mes <!-- D76 -->. En los agregados, el escalón es menor que 0,002 en log.
- Desplazamiento-participación con celdas de edad (35–44, 45–60) × sexo × 25 dominios: el 96 % del cambio en las 23 ciudades ocurre dentro de las celdas <!-- D77 -->.
- El escalón es **mayor sin ponderar** (ventana 2024–26, 23 ciudades) en:
  - hasta bachillerato: −4,58 pp <!-- D15 -->, frente a −3,91 pp ponderado;
  - estrato 4–6: +4,19 pp <!-- D44 -->, frente a +3,30;
  - apartamento: +4,24 pp <!-- D47 -->, frente a +2,53;
  - régimen contributivo o especial: +2,59 pp <!-- D53 -->, frente a +1,35;
  - CIUO 1–3: +4,22 pp <!-- D55 -->, frente a +3,33.
- **No** lo es en tarjeta, crédito de vivienda ni vivienda propia, donde el ponderado es mayor.
- **Veredicto:** contradice "solo pesos". Es consistente con H3, con el matiz anterior.

### T15 — Verificación documental con los archivos públicos

| | |
|---|---|
| Descarta | H2 (parcial) |
| Script | `t15_documental.py` |
| Tablas | `t15_encabezados.csv`, `t15_etiquetas_dta.csv`, `t15_codigos_observados.csv` |

**Predicción.**
- H2: cambian las variables, las etiquetas o los códigos de educación en 2026-01.
- H1/H3: el instrumento publicado es el mismo.

**Resultado.**
- **Encabezados de los 8 módulos, mes a mes:**
  - educación, vivienda, salud e informante, sin cambios;
  - en 2026-01 aparecen 7 variables: `P1879S1`, `P3363S1` y `P3560`–`P3563` en Ocupados, y `P750S4` en Otros ingresos <!-- D78 -->;
  - desaparece `P7440` en No ocupados.
  - Es decir, el archivo de 2026 sí trae cambios en otros módulos.
- **Archivos .DTA:** no traen diccionario (la etiqueta de cada variable es su nombre y no hay etiquetas de valores). No sirven para comparar textos.
- **Códigos observados** de `P3042` y `P3043`: idénticos en 2022–2026. Los de `P3042S1` también, salvo 3–4 casos sueltos por año con valores de 21 a 28.
- **Pendiente:** cotejar el formulario y el manual de recolección (capítulo G, educación) de 2025 y 2026, con páginas citadas. Los documentos deben guardarse en `docs/fuentes/`.
- **Veredicto:** contradice parcialmente H2.

### T16 — Matriz de veredicto

| | |
|---|---|
| Script | `t16_matriz_veredicto.py` |
| Tablas | `t16_matriz_veredicto.csv` y `t16_matriz_veredicto.md`, reproducida en la sección 1 |

## 3. Diferencias con la ficha previa

La ficha previa es `outputs/09_muestra_vs_registro.md` (§5, §6 y §9), con las tablas `07_*`, `08_*` y `09_*`. La comparación cifra por cifra está en `cifras_dane.csv`: **58 cifras confirmadas, 25 nuevas y 0 que difieren** (tolerancias de `src/brief/cifras.py`).

| # | Tema | Ficha previa | Este paquete |
|---|---|---|---|
| 1 | Rótulo "23 ciudades" | "`CLASE == 1`" | `CLASE == 1` y `AREA` ∈ 23 áreas. Las cifras coinciden porque el código previo ya filtraba por `AREA`: el error era del rótulo |
| 2 | Ventana del escalón | Solo 2024–26 | Las dos ventanas. Con 2022–26, 23 ciudades −2,85 pp y **rural −1,28 pp, p = 0,001** |
| 3 | Estacionalidad | "Todos los saltos dic.→ene. fueron positivos o ≈ 0" | Solo con la serie ponderada; sin ponderar, 2023→24 = −1,57 pp |
| 4 | Kitagawa | +0,028 pp (−1,17 %) | Replicada exactamente; se mantiene |
| 5 | sup-Wald | Barrido 2024-07…2026-06, solo el mes | Dos ventanas, tramo mínimo de 6 meses, supF y valores críticos simulados. Mismo mes en las series de educación. En tarjeta, crédito y apartamento, el mes depende de la ventana |
| 6 | Pseudo-cohortes | `src/07`: % hasta bachillerato, nacidos 1957–1992, con fusiones de celdas | Réplica: β −1,550 frente a −1,551. Prueba nueva con % con título universitario, nacidos 1966–1986, por dominio |
| 7 | Estrato 4–6 | Denominador: estratos válidos 1–6 | Denominador: todas las personas. Escalón +3,30 frente a +3,28 pp |
| 8 | Régimen de salud | Contributivo solo (+1,02 pp, p = 0,071) y especial aparte | Contributivo + especial (+1,35 pp, p = 0,011) |
| 9 | Ingreso por nivel (T12) | "Mixto (B + compresión)" | Réplica exacta de las cifras; veredicto **no concluyente**, fuera de la nota |
| 10 | Documental | "Sin explicación documentada en formulario, manual ni diccionario" | Formulario y manual no cotejados (pendiente). Se agrega: 7 variables nuevas en otros módulos en 2026-01 |
| 11 | Pond. vs. sin pond. | "Más pronunciado sin ponderar" | Cierto para educación, estrato, apartamento, salud y CIUO; falso para tarjeta, crédito y vivienda propia |
| 12 | Cuadre CINE | Máx. \|dif\| = 0,0006 miles | 0,0004 miles |

## 4. Lo que no se pudo hacer

- **T15:** no hay en el repositorio copia del formulario ni del manual de recolección 2025/2026. Sin ellos no se pueden citar páginas.
- **Diseño muestral:** sin las UPM, los errores estándar no lo incorporan.
- **Causa:** no se puede identificar con los microdatos públicos; esa es la consulta al DANE.
