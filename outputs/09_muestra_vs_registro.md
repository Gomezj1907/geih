# Muestra vs. registro: el salto educativo de 2026

> Script reproducible consolidado: [09_sample_vs_recording.py](file:///c:/dev/geih/src/09_sample_vs_recording.py)

---

## 1. Veredicto

**En palabras simples:** El salto educativo de enero de 2026 no es estacionalidad ni un error de anotación de la educación: en las 23 ciudades entraron a la encuesta hogares de mayor estrato, mejor vivienda, mayor acceso financiero y más cargos directivos y profesionales, pero los 6 resultados centrales del *policy brief* sobreviven casi intactos al reponderar 2026 con la estructura educativa y de estrato de 2025.

- **¿Estacionalidad? No.** En `2022–2025`, todos los saltos ponderados diciembre$\rightarrow$enero en adultos de 35–60 años fueron positivos o prácticamente nulos (`+0,44`, `+0,55`, `−0,20 pp` Nacional; `+0,94`, `+1,17`, `+0,44 pp` en 23 ciudades). En enero de 2026 cae **`−2,82 pp` Nacional** ($z = -2{,}05$ ponderado; **$-3{,}67\text{ pp}$, $z = -4{,}93$ sin ponderar**) y **`−3,05 pp` en 23 ciudades** ($z = -1{,}82$ ponderado; **$-4{,}92\text{ pp}$, $z = -5{,}29$ sin ponderar**). Ningún mes de 2026 entra en el rango mínimo–máximo `2022–2025` en Total Nacional ni en 23 ciudades sin ponderar, y 8 de 9 meses en 23 ciudades ponderado quedan estrictamente por debajo del mínimo histórico de `2022–2025`.
- **¿A (registro), B (muestra) o mezcla? B — Cambio de muestra urbana en enero de 2026** (con posible compresión salarial simultánea por el alza de `+23%` del SMMLV en la mediana universitaria).
  - **Evidencia decisiva:** el quiebre de `2026-01` aparece simultáneamente en variables **completamente independientes del capítulo de educación**: en las 23 ciudades saltan estrato 4–6 (`+3,28 pp` pond., $t = +5{,}02$; **`+4,21 pp` sin pond., $t = +8{,}68$**, *sup-Wald* `2026-01`), vivienda en apartamento (`+2,53 pp` pond.; `+4,24 pp` sin pond.), tenencia propia (`+2,26 pp` pond., *sup-Wald* `2026-01`), pisos y cuartos, tarjeta de crédito (`+2,07 pp`, $t = +6{,}57$, *sup-Wald* `2026-01`), crédito de vivienda (`+2,20 pp`, $t = +4{,}60$), salud subsidiada (`−1,26 pp` pond.; `−2,61 pp` sin pond.), ocupaciones `CIUO-08 GG 1–3` (`+3,33 pp` pond., $t = +5{,}13$; **`+4,22 pp` sin pond., $t = +9{,}31$**) y diplomas universitarios/posgrado `P3043` (`+3,52 pp`, $t = +7{,}05$, *sup-Wald* `2026-01`), mientras los semestres aprobados (`9,46`) y el `% sin título` en `P3042 == 10` (`11,98% → 11,86%`) permanecen planos. El hecho de que casi todo salto sea **más grande en las series no ponderadas** que en las ponderadas confirma que cambió la composición física de la muestra entrevistada y que los factores `FEX_C18` solo amortiguaron parcialmente el cambio.
- **¿Sobreviven los resultados centrales del brief al repesado?** **Sí**, salvo el incremento agregado de independientes cotizantes que se reduce a la mitad (`+171,7k → +82,6k..+90,5k`, manteniendo signo y significancia en DFL):

| Resultado central del brief | Original (`FEX_C18`) | DFL-Edu (3 dom.) | Raking Edu + Estrato | ¿Sobrevive? |
| :--- | :---: | :---: | :---: | :---: |
| **1. Vara fija** (`< $1.423.500` dic. 2025, ene.–sep.) | `44,91% → 38,71%` (`−6,20 pp`, $p<0{,}0001$) | `−5,44 pp` (`87,6%`, $p<0{,}0001$) | `−5,40 pp` (`87,0%`, $p<0{,}0001$) | **Sí** (mismo signo, $p<0{,}0001$, retiene `87%–88%`) |
| **2. Mediana ingreso real** (dic. 2025, prom. mensual) | `$1,435M → $1,655M` (`+$219,8k`) | `+$213,0k` (`−3,1%`) | `+$213,0k` (`−3,1%`) | **Sí** (cambia solo `−3,1%`; agrupada `−1,2%`) |
| **3. `% < SMMLV vigente`** (`< 100%` estricto / `< 95%`) | `+3,71 pp` / `+0,94 pp` (`p<0,001`) | `+4,67 pp` / `+1,80 pp` (`p<0,0001`) | `+4,79 pp` / `+1,88 pp` (`p<0,0001`) | **Sí, se refuerza** (`+26%` a `+29%` más incumplimiento; el `−0,91 pp` de `exact_lt` pasa a `0,00 pp`) |
| **4. Bunching formal** (`$2,15M / $2,50M / $2,80M`) | `−700,2k / −136,8k / −171,5k` | `−693,0k / −143,8k / −185,3k` | `−685,0k / −134,0k / −175,0k` | **Sí** (`<2,2%` de cambio en `$2,15M`; NS en `$2,50M/$2,80M`) |
| **5. Celdas SIN educación** (`200` celdas, TWFE `src/06`) | Salario/h `+0,165` (`p=0,138`); TO `+4,57 pp` (`p=0,128`) | Salario/h **`+0,218` (`p=0,049`)**; TO `+4,58 pp` (`p=0,123`) | Salario/h `+0,183` (`p=0,115`); TO `+4,54 pp` (`p=0,135`) | **Sí** (salario positivo, sin caída en TO) |
| **6. Independientes cotizantes / PET** | Celdas: `+0,92 pp` (`p=0,375`) \| Agregado: **`+171,7k`** (`p<0,0001`) | Celdas: `+0,81 pp` (`p=0,399`) \| Agregado: **`+90,5k`** (`p=0,029`) | Celdas: `+0,52 pp` (`p=0,581`) \| Agregado: **`+82,6k`** (`p=0,053`) | **Nulo en celdas / Parcial en agregado** (`−47%` a `−52%`) |

---

## 2. Estacionalidad (2022–2026)

**En palabras simples:** A lo largo de casi cinco años (57 meses desde enero de 2022), nunca había ocurrido una caída como la de enero de 2026: todos los eneros previos subieron o quedaron estables, y prácticamente todo 2026 se sitúa fuera de la banda histórica 2022–2025.

Tablas y gráfico: [09_p1_seasonality_2022_2026.csv](file:///c:/dev/geih/outputs/tables/09_p1_seasonality_2022_2026.csv), [09_p1_annual_summary_dec_jan.csv](file:///c:/dev/geih/outputs/tables/09_p1_annual_summary_dec_jan.csv) y [09_p1_seasonality_2022_2026.png](file:///c:/dev/geih/outputs/charts/09_p1_seasonality_2022_2026.png).

### 2.1 Saltos diciembre $\rightarrow$ enero y $z$-score frente a la volatilidad mensual 2022–2025 ($N = 47$ cambios mensuales)

| Serie (adultos 35–60, `% <= bachillerato`) | `2022→23` | `2023→24` | `2024→25` | **`2025→26`** | DE $\Delta_m$ (`22–25`) | $z$-score `2025→26` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Total Nacional — Ponderado (`FEX_C18`)** | `+0,44 pp` | `+0,55 pp` | `−0,20 pp` | **`−2,82 pp`** | `1,35 pp` | **`−2,05`** |
| **Total Nacional — Sin ponderar** | `−0,22 pp` | `−1,57 pp` | `+0,39 pp` | **`−3,67 pp`** | `0,74 pp` | **`−4,93`** |
| **23 Ciudades — Ponderado (`FEX_C18`)** | `+0,94 pp` | `+1,17 pp` | `+0,44 pp` | **`−3,05 pp`** | `1,65 pp` | **`−1,82`** |
| **23 Ciudades — Sin ponderar** | `+0,35 pp` | `−1,01 pp` | `+1,44 pp` | **`−4,92 pp`** | `0,93 pp` | **`−5,29`** |

### 2.2 Resumen anual y cruce con el rango `[mín., máx.]` de `2022–2025`

| Serie | Promedio `2022–2025` | Rango `2022–2025` `[mín., máx.]` | Promedio `2026` (9m) | Rango `2026` `[mín., máx.]` | ¿Algún mes 2026 entra en `2022–2025`? |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Nacional (pond.)** | `71,02%` (`71,91 / 71,10 / 70,61 / 70,46`) | `[69,29%, 73,56%]` | **`67,93%`** | `[66,93%, 68,93%]` | **No** (`máx 2026 − mín 22–25 = −0,35 pp`) |
| **Nacional (sin pond.)** | `69,57%` (`70,43 / 69,90 / 68,91 / 69,05`) | `[68,11%, 71,02%]` | **`66,13%`** | `[65,29%, 66,73%]` | **No** (`brecha = −1,38 pp`) |
| **23 Ciudades (pond.)** | `60,25%` (`61,21 / 60,10 / 59,64 / 60,04`) | `[57,51%, 62,93%]` | **`56,40%`** | `[54,39%, 57,52%]` | **Solo `2026-01`** por `+0,003 pp` (`57,518%` vs. `57,515%` en `2025-06`); **8/9 meses** debajo |
| **23 Ciudades (sin pond.)** | `64,30%` (`65,12 / 64,43 / 63,39 / 64,26`) | `[62,40%, 66,16%]` | **`60,03%`** | `[59,23%, 60,83%]` | **No** (`brecha = −1,57 pp`) |

![Serie de estacionalidad 2022-2026 y saltos diciembre a enero](file:///c:/dev/geih/outputs/charts/09_p1_seasonality_2022_2026.png)

---

## 3. Indicadores socioeconómicos

**En palabras simples:** Al cruzar el módulo de vivienda y hogar —que no tiene nada que ver con educación— contra los mismos adultos de 35–60 años, en enero de 2026 aparecen en las 23 ciudades hogares de estrato más alto, más apartamentos, mejores pisos, más cuartos, mayor vivienda propia, menos régimen subsidiado y bastante más tenencia de tarjetas y créditos.

Tablas y gráfico: [09_p2a_socioecon_monthly.csv](file:///c:/dev/geih/outputs/tables/09_p2a_socioecon_monthly.csv), [09_p2a_socioecon_breaks.csv](file:///c:/dev/geih/outputs/tables/09_p2a_socioecon_breaks.csv) y [09_p2a_socioecon_23cities.png](file:///c:/dev/geih/outputs/charts/09_p2a_socioecon_23cities.png).

### 3.1 Diccionario de variables y estabilidad del cuestionario (`Datos del hogar y la vivienda`)
- Emparejamiento 1:1 exacto (`100,0%` en los 33 meses, 0 duplicados) por `(DIRECTORIO, SECUENCIA_P)` sobre adultos 35–60 de `geih_panel.parquet`.
- Variables utilizadas: **estrato** (`P4030S1A1`, válidos `1–6`), **tipo de vivienda** (`P4000` en 2024 $\rightarrow$ renombrada `P4005` en `2025–2026` con codificación idéntica: `1=Casa`, `2=Apartamento`), **paredes** (`P4010==1` bloque/ladrillo), **pisos** (`P4020 in {4,5,6}` baldosa/vinilo/madera pulida/mármol), **cuartos** (`P5000`), **tenencia** (`P5090 in {1,2}` propia, `==3` arriendo), **régimen de salud** (`P6100` en *Características generales*: `1=contributivo`, `2=especial`, `3=subsidiado`), **servicios públicos** (`P4030S1`–`S5`) y **productos financieros estables `2024–2026`** (`P5222S1` cta. corriente, `S3` CDT, `S4` crédito vivienda, `S5` crédito vehículo, `S6` tarjeta de crédito, `S7` crédito consumo; *nota:* en `2025-01` el DANE introdujo `P5222S11` billetera digital, afectando el nivel 2024$\rightarrow$2025 de `S2`, `S8` y `S9`, pero `S1–S10` no tuvieron cambios entre 2025 y 2026).

### 3.2 Escalón estructural en `2026-01` (`y_t = a + b·t + d·I(t ≥ 2026-01)`) en indicadores independientes de `P3042`

| Indicador (adultos 35–60) | 23 Ciudades (`FEX_C18`): $\Delta_{25\to26}$ \| $d_{2026-01}$ ($t$; $p$) | 23 Ciudades (Sin pond.): $\Delta_{25\to26}$ \| $d_{2026-01}$ ($t$; $p$) | Nacional (`FEX_C18`): $d_{2026-01}$ ($t$; $p$) |
| :--- | :--- | :--- | :--- |
| **Estrato 4–6** (`P4030S1A1 ∈ 4–6`) | `+2,32 pp` \| **`+3,28 pp`** ($t=+5{,}02$, $p<10^{-4}$, *sW* `2026-01`) | `+3,04 pp` \| **`+4,21 pp`** ($t=+8{,}68$, $p<10^{-4}$, *sW* `2026-01`) | **`+2,13 pp`** ($t=+4{,}07$, $p=0{,}0003$, *sW* `2026-01`) |
| **Estrato promedio** (`1–6`) | `+0,075` \| **`+0,091`** ($t=+4{,}30$, $p=0{,}0002$) | `+0,080` \| **`+0,110`** ($t=+7{,}65$, $p<10^{-4}$, *sW* `2026-01`) | **`+0,050`** ($t=+3{,}25$, $p=0{,}0028$) |
| **Estrato 1–2** (`P4030S1A1 ∈ 1–2`) | `−2,16 pp` \| `−2,58 pp` ($t=-2{,}16$, $p=0{,}039$) | `−2,58 pp` \| **`−3,51 pp`** ($t=-4{,}71$, $p=0{,}0001$) | `−1,14 pp` ($t=-1{,}12$, $p=0{,}27$) |
| **Apartamento** (`P4000/P4005 == 2`) | `+3,44 pp` \| **`+2,53 pp`** ($t=+2{,}64$, $p=0{,}013$) | `+4,88 pp` \| **`+4,24 pp`** ($t=+5{,}38$, $p<10^{-4}$) | **`+2,23 pp`** ($t=+3{,}28$, $p=0{,}0026$) |
| **Pisos baldosa/mármol/madera** | `+1,29 pp` \| **`+1,08 pp`** ($t=+2{,}68$, $p=0{,}012$) | `+1,09 pp` \| **`+0,69 pp`** ($t=+2{,}45$, $p=0{,}020$, *sW* `2026-01`) | **`+1,34 pp`** ($t=+3{,}20$, $p=0{,}0032$) |
| **Vivienda $\ge 4$ cuartos** (`P5000 >= 4`) | `+1,83 pp` \| **`+2,72 pp`** ($t=+3{,}15$, $p=0{,}0037$) | `+0,43 pp` \| **`+1,55 pp`** ($t=+2{,}69$, $p=0{,}012$, *sW* `2026-01`) | **`+1,35 pp`** ($t=+2{,}41$, $p=0{,}022$, *sW* `2026-01`) |
| **Vivienda propia** (`P5090 ∈ 1–2`) | `+0,22 pp` \| **`+2,26 pp`** ($t=+3{,}75$, $p=0{,}0008$, *sW* `2026-01`) | `+0,03 pp` \| **`+1,27 pp`** ($t=+3{,}15$, $p=0{,}0036$, *sW* `2026-01`) | **`+1,52 pp`** ($t=+3{,}35$, $p=0{,}0022$, *sW* `2026-01`) |
| **Salud contributivo** (`P6100 == 1`) | `+0,81 pp` \| `+1,02 pp` ($t=+1{,}87$, $p=0{,}071$) | `+1,86 pp` \| **`+2,08 pp`** ($t=+4{,}79$, $p<10^{-4}$) | `+0,82 pp` ($t=+1{,}63$, $p=0{,}11$) |
| **Salud subsidiado** (`P6100 == 3`) | `−0,67 pp` \| **`−1,26 pp`** ($t=-2{,}68$, $p=0{,}012$) | `−1,82 pp` \| **`−2,61 pp`** ($t=-5{,}93$, $p<10^{-4}$) | `−0,66 pp` ($t=-1{,}24$, $p=0{,}23$) |
| **Crédito vivienda** (`P5222S4`) | `+2,28 pp` \| **`+2,20 pp`** ($t=+4{,}60$, $p=0{,}0001$, *sW* `2026-01`) | `+1,90 pp` \| **`+1,75 pp`** ($t=+6{,}58$, $p<10^{-4}$, *sW* `2026-01`) | **`+1,35 pp`** ($t=+3{,}69$, $p=0{,}0009$) |
| **Tarjeta de crédito** (`P5222S6`) | `+1,95 pp` \| **`+2,07 pp`** ($t=+6{,}57$, $p<10^{-4}$, *sW* `2026-01`) | `+1,09 pp` \| **`+1,34 pp`** ($t=+5{,}51$, $p<10^{-4}$) | **`+1,36 pp`** ($t=+5{,}43$, $p<10^{-4}$, *sW* `2026-01`) |
| **Crédito consumo** (`P5222S7`) | `+4,90 pp` \| **`+4,52 pp`** ($t=+5{,}88$, $p<10^{-4}$, *sW* `2026-01`) | `+4,20 pp` \| **`+3,95 pp`** ($t=+7{,}69$, $p<10^{-4}$, *sW* `2026-01`) | **`+2,82 pp`** ($t=+5{,}13$, $p<10^{-4}$) |

*(Además, en Nacional ponderado saltan en `2026-01` paredes de bloque `+0,73 pp` [$p=0{,}015$, *sW* `2026-01`], acueducto `+1,52 pp` [$p=0{,}0008$, *sW* `2026-01`] y basuras `+1,14 pp` [$p=0{,}027$, *sW* `2026-01`].)*

![Indicadores socioeconómicos independientes de educación en 23 ciudades](file:///c:/dev/geih/outputs/charts/09_p2a_socioecon_23cities.png)

---

## 4. Ocupación

**En palabras simples:** En el módulo de Ocupados (`OCI == 1`), que se recolecta aparte, la proporción de adultos de 35–60 años en cargos directivos, profesionales y técnicos (`CIUO-08 GG 1–3`) también pega un brinco abrupto en enero de 2026 en las 23 ciudades.

Tabla y gráfico: [09_p2b_occupation_ciuo.csv](file:///c:/dev/geih/outputs/tables/09_p2b_occupation_ciuo.csv) y [09_p2b_2c_occ_diploma.png](file:///c:/dev/geih/outputs/charts/09_p2b_2c_occ_diploma.png) (Panel A).

- **23 Ciudades — Ponderado (`FEX_C18`):** `CIUO-08 GG 1–3` pasa de `33,63%` (`2024`) y `33,25%` (`2025`) a **`36,10%`** (`2026`, `+2,86 pp`), con escalón en `2026-01` de **`d = +3,330 pp`** (`EE = 0,649`, $t = +5{,}13$, $p < 0{,}0001$, $R^2 = 0{,}619$, *sup-Wald* `2026-02` $F=26{,}65$). Por subgrupo: `GG1` directivos (`d = +0,978 pp`, $p = 0{,}023$), `GG2` profesionales (`+1,82 pp` ene.–sep.; `d = +1,615 pp`, $p = 0{,}0065$), `GG3` técnicos (`d = +0,737 pp`, $p = 0{,}083$) y `GG4–9` (`d = −3,410 pp`, $p < 0{,}0001$).
- **23 Ciudades — Sin ponderar:** `GG 1–3` pasa de `29,91%` (`2024`) y `28,54%` (`2025`) a **`32,17%`** (`2026`, `+3,64 pp`), escalón en **`2026-01` de `d = +4,221 pp`** ($t = +9{,}31$, $p < 0{,}0001$, $R^2 = 0{,}800$, *sup-Wald* **`2026-01`** $F = 86{,}69$).
- **Total Nacional — Ponderado / Sin ponderar:** ponderado `25,79% → 27,19%` (`+1,39 pp`; escalón `2026-01` **`d = +1,466 pp`**, $t = +2{,}84$, $p = 0{,}008$, *sup-Wald* `2026-01`); sin ponderar `25,90% → 28,17%` (`+2,27 pp`; escalón `2026-01` **`d = +2,656 pp`**, $t = +7{,}99$, $p < 0{,}0001$, *sup-Wald* `2026-01`). **Apoya inequívocamente la hipótesis B (cambio de muestra).**

---

## 5. Nivel alcanzado vs. título y semestres

**En palabras simples:** El salto de 2026 viene acompañado de diplomas universitarios y de posgrado reales (`P3043`), mientras que el porcentaje de universitarios sin título y los semestres cursados (`P3042S1`) no cambian en absoluto, lo que descarta que se hayan anotado estudios incompletos como educación superior.

Tabla: [09_p2c_p3042_vs_p3043_semesters.csv](file:///c:/dev/geih/outputs/tables/09_p2c_p3042_vs_p3043_semesters.csv) y gráfico [09_p2b_2c_occ_diploma.png](file:///c:/dev/geih/outputs/charts/09_p2b_2c_occ_diploma.png) (Panel B).

- **23 Ciudades — `FEX_C18`:**
  - `P3042 ∈ {10–13}` (universitaria+): `26,51%` (`2024`) | `25,74%` (`2025`) $\rightarrow$ **`28,94%`** (`2026`, `+3,20 pp`), escalón `2026-01` **`d = +3,655 pp`** ($t = +6{,}72$, $p < 0{,}0001$, *sup-Wald* `2026-01`).
  - **Título obtenido `P3043 ∈ {7–10}`:** `24,47%` (`2024`) | `23,77%` (`2025`) $\rightarrow$ **`26,82%`** (`2026`, `+3,06 pp`), escalón `2026-01` **`d = +3,516 pp`** ($t = +7{,}05$, $p < 0{,}0001$, *sup-Wald* **`2026-01`**). Tanto el título universitario (`P3043 == 7`: `d = +1,695 pp`, $p = 0{,}001$) como los posgrados (`P3043 ∈ 8–10`: `d = +1,822 pp`, $p < 0{,}0001$) saltan juntos en `2026-01`.
  - **Sin ponderar (23 ciudades):** `P3042 ∈ {10–13}` sube `d = +4,686 pp` ($t = +11{,}63$) y `P3043 ∈ {7–10}` sube `d = +4,551 pp` ($t = +12{,}57$).
- **Total Nacional — `FEX_C18` / Sin ponderar:** `P3042 ∈ {10–13}` sube `d = +2,045 pp` ($t = +4{,}47$, pond.) / `d = +3,153 pp` ($t = +11{,}81$, sin pond.) y **`P3043 ∈ {7–10}` sube `d = +1,902 pp` ($t = +4{,}49$, pond.) / `d = +3,046 pp` ($t = +12{,}95$, sin pond.)**, ambos con *sup-Wald* exactamente en **`2026-01`**.
- **Entre quienes reportan `P3042 == 10` (universitaria):**
  - `% sin título universitario`: plano en `12,15%` (`2024`) | `12,15%` (`2025`) | `12,66%` (`2026`) en Nacional pond. (`d = +0,13 pp`, $p = 0{,}86$) y **`12,05%` | `11,98%` | `11,86%`** en 23 ciudades pond. (`d = −0,37 pp`, $p = 0{,}71$; sin pond. `10,12% → 10,08%`, $p = 0{,}30$).
  - **Semestres aprobados (`P3042S1`):** distribución idéntica (`88,9%` con `9–10` semestres en 23 ciudades tanto en 2025 como en 2026; promedio **`9,455 → 9,460`**, $p = 0{,}63$; mediana `10,0` en todos los años). **Descarta la hipótesis A (registro de estudios incompletos).**

![Ocupación CIUO-08 y títulos P3043 en 23 ciudades](file:///c:/dev/geih/outputs/charts/09_p2b_2c_occ_diploma.png)

---

## 6. Ingreso por nivel educativo

**En palabras simples:** El ingreso real de quienes tienen hasta bachillerato subió de la mano del salario mínimo (`+16%` en 23 ciudades) sin ganar terreno frente a la mediana urbana (`+18,2%`), mientras que la mediana de los universitarios en la serie ponderada de 23 ciudades se estancó (`−0,6%`), comprimiendo el premio universitario de `2,43` a `2,04` medianas.

Tabla y gráfico: [09_p2d_income_by_edu.csv](file:///c:/dev/geih/outputs/tables/09_p2d_income_by_edu.csv) y [09_p2d_income_by_edu.png](file:///c:/dev/geih/outputs/charts/09_p2d_income_by_edu.png).

| Grupo (ocupados 35–60, `INGLABO > 0`, COP dic. 2025) | Mediana `2025` | Mediana `2026` | Cambio real | Razón `Med / Med_Total` (`25 → 26`) | Escalón `2026-01` en razón |
| :--- | ---: | ---: | ---: | :---: | :--- |
| **23 Ciudades — `FEX_C18` (Total)** | `$1.620.971` | `$1.916.431` | **`+18,23%`** | `1,000 → 1,000` | — (media `$2,67M → $3,02M`, `+13,0%`) |
| — $\le$ Bachillerato (`1–6`) | `$1.438.235` | `$1.668.504` | `+16,01%` | `0,887 → 0,871` (`−1,87%`) | `d = −0,027` ($t=-2{,}01, p=0{,}053$) |
| — Técnica / Tecnol. (`7–9`) | `$1.698.753` | `$1.925.397` | `+13,34%` | `1,048 → 1,005` (`−4,13%`) | `d = −0,051` ($t=-2{,}33, p=0{,}027$) |
| — Universitaria+ (`10–13`) | `$3.933.062` | `$3.911.128` | **`−0,56%`** | **`2,426 → 2,041`** (**`−15,89%`**) | **`d = −0,384`** ($t=-5{,}08, p<10^{-4}$) |
| **23 Ciudades — Sin pond. (Total)** | `$1.457.872` | `$1.729.555` | **`+18,64%`** | `1,000 → 1,000` | — |
| — $\le$ Bachillerato (`1–6`) | `$1.353.604` | `$1.482.475` | `+9,52%` | `0,929 → 0,857` (`−7,68%`) | `d = −0,108` ($t=-5{,}75, p<10^{-5}$) |
| — Universitaria+ (`10–13`) | `$3.088.641` | `$3.512.025` | **`+13,71%`** | `2,119 → 2,031` (`−4,15%`) | `d = −0,090` ($t=-1{,}69, p=0{,}102$ NS) |
| **Total Nacional — `FEX_C18` (Total)** | `$1.448.325` | `$1.685.593` | **`+16,38%`** | `1,000 → 1,000` | — |
| — $\le$ Bachillerato (`1–6`) | `$1.249.480` | `$1.423.794` | `+13,95%` | `0,863 → 0,845` (`−2,09%`) | `d = −0,107` ($t=-3{,}82, p=0{,}0006$) |
| — Universitaria+ (`10–13`) | `$3.584.510` | `$3.811.753` | `+6,34%` | `2,475 → 2,261` (`−8,63%`) | `d = −0,262` ($t=-3{,}05, p=0{,}0048$) |

**Interpretación:** Contrario a la predicción pura de **A** (donde subiría el ingreso relativo de `<= bachillerato` al perder a sus miembros más educados), la razón relativa de `<= bachillerato` **no sube sino que cae** (`0,887 → 0,871` pond.; `0,929 → 0,857` sin pond.) porque el aumento de `+23%` del SMMLV elevó la mediana agregada (`+18,2%`). Al mismo tiempo, en la serie ponderada de 23 ciudades sí cae el premio relativo universitario (`−15,9%`), reflejando tanto la compresión mecánica del salario mínimo como que los hogares de estrato 4–6 y profesionales que entraron a la muestra de 2026 tienen ingresos en torno a `$3,5M–$3,9M` (cerca de la mediana universitaria de `2025`, aunque sin ponderar la mediana universitaria sube `+13,7%` y su razón relativa no quiebra significativamente, $p = 0{,}102$).

![Ingreso laboral real por nivel educativo en 23 ciudades](file:///c:/dev/geih/outputs/charts/09_p2d_income_by_edu.png)

### 6.1 Matriz consolidada de veredicto: Predicciones A vs. B (Tabla [09_p2e_verdict_matrix.csv](file:///c:/dev/geih/outputs/tables/09_p2e_verdict_matrix.csv))

| Prueba | Predicción **A (Registro)** | Predicción **B (Muestra)** | Resultado observado (23 ciudades) | Apoya |
| :--- | :--- | :--- | :--- | :---: |
| **2a. Socioeconómicos** | Sin salto en `2026-01` | Saltan hacia mayor estrato/activos | Estrato 4–6 (`+3,28 pp` pond. / `+4,21 pp` sin pond.), apto, tenencia, salud y crédito saltan en `2026-01` | **B** |
| **2b. Ocupación CIUO 1–3** | No se mueve (`d ≈ 0`) | Sube con la educación | Sube `+3,33 pp` pond. ($t=+5{,}13$) y `+4,22 pp` sin pond. ($t=+9{,}31$) en `2026-01` | **B** |
| **2c. Título `P3043` y `P3042S1`** | Salta `P3042` sin `P3043`; más sin título/bajos sem. | `P3043` sube a la par; semestres y `% sin título` planos | `P3043 (7–10)` salta `+3,52 pp` ($t=+7{,}05$); semestres (`9,46`) y `% sin título` (`11,9%`) planos | **B** |
| **2d. Ingreso por educación** | Cae relativo univ.+ y sube relativo `<= bach.` | Relativos estables y sube agregado | Mediana total `+18,2%`; `<= bach.` relativo baja; univ.+ relativo cae `−15,9%` pond. (`−4,2%` NS sin pond.) | **Mixto (B + compresión SMMLV)** |

---

## 7. Repesado y robustez de los resultados del brief

**En palabras simples:** Cuando ajustamos los pesos de 2026 para devolverle al país exactamente la misma mezcla educativa y de estrato que tenía en 2025 —sin cambiar el tamaño de población de ningún grupo de edad, sexo o ciudad—, prácticamente todos los resultados principales del *policy brief* se mantienen firmes.

Tablas y gráfico: [09_p3_reweighting_brief_results.csv](file:///c:/dev/geih/outputs/tables/09_p3_reweighting_brief_results.csv), [09_p3_cells_no_edu_twfe.csv](file:///c:/dev/geih/outputs/tables/09_p3_cells_no_edu_twfe.csv) y [09_p3_reweighting_robustness.png](file:///c:/dev/geih/outputs/charts/09_p3_reweighting_robustness.png).

### 7.1 Construcción y verificación exacta de los pesos contrafactuales 2026
Partiendo de `FEX_C18` en [geih_panel.parquet](file:///c:/dev/geih/outputs/processed/geih_panel.parquet) (y estrato `P4030S1A1` unido 1:1 desde *Datos del hogar y la vivienda*), manteniendo 2024–2025 intactos, se construyeron tres pesos para `2026-01..2026-09` preservando exactamente la PET de cada `mes × celda` (error máximo $< 10^{-9}$ personas):
1. **`FEX_DFL_EDU3` (DFL-Edu base):** reponderación tipo DiNardo-Fortin-Lemieux dentro de cada `edad(5) × sexo(2) × dominio(3)` igualando las 4 categorías `P3042` (`primaria`, `bachillerato`, `tecnica`, `universitaria`) a `ene.–sep. 2025` (error máx. `2,22e-16`).
2. **`FEX_DFL_EDU25` (DFL-Edu fino):** mismo DFL dentro de `edad(5) × sexo(2) × 25 dominios` (23 ciudades + resto urbano + rural; `0` celdas con faltantes).
3. **`FEX_RAKE_EDU_EST` (Raking conjunto Edu + Estrato):** ajuste proporcional iterativo (*IPF/raking*, 30 iteraciones) dentro de cada `mes × edad(5) × sexo(2) × dominio(3)` para igualar simultáneamente la distribución de `P3042 (4)` **y** `estrato (1–2 / 3 / 4–6 / 0-9-NA)` a `ene.–sep. 2025` (error marginal máx. `4,97e-15`). Así, en 2026 la PET 15+ universitaria vuelve de `19,59%` a `18,04%` (`2025 = 18,07%`) y el estrato 4–6 vuelve de `9,58%` a `8,46%` (`2025 = 8,44%`).

### 7.2 Comparativo lado a lado de los 6 resultados centrales

| Métrica | Original (`FEX_C18`) | `DFL-Edu3` | `DFL-Edu25` | `Raking Edu+Estrato` | $\Delta$ Magnitud vs. Orig. / Significancia |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **1. Vara fija (`< $1.423.500` real, ene.–sep.)** | `44,91% → 38,71%` (**`−6,20 pp`**) | `−5,44 pp` | `−5,46 pp` | **`−5,40 pp`** | Se atenúa **`−11,9%` a `−13,0%`**; retiene `87%–88%`, mismo signo, $p<0{,}0001$ |
| **2. Mediana real (`prom. 9m`, COP dic. 2025)** | `$1,435M → $1,655M` (**`+$219,8k`**) | `+$213,0k` | `+$213,0k` | **`+$213,0k`** | Se atenúa **`−3,13%`** (mediana agrupada `+$229,6k → +$226,9k`, `−1,18%`) |
| **3a. `< 100% SMMLV vigente`** | `47,86% → 51,57%` (**`+3,71 pp`**) | `+4,67 pp` | `+4,64 pp` | **`+4,79 pp`** | Aumenta **`+25,1%` a `+29,2%`**, $p<0{,}0001$ |
| **3b. `< SMMLV − $1.000` (`exact_lt`, `src/02`)** | `46,44% → 45,53%` (`−0,91 pp`, $p=0{,}0009$) | `−0,01 pp` ($p=0{,}91$) | `−0,05 pp` ($p=0{,}78$) | `+0,08 pp` ($p=0{,}84$) | El leve descenso aparente **desaparece a `0,00 pp`** |
| **3c. `< 95% SMMLV vigente` (`b5_lt`, `src/02`)** | `43,14% → 44,08%` (**`+0,94 pp`**) | `+1,80 pp` | `+1,76 pp` | **`+1,88 pp`** | Se duplica (`+88%` a `+100%`), $p<0{,}0001$ |
| **4a. Bunching formal tope `$2,15M`** (mar.–jun.) | **`−700,2k`** (`EE=99,6`, $p<0{,}0001$) | `−693,0k` ($p<0{,}0001$) | `−688,9k` ($p<0{,}0001$) | **`−685,0k`** ($p<0{,}0001$) | Cambia **`−1,0%` a `−2,2%`**; idéntico |
| **4b. Bunching formal tope `$2,50M`** | **`−136,8k`** (`EE=106,7`, $p=0{,}200$) | `−143,8k` ($p=0{,}178$) | `−140,0k` ($p=0{,}191$) | **`−134,0k`** ($p=0{,}208$) | Sigue **nulo** (`p ≈ 0,18–0,21`) |
| **4c. Bunching formal tope `$2,80M`** | **`−171,5k`** (`EE=111,2`, $p=0{,}123$) | `−185,3k` ($p=0{,}095$) | `−183,5k` ($p=0{,}100$) | **`−175,0k`** ($p=0{,}115$) | Sigue **nulo** (`p ≈ 0,10–0,12`) |
| **4d. Bunching total ocupados (`$2,15M / $2,50M / $2,80M`)** | `−77,9k / +775,2k / +723,6k` | `−18,4k / +824,0k / +766,5k` | `−17,1k / +826,0k / +766,9k` | `+4,4k / +851,2k / +794,3k` | Balance total a `$2,50M/$2,80M` mejora **`+6%` a `+10%`** ($p<0{,}0001$) |
| **5. Celdas SIN educación (`200` celdas, TWFE `src/06`)** | `log_hw_oci`: `+0,165` (`p=0,138`); `occ_pet`: `+4,57 pp` (`p=0,128`); `asal_priv`: `+3,12 pp` (`p=0,224`) | `log_hw_oci`: **`+0,218` (`p=0,049`)**; `occ_pet`: `+4,58 pp` (`p=0,123`); `asal_priv`: `+3,71 pp` (`p=0,147`) | `log_hw_oci`: `+0,205` (`p=0,059`); `occ_pet`: `+4,90 pp` (`p=0,091`); `asal_priv`: `+3,94 pp` (`p=0,129`) | `log_hw_oci`: `+0,183` (`p=0,115`); `occ_pet`: `+4,54 pp` (`p=0,135`); `asal_priv`: `+3,41 pp` (`p=0,169`) | Salario/hora **se fortalece** (`+11%` a `+32%`); tasa de ocupación y asalariados/PET sin caída |
| **6a. Indep. cotizantes / PET en celdas sin educación** | `+0,92 pp` (`EE=1,04`, $p=0{,}375$) | `+0,81 pp` ($p=0{,}399$) | `+0,63 pp` ($p=0{,}484$) | `+0,52 pp` ($p=0{,}581$) | Sigue **estadísticamente nulo** en todos los pesos |
| **6b. Indep. cotizantes agregado (ene.–sep. `25→26`)** | **`+171,73k`** (`+0,365 pp`, $p<0{,}0001$) | **`+90,54k`** (`+0,168 pp`, $p=0{,}029$) | **`+93,75k`** (`+0,176 pp`, $p=0{,}023$) | **`+82,64k`** (`+0,149 pp`, $p=0{,}053$) | Se **reduce `−45%` a `−52%`** (mitad era composición); conserva signo |

*(Nota diagnóstica sobre las 200 celdas sin educación: el coeficiente de `log_pet` en `Bite_2025 × Post_2026` sigue siendo negativo `−0,191` porque las ciudades de mayor `Bite` tienen estructuras demográficas de edad × ciudad con tendencias diferenciales, reflejadas en el rechazo de pre-tendencias para tasas de ocupación `p=0,024` y asalariados/PET `p=0,006` al eliminar educación.)*

![Robustez de los 6 resultados del brief al repesado DFL y Raking](file:///c:/dev/geih/outputs/charts/09_p3_reweighting_robustness.png)

---

## 8. Frases listas para el brief

**En palabras simples:** Estas tres frases resumen con precisión el hallazgo metodológico y la solidez de las conclusiones principales en lenguaje directo para el lector del *policy brief*.

1. «Una auditoría de los microdatos crudos de la GEIH (`2022–2026`) detectó que en enero de 2026 ingresó a la muestra urbana de las 23 áreas metropolitanas una cohorte muestral de mayor estrato socioeconómico (`+3,3 pp` en estratos 4–6), mayor proporción de profesionales (`+3,3 pp` en grupos directivos/profesionales/técnicos) y menor peso de adultos con educación hasta bachillerato (`−3,9 pp`), sin que hubieran cambiado el formulario, el manual ni las llaves de unión.»
2. «Para evitar atribuir al salario mínimo este cambio composicional de la muestra urbana, reponderamos las observaciones de 2026 mediante ajuste proporcional iterativo (*DFL* y *raking*) hasta reproducir exactamente la estructura por nivel educativo y estrato socioeconómico de 2025 dentro de cada grupo de edad, sexo y dominio.»
3. «Todos los hallazgos centrales sobreviven al repesado: la caída de trabajadores por debajo del mínimo real de 2025 pasa de `−6,20 pp` a `−5,40 pp` (`87%` del efecto, $p < 0{,}0001$), el incremento de la mediana salarial real apenas varía (`+$220 mil` vs. `+$213 mil`), el porcentaje bajo el SMMLV vigente sube aún más (`+3,71 pp` a `+4,79 pp`), y el desplazamiento formal en el extremo bajo del salario mínimo (`−700 mil` en `$2,15M`, compensado al ampliar la ventana a `$2,50M–$2,80M`) cambia menos de `2,2%`, mientras que cerca de la mitad del alza agregada en independientes cotizantes (`+172 mil` a `+83 mil`) obedecía al cambio composicional.»

---

## 9. Evidencia para enviar al DANE

**En palabras simples:** Esta ficha resume en una página, con datos estrictamente fácticos y verificables en los archivos públicos de ANDA, la discontinuidad observada desde enero de 2026 para elevar una consulta técnica formal al DANE.

> **Nota técnica — Consulta sobre discontinuidad composicional en la GEIH a partir de enero de 2026 (microdatos ANDA)**
>
> **1. Hallazgo principal en la serie mensual (2022-01 a 2026-09):**  
> En adultos de `35 a 60 años` (cohorte que ya culminó su formación escolar), el porcentaje con escolaridad hasta bachillerato (`P3042 ∈ 1..6`) permaneció estable entre 2022 y 2025 y presenta un quiebre escalonado exacto en **enero de 2026 (`2026-01`)**:
> - **Total Nacional (ponderado `FEX_C18`):** `71,91%` (`2022`), `71,10%` (`2023`), `70,61%` (`2024`), `70,46%` (`2025`, dic. `70,69%`) $\rightarrow$ **`67,88%` en `2026-01`** ($\Delta_m = -2{,}82\text{ pp}$, $z = -2{,}05$) y **`67,93%`** promedio ene.–sep. 2026. Ninguno de los 9 meses de 2026 (`66,93%–68,93%`) entra en el rango `2022–2025` (`69,29%–73,56%`).
> - **Total Nacional (sin ponderar):** `69,57%` promedio `2022–2025` (rango `68,11%–71,02%`, dic. `2025 = 69,71%`) $\rightarrow$ **`66,04%` en `2026-01`** ($\Delta_m = -3{,}67\text{ pp}$, $z = -4{,}93$; promedio 2026 `66,13%`).
> - **23 Ciudades y A.M. (`CLASE == 1`):** `60,25%` promedio `2022–2025` (dic. `2025 = 60,57%`) $\rightarrow$ **`57,52%` en `2026-01`** ($\Delta_m = -3{,}05\text{ pp}$) y `54,39%` en `2026-02` (promedio 2026 `56,40%`, `−3,52 pp` frente a ene.–sep. 2025). Sin ponderar: `64,26%` (`2025`) $\rightarrow$ `59,77%` en `2026-01` ($\Delta_m = -4{,}92\text{ pp}$, $z = -5{,}29$).
>
> **2. Desagregación geográfica y por códigos educativos (ene.–sep. 2025 $\rightarrow$ 2026):**  
> - El quiebre en `2026-01` (modelo con tendencia lineal + escalón) se concentra en **`23 ciudades`** ($d = -3{,}91\text{ pp}$, $t = -5{,}77$, $p < 10^{-5}$), frente a `−1,13 pp` en `rural` ($p = 0{,}052$) y ausencia de escalón en `resto urbano` ($d = -0{,}27\text{ pp}$, $p = 0{,}815$). Entre las 23 ciudades, 19 muestran descenso entre ene.–sep. 2025 y 2026 (p. ej. Popayán `−8,91 pp`, Bucaramanga `−8,00 pp`, Armenia `−7,27 pp`, Neiva `−7,24 pp`, Tunja `−7,12 pp`, Manizales `−6,54 pp`, Cali `−3,11 pp`, Barranquilla `−3,01 pp`, Medellín `−2,95 pp`, Bogotá `−2,93 pp`).
> - En adultos 35–60 (Total Nacional), pierden peso `3. Básica primaria` (`−1,60 pp`), `4. Básica secundaria` (`−0,43 pp`) y `1. Ninguno` (`−0,30 pp`), y ganan `10. Universitaria` (`+0,83 pp`), `11. Especialización` (`+0,59 pp`), `12. Maestría` (`+0,47 pp`) y `9. Tecnológica` (`+0,40 pp`).
> - Al aplicar la sintaxis oficial `CINE 11` (`Código_SAS` del anexo `anex-GEIHFLE-2025.xlsx`, que exige `P3042 + P3042S1 + P3043`), nuestra extracción 2024–2025 coincide al milésimo con las cifras publicadas por el DANE (`max |dif| = 0,0006 mil` personas), pero en ene.–sep. 2026 en adultos 35–60 los diplomas de `Postgrado (CINE 8)` saltan `+1,01 pp` (`5,71% → 6,72%`, $+17{,}6\%$ relativo) y `Universitaria (CINE 7)` `+0,74 pp`, sin cambios en semestres cursados ni en `% sin título`.
>
> **3. Coincidencia simultánea en variables ajenas a educación (`2026-01`, 23 ciudades):**  
> El mismo escalón de enero de 2026 ocurre en variables de otros capítulos y módulos (siendo más pronunciado en datos sin ponderar):
> - **Vivienda y estrato:** `Estrato 4–6` (`P4030S1A1`) sube `+3,28 pp` pond. ($t = +5{,}02$) y `+4,21 pp` sin pond. ($t = +8{,}68$); `Apartamento` (`P4005 == 2`) sube `+2,53 pp` pond. / `+4,24 pp` sin pond.; `Tenencia propia` `+2,26 pp` pond.; `Crédito de vivienda` (`P5222S4`) `+2,20 pp` y `Tarjeta de crédito` (`P5222S6`) `+2,07 pp` ($t = +6{,}57$).
> - **Ocupación (`OFICIO_C8`):** Grandes grupos `CIUO-08 1–3` (directivos, profesionales y técnicos) suben `+3,33 pp` pond. ($t = +5{,}13$) y `+4,22 pp` sin pond. ($t = +9{,}31$).
>
> **4. Hipótesis ya descartadas mediante verificación técnica:**  
> - **Estacionalidad:** los tres ciclos `dic.→ene.` previos (`2022→23`, `2023→24`, `2024→25`) fueron positivos o cercanos a cero.
> - **Llaves o estructura de archivo:** pese a la anotación del diccionario 2026 (`NUMBER(15)`/`NUMBER(4)`), en los CSV reales `DIRECTORIO` conserva 7 dígitos (`8.473.909–8.744.302`), `HOGAR` 1 dígito, `0` duplicados y empalme `100%` `1:1` entre módulos.
> - **Informante (`P6016`):** el auto-reporte en adultos 35–60 se mantiene en `97,8% → 97,5%` (`98,3% → 98,4%` en 23 ciudades); la descomposición de Kitagawa atribuye `−1,17%` (`+0,028 pp`, signo opuesto) a mezcla de informantes.
>
> **5. Consulta técnica puntual:** ¿Ocurrió en enero de 2026 una rotación extraordinaria de segmentos, actualización de muestra maestra o recalibración de campo en las 23 áreas metropolitanas de la GEIH que explique el desplazamiento simultáneo hacia estratos altos, profesionales y diplomas superiores?

---

## 10. Limitaciones y pendientes

**En palabras simples:** El repesado corrige la mezcla observada por edad, sexo, dominio, educación y estrato, pero si dentro de un mismo estrato y nivel educativo también entraron hogares ligeramente distintos en variables no observadas, la pequeña fracción que no observamos no puede reponderarse directamente.

1. **Variables no observables dentro de celda:** los métodos *DFL* y *raking* igualan exactamente las distribuciones marginales conjuntas de `edad × sexo × dominio × educación` (y `estrato`), pero mantienen el supuesto de ignorabilidad condicional dentro de cada celda. Aun así, el hecho de que añadir `estrato` sobre `DFL-Edu3` mueva menos de `0,04 pp` la vara fija (`−5,44 → −5,40 pp`) y `0k` la mediana (`+$213,0k`) sugiere que los efectos de selección residual son muy acotados.
2. **Pre-tendencias en celdas sin educación (`200` celdas `edad × sexo × 25 dominios`):** al eliminar la dimensión educativa de las celdas de `src/06`, persiste una correlación negativa de `log_pet` (`−0,191`, $p < 0{,}0001$) y rechazo de pre-tendencias paralelas en ocupación (`p=0,024`) y asalariados/PET (`p=0,006`), debido a que ciudades de distinto `Bite_2025` tienen pirámides de edad con trayectorias demográficas y laborales distintas cuando no se controla por tendencias específicas de celda (como se verificó en `src/07`).
3. **Respuesta oficial del DANE:** queda pendiente remitir la ficha de la Sección 9 al DANE o cotejar con las notas metodológicas de cierre de año de la GEIH 2026 cuando se publiquen.
