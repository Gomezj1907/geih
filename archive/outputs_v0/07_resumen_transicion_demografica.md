# Transición demográfica vs. artefacto: resumen

## 1. Veredicto

**En palabras simples:** La caída de la población en edad de trabajar de las celdas más expuestas al salario mínimo en 2026 no es solo envejecimiento poblacional ni un ajuste repentino de los factores de expansión del DANE: en 2026 aparece un salto abrupto en el nivel educativo reportado por adultos mayores de 30 años (menos personas reportan tener hasta bachillerato y más reportan educación superior), lo que apunta a un **artefacto de la encuesta** mezclado con una tendencia demográfica gradual de fondo.

| Test 1 ($\beta$) | Test 2 (adultos / descomposición) | Conclusión | ¿Aplica? |
| :--- | :--- | :--- | :--- |
| $\approx 0$ | adultos estables; cambio solo en jóvenes | Transición demográfica | No |
| $< 0$ | adultos estables; salto en el término demográfico | Actualización de proyecciones o factores | No |
| **$< 0$** | **salto en la educación de los adultos** | **Artefacto de la encuesta** | **Sí (fila aplicable)** |

**Justificación:** Se marca la **tercera fila (Artefacto de la encuesta)** porque se cumplen simultáneamente sus dos condiciones, mientras que se descarta un salto discreto en proyecciones/`FEX_C18` en enero de 2026:
1. **Test 1 ($\beta < 0$ con quiebre en 2026):** Aunque la tendencia lineal por celda absorbe 35%–48% de la caída en `log(PET 18+)` ($\beta$ pasa de $-0{,}2395$, $p = 0{,}033$ a $-0{,}1554$, $p = 0{,}066$ con control de Ley 2101; o de $-0{,}1994$ a $-0{,}1042$, $p = 0{,}022$ sin ese control), persiste un **salto discreto negativo en 2026T1** de $-0{,}2596$ ($p = 0{,}011$) por encima de la tendencia pre-2026 (prueba conjunta `2026T1–T3`: $F = 5{,}07$, $p = 0{,}003$).
2. **Test 2a (salto en la educación de adultos 30+):** Dentro de cohortes fijas que ya tenían 30+ años en 2022 (y 30–65 años en particular), la proporción con $\le$ bachillerato no venía bajando entre 2022 y 2025 ($\theta = +0{,}215\text{ pp/año}$, $p = 0{,}006$) y cae de golpe **$-1{,}328\text{ pp}$ en 2026** ($p < 0{,}001$; **$-1{,}551\text{ pp}$** en adultos 30–65, $p < 0{,}001$). En cambio, los jóvenes de 18–28 años en 2022 muestran una tendencia educativa suave ($\theta = -0{,}575\text{ pp/año}$, $p = 0{,}045$) sin quiebre en 2026 ($+0{,}112\text{ pp}$, $p = 0{,}817$).
3. **Test 2b y 2c (composición educativa vs. factores `FEX_C18`):** En la descomposición exacta de `src/06` (`2024T1–2026T3`, $\Delta \log\text{PET} = -0{,}2042$), el **60,6%** vive en cambios de composición educativa dentro de los mismos estratos (`edad × sexo × dominio`) y el **39,4%** en el término demográfico; al incluir tendencias lineales por celda, el componente demográfico desaparece a cero ($-0{,}0120$, $p = 0{,}635$; **4,7%**) y el **95,3%** restante proviene del salto educativo dentro de los estratos ($-0{,}2455$, $p = 0{,}021$). Además, la serie mensual de `FEX_C18` no muestra ningún salto anómalo en enero de 2026 ($+0{,}14\%$ mensual, $z = +0{,}09$) ni correlación entre los saltos de enero y `Bite_2025` ($r = -0{,}095$, $p = 0{,}658$). Esto también explica por qué el placebo 2024→2025 daba nulo ($+0{,}06$, $p = 0{,}55$): el cambio de composición educativa en adultos ocurrió específicamente en 2026.

---

## 2. Datos y validación

**En palabras simples:** Se amplió la base de microdatos desde enero de 2022 bajo el mismo marco censal de 2018 y se comprobó que reproduce con exactitud milimétrica las cifras oficiales de ocupados y desempleo publicadas por el DANE para 2022 y 2023.

- **Cobertura temporal y tamaño muestral:** 57 meses continuos (`2022-01` a `2026-09`, 19 trimestres `2022T1–2026T3`) bajo el marco CNPV 2018 (sin usar 2021 ni años previos). El panel separado de 2022–2023 ([geih_panel_2022_2023_demo.parquet](file:///c:/dev/geih/outputs/processed/geih_panel_2022_2023_demo.parquet)) suma `1.780.261` registros totales; al unirlo con [geih_panel.parquet](file:///c:/dev/geih/outputs/processed/geih_panel.parquet) se obtiene una muestra consolidada de **`2.982.795` observaciones en PET 18+** (`93` celdas demográficas idénticas a `src/06`, `1.767` celdas-trimestre).
- **Validación DANE 2022–2023** ([07_validation_2022_2023.csv](file:///c:/dev/geih/outputs/tables/07_validation_2022_2023.csv)):
  - **Ocupados (trimestre móvil `2022-03` a `2023-12` vs. [anex-GEIHEISS-jul-sep2026.xlsx](file:///c:/dev/geih/data/external/anex-GEIHEISS-jul-sep2026.xlsx)):** diferencia máxima absoluta de **`0,0000k`** personas.
  - **Tasas anuales oficiales (Total Nacional):** 2022 con `TD = 11,21%` (DANE: `11,2%`), `TO = 56,50%` (DANE: `56,5%`), `TGP = 63,63%` (DANE: `63,6%`); 2023 con `TD = 10,16%` (DANE: `10,2%`), `TO = 57,62%` (DANE: `57,6%`), `TGP = 64,14%` (DANE: `64,1%`).
- **Hallazgos de esquema / limpieza:** La columna `PT` no viene en los archivos de Características Generales de 2022-01 (no se necesita porque cada fila del módulo es una persona de la población total) y el código `P3042` mantiene exactamente los valores `1..13` y `99` en los cinco años. En `log(AsalPriv)`, 2 de 1.767 celdas-trimestre (`universitaria|60+|M|rural` en `2024T4` y `2025T4`) tienen `0` asalariados privados, quedando `1.765` observaciones válidas.

---

## 3. Test 1: tendencia o quiebre

**En palabras simples:** Cuando se descuenta la tendencia propia de cada grupo demográfico desde 2022, desaparece por completo la supuesta ganancia en asalariados privados sobre población, mientras que la contracción poblacional (`log PET`) de las celdas expuestas se atenúa a la mitad pero conserva un brinco abrupto al comenzar 2026.

Tabla de $\beta$ sobre `Bite_2025_emp × Post_2026` (WLS ponderado por `PET 2025`, EE agrupados por las 93 celdas; tablas completas en [07_test1_twfe_trends.csv](file:///c:/dev/geih/outputs/tables/07_test1_twfe_trends.csv) y [07_test1_event_study.csv](file:///c:/dev/geih/outputs/tables/07_test1_event_study.csv)):

| Variable dependiente | Ventana | Control Ley 2101 | Sin tendencias $\beta$ (EE; $p$) | Con tendencias $\lambda_c \cdot t$ $\beta$ (EE; $p$) | Cambio al añadir tendencias |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `log(PET 18+)` | `2024T1–2026T3` (réplica `src/06`) | Sí | **$-0{,}2042$** ($0{,}0928$; $p = 0{,}028$) | — | Referencia `src/06` |
| `log(PET 18+)` | `2022T1–2026T3` | Sí | **$-0{,}2395$** ($0{,}1126$; $p = 0{,}033$) | **$-0{,}1554$** ($0{,}0845$; $p = 0{,}066$) | Atenúa $+0{,}0842$ ($-35{,}1\%$) |
| `log(PET 18+)` | `2022T1–2026T3` | No | **$-0{,}1994$** ($0{,}0731$; $p = 0{,}006$) | **$-0{,}1042$** ($0{,}0455$; $p = 0{,}022$) | Atenúa $+0{,}0952$ ($-47{,}8\%$) |
| `log(AsalPriv)` | `2022T1–2026T3` | Sí | $+0{,}1317$ ($0{,}1549$; $p = 0{,}395$) | $-0{,}0475$ ($0{,}1345$; $p = 0{,}724$) | Cambia de signo a nulo |
| `log(AsalPriv)` | `2022T1–2026T3` | No | $-0{,}1083$ ($0{,}0872$; $p = 0{,}214$) | $-0{,}1575$ ($0{,}1466$; $p = 0{,}283$) | Permanece nulo |
| `AsalPriv / PET` (pp) | `2022T1–2026T3` | Sí | **$+9{,}7527$** ($2{,}6870$; $p = 0{,}0003$) | **$+1{,}3470$** ($2{,}2848$; $p = 0{,}555$) | Colapsa $-86{,}2\%$ a nulo |
| `AsalPriv / PET` (pp) | `2022T1–2026T3` | No | **$+6{,}4228$** ($1{,}7839$; $p = 0{,}0003$) | $-2{,}1921$ ($1{,}3146$; $p = 0{,}095$) | Se revierte / anula |

**Estudio de eventos (`log PET 18+`, base `2025T4`):**
- Pendiente lineal pre-2026 (`2022T1–2025T4`): $-0{,}0091$ por trimestre ($-0{,}0363$/año; $p = 0{,}343$).
- **Salto en `2026T1` sobre la tendencia extrapolada:** **$-0{,}2596$** (EE $0{,}1020$; **$p = 0{,}011$**); en `2026T3` es $-0{,}1828$ ($p = 0{,}013$). La prueba conjunta de que los tres trimestres de 2026 caen sobre la tendencia previa se rechaza con $F = 5{,}07$ (**$p = 0{,}0027$**). (Sin control de Ley 2101: salto `2026T1` $= -0{,}1723$, $p = 0{,}0019$; $F = 6{,}52$, $p = 0{,}0005$).
- En contraste, `AsalPriv/PET` traía una pendiente alcista pre-2026 de $+0{,}8969\text{ pp/trim}$ ($+3{,}59\text{ pp/año}$, $p = 0{,}0027$) y **no muestra ningún salto en 2026** ($+0{,}87\text{ pp}$ en `2026T1`, $p = 0{,}802$; prueba conjunta $F = 1{,}90$, $p = 0{,}135$).
- Gráfico de soporte: [07_test1_event_study_pet.png](file:///c:/dev/geih/outputs/charts/07_test1_event_study_pet.png).

---

## 4. Test 2: cohortes y composición

**En palabras simples:** Los adultos que ya habían terminado su ciclo escolar muestran un desplome educativo repentino en 2026 que no debería existir demográficamente, mientras que los pesos poblacionales (`FEX_C18`) no dan ningún salto en enero de 2026; además, más del 60%–95% de la caída relativa en el tamaño de las celdas viene de ese cambio educativo dentro de los mismos grupos de edad, sexo y dominio.

### 4a. Pseudo-cohortes (`ene.–sep. 2022–2026`)
- **Regla de fusión y muestra:** Se agruparon los años de nacimiento aproximados (`año − P6040`) en bandas de 3 años × sexo × dominio (`120` cohortes iniciales: `96` de adultos 30+ en 2022 con nacimiento $\le 1992$, y `24` de jóvenes 18–28 en 2022 con nacimiento `1994–2004`; se excluyen nacidos en `1993` [29 años en 2022] y `>2004` [menores de 18 en 2022]). Las `120` cohortes superan `n >= 250` en todos los años (`0` fusiones necesarias; mínimo observado `n = 594`, mediana `2.120`). Tablas: [07_test2a_pseudocohorts.csv](file:///c:/dev/geih/outputs/tables/07_test2a_pseudocohorts.csv) y [07_test2a_pseudocohorts_reg.csv](file:///c:/dev/geih/outputs/tables/07_test2a_pseudocohorts_reg.csv).
- **Resultados de $s_{gt} = \mu_g + \theta \cdot t + \beta \cdot \text{Post}_{2026} + \varepsilon_{gt}$ (ponderado por PET 2022, EE por cohorte):**
  - **Adultos 30+ en 2022 (`96` cohortes):** $\theta = +0{,}215\text{ pp/año}$ (EE $0{,}079$, $p = 0{,}0063$) y **$\beta_{2026} = -1{,}328\text{ pp}$** (EE $0{,}252$, **$p = 1{,}38 \times 10^{-7}$**). La media ponderada con $\le$ bachillerato pasó de `73,60%` (2022) y `74,32%` (2025) a **`72,99%` (2026)**. (Sin ponderar: $\beta_{2026} = -0{,}982\text{ pp}$, $p = 3{,}0 \times 10^{-5}$).
  - **Subgrupos adultos:** El salto se concentra en **adultos de 30–65 años en 2022** (`72` cohortes: $\theta = +0{,}257\text{ pp/año}$, $p = 0{,}005$; **$\beta_{2026} = -1{,}551\text{ pp}$**, $p = 6{,}5 \times 10^{-8}$), mientras que en **66+ años** (`24` cohortes) es nulo ($\theta = +0{,}013$, $p = 0{,}903$; $\beta_{2026} = -0{,}268\text{ pp}$, $p = 0{,}427$).
  - **Jóvenes 18–28 en 2022 (`24` cohortes):** $\theta = -0{,}575\text{ pp/año}$ (EE $0{,}287$, $p = 0{,}0455$) y **$\beta_{2026} = +0{,}112\text{ pp}$** (EE $0{,}486$, **$p = 0{,}817$**). Su participación baja de forma continua de `60,40%` (2022) a `58,46%` (2025) y `57,78%` (2026).
- Gráfico: [07_test2a_pseudocohorts.png](file:///c:/dev/geih/outputs/charts/07_test2a_pseudocohorts.png).

### 4b. Descomposición exacta $\Delta\log\text{PET}_c = \Delta\log\text{PET}_{\text{edad}\times\text{sexo}\times\text{dom}} + \Delta\log s^{\text{educ}}_{c|\text{edad}\times\text{sexo}\times\text{dom}}$
Resultados en [07_test2b_decomposition.csv](file:///c:/dev/geih/outputs/tables/07_test2b_decomposition.csv) (aditividad verificada a $< 10^{-10}$):
- **Réplica exacta TWFE `src/06` (`2024T1–2026T3`, con Ley 2101, sin tendencias):**
  - Total: **$-0{,}2042$** ($p = 0{,}0277$)
  - Término demográfico (`edad×sexo×dom`): **$-0{,}0805$** ($p = 0{,}0019$) $\rightarrow$ **`39,4%`** del efecto.
  - Término de composición educativa (`s_educ`): **$-0{,}1237$** ($p = 0{,}1802$) $\rightarrow$ **`60,6%`** del efecto.
- **Misma descomposición añadiendo tendencias por celda (`2024T1–2026T3`):**
  - Total: **$-0{,}2575$** ($p = 0{,}0194$) = Demográfico **$-0{,}0120$** ($p = 0{,}635$, **`4,7%`**) + Composición educativa **$-0{,}2455$** ($p = 0{,}0208$, **`95,3%`**).
- **Panel extendido `2022T1–2026T3` con tendencias por celda:**
  - Total: **$-0{,}1554$** ($p = 0{,}0659$) = Demográfico **$+0{,}0249$** ($p = 0{,}282$, **`-16,0%`**) + Composición educativa **$-0{,}1802$** ($p = 0{,}0164$, **`116,0%`**).
- **Corte transversal `ene.–sep. 2025 → 2026`:** Total $-0{,}1626$ ($p = 0{,}003$) = Demográfico $-0{,}0459$ (`28,2%`, $p = 0{,}044$) + Educativo $-0{,}1167$ (`71,8%`, $p = 0{,}034$) [con Ley 2101: $-0{,}2189 = -0{,}0673$ (`30,8%`) $+ -0{,}1515$ (`69,2%`)].

### 4c. Factores de expansión (`FEX_C18`, `2022-01` a `2026-09`)
Resultados en [07_test2c_fex_jumps.csv](file:///c:/dev/geih/outputs/tables/07_test2c_fex_jumps.csv) y gráfico [07_test2c_fex_series.png](file:///c:/dev/geih/outputs/charts/07_test2c_fex_series.png):
- **¿Hay salto en enero de 2026?** **No.** En `PT Total`, el cambio mensual de enero de 2026 fue `+0,0823%` (prácticamente idéntico a ene-2023 `+0,0902%`, ene-2024 `+0,0864%` y ene-2025 `+0,0846%`; exceso `+0,0009 pp`, $z = +0{,}20$). En `PET 18+ Total`, enero de 2026 creció `+0,1356%` (exceso `+0,0187 pp`, $z = +0{,}09$; prueba estacional de quiebre en ene-2026: $-0{,}0014$, $p = 0{,}167$).
- **Por edad y dominio:** Ningún grupo de edad (`18–28`, `29–44`, `45–59`, `60+`) presenta salto estacional significativo en enero de 2026 ($p \ge 0{,}306$ en todos). Lo que sí muestran los `FEX_C18` es la **tendencia demográfica continua** de 57 meses: `60+` crece a índice `119,1` (`2022-01 = 100`) y `18–28` baja a `94,9`.
- **Correlación en los 24 estratos (`edad×sexo×dom`) contra `Bite_2025_emp`:** El salto de enero de 2026 no correlaciona con `Bite_2025` ($r = -0{,}095$, $p = 0{,}658$; salto estacional $r = +0{,}066$, pendiente WLS $p = 0{,}817$). Solo el cambio acumulado interanual (`ene.–sep. 2025→2026`) correlaciona negativamente ($r = -0{,}380$, $p = 0{,}030$ ponderado), reflejando esa pendiente demográfica multianual.

---

## 5. Descriptivo en tasas

**En palabras simples:** Entre 2025 y 2026 la tasa de ocupación de las personas con hasta bachillerato en realidad **subió** (`+0,27 pp`), por lo que la pérdida de `75,4 mil` ocupados de ese grupo proviene enteramente de que su población estimada encogió en `280,3 mil` personas, mientras que la población con educación superior se disparó en `828,8 mil`.

Cifras de enero–septiembre (`2022–2026`, niveles en miles; tablas completas para PET 15+ y PET 18+ en [07_descriptivo_tasas_2022_2026.csv](file:///c:/dev/geih/outputs/tables/07_descriptivo_tasas_2022_2026.csv) y [07_descomposicion_75k.csv](file:///c:/dev/geih/outputs/tables/07_descomposicion_75k.csv)):

| Grupo (PET 15+, ene.–sep.) | `PET 2022` (k) | `PET 2025` (k) | `PET 2026` (k) | `OCI/PET 2022` | `OCI/PET 2025` | `OCI/PET 2026` | `AsalPriv/PET 2025` | `AsalPriv/PET 2026` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **$\le$ Bachillerato (`P3042 1–6`)** | 27.875,9 | 28.656,4 | 28.376,1 | 52,60% | 54,73% | **55,00%** | 20,67% | **20,80%** |
| — Primaria (`1–3`) | 10.258,8 | 10.148,2 | 9.809,8 | 48,99% | 49,66% | 49,06% | 10,08% | 9,65% |
| — Bachillerato (`4–6`) | 17.617,1 | 18.508,2 | 18.566,3 | 54,70% | 57,51% | 58,15% | 26,48% | 26,69% |
| **Superior (`P3042 7–13`)** | 11.051,9 | 11.949,2 | 12.778,1 | 65,21% | 66,56% | **66,96%** | 38,01% | 37,74% |
| — Técnica (`7–9`) | 4.226,8 | 4.612,6 | 4.717,0 | 63,25% | 65,57% | 65,74% | 39,71% | 39,76% |
| — Universitaria (`10–13`) | 6.825,1 | 7.336,6 | 8.061,0 | 66,42% | 67,19% | 67,66% | 36,94% | 36,56% |
| **Jóvenes `18–28` años** | 8.924,4 | 8.600,6 | 8.580,7 | 54,28% | 57,13% | **57,36%** | 33,28% | **33,43%** |
| **Total Nacional (PET 15+)** | 38.928,9 | 40.605,7 | 41.154,2 | 56,18% | 58,21% | 58,72% | 25,77% | 26,06% |

**Descomposición exacta del cambio en ocupados con $\le$ bachillerato (`ene.–sep. 2025 → 2026`, PET 15+):**
- Cambio total en ocupados ($\Delta\text{OCI}$): **`−75,40k`** (`15.683,51k → 15.608,11k`, idéntico al `−75,4k` de `src/03`).
- **Efecto población** ($\Delta\text{PET} \times \text{tasa}_{2025} = -280{,}27\text{k} \times 54{,}73\%$): **`−153,39k`** (**203,4%** de la caída neta).
- **Efecto tasa** ($\Delta\text{tasa} \times \text{PET}_{2026} = +0{,}275\text{ pp} \times 28.376{,}1\text{k}$): **`+77,99k`** (**−103,4%**, compensa la mitad de la reducción poblacional).
- *(En PET 18+, $\Delta\text{OCI} = -81{,}42\text{k} = -139{,}45\text{k}$ de efecto población $+ 58{,}03\text{k}$ de efecto tasa).* En cambio, en educación superior los `+601,67k` nuevos ocupados vienen en un **91,7%** (`+551,71k`) de expansión de la PET universitaria (`+724,4k` en `PET 2025→2026`, $+9{,}87\%$) frente a solo `+8,3%` (`+49,96k`) por mejora de su tasa de ocupación.

---

## 6. Frases listas para el brief

**En palabras simples:** Estas frases traducen la evidencia estadística a un lenguaje directo y verificable para el texto del *policy brief*.

1. «La aparente pérdida de `75,4 mil` empleos entre trabajadores con educación hasta bachillerato (`2025→2026`) no refleja menor probabilidad de trabajar —de hecho, su tasa de ocupación subió `+0,27 puntos porcentuales` (de `54,7%` a `55,0%`)—, sino una reducción de `280,3 mil` personas en el tamaño poblacional estimado para ese grupo (`−153,4 mil` ocupados por efecto población frente a `+78,0 mil` ganados por tasa).»
2. «Al seguir exactamente a las mismas generaciones adultas de `30 a 65 años` entre 2022 y 2026, el porcentaje con educación hasta bachillerato se mantuvo estable hasta 2025 y cayó súbitamente `−1,55 puntos porcentuales` en 2026 ($p < 0{,}001$), un cambio improbable en cohortes que ya terminaron su escolaridad.»
3. «Al descontar la tendencia demográfica propia de cada grupo desde 2022, desaparece tanto el efecto negativo sobre el empleo asalariado privado en niveles como el aparente incremento en su participación sobre la población (`+9,75 pp` cae a `+1,35 pp`, $p = 0{,}56$), confirmando que la señal de `log(empleo)` en celdas demográficas mezclaba contracción poblacional y reclasificación educativa de 2026.»

---

## 7. Limitaciones y pendientes

**En palabras simples:** Todavía no sabemos qué cambió exactamente en la recolección o imputación del nivel educativo (`P3042`) en 2026, ni hemos comprobado qué pasa con el empleo y los ingresos cuando se elimina la educación de la definición de las celdas.

- **Limitaciones:**
  1. Los microdatos públicos (`CARACTER`) no permiten distinguir si el salto educativo de 2026 en adultos `30–65` proviene de un cambio en el cuestionario/capacitación en campo, de un cambio en la muestra rotativa (sesgo de respuesta o marco muestral de segmentos) o de un ajuste interno de calibración/imputación del DANE.
  2. El panel 2022–2026 aquí construido no incluye deflactores ni horas trabajadas para 2022–2023, por lo que no reestimó la primera etapa salarial en la ventana completa de 19 trimestres.
  3. En la cohorte de jóvenes `18–28`, al exigir observación en los cinco años (`2022–2026`), la banda más joven (`2003–2004`) abarca dos años de nacimiento en lugar de tres y excluye a quienes cumplieron 18 años después de 2022.
- **Pendientes recomendados:**
  1. **Auditar el salto de `P3042` en 2026:** revisar mes a mes (`2025-01` a `2026-09`) qué códigos exactos de `P3042` (`1–3` vs. `4–6` vs. `10–13`) y qué ciudades/dominios concentran la caída de `−1,55 pp` en adultos `30–65`, y cruzar con `P3043` (diploma obtenido) y `P6170` (estudia actualmente).
  2. **Prueba de robustez sin educación (`edad × sexo × dominio`):** reestimar la primera etapa salarial y los efectos sobre `OCI/PET`, `AsalPriv/PET` e informalidad en las `24` celdas que **no** condicionan en `P3042`, donde `PET` evoluciona suavemente y no sufre el salto educativo de 2026.
  3. **Revisar si en `src/05`–`src/06` conviene reportar solo tasas (`OCI/PET` y `AsalPriv/PET`) con tendencias por celda**, evitando `log(nivel)` como resultado principal en el *policy brief*.
