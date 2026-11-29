# Informe final de auditoría — GEIH 2026 y salario mínimo

> Sesión 1 de 2 (auditoría y verificación). Rama `audit-v1`, 29-nov-2026.
> **Documento autocontenido para la sesión 2** (reorganización y brief v2). No hace falta leer la conversación que lo produjo.

## 0. Qué se hizo y dónde está

| Documento o carpeta | Contenido |
|---|---|
| `docs/MAPA_REPO.md` | Inventario del repo, ficha de cada script, diagrama de dependencias, deuda técnica (tarea 5.1). |
| `docs/VERIFICACION_INDEPENDIENTE.md` | Réplica *clean room* de las cifras del brief y de la ficha DANE, cifra por cifra (tarea 5.2). |
| `docs/ROBUSTEZ_5_3.md` | Repesado ampliado, distribución de Bite, Shapley y cifras del borrador anterior (tarea 5.3). |
| **`audit/cifras_verificadas.csv`** | **Fuente única de verdad: 80 cifras** con valor previo, valor replicado, script, tabla de origen, veredicto y si va al brief. |
| `audit/a00`–`a11`, `a99` | Código de réplica, independiente de `src/`. Lee los ZIP crudos del DANE. |
| `audit/resultados/` | Salidas de la réplica (CSV y un PNG). |

**Método:** se escribió un cargador nuevo desde los ZIP crudos de `data/raw/GEIH/` (2022-01 a 2026-09).
- Las definiciones salen de los documentos del DANE: código STATA de informalidad, sintaxis SAS de CINE 11, anexos de mercado laboral, IPC y RELAB.
- Las especificaciones que no son del DANE (ventanas, celdas) se tomaron de las descripciones metodológicas de los `.md`, sin leer el código.
- Solo después se compararon las tablas de `outputs/` y se leyó `src/` para explicar las diferencias. Tolerancia: < 0,05 pp en tasas, < 0,5 % en niveles, < 5 % en coeficientes.

**Reproducir:** `.venv/Scripts/python.exe audit/a00_cargar.py` (5 min); luego `a01` … `a11` en orden; al final `a99_comparar.py`, que regenera `cifras_verificadas.csv`. Todo tarda menos de 10 min.

---

## 1. Veredicto por cifra del brief

Estado: **confirmada** (replica dentro de la tolerancia), **corregida** (valor nuevo), **condicional** (correcta, pero solo se usa con la redacción indicada), **eliminada**, **fuente externa**.

| # | Cifra | Valor previo | Valor auditado | Veredicto | Redacción y condición |
|---|---|---|---|---|---|
| 1 | Validación GEIH vs. DANE (ocupados, TD, PET; 57 meses) | "cuadra exacto" | máx. \|dif\| 0,0005 mil personas; TD 0,00005 pp | **confirmada** | |
| 2 | Informalidad DANE jul.–sep. 2026 | 54,51 % | 54,5129 % (DANE: 54,5129 %) | **confirmada** | |
| 3 | Aumento real del mínimo, ex ante (IPC dic. 2025 = 5,10 %) | 17,0 % | 17,03 % | **confirmada** | Reportar junto con la cifra 4 y explicar la erosión por la inflación de 2026. |
| 4 | Aumento real del mínimo a oct. 2026 (IPC anual = 6,30 %) | 15,7 % | 15,71 % | **confirmada** | |
| 5 | Vara fija (% ocupados bajo $1.423.500 de dic. 2025), ene.–sep. | 44,91 → 38,71 %, −6,20 pp | idéntico (EE 0,27) | **confirmada** | Universo: ocupados con INGLABO > 0 (declararlo). |
| 6 | Vara fija en personas | −1,16 M | −1,159 M | **confirmada** | |
| 7 | Vara fija repesada (raking edu + estrato) | −5,40 pp | −5,39 pp | **confirmada** | Cifra principal o junto a la 5. |
| 8 | Vara fija, raking **ampliado** (+ apartamento, vivienda propia, tarjeta) | — | **−5,15 pp** (−0,97 M) | **nueva** | Prueba de robustez: retiene el 83 %. |
| 9 | Mediana del ingreso laboral real | +$220k | +$219,8k | **confirmada** | |
| 10 | Mediana real repesada | +$213k | +$213,0k (ampliado +$212,9k) | **confirmada** | |
| 11 | % bajo el SMMLV vigente ("cifra escandalosa") | +3,7 pp (rep. +4,8) | +3,71 pp (rep. +4,79; ampliado +4,98) | **confirmada** | |
| 12 | **Shapley: línea / ingresos** | **+12,34 / −14,55 pp** (Δ −2,20) | **+15,1 / −11,4 pp** (Δ +3,71); repesado +15,2 / −10,5 | **corregida** | "Subir la línea habría sumado ~15 pp; el alza de los ingresos reales restó ~11 pp; neto +3,7 pp." |
| 13 | **Bunching formal, rango del neto** | [−700k ; −137k] | [−700k ; −137k] con los pesos originales; **[−725k ; −137k]** incluyendo el raking ampliado | **confirmada, rango ampliado** | Nunca presentar −700k sola. Ver la cifra 15. |
| 14 | Bunching formal en pp de la PET a $2,50 M | −0,54 pp, p = 0,016 | −0,544 pp, p = 0,037 (otro EE); p 0,009–0,126 según la definición de formal | **condicional** | No llamarla "significativa" sin matiz. Se puede omitir. |
| 15 | "No significativo desde $2,50 M" | p = 0,20 / 0,12 | igual con los pesos originales; **con raking ampliado, $2,80 M = −235k (p = 0,033)** | **corregida (redacción)** | Escribir "en las ventanas anchas el déficit es pequeño y su significancia depende del repesado". |
| 16 | Placebo $3,0–4,5 M | +0,34 pp | +0,335 pp | **confirmada** | La ventana ancha capta crecimiento general. |
| 17 | RELAB jul.–ago. 2026 por exposición | alta −1,74 %, baja −2,72 % | idéntico | **confirmada, condicional** | La brecha (+0,98 pp) tiene **p = 0,38** (N = 14 ramas). Escribir "el frenazo no se concentra en las ramas expuestas", no "las expuestas cayeron menos". |
| 18 | **Primera etapa salarial** (el salario/hora sube más donde el mínimo muerde) | "robusta en todas las especificaciones" | Celdas **con** educación: β 0,227 (ocupados) y 0,348 (asalariados), p < 0,001, pre-tendencias p = 0,48 / 0,42, aguanta el raking. Celdas **sin** educación: β 0,160, **p = 0,157** | **confirmada con matiz** | Apoyarse en las celdas con educación y mencionar que sin educación el signo se mantiene, sin significancia. |
| 19 | Magnitud p75 vs. p25 de exposición | — | salario/hora **+5,4 %** (ocupados), **+8,4 %** (asalariados) | **nueva** | Bite: p25 13,3 %, p75 36,5 % (93 celdas). |
| 20 | Empleo: "sin evidencia robusta de pérdida" (tasas sobre la PET) | n.s.; pre-tendencias fallan | ocupados/PET +4,25 (p = 0,17); asalariados +3,18 (p = 0,23); pre-tendencias p = 0,026 / 0,004 | **confirmada** | "No detectamos", nunca "no hubo". |
| 21 | Estructural: 44,91 % de los ocupados ganaba menos del mínimo de 2025 en 2025 | 44,91 % | 44,914 % | **confirmada** | |
| 22 | "200 pb" de contribución a la inflación (BanRep, IPM ene. 2026, Recuadro 1, p. 45) | 200 pb | rastreado en la fuente | **fuente externa** | Es una contribución estimada por modelo, no una proyección. El "17,2 pp" del recuadro es el exceso sobre inflación + productividad, no el aumento real. |
| 23 | Escalera de asalariados por educación (8,80 / 2,34 / 1,25 / −7,46 %) | | replica con los pesos originales; **≈ 0 % con repesado** | **eliminada** | Artefacto del cambio de muestra. |

El detalle completo (80 filas, con las cifras de la ficha DANE y las de sensibilidad) está en `audit/cifras_verificadas.csv`.

---

## 2. Errores y problemas encontrados en `src/`

| # | Archivo:línea | Problema | Impacto | ¿Cambia una cifra del brief? |
|---|---|---|---|---|
| E1 | `src/02_audit_cruz_ossa.py:906–937` | La descomposición de Shapley usa las líneas medias ene.–sep. en pesos reales (t25 = $1.449.169, t26 = $1.684.446). No se volvió a correr tras corregir la vara. Con una línea promediada, la masa que gana exactamente el mínimo queda debajo o encima según el mes. | El cambio observado sale −2,2 pp en vez de +3,7 pp. | **Sí:** +12,34 / −14,55 → **+15,1 / −11,4** (cifra 12). |
| E2 | `src/02_audit_cruz_ossa.py:598–599, 690–760` | Sigue vivo el cálculo de la vara descartada de $1.449.169 (`t25_w`, `bar_avg25`), que se escribe en `02_deflactor_and_smmlv_consistency.csv` (columnas `*_1449k`). | Riesgo de que alguien la vuelva a citar. | No (ya no se usa). Archivar. |
| E3 | `src/02_audit_cruz_ossa.py:879–901` y `src/09_sample_vs_recording.py:2657–2659` | Dos convenciones de "proporción ene.–sep.": promedio de 9 porcentajes mensuales (`02_pradatos_vs_ossa_summary.csv`: vara 44,96 %) vs. agrupado (`02_deflactor…`: 44,91 %). `09_p3_reweighting_brief_results.csv` mezcla ambas en la misma tabla. | Diferencias de 0,05–0,08 pp. | No. Unificar a agrupado. |
| E4 | `src/make_editorial_charts.py:447–505` (+ `assert` en 458–461) | `fig04` dibuja la escalera educativa eliminada. | Gráfico con un hallazgo falso. | Sí: quitar `fig04`. |
| E5 | `src/make_editorial_charts.py:379–445` | `fig03` titula "contracción relativa en el empleo asalariado expuesto" (log_emp −0,129, descartado) e importa `src/05` con `importlib` (efectos colaterales sobre `rcParams`). | Gráfico con un hallazgo descartado. | Sí: quitar `fig03`. |
| E6 | `src/make_editorial_charts.py:162–243` | `fig01` muestra solo la vara sin repesar. | Incompleto. | Añadir la serie repesada. |
| E7 | `src/make_editorial_charts.py:557–630` | `fig05` incluye el panel de independientes cotizantes (mecanismo IBC, descartado). | | Quitar ese panel. |
| E8 | `src/09_sample_vs_recording.py:36, 821, 1686` | Tres rutas absolutas `C:\dev\geih`. `09` son tres scripts pegados (imports en las líneas 18, 806 y 1673) con funciones definidas 3 veces. | No es portable. | No. |
| E9 | `src/08_audit_keys_education.py` (modelo A) y `src/09_sample_vs_recording.py:481–517, 536` | El escalón `y = a + b·t + d·I(t ≥ 2026-01)` se estima solo en 2024-01..2026-09, pero la ficha DANE lo presenta junto a estadísticas de 2022–2025 sin declarar la ventana. | Con 2022–2026: 23 ciudades −2,85 pp (no −3,91) y **rural −1,28 pp (p = 0,001)**, no "p = 0,052". | Sí, en la ficha DANE (sección 4). |
| E10 | `src/04_causal_bunching_did.py:151–155`, `src/02:695–699`, `src/09` | El "PSU" es vivienda × mes (`DIRECTORIO`); la GEIH pública no trae el segmento ni el estrato de diseño. El EE de los pp de la PET en `04` (regresión sobre la PET) difiere del de la réplica (totales con la PET fija): p 0,016 vs. 0,037. | **Todos los p-valores a nivel persona probablemente están subestimados** (los de la réplica también). | Afecta la redacción de la cifra 14. |
| E11 | Todo `src/05`, `06`, `09` | No hay ninguna corrección por pruebas múltiples (≈ 75 contrastes en `06`, 32 en `09` parte 3). | Con Bonferroni, la primera etapa de `06` sobrevive en 9 de 10 especificaciones; no sobreviven la cifra 14 ni la brecha de RELAB sin sector público (p = 0,036). | Redacción: pocos resultados preespecificados. |
| E12 | `outputs/revision_externa_resultados.md` §3.2 y el handoff §3.1 | "Las ramas expuestas cayeron MENOS": la propia tabla `03_relab_high_low_exposure.csv` (fila 21) trae p = 0,38. | Sobre-interpretación. | Sí, la redacción de la cifra 17. |
| E13 | Handoff §3.1 ("primera etapa robusta en todas las especificaciones") | En las 200 celdas sin educación de `09` es n.s. (p = 0,138 en la tabla de `09`). | Sobre-interpretación. | Sí, la redacción de la cifra 18. |
| — | `src/01_build_panel.py:191–313` | **Sin error.** La informalidad replica la sintaxis del DANE exactamente. | | |

No se encontraron filtros de edad o de ingreso ocultos fuera de los declarados (`INGLABO > 0`, PET 15+, celdas 18+). Todos los scripts usan `FEX_C18`, y el deflactor tiene una sola fuente (`02_cpi_monthly_2003_2026.csv`, base dic. 2025), replicada desde el anexo IPC.

---

## 3. Cifras aprobadas para el brief

Cada fila de `audit/cifras_verificadas.csv` con `aprobada_brief = si` puede usarse tal cual. Las que dicen `condicional` solo con la redacción de la columna `nota`. Las principales:

| id en CSV | Cifra aprobada | Script | Tabla de la réplica |
|---|---|---|---|
| V01–V03 | GEIH = DANE; informalidad 54,51 % (jul.–sep. 2026) | `a01_validacion_dane.py` | `a01_validacion_*.csv` |
| M01, M02 | Aumento real del mínimo: 17,0 % ex ante; 15,7 % a oct. 2026 | `a02_deflactor_minimo.py` | `a02_minimo_real.csv` |
| I01–I04 | Vara fija 44,9 % → 38,7 %, −6,2 pp, −1,16 M | `a03_vara_mediana.py` | `a03_vara_mediana.csv` |
| I05, I06, I12 | Repesada: −5,4 pp (DFL/raking); −5,15 pp (ampliado) | `a04_repesado.py` | `a04_vara_mediana_repesado.csv` |
| I07, I08 | Mediana real +$220k (repesada +$213k) | `a03`, `a04` | ídem |
| I09, I10 | % bajo el SMMLV vigente +3,7 pp (repesado +4,8) | `a03`, `a04` | ídem |
| S01–S05 | Shapley: línea +15 pp, ingresos −11 pp (repesado +15 / −10,5) | `a08_shapley.py` | `a08_shapley.csv` |
| B2.15M, B2.50M, BA2.15M | Bunching formal: rango [−725k ; −137k] | `a05_bunching.py` | `a05_bunching.csv` |
| BPL | Placebo +0,34 pp | `a05_bunching.py` | `a05_bunching.csv` |
| R01, R02 | RELAB: alta −1,74 %, baja −2,72 % (no significativo) | `a06_relab.py` | `a06_relab_grupos.csv` |
| F01–F05, P01, P02 | Primera etapa (celdas con educación): +5,4 % / +8,4 % de p25 a p75; empleo n.s. | `a10_celdas_con_educacion.py`, `a11_bite_distribucion.py` | `a10_celdas_edu_twfe.csv`, `a11_magnitudes_p75_p25.csv` |
| C_occ_pet, C_asal_pet, Cpre_* | Celdas sin educación: empleo n.s.; fallan las pre-tendencias → "no detectamos" | `a07_celdas_discontinuidad.py` | `a07_celdas_twfe.csv` |
| E01–E09 | Discontinuidad de 2026 (para el recuadro de calidad de datos) | `a07_celdas_discontinuidad.py` | `a07_resumen_series_educacion.csv`, `a07_indicadores_discontinuidad.csv` |
| Z01 | 200 pb (BanRep): solo como cita externa | lectura de `Recuadro_1.pdf` | — |

**Frases que la auditoría respalda:**
- "Con una vara fija en pesos de dic. 2025, la proporción de ocupados bajo el antiguo mínimo cayó de 44,9 % a 38,7 % (−6,2 pp; −5,4 pp corrigiendo el cambio de muestra)."
- "La 'cifra escandalosa' (+3,7 pp bajo el mínimo vigente) es la línea moviéndose: subirla sumó ~15 pp; el aumento del ingreso real restó ~11 pp."
- "Donde el mínimo muerde más, el salario real por hora subió entre 5 y 8 % más que donde muerde menos."
- "No detectamos destrucción de empleo en nueve meses; en el empleo formal cerca del mínimo el balance neto está entre −725k y −137k según la ventana, y en las ventanas anchas es pequeño."
- "El frenazo de las planillas (PILA) en jul.–ago. no se concentra en las ramas más expuestas al mínimo."

---

## 4. Estado de la ficha para el DANE (§9 de `outputs/09_muestra_vs_registro.md`)

Todas las cifras se replicaron desde los ZIP crudos con un cargador independiente, salvo las que se indican.

| Bloque de la ficha | Estado | Acción antes de enviar |
|---|---|---|
| 1. Serie nacional ponderada y sin ponderar (71,91 / 71,10 / 70,61 / 70,46 → 67,88; Δ −2,82; rangos) | ✅ replicada | z = −2,05 vs. −2,09 (convención de la desviación estándar); se puede dejar. |
| 1. 23 ciudades (60,57 → 57,52 → 54,39; −3,52 pp) | ✅ replicada | El rótulo dice "`CLASE == 1`"; el código usa `CLASE == 1` **y** `AREA ∈ 23 ciudades`. Escribir "23 ciudades y áreas metropolitanas (AREA)". |
| 2. Escalón por dominio (−3,91 / −1,13 / −0,27) | ✅ replicado **con la ventana 2024–26** | Declarar la ventana. Añadir que con 2022–26 el escalón de 23 ciudades es −2,85 pp y el rural −1,28 pp (p = 0,001); no decir que el rural es nulo. |
| 2. 19 de 23 ciudades; Popayán −8,91 … Bogotá −2,93 | ✅ | — |
| 2. Códigos P3042 y CINE 8 (+1,01 pp), CINE 7 (+0,74) | ✅ (la sintaxis CINE cuadra al milésimo con el anexo 2024–2025) | — |
| 3. Estrato, apartamento, vivienda propia, crédito de vivienda, tarjeta, CIUO 1–3 | ✅ (estrato nacional +2,06 vs. +2,13: denominador) | — |
| 4. Estacionalidad "positiva o ≈ 0" | ⚠️ solo vale para la serie ponderada | Precisarlo: sin ponderar, dic. 2023 → ene. 2024 fue −1,57 pp. |
| 4. Llaves (DIRECTORIO de 7 dígitos, 8.473.909–8.744.302) | ✅ | — |
| 4. Informante P6016 (97,8 → 97,5 %; 98,3 → 98,4 %) | ✅ | — |
| 4. Descomposición de Kitagawa del informante (−1,17 %) | 🔲 no replicada | **Retirarla.** El dato de autorreporte estable basta. |
| 5. Consulta técnica | sin cifras | — |

**Veredicto:** la ficha se puede enviar después de los 4 cambios de redacción (rótulo, ventana, estacionalidad, Kitagawa). Ninguna cifra cambia de signo ni de orden de magnitud.

---

## 5. Análisis descartados (§3.2 del handoff) y descartes nuevos

| Descartado en §3.2 | ¿Sigue descartado? | ¿Dónde sigue vivo? |
|---|---|---|
| Recorte de horas / auge del medio tiempo | Sí (no se reanalizó) | `src/02` (bloque de horas y Ley 2101), `src/04` (DiD de horas), `src/05`; HTML del brief, sección 4 |
| "El empleo nuevo fue para técnicos y universitarios; la baja escolaridad perdió 75,4k" | **Sí, confirmado:** la escalera desaparece al repesar | `src/07` (`07_descomposicion_75k.csv`), `fig04`, HTML del brief, sección 3 |
| Contracción relativa del empleo asalariado (log_emp −0,129) | Sí | `src/05`, `fig03` |
| Caída de independientes cotizantes / mecanismo IBC | Sí (en celdas sin educación: +0,90 pp, p = 0,39) | `src/03`, `fig05` (panel derecho) |
| "Casi 3,0 millones fuera del antiguo mínimo" | Sí; la cifra correcta es −1,16 M | `src/02` sección B, `outputs/summary_report.md` |
| DiD de horas por ciudades como evidencia causal | Sí | `src/04` |

**Descartes o correcciones nuevos de esta auditoría:**
1. Shapley +12,34 / −14,55 → reemplazado por +15,1 / −11,4 (E1).
2. "Las ramas expuestas cayeron menos" (RELAB) → no significativo (E12).
3. "Primera etapa robusta en todas las especificaciones" → solo en celdas con educación (E13).
4. "No significativo desde $2,50 M" → depende del repesado (cifra 15).
5. Bunching en pp de la PET a $2,50 M "significativo" → no usar sin matiz (cifra 14).
6. Escalera 8,80 / 2,34 / 1,25 / −7,46 → eliminada (es el mismo artefacto del punto 2 de §3.2).

---

## 6. Recomendaciones para la reorganización (sesión 2)

**Conservar** (en una estructura limpia, con una sola fuente de constantes):
- `scripts/descargar_geih.py`.
- `audit/` completo, **como pipeline principal de cifras del brief**: es independiente, más corto, se valida contra el DANE y ya reproduce todo lo que va al brief. Convertir `comun.py` en el módulo de constantes (SMMLV, 23 ciudades, deflactor) y añadir un `run_all.py` que encadene `a00 → a11 → a99`.
- `src/01_build_panel.py`: correcto. Puede archivarse si `audit/a00` lo reemplaza; si se conserva, documentarlo.
- `src/08_audit_keys_education.py`: anexo de calidad de datos (llaves, crudo vs. panel, informante).
- `src/09_sample_vs_recording.py`: solo como antecedente; su contenido útil está replicado en `audit/a04` y `a07`. Si se conserva, partirlo en 3 módulos y quitar las rutas absolutas.

**Archivar** (mover a `archive/` con un README que explique por qué):
- `src/02` (bloque de horas, sección B de $1.449.169 y Shapley viejo; lo vigente está en `audit/a02`–`a03`, `a08`).
- `src/03` (lo vigente está en `audit/a06`).
- `src/04` (lo vigente está en `audit/a05`).
- `src/05` entero.
- `src/06` (replicado en `audit/a10`).
- `src/07` (su única pieza necesaria, el panel 2022–23, ya no hace falta: `audit/a00` carga 2022 desde los crudos).
- `src/make_editorial_charts.py`: rehacer los gráficos desde `audit/resultados/`. Eliminar `fig03` y `fig04`, actualizar `fig01` (añadir el repesado) y quitar el panel de independientes de `fig05`.
- `outputs/summary_report.md`, `revision_externa_resultados.md`, `revision_horas_celdas_resultados.md`, `revision_celdas_demograficas_resultados.md` y `07_resumen_transicion_demografica.md`: históricos, con cifras descartadas.

**Otros:**
- Añadir `pyproject.toml`/`requirements.txt` (hoy el entorno solo existe en `.venv`).
- Copiar el brief v1 (HTML/PDF), `Recuadro_1.pdf` y la documentación del DANE (diccionarios, formulario, manual) desde Descargas a `docs/fuentes/`.
- `data/external/anex-IPC-oct2026.xlsx` no lo usa ningún script.
- Añadir una nota técnica en el brief: los EE no incorporan el diseño muestral (la GEIH pública no trae las UPM), y no hay corrección por pruebas múltiples, por lo que se privilegian los rangos y las conclusiones de signo.

## 7. Pendientes y limitaciones

- **Diferencia no explicada:** ocupados/PET en las 200 celdas sin educación (+4,57 en `src/09` vs. +4,25 en la réplica). No es significativa en ninguna versión; no cambia la conclusión.
- **Kitagawa del informante:** no replicada; se recomienda retirarla de la ficha.
- **Errores estándar:** sin UPM ni estratos de diseño, todos los p-valores son aproximados y probablemente optimistas.
- **Supuesto del repesado:** corrige lo observable (edad, sexo, dominio, educación, estrato, vivienda, tarjeta); si el cambio de muestra de 2026 también movió variables no observadas dentro de esas celdas, queda un sesgo residual. El paso del raking edu + estrato al ampliado movió la vara 0,24 pp, lo que sugiere que ese residuo es acotado.
- **Respuesta del DANE** sobre el cambio de muestra urbana de 2026-01: pendiente.
