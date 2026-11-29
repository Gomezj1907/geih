# Metodología

> Definiciones con las que se calculan las cifras de [`resultados/cifras.csv`](../resultados/cifras.csv).
> Los parámetros (SMMLV, vara, ventanas, topes, bandas de edad, lista de ciudades) están en [`config.py`](../config.py): ningún script los escribe por su cuenta.
> El código vive en [`src/comun/`](../src/comun/) (carga, deflactor, estadística, definiciones), [`src/brief/`](../src/brief/) (un script por cifra del brief) y [`src/discontinuidad_2026/`](../src/discontinuidad_2026/) (pruebas T1–T16 del paquete DANE).

## 1. Datos

- **Fuente:** microdatos mensuales de la GEIH del DANE (marco 2018), 2022-01 a 2026-09 (`config.DESDE`, `config.HASTA`; 57 meses). Se leen directamente desde los ZIP crudos: ver [`data/README.md`](../data/README.md).
- **Cargador propio** (`src/comun/`):
  - abre cada ZIP y ubica los módulos por nombre normalizado;
  - une a nivel persona con la llave `DIRECTORIO, SECUENCIA_P, ORDEN, HOGAR` (`config.KEY`) y el módulo de hogar con `DIRECTORIO, SECUENCIA_P, HOGAR`;
  - verifica que no haya duplicados ni registros sin pareja;
  - guarda un parquet por mes en `data/cache/`.
- **Factor de expansión:** `FEX_C18` en todas las cifras, salvo las repesadas (§5).
- **Validación:** la carga cuadra con el DANE publicado en ocupados, PET, desocupados y TD de los 57 meses (V01, V02), en la informalidad (V03) y en CINE 11 2024–2025 (D02).

## 2. Definiciones básicas

| Concepto | Definición |
|---|---|
| PET | Población de 15 años o más (PET 18+ en las celdas). |
| Ocupado | `OCI = 1`. |
| Asalariado privado | Ocupado con `P6430 = 1`. |
| Ingreso laboral | `INGLABO` (ingreso laboral mensual imputado por el DANE). |
| **Universo de ingresos** | **Ocupados con `INGLABO > 0`.** Excluye cerca del 3,8 % de los ocupados en 2025 y el 3,2 % en 2026. Incluyendo los ceros, la vara fija cambia −6,15 pp en vez de −6,20 (auditoría, doc.). |
| Formal (bunching) | Cotiza a pensión: `P6920 = 1`. Variantes de robustez: `P6920 ∈ {1, 3}` e informalidad oficial del DANE. |
| Informalidad DANE | Traducción literal del código STATA del anexo GEIHEISS (`informalidad_dane` en `src/comun/definiciones.py`). |
| Educación (4 niveles) | `P3042`: 1–3 (y 99 o faltante) → primaria o menos; 4–6 → bachillerato; 7–9 → técnica o tecnológica; 10–13 → universitaria o posgrado. |
| Estrato (4) | `P4030S1A1`: 1–2, 3, 4–6, otro. |
| Dominio (3) | 23 ciudades y áreas metropolitanas (`AREA ∈ config.CIUDADES23`), resto urbano (`CLASE = 1` fuera de las 23) y rural (`CLASE = 2`). Para las celdas sin educación: 25 dominios (cada una de las 23 ciudades, resto urbano y rural). |
| Proporciones ene.–sep. | Media ponderada **agrupando los 9 meses**, nunca como promedio de porcentajes mensuales. Personas = suma de pesos / 9. |

## 3. Deflactor y salario mínimo

- **Deflactor:** IPC total nacional del DANE (`anex-IPC-Indices-oct2026.xlsx`), **base dic. 2025** (`config.MES_BASE_DEFLACTOR`). Ingreso real = `INGLABO × IPC(dic. 2025) / IPC(mes)`.
- **SMMLV** (`config.SMMLV`): $1.423.500 en 2025 y $1.750.905 en 2026 (Decreto 1469/2025, sostenido por el Decreto 159/2026), +23 % nominal.
- **Aumento real:** 17,03 % ex ante, con el IPC de dic. 2025 = 5,10 % (M01), y 15,71 % a oct. 2026, con el IPC anual de 6,30 % (M02).

## 4. Vara fija, mediana y "% bajo el mínimo vigente"

- **Vara fija** (`config.VARA` = $1.423.500): proporción de ocupados con ingreso **real** por debajo del SMMLV de 2025 expresado en pesos de dic. 2025. Se compara ene.–sep. 2026 con ene.–sep. 2025 (I01–I04). Es la medida que no se mueve con el tratamiento.
- **% bajo el SMMLV vigente** (la "cifra escandalosa"): `INGLABO` nominal < SMMLV del año del mes (I09). Su línea sube un 23 % en 2026.
- **Mediana real:** promedio de las 9 medianas mensuales ponderadas (I07).
- **EE:** linealización de la media ponderada con conglomerado `DIRECTORIO` (vivienda), con 2025 y 2026 como muestras independientes. Ver las limitaciones del EE en [`LIMITACIONES.md`](../LIMITACIONES.md).

### Descomposición de Shapley (S01–S05)

Δ = F26(< T26) − F25(< T25) = componente **línea** + componente **ingresos**:

- línea = ½ [ (F25(< T26) − F25(< T25)) + (F26(< T26) − F26(< T25)) ]
- ingresos = ½ [ (F26(< T25) − F25(< T25)) + (F26(< T26) − F25(< T26)) ]

**Convención A, la vigente: "mínimo vigente".** En cada mes, cada año se compara con su propio SMMLV nominal, de modo que Δ coincide con el "% bajo el SMMLV vigente". Los contrafactuales cruzados usan el valor real de la otra línea en el mismo mes calendario. La convención B, con líneas fijas en pesos de dic. 2025, se reporta solo como sensibilidad.

La versión previa usaba líneas **promediadas** en el año ($1.449.169 / $1.684.446). Con una línea promediada, la masa que gana exactamente el mínimo cae debajo o encima según el mes, y el Δ salía −2,2 pp en vez de +3,7 (error E1).

## 5. Repesado de 2026 a la estructura de 2025

Motivación: desde 2026-01 la muestra urbana trae hogares de mayor nivel socioeconómico (ver [`docs/dane_2026/`](dane_2026/)). El repesado devuelve a 2026 la composición observable de 2025.

- **Celdas:** mes × edad(5) × sexo(2) × dominio(3). Las bandas de edad son `config.EDAD5_REPESADO`: 15–24, 25–34, 35–44, 45–59 y 60+.
  - Son una elección propia, documentada. El pipeline previo usaba 15–17, 18–28, 29–44, 45–59 y 60+; con esas bandas la réplica coincide exactamente, y con las propias la diferencia es menor al 1 %.
- **Restricción:** dentro de cada celda se conserva la PET 15+ con `FEX_C18` (error < 1e-9). Solo se redistribuye el peso entre categorías.
- **Metas:** participaciones agrupadas ene.–sep. 2025 de cada celda.
- **Tres pesos:**

| Peso | Método | Márgenes igualados a 2025 |
|---|---|---|
| `FEX_DFL_EDU` | Repesado DFL (DiNardo-Fortin-Lemieux) por educación | educación (4) |
| `FEX_RAKE_EE` | Raking (IPF) | educación (4) y estrato (4) |
| `FEX_RAKE_AMP` | **Raking ampliado** | educación, estrato, apartamento (`P4005 = 2`), vivienda propia (`P5090 ∈ {1, 2}`) y tarjeta de crédito (`P5222S6 = 1`) |

- **Convergencia:** el raking itera hasta un error < 1e-10 en los márgenes. Se exceptúan 4 celdas-mes rurales sin casos de estrato 4–6 en 2026, donde la meta perdida es ≤ 0,6 %. La verificación queda en `resultados/brief/` (tablas de verificación de pesos y de categorías faltantes).
- **Por qué el ampliado:** el raking de educación + estrato dejaba un exceso de apartamento (+1,8 pp) y de tarjeta (+0,6 pp) frente a 2025. El ampliado los corrige. La vara pasa de −5,39 (I06) a −5,15 pp (I12).
- **Supuesto:** ignorabilidad condicional a las celdas y márgenes. Ver [`LIMITACIONES.md`](../LIMITACIONES.md).

## 6. Bunching (masa faltante y excedente; Cengiz et al., 2019)

- **Periodos:** mar.–jun. 2026 frente a mar.–jun. 2025 (`config.BUNCHING_MESES`), en promedio mensual de personas.
- **Variable:** ingreso laboral real (`INGLABO > 0`) en pesos de dic. 2025, en bins de $50.000.
- **Masa faltante:** cambio en personas con ingreso real en [$1,25 M; $1,65 M) (`config.BUNCHING_FALTANTE`).
- **Masa excedente:** cambio en [$1,65 M; tope), con tope ∈ {$2,15; $2,30; $2,50; $2,80 M} (`config.BUNCHING_TOPES`).
- **Neto** = excedente + faltante, en miles de personas y en pp de la PET 15+.
- **Segmentos:** todos los ocupados, formales (cotizan a pensión) e informales.
- **Placebo:** cambio en [$3,0 M; $4,5 M) (`config.BUNCHING_PLACEBO`); +0,335 pp de la PET (BPL).
- **EE:** totales con conglomerado `DIRECTORIO`. La PET se trata como fija, porque está calibrada a proyecciones de población.
- **Presentación:** siempre como **rango** según la ventana y el peso, **[−725k ; −137k]** (BA2.15M, B2.50M). Nunca se presenta un tope solo.

## 7. RELAB por exposición sectorial (R01–R02)

- **Exposición por sección CIIU** (14 grupos de RELAB): proporción, en 2025, de asalariados privados formales (`P6430 = 1`, `P6920 = 1`, `INGLABO > 0`) con `INGLABO` nominal en [0,95; 1,05] × SMMLV 2025.
- **Alta exposición:** sección por encima del promedio nacional de ese indicador (34,07 %, doc.).
- **RELAB** (`anex-RELAB-empleo-ago2026.xlsx`, hoja "RL dep sector"): variación anual de jul. + ago. 2026 frente a jul. + ago. 2025.
- La brecha entre grupos se prueba entre ramas: N = 14, p = 0,38.

## 8. Celdas, exposición y TWFE

### 8.1 Exposición predeterminada

La exposición se fija con datos de **2025** (antes del aumento), así que no se mueve con el tratamiento:

- **Bite_c:** % de los ocupados (18+) de la celda en 2025 con `INGLABO` nominal en [0,95 × SMMLV 2025; SMMLV 2026). Es la proporción que el nuevo mínimo "muerde".
- **LeyExp_c:** % de los ocupados de la celda en 2025 que trabajaban más de 44 horas semanales (`P6800 > 44`). Es un control por la exposición a la reducción de jornada de la Ley 2101, que cambia en el mismo periodo.

### 8.2 Dos grillas de celdas

| Grilla | Celdas | Uso |
|---|---|---|
| **Sin educación:** edad(4) × sexo(2) × dominio(25) | 200 | Empleo en tasas sobre la PET. Al no condicionar en educación, no depende de la composición educativa de la muestra. |
| **Con educación:** educación(4) × edad(4) × sexo(2) × dominio(3) | 96 en total; 93 tras fusionar | Primera etapa salarial: al fijar la educación dentro de la celda, el cambio de muestra de 2026 afecta menos el salario medio. |

- Edades: `config.EDAD4_CELDAS` = 18–28, 29–44, 45–59 y 60+.
- Regla de fusión en la grilla con educación: si una celda tiene menos de `config.MIN_N_CELDA_2025` = 250 observaciones en 2025, se unen resto urbano y rural en "resto país".

### 8.3 Especificación (DiD con tratamiento continuo, diseño de "bite"; Card, 1992)

y_ct = α_c + δ_t + β (Bite_c × Post_t) + γ (LeyExp_c × Post_t) + ε_ct

- **Panel:** trimestral, 2024T1–2026T3. Post = trimestres desde 2026T1.
- **Estimación:** efectos fijos de celda y de trimestre, con mínimos cuadrados ponderados por la PET 18+ de la celda en 2025. EE agrupados por celda (`twfe` en `src/comun/estadistica.py`).
- **Resultados:**
  - ocupados/PET y asalariados privados/PET, en pp;
  - log del salario real por hora (log de la media; salario por hora = ingreso real / (`P6800` × 4,33)), para ocupados y asalariados privados;
  - log de la PET, como diagnóstico.
- **Pre-tendencias:** estudio de eventos con Bite × trimestre y LeyExp × trimestre (base 2025T4) y prueba F conjunta de los coeficientes pre de Bite.
- **Magnitud reportada:** el contraste **p75 vs. p25 de Bite**, β × (p75 − p25), no β por unidad. En las celdas con educación, Bite p25 = 13,3 % y p75 = 36,5 %, lo que da +5,4 % (ocupados, P01) y +8,4 % (asalariados, P02) en el salario por hora.

## 9. Lecciones metodológicas

La regla general: **lo que define una comparación no puede moverse con el tratamiento.** Cada trampa del proyecto la rompió de una forma distinta:

| Trampa | Qué se movía | Corrección |
|---|---|---|
| 1. Línea que se mueve | El "% bajo el mínimo" usa una línea que subió un 23 %. | Vara fija ajustada por inflación (§4). |
| 2. Línea promediada | Una línea promediada en el año clasifica mal a la masa que gana exactamente el mínimo (rompió el Shapley). | Cada mes se compara con su propia línea (§4, convención A). |
| 3. Grupos que se mueven | El DDD agrupaba por el ingreso **actual**, que responde al tratamiento. | Exposición predeterminada en celdas con datos de 2025 (§8.1). |
| 4. Base que se mueve | Rama mutable, log de niveles y una PET que encoge en las celdas. | Tasas sobre la PET, sin rama (§8.3). |
| 5. Muestra que se mueve | La GEIH 2026 trae hogares de mayor nivel socioeconómico en las 23 ciudades. | Repesado DFL y raking a la estructura de 2025, incluido un raking ampliado con vivienda y tarjeta (§5). |

Prácticas que se derivan de estas trampas:
- Las proporciones se agrupan siempre en los 9 meses.
- Todos los parámetros vienen de `config.py`.
- Cada cifra publicada tiene una fila en `cifras.csv` con su script y su tabla.
- Se privilegian los rangos y el signo sobre los p-valores aislados (ver [`LIMITACIONES.md`](../LIMITACIONES.md)).
- Se escribe "no detectamos", nunca "no hubo", cuando el poder o las pre-tendencias no lo permiten.

## Referencias

- Card, D. (1992). "Using Regional Variation in Wages to Measure the Effects of the Federal Minimum Wage". *Industrial and Labor Relations Review*, 46(1).
- Cengiz, D., Dube, A., Lindner, A. y Zipperer, B. (2019). "The Effect of Minimum Wages on Low-Wage Jobs". *Quarterly Journal of Economics*, 134(3).
- Callaway, B., Goodman-Bacon, A. y Sant'Anna, P. (2024). "Difference-in-Differences with a Continuous Treatment". NBER WP 32117.
- DiNardo, J., Fortin, N. y Lemieux, T. (1996). "Labor Market Institutions and the Distribution of Wages, 1973–1992". *Econometrica*, 64(5).
- Banco de la República (2026). *Informe de Política Monetaria*, enero, Recuadro 1 (copia en [`docs/fuentes/`](fuentes/)).
