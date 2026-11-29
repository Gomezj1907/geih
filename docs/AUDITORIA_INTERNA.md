# Auditoría interna: réplica independiente de las cifras

> Condensa los cuatro documentos de la auditoría de la sesión 1 (29-nov-2026), archivados en [`archive/auditoria_sesion1/`](../archive/auditoria_sesion1/): `INFORME_AUDITORIA.md`, `VERIFICACION_INDEPENDIENTE.md`, `ROBUSTEZ_5_3.md` y `MAPA_REPO.md`.
> **Fuente única de las cifras:** [`resultados/cifras.csv`](../resultados/cifras.csv). Cada número de este documento sale de ese archivo (se cita su `id`) o de los documentos archivados (se indica "doc."). Si algo difiere, manda el CSV.

## 1. Por qué hubo una auditoría

Un agente anterior produjo el primer pipeline (`src/01`–`09`, hoy en `archive/src_v0/`) y un borrador del brief. En la revisión aparecieron errores serios:
- una vara mal deflactada ($1.449.169) que inflaba la mejora 2025 → 2026;
- un efecto en horas presentado como "el resultado más sólido", que era composición;
- una caída de la PET atribuida a la demografía, que era un cambio de muestra en 2026;
- validaciones que solo comparaban dos salidas del mismo código.

Por eso todo el trabajo previo se trató como hipótesis y se replicó desde cero.

## 2. Método clean room

1. **Datos.** Un cargador nuevo lee directamente los ZIP crudos del DANE (`data/raw/GEIH/`, 2022-01 a 2026-09, 57 meses). No usa `data/interim/` ni el panel del pipeline previo. Hoy ese cargador vive en `src/comun/`.
2. **Definiciones.** Salen de documentos del DANE:
   - código STATA de informalidad (anexo GEIHEISS);
   - sintaxis SAS de CINE 11 (anexo GEIHFLE 2025);
   - anexos de mercado laboral, IPC y RELAB.

   Las especificaciones que no son del DANE (ventanas, celdas, exposición) se tomaron de las descripciones metodológicas de los informes `.md` previos, **sin leer el código**.
3. **Comparación.** Solo después de replicar se abrieron las tablas previas (`archive/outputs_v0/tables/`). La comparación es automática: el script de cifras de `src/brief/` escribe `resultados/cifras.csv` con `valor_previo`, `valor_replicado`, `dif`, `coincide`, `veredicto` y `aprobada_brief`.
   - Tolerancia: |dif| < 0,05 pp en tasas, < 0,5 % en niveles y < 5 % relativo en coeficientes.
   - Los p-valores se comparan por conclusión (≶ 0,05).
4. **Discrepancias.** Al final se leyó el código previo, solo para explicar cada discrepancia y para revisar filtros, pesos, deflactor, ventanas, errores estándar y pruebas múltiples.

**Calidad de la carga** (doc.):
- 0 llaves duplicadas, 0 registros sin pareja entre módulos y 0 personas sin hogar.
- La identidad OCI + DSI + FFT = 1 se cumple en el 100 % de la PET.
- El cargador acepta las irregularidades de los ZIP del DANE: ZIP anidados, nombres de módulo variables y separadores `;` y `,`.

**Reproducir:** `python run_all.py` (ver el [README](../README.md)). Regenera las 154 filas de `cifras.csv` (71 del brief y 83 del paquete DANE).

### Resultado global (154 filas de `cifras.csv`: 71 del brief y 83 del paquete DANE)

| Columna `coincide` | Filas | Lectura |
|---|---:|---|
| `si` | 94 | Replica dentro de la tolerancia (38 del brief y 56 del paquete DANE). |
| `misma_conclusion` | 14 | Mismo signo y misma conclusión; p-valor distinto (12 del brief y 2 del paquete DANE). |
| `no` | 6 | I11 y BR2.80M (convención o bandas de edad, inmateriales); C_occ_pet (no explicada, n.s. en ambas versiones); S01–S03 (Shapley, corregido: error E1). |
| `sin_previo` | 40 | Cifras nuevas de la auditoría (15 del brief y 25 del paquete DANE). |

Por veredicto: 105 confirmadas, 2 confirmadas con p distinto, 3 corregidas, 36 nuevas, 2 nuevas de sensibilidad, 4 eliminadas, 1 no replicada exacta (inmaterial) y 1 fuente externa. En la columna `aprobada_brief` hay 127 `si`, 8 `condicional` (solo con la redacción de la columna `nota`) y 19 `no`. (Antes de unir el fragmento DANE —y retirar los 9 ids duplicados E01–E09— la tabla del brief tenía 80 filas.)

## 3. Veredicto por cifra

Estados: **confirmada** (replica), **corregida** (valor nuevo), **condicional** (correcta, pero solo con la redacción indicada), **nueva**, **eliminada**, **fuente externa**.

### 3.1 Validación contra el DANE

| id | Cifra | Previo | Replicado | Veredicto |
|---|---|---|---|---|
| V01 | Ocupados mensuales vs. DANE, máx. \|dif\| 2024–2026 (miles) | 0,0047 | 0,00048 | confirmada |
| V02 | TD promedio jul.–sep. 2026 (%) | 8,493 | 8,495 | confirmada |
| V03 | Informalidad DANE jul.–sep. 2026 (%) | 54,51 | 54,5129 (DANE: 54,5129) | confirmada |

CINE 11 de los ocupados 2024–2025 contra el anexo del DANE: máx. \|dif\| = 0,0004 miles (D02).

### 3.2 Salario mínimo, vara fija e ingresos (ocupados con INGLABO > 0, ene.–sep. 2026 vs. 2025)

| id | Cifra | Previo | Replicado | Veredicto |
|---|---|---|---|---|
| M01 | Aumento real del SMMLV ex ante (IPC dic. 2025 = 5,10 %) | 17,03 % | 17,03 % | confirmada |
| M02 | Aumento real del SMMLV a oct. 2026 (IPC anual 6,30 %) | 15,71 % | 15,71 % | confirmada |
| I01 / I02 | Vara fija: % bajo $1.423.500 de dic. 2025 | 44,91 → 38,71 % | 44,91 → 38,71 % | confirmada |
| I03 | Vara fija, cambio | −6,20 pp | −6,20 pp (EE 0,27, doc.) | confirmada |
| I04 | Vara fija, personas | −1.158,7 mil | −1.158,7 mil | confirmada |
| I05 | Vara fija repesada, DFL por educación | −5,44 pp | −5,42 pp | confirmada |
| I06 | Vara fija repesada, raking educación + estrato | −5,40 pp | −5,39 pp | confirmada |
| I12 | Vara fija repesada, raking **ampliado** | — | −5,15 pp | nueva (retiene el 83 % del efecto) |
| I07 | Mediana del ingreso laboral real, cambio | +$219.836 | +$219.836 | confirmada |
| I08 | Mediana real repesada (raking) | +$212.959 | +$212.959 | confirmada |
| I09 | % bajo el SMMLV vigente ("cifra escandalosa"), cambio | +3,71 pp | +3,71 pp | confirmada |
| I10 | Ídem, repesado (raking) | +4,79 pp | +4,79 pp | confirmada |
| I11 | % bajo el 95 % del SMMLV 2025, nivel 2025 | 43,14 % | 43,08 % | confirmada; no va al brief (diferencia de convención, E3) |

Sensibilidades (doc.):
- Vara fija incluyendo INGLABO = 0: −6,15 pp.
- Raking ampliado: −0,97 M personas, mediana +$212,9k y % bajo el SMMLV vigente +4,98 pp.
- Con las bandas de edad del pipeline previo, el repesado replica exacto (−5,4355 / −5,3961). Con las bandas propias cambia menos de 1 %.

### 3.3 Descomposición de Shapley de la "cifra escandalosa"

| id | Cifra | Previo | Replicado | Veredicto |
|---|---|---|---|---|
| S01 | Componente línea | +12,34 pp | **+15,14 pp** | corregida (E1) |
| S02 | Componente ingresos | −14,55 pp | **−11,43 pp** | corregida (E1) |
| S03 | Cambio observado | −2,20 pp | **+3,71 pp** | corregida: ahora coincide con I09 |
| S04 / S05 | Repesado (raking): línea / ingresos | — | +15,24 / −10,46 pp | nueva |

Redacción aprobada: "Si los ingresos no hubieran cambiado, subir la línea habría sumado unos 15 pp; el aumento de los ingresos reales restó unos 11 pp; el neto observado es +3,7 pp."

### 3.4 Bunching formal (cotizantes a pensión, P6920 = 1), mar.–jun. 2026 vs. 2025

| id | Tope de la ventana | Neto formal (miles) | pp de la PET (p) | Veredicto |
|---|---|---|---|---|
| B2.15M / BP2.15M / BPp2.15M | $2,15 M | −700,2 | −1,898 (p < 0,001) | confirmada |
| B2.30M / BP2.30M / BPp2.30M | $2,30 M | −600,1 | −1,662 (p < 0,001) | confirmada |
| B2.50M / BP2.50M / BPp2.50M | $2,50 M | −136,8 | −0,544 (p = 0,037; previo 0,016) | neto confirmado; pp de la PET **condicional** |
| B2.80M / BP2.80M / BPp2.80M | $2,80 M | −171,5 (condicional) | −0,644 (p = 0,018; previo 0,006) | p con veredicto "confirmada (p distinto)", no va al brief |
| BR2.15M / BR2.50M / BR2.80M | Repesado (raking) | −682,7 / −133,5 / −176,3 | — | confirmada (BR2.80M, 0,7 % por las bandas de edad) |
| BA2.15M / BA2.50M / BA2.80M | Raking ampliado | −725,0 / −188,9 / −234,8 | BAp2.80M: p = 0,033 | nueva; BA2.50M y BA2.80M condicionales |
| BPL | Placebo $3,0–4,5 M | — | +0,335 pp | confirmada |

**Rango aprobado: [−725k ; −137k]**, según la ventana y el repesado. Nunca se presenta −700k sola.

El p-valor del bunching en pp de la PET a $2,50 M va de 0,009 a 0,126 según la definición de formal y el EE (doc.):

| Formal | Neto (p) | pp de la PET (p) |
|---|---|---|
| P6920 = 1 | −136,8k (0,200) | −0,544 (0,037) |
| P6920 ∈ {1, 3} | −117,7k (0,273) | −0,501 (0,057) |
| Informalidad oficial DANE | −76,9k (0,469) | −0,398 (0,126) |
| P6920 = 1, raking ampliado | −188,9k (0,073) | −0,670 (0,009) |

### 3.5 RELAB (PILA) por exposición sectorial, jul.–ago. 2026

| id | Cifra | Previo | Replicado | Veredicto |
|---|---|---|---|---|
| R01 | Ramas de alta exposición, variación anual | −1,74 % | −1,74 % | confirmada; redacción condicionada |
| R02 | Ramas de baja exposición | −2,72 % | −2,72 % | confirmada; redacción condicionada |

La brecha (+0,98 pp) tiene p = 0,38 con N = 14 ramas. Sin el sector público es +1,82 pp, p = 0,036 (doc.). Redacción: "el frenazo no se concentra en las ramas expuestas", nunca "las expuestas cayeron menos".

### 3.6 Celdas con exposición predeterminada (TWFE 2024T1–2026T3)

**Con educación** (93 celdas educación × edad × sexo × dominio):

| id | Cifra | Previo | Replicado | Veredicto |
|---|---|---|---|---|
| F01 | β log salario real/hora, ocupados | 0,2268 | 0,227 | confirmada |
| F02 | β log salario real/hora, asalariados privados | 0,3476 | 0,348 | confirmada |
| F03 | p de pre-tendencias (ocupados) | — | 0,48 | nueva |
| F04 | β ocupados con raking | — | 0,247 | nueva |
| F05 | β ocupados/PET | 3,42 | 3,42 (p = 0,099, n.s.) | confirmada |
| P01 | Efecto p75 vs. p25 de Bite, salario/hora ocupados | — | 0,0527 log → **+5,4 %** | nueva |
| P02 | Ídem, asalariados | — | 0,0808 log → **+8,4 %** | nueva |

Según el doc., β 0,227 tiene p = 0,0003 y β 0,348 tiene p < 0,0001; el p de pre-tendencias de asalariados es 0,42; Bite p25 = 13,3 % y p75 = 36,5 %.

**Sin educación** (200 celdas edad × sexo × 25 dominios):

| id | Cifra | Previo | Replicado | Veredicto |
|---|---|---|---|---|
| C_occ_pet / Cp_occ_pet | β ocupados/PET (p) | +4,57 (0,128) | +4,25 (0,166) | **no replicada exacta**, inmaterial (n.s. en ambas) |
| C_asal_pet / Cp_asal_pet | β asalariados privados/PET (p) | +3,12 (0,224) | +3,18 (0,226) | confirmada |
| Cpre_occ_pet / Cpre_asal_pet | p de pre-tendencias | 0,024 / 0,006 | **0,026 / 0,004** | confirmada: **fallan** |
| C_log_mean_hw / Cp_log_mean_hw | β log salario real/hora (p) | 0,165 (0,138) | 0,160 (0,157) | confirmada; n.s., no va al brief |
| Cpre_log_mean_hw | p de pre-tendencias, salario | 0,129 | 0,153 | confirmada |
| Cx_log_hw / Cxp_log_hw | Variante media de logs (p de pre-tendencias) | — | 0,206 (0,0002) | sensibilidad: significativa, pero fallan las pre-tendencias |
| C_indcot_pet / Cp_indcot_pet | Independientes cotizantes/PET (p) | 0,92 (0,375) | 0,90 (0,394) | confirmada; no va (mecanismo IBC descartado) |
| C_log_pet / Cp_log_pet | log PET (p) | −0,191 | −0,190 (p < 0,001) | confirmada; diagnóstico: la PET de las celdas se mueve |

Lectura:
- La primera etapa salarial es sólida en las celdas con educación: pasa la prueba de pre-tendencias y aguanta el raking. Sin educación, el signo es el mismo pero n.s.
- En empleo no se detecta efecto en ninguna grilla, y sin educación fallan las pre-tendencias. Por eso se escribe "no detectamos", nunca "no hubo".

### 3.7 Discontinuidad de la muestra en 2026-01 (insumo de la nota al DANE)

Estas cifras están en el fragmento del paquete DANE (`resultados/discontinuidad_2026/cifras_dane.csv`, ids D…). Hasta la reorganización aparecían duplicadas en el brief como E01–E09; esos ids se retiraron, y el chequeo de `src/brief/cifras.py` los compara con su id nuevo.

| id | Cifra | Previo | Replicado | Veredicto |
|---|---|---|---|---|
| D04 (antes E01) | % con hasta bachillerato, 35–60, nacional ponderado, ene. 2026 | 67,88 | 67,88 | confirmada |
| D05 (antes E02) | Salto dic. 2025 → ene. 2026, nacional ponderado | −2,82 pp | −2,82 pp | confirmada |
| D13 (antes E03) | Escalón 23 ciudades, ventana 2024–26 | −3,91 pp | −3,91 pp | confirmada, **declarar la ventana** |
| D14 (antes E04) | Escalón 23 ciudades, ventana 2022–26 | — | −2,85 pp | nueva |
| D43 (antes E05) | Estrato 4–6, 23 ciudades, escalón | +3,28 pp | +3,30 pp | confirmada |
| D54 (antes E06) | CIUO 1–3, 23 ciudades, escalón | +3,33 pp | +3,33 pp | confirmada |
| D51 (antes E07) | Tarjeta de crédito, 23 ciudades, escalón | +2,07 pp | +2,07 pp | confirmada |
| D46 (antes E08) | Apartamento, 23 ciudades, escalón | +2,53 pp | +2,53 pp | confirmada |
| D65 (antes E09) | CINE 8 (posgrado), 35–60, cambio ene.–sep. | +1,01 pp | +1,01 pp | confirmada |

Con la ventana 2022–26, el escalón rural es −1,28 pp (D19; p = 0,001, D20), no el −1,13 pp (D17; p = 0,052, D18) de la ventana corta.

### 3.8 Eliminadas y fuente externa

| id | Cifra | Valor | Veredicto |
|---|---|---|---|
| X01 / X02 | Escalera de asalariados por educación: primaria / universitaria, pesos originales | −7,46 % / +8,77 % | **eliminada** |
| X03 / X04 | Ídem con raking | +0,10 % / +0,07 % | eliminada: con repesado la escalera desaparece |
| Z01 | Contribución del aumento del mínimo a la inflación 2026 (BanRep, IPM ene. 2026, Recuadro 1, p. 45) | 200 pb | **fuente externa**, condicional: es una contribución estimada por modelo, no una proyección; el "17,2 pp" del recuadro no es el aumento real |

## 4. Errores encontrados en el código previo

Detalle con números de línea en [`archive/README.md`](../archive/README.md) y en `archive/auditoria_sesion1/INFORME_AUDITORIA.md` §2.

| # | Problema | ¿Cambió una cifra? |
|---|---|---|
| E1 | Shapley calculado con líneas promediadas en el año ($1.449.169 / $1.684.446): clasifica mal a quien gana exactamente el mínimo. | **Sí:** +12,34 / −14,55 → +15,1 / −11,4 (S01–S03). |
| E2 | Código vivo de la vara descartada de $1.449.169. | No (ya no se usaba). Origen de "casi 3,0 millones"; la cifra correcta es −1,16 M (I04). |
| E3 | Dos convenciones de proporción ene.–sep. (promedio de porcentajes mensuales vs. agrupado), mezcladas en la misma tabla. | No (0,05–0,08 pp). Unificado a agrupado. |
| E4 | `fig04` dibuja la escalera educativa eliminada. | Sí: gráfico retirado. |
| E5 | `fig03` presenta una contracción del empleo asalariado ya descartada. | Sí: gráfico retirado. |
| E6 | `fig01` muestra solo la vara sin repesar. | Incompleto. |
| E7 | `fig05` incluye el panel de independientes cotizantes (IBC, descartado). | Sí: panel retirado. |
| E8 | Rutas absolutas y un script que eran tres pegados. | No (portabilidad). |
| E9 | Escalón de 2026-01 estimado en 2024–26 sin declarar la ventana. | Sí, en la ficha DANE: con 2022–26 es −2,85 pp y el rural es significativo. |
| E10 | EE agrupados en vivienda × mes: la GEIH pública no trae UPM. Distintos métodos de EE dan p 0,016 vs. 0,037. | Afecta la redacción de BP2.50M. **Afecta también a la réplica** (ver LIMITACIONES). |
| E11 | Ninguna corrección por pruebas múltiples (≈ 75 contrastes en el script de celdas con educación). | Redacción: con Bonferroni, la primera etapa sobrevive en 9 de 10 especificaciones; no sobreviven BP2.50M ni la brecha de RELAB sin sector público (doc.). |
| E12 | "Las ramas expuestas cayeron MENOS", cuando la propia tabla traía p = 0,38. | Sí, la redacción de R01–R02. |
| E13 | "Primera etapa robusta en todas las especificaciones": falsa en las celdas sin educación. | Sí, la redacción de F01–F04. |

**Sin error:** la construcción de la informalidad DANE del pipeline previo (`01_build_panel.py`) traduce exactamente la sintaxis del DANE. No hay filtros ocultos de edad o ingreso fuera de los declarados (INGLABO > 0, PET 15+, celdas 18+). Todos los scripts usan `FEX_C18`, y el deflactor tiene una sola fuente.

## 5. Descartes

Afirmaciones del trabajo previo que **no** se usan.

| Afirmación | Motivo | Evidencia |
|---|---|---|
| Recorte de horas / auge del medio tiempo | Composición y Ley 2101; con exposición predeterminada da cero. | descartado antes de la auditoría; no se reanalizó |
| "El empleo nuevo fue para técnicos y universitarios; la baja escolaridad perdió 75,4k" y la escalera 8,80 / 2,34 / 1,25 / −7,46 % | Artefacto del cambio de muestra de 2026. | X01–X04: con raking, ≈ 0 % |
| Contracción relativa del empleo asalariado (log_emp −0,129) | Venía de la rama en las celdas y del denominador PET. | — |
| Caída de independientes cotizantes / mecanismo IBC | En las celdas sin educación, +0,90 pp, p = 0,39. | C_indcot_pet, Cp_indcot_pet |
| "Casi 3,0 millones fuera del antiguo mínimo" | Artefacto del deflactor ($1.449.169). | I04: −1,16 M |
| DiD de horas por ciudades como evidencia causal | Descartado antes de la auditoría. | — |
| Shapley +12,34 / −14,55 pp | E1. | S01–S03 |
| "Las ramas expuestas cayeron menos" | E12: p = 0,38. | R01–R02 |
| "Primera etapa robusta en todas las especificaciones" | E13. | C_log_mean_hw |
| "No significativo desde $2,50 M" / "inalterado por el repesado" | Con el raking ampliado, $2,80 M = −235k (p = 0,033). | BA2.80M, BAp2.80M |
| "−0,54 pp de la PET a $2,50 M es significativo (p = 0,016)" | El p va de 0,009 a 0,126 según la definición de formal y el EE. | BP2.50M, BPp2.50M |

## 6. Estado de la ficha para el DANE

La ficha previa (§9 de `archive/outputs_v0/09_muestra_vs_registro.md`) se replicó desde los ZIP crudos. Ninguna cifra cambia de signo ni de orden de magnitud, pero hacían falta cuatro correcciones de redacción:
1. El rótulo "23 Ciudades (`CLASE == 1`)" debe decir `CLASE == 1` y `AREA ∈ 23 ciudades`.
2. Hay que declarar la ventana del escalón y reportar también la serie larga, en la que el rural es significativo (D13, D14).
3. La estacionalidad "positiva o ≈ 0" de los saltos dic. → ene. previos solo vale para la serie ponderada. Sin ponderar, dic. 2023 → ene. 2024 fue −1,57 pp (D33).
4. La descomposición de Kitagawa del informante se replicó en el paquete DANE (T13; D72–D74: +0,028 pp, −1,17 % del cambio nacional), así que se mantiene.

El paquete corregido (nota, anexo técnico por prueba T1–T16 y tablas) está en [`docs/dane_2026/`](dane_2026/), con el código en [`src/discontinuidad_2026/`](../src/discontinuidad_2026/). **Ese es el documento vigente sobre la discontinuidad de 2026.** Esta sección solo resume lo que la auditoría encontró.

## 7. Pendientes

- **Diferencia no explicada** en ocupados/PET de las celdas sin educación: +4,57 (previo) vs. +4,25 (réplica). No es significativa en ninguna versión.
- **Respuesta del DANE** sobre el cambio de muestra urbana de 2026-01: pendiente.
- Limitaciones de inferencia (EE sin diseño muestral, pruebas múltiples, supuesto del repesado): ver [`LIMITACIONES.md`](../LIMITACIONES.md).
