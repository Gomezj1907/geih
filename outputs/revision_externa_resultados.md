# Resultados de los Ajustes Técnicos — Revisión Externa (SMMLV 2026: GEIH + RELAB/PILA + IPC)

**Fecha de generación:** 28 de noviembre de 2026  
**Alcance:** Actualización de código en [`src/01_build_panel.py`](../src/01_build_panel.py), [`src/02_audit_cruz_ossa.py`](../src/02_audit_cruz_ossa.py), [`src/03_disagg_and_pila.py`](../src/03_disagg_and_pila.py) y [`src/04_causal_bunching_did.py`](../src/04_causal_bunching_did.py), y regeneración de tablas y gráficos en `outputs/tables/` y `outputs/charts/`. *(No se ha modificado todavía el HTML/PDF del policy brief.)*

---

## 1. Bloque 1 — Verificación de variables y validación DANE (`src/01_build_panel.py`)

Se verificó directamente [`outputs/processed/geih_panel.parquet`](processed/geih_panel.parquet) (incorporando `verify_existing_panel()` y la bandera `--verify-only`):

| Verificación | Resultado observado | Referencia oficial DANE | Estado |
|---|---:|---:|---|
| Filas totales del panel (`2024-01` a `2026-09`, 33 meses) | `2.247.508` (`74` columnas) | — | OK |
| Muestra de ocupados (`OCI == 1`) | `975.778` | — | OK |
| Cobertura no nula de `OFICIO_C8` (CIUO-08, 4 dígitos) en `OCI == 1` | `100,00 %` (`975.778 / 975.778`) | — | Ya incluida |
| Cobertura no nula de `RAMA2D_R4` (CIIU Rev. 4, 2 dígitos) en `OCI == 1` | `100,00 %` (`975.778 / 975.778`) | — | Ya incluida |
| Ocupados trimestre móvil jul.–sep. 2026 (miles) | `24.160,50` | `24.160,50` | Exacto |
| Tasa de informalidad DANE jul.–sep. 2026 (%) | `54,51 %` | `54,51 %` | Exacto |

---

## 2. Bloque 2 — Horas, Ley 2101, DDD/Placebo, salario por hora y deflactores (`src/02_audit_cruz_ossa.py`)

- **Tablas:** [`02_hours_ley2101_simulation.csv`](tables/02_hours_ley2101_simulation.csv), [`02_hours_ddd_placebo.csv`](tables/02_hours_ddd_placebo.csv), [`02_hourly_wage.csv`](tables/02_hourly_wage.csv), [`02_deflactor_and_smmlv_consistency.csv`](tables/02_deflactor_and_smmlv_consistency.csv), [`02_intensive_margin_hours.csv`](tables/02_intensive_margin_hours.csv).
- **Gráficos:** [`02_ley2101_ddd_and_hourly_wage.png`](charts/02_ley2101_ddd_and_hourly_wage.png), [`02_intensive_margin_hours.png`](charts/02_intensive_margin_hours.png).
- **Inferencia:** errores estándar (EE) agrupados por unidad primaria de muestreo (`DIRECTORIO × mes`).

### 2.1 Simulación de cumplimiento de Ley 2101 (`P6430 == 1`, `P6800 > 0`)

Se reporta tanto el truncamiento pleno (`min(P6800, tope)`) como el recorte escalonado marginal (`min(P6800, tope_post) - min(P6800, tope_pre)`):

| Ventana (Tope legal) | Grupo (`P6430 == 1`) | Muestra (`n_pre / n_post`) | Media obs. Pre (h) | Media sim. plena (h) | Recorte Ley pleno (h) | Media obs. Post (h) | Δ Obs. (EE; *p*) | Residuo `Obs - Sim plena` (EE; *p*) | % Cumpl. implícito | Residuo escalón marginal (EE; *p*) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **S1: 2025→2026** (`46→44h`) | Bajos ingresos (`<= $1,8M`) | `51.178 / 39.812` | 46,07 | 41,57 | -4,50 | 44,03 | -2,04 (`0,13`; `<0,0001`) | **+2,46** (`0,11`; `<0,0001`) | 45,3 % | **-0,50** (`0,13`; `0,0001`) |
| **S1: 2025→2026** (`46→44h`) | Total asal. privados | `74.002 / 75.430` | 46,50 | 42,07 | -4,42 | 45,00 | -1,50 (`0,09`; `<0,0001`) | **+2,93** (`0,07`; `<0,0001`) | 33,9 % | **+0,04** (`0,09`; `0,6822`) |
| **S1: 2025→2026** (`46→44h`) | Medios (`$2,2M–$4,0M`, sin GG1) | `7.737 / 12.418` | 47,03 | 43,04 | -4,00 | 46,23 | -0,81 (`0,19`; `<0,0001`) | **+3,19** (`0,14`; `<0,0001`) | 20,2 % | **+0,71** (`0,18`; `0,0001`) |
| **T3: 2025→2026** (`44→42h`) | Bajos ingresos (`<= $1,8M`) | `25.450 / 18.368` | 45,21 | 40,02 | -5,20 | 42,67 | -2,55 (`0,19`; `<0,0001`) | **+2,65** (`0,16`; `<0,0001`) | 49,0 % | **-0,99** (`0,19`; `<0,0001`) |
| **T3: 2025→2026** (`44→42h`) | Total asal. privados | `38.036 / 37.358` | 45,65 | 40,52 | -5,13 | 43,92 | -1,73 (`0,12`; `<0,0001`) | **+3,40** (`0,10`; `<0,0001`) | 33,8 % | **-0,18** (`0,12`; `0,1427`) |
| **Placebo S1: 2024→2025** (`47→46h`) | Bajos ingresos (`<= $1,8M`) | `53.912 / 51.178` | 46,70 | 43,16 | -3,54 | 46,07 | -0,63 (`0,12`; `<0,0001`) | **+2,91** (`0,10`; `<0,0001`) | 17,8 % | **+0,14** (`0,12`; `0,2433`) |
| **Placebo S1: 2024→2025** (`47→46h`) | Total asal. privados | `74.844 / 74.002` | 46,97 | 43,56 | -3,40 | 46,50 | -0,47 (`0,09`; `<0,0001`) | **+2,93** (`0,08`; `<0,0001`) | 13,8 % | **+0,28** (`0,09`; `0,0018`) |

- **Lectura:** bajo cumplimiento pleno (`min(P6800, 44)` / `42`), el recorte teórico (`-4,50h` y `-5,20h`) excede la caída observada (`-2,04h` y `-2,55h`) por incumplimiento crónico en la cola superior (>48h), pero bajo el escalón legal marginal (`46→44h` y `44→42h`) el segmento de bajos ingresos cae significativamente más que la ley (`-0,50h`, *p* = `0,0001` en S1; `-0,99h`, *p* `< 0,0001` en T3), algo ausente en el placebo 2024→2025 (`+0,14h`, *p* = `0,2433`). Además, el truncamiento legal explica **0,00 pp** del aumento en `<30h` y `<40h`.

### 2.2 y 2.3 Triple diferencia (DDD) y Placebo 2024 vs. 2025 (`<= $1,8M` vs. `$2,2M–$4,0M` reales)

| Especificación | Comparación | Resultado | `n` total (`clústeres`) | Δ Bajos | Δ Medios | Est. sin EF (EE; *p*) | Est. con EF mes+dpto (EE; *p*) |
|---|---|---|---:|---:|---:|---:|---:|
| **Sin CIUO GG1** (base) | **S1 2026 vs. 2025** | Horas medias (`P6800`) | `108.509` (`88.060`) | -2,073 | -0,808 | **-1,265** (`0,229`; `<0,0001`) | **-1,268** (`0,230`; `<0,0001`) |
| **Sin CIUO GG1** (base) | **S1 2026 vs. 2025** | `% <30h` (pp) | `108.509` (`88.060`) | +2,142 | +0,172 | **+1,970** (`0,383`; `<0,0001`) | **+1,961** (`0,390`; `<0,0001`) |
| **Sin CIUO GG1** (base) | **S1 2026 vs. 2025** | `% <40h` (pp) | `108.509` (`88.060`) | +3,563 | +0,166 | **+3,397** (`0,561`; `<0,0001`) | **+3,284** (`0,565`; `<0,0001`) |
| **Sin CIUO GG1** (base) | **T3 2026 vs. 2025** | Horas medias (`P6800`) | `53.484` (`43.441`) | -2,528 | -0,896 | **-1,632** (`0,315`; `<0,0001`) | **-1,557** (`0,314`; `<0,0001`) |
| **Sin CIUO GG1** (base) | **T3 2026 vs. 2025** | `% <30h` (pp) | `53.484` (`43.441`) | +3,955 | -0,280 | **+4,235** (`0,584`; `<0,0001`) | **+4,065** (`0,585`; `<0,0001`) |
| **Sin CIUO GG1** (base) | **T3 2026 vs. 2025** | `% <40h` (pp) | `53.484` (`43.441`) | +5,609 | -0,453 | **+6,062** (`0,820`; `<0,0001`) | **+5,714** (`0,808`; `<0,0001`) |
| **Sin CIUO GG1** (base) | **Placebo S1 2025 vs. 2024** | Horas medias (`P6800`) | `116.053` (`93.127`) | -0,592 | -0,346 | -0,246 (`0,239`; `0,3030`) | **-0,266** (`0,240`; `0,2674`) |
| **Sin CIUO GG1** (base) | **Placebo S1 2025 vs. 2024** | `% <30h` (pp) | `116.053` (`93.127`) | -0,217 | -0,016 | -0,201 (`0,349`; `0,5644`) | **-0,195** (`0,351`; `0,5781`) |
| **Sin CIUO GG1** (base) | **Placebo S1 2025 vs. 2024** | `% <40h` (pp) | `116.053` (`93.127`) | -0,253 | -0,038 | -0,215 (`0,554`; `0,6982`) | **-0,280** (`0,554`; `0,6133`) |
| **Sin CIUO GG1** (base) | **DDD 3 vías S1 `(26–25) - (25–24)`** | Horas medias (`P6800`) | `224.562` (`134.853`) | — | — | **-1,019** (`0,404`; `0,0117`) | **-0,973** (`0,405`; `0,0162`) |
| **Sin CIUO GG1** (base) | **DDD 3 vías S1 `(26–25) - (25–24)`** | `% <30h` (pp) | `224.562` (`134.853`) | — | — | **+2,171** (`0,624`; `0,0005`) | **+2,046** (`0,625`; `0,0011`) |
| **Sin CIUO GG1** (base) | **DDD 3 vías S1 `(26–25) - (25–24)`** | `% <40h` (pp) | `224.562` (`134.853`) | — | — | **+3,612** (`0,955`; `0,0002`) | **+3,454** (`0,954`; `0,0003`) |
| **Sin GG1 ni >p90** (robustez) | **S1 2026 vs. 2025** | Horas / `<30h` / `<40h` | `108.053` (`87.709`) | -2,073 | -0,843 | `-1,230` / `+1,992` / `+3,443` | **`-1,225`** (`0,233`; `<0,0001`) / **`+1,974`** (`0,394`; `<0,0001`) / **`+3,326`** (`0,568`; `<0,0001`) |
| **Sin GG1 ni >p90** (robustez) | **T3 2026 vs. 2025** | Horas / `<30h` / `<40h` | `53.286` (`43.286`) | -2,528 | -0,941 | `-1,586` / `+4,267` / `+5,842` | **`-1,519`** (`0,317`; `<0,0001`) / **`+4,109`** (`0,589`; `<0,0001`) / **`+5,520`** (`0,797`; `<0,0001`) |
| **Sin GG1 ni >p90** (robustez) | **Placebo S1 2025 vs. 2024** | Horas / `<30h` / `<40h` | `115.021` (`92.332`) | -0,592 | -0,511 | `-0,081` / `-0,249` / `-0,433` | **`-0,107`** (`p=0,664`) / **`-0,252`** (`p=0,474`) / **`-0,527`** (`p=0,342`) |
| **Sin GG1 ni >p90** (robustez) | **DDD 3 vías S1 `(26–25) - (25–24)`** | Horas / `<30h` / `<40h` | `223.074` (`134.043`) | — | — | `-1,149` / `+2,241` / `+3,876` | **`-1,104`** (`0,414`; `0,0077`) / **`+2,122`** (`0,632`; `0,0008`) / **`+3,734`** (`0,961`; `0,0001`) |

### 2.4 Margen parcial y salario real por hora (`INGLABO_real / (P6800 * 4.33)`, pesos dic. 2025)

| Grupo (`P6430 == 1`, `INGLABO > 0`) | Periodo | `n` | Horas medias (EE) | `% <30h` (EE) | `% <40h` (EE) | Salario/h medio \$ (EE) | Salario/h mediano \$ | Δ YoY Salario/h media % (EE \$; *p*) | Δ YoY Salario/h mediana % | Δ YoY `<30h` pp (EE; *p*) | Δ YoY `<40h` pp (EE; *p*) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bajos ingresos (`<= $1,8M`)** | S1-2024 | `53.912` | 46,70 (`0,08`) | 6,54 % (`0,19`) | 10,54 % (`0,24`) | \$6.491,4 (`28,0`) | \$6.731,8 | — | — | — | — |
| **Bajos ingresos (`<= $1,8M`)** | S1-2025 | `51.178` | 46,07 (`0,09`) | 6,40 % (`0,20`) | 10,29 % (`0,24`) | \$6.763,7 (`17,5`) | \$7.034,0 | +4,19 % (`33,0`; `<0,0001`) | +4,49 % | -0,14 (`0,28`; `0,6188`) | -0,24 (`0,34`; `0,4776`) |
| **Bajos ingresos (`<= $1,8M`)** | S1-2026 | `39.812` | 44,03 (`0,10`) | 8,49 % (`0,26`) | 13,77 % (`0,32`) | \$7.543,0 (`32,5`) | \$8.072,3 | **+11,52 %** (`36,9`; `<0,0001`) | **+14,76 %** | **+2,08** (`0,33`; `<0,0001`) | **+3,47** (`0,40`; `<0,0001`) |
| **Bajos ingresos (`<= $1,8M`)** | T3-2024 | `26.332` | 46,35 (`0,12`) | 6,63 % (`0,28`) | 10,53 % (`0,34`) | \$6.585,5 (`33,3`) | \$6.629,2 | — | — | — | — |
| **Bajos ingresos (`<= $1,8M`)** | T3-2025 | `25.450` | 45,21 (`0,12`) | 6,22 % (`0,27`) | 10,23 % (`0,35`) | \$6.920,0 (`36,7`) | \$7.207,4 | +5,08 % (`49,6`; `<0,0001`) | +8,72 % | -0,40 (`0,39`; `0,3057`) | -0,30 (`0,49`; `0,5384`) |
| **Bajos ingresos (`<= $1,8M`)** | T3-2026 | `18.368` | 42,67 (`0,15`) | 10,02 % (`0,40`) | 15,65 % (`0,49`) | \$7.732,7 (`52,1`) | \$8.252,9 | **+11,74 %** (`63,8`; `<0,0001`) | **+14,51 %** | **+3,79** (`0,49`; `<0,0001`) | **+5,43** (`0,60`; `<0,0001`) |
| **Total asalariados privados** | S1-2024 | `73.561` | 46,97 (`0,07`) | 4,82 % (`0,14`) | 8,17 % (`0,19`) | \$10.907,7 (`126,8`) | \$7.024,5 | — | — | — | — |
| **Total asalariados privados** | S1-2025 | `73.615` | 46,51 (`0,06`) | 4,46 % (`0,14`) | 7,60 % (`0,18`) | \$11.376,9 (`131,0`) | \$7.580,0 | +4,30 % (`182,3`; `0,0101`) | +7,91 % | -0,36 (`0,20`; `0,0642`) | -0,57 (`0,26`; `0,0262`) |
| **Total asalariados privados** | S1-2026 | `75.248` | 45,00 (`0,06`) | 4,58 % (`0,14`) | 8,10 % (`0,18`) | \$13.132,0 (`117,7`) | \$9.336,4 | **+15,43 %** (`176,1`; `<0,0001`) | **+23,17 %** | +0,12 (`0,19`; `0,5253`) | +0,50 (`0,25`; `0,0452`) |
| **Total asalariados privados** | T3-2024 | `36.327` | 46,67 (`0,10`) | 4,81 % (`0,20`) | 8,05 % (`0,26`) | \$11.124,1 (`193,5`) | \$7.231,9 | — | — | — | — |
| **Total asalariados privados** | T3-2025 | `37.853` | 45,66 (`0,09`) | 4,26 % (`0,18`) | 7,37 % (`0,24`) | \$11.622,8 (`158,6`) | \$7.892,2 | +4,48 % (`250,2`; `0,0463`) | +9,13 % | -0,55 (`0,27`; `0,0428`) | -0,68 (`0,35`; `0,0545`) |
| **Total asalariados privados** | T3-2026 | `37.277` | 43,93 (`0,09`) | 5,12 % (`0,20`) | 8,59 % (`0,26`) | \$13.723,6 (`220,3`) | \$9.633,4 | **+18,07 %** (`271,5`; `<0,0001`) | **+22,06 %** | **+0,86** (`0,27`; `0,0016`) | **+1,22** (`0,35`; `0,0006`) |

### 2.5 Consistencia de deflactores y vara fija del antiguo mínimo

**Parte A — Aumento real del SMMLV (+23,00 % nominal: \$1.423.500 → \$1.750.905):**

| Convención | Base real (pesos dic. 2025) | SMMLV 2026 real (pesos dic. 2025) | Inflación de referencia | Aumento real SMMLV |
|---|---:|---:|---:|---:|
| **(a) Ex ante contra IPC anual dic. 2025 (5,10 %)** | \$1.423.500 | \$1.665.942 | `5,10 %` | **`+17,03 %`** |
| **(b) Promedio ene.–sep. 2026 vs. ene.–sep. 2025** | \$1.449.169 | \$1.684.446 | `5,82 %` (IPC medio ene.–sep.) | **`+16,24 %`** |
| **(c) Interanual a oct. 2026 (IPC anual oct. 2026 = 6,30 %)** | \$1.428.284 (oct. 2025) | \$1.652.680 (oct. 2026) | `6,30 %` | **`+15,71 %`** |
| *(Nota c-alt)* Oct. 2026 vs. dic. 2025 (año corrido) | \$1.423.500 (dic. 2025) | \$1.652.680 (oct. 2026) | `5,94 %` | `+16,10 %` |

**Parte B — Ocupados (`INGLABO > 0`) bajo el antiguo mínimo: vara fija `\$1.423.500` vs. promedio real ene.–sep. 2025 (`$1.449.169`):**

| Periodo | `n` | Bajo vara fija `\$1.423.500` (% y EE) | Ocupados `< \$1.423.500` (miles/mes) | Bajo vara `\$1.449.169` (%) | Ocupados `< \$1.449.169` (miles/mes) | Diferencia exacta (`1.449k - 1.423,5k`) |
|---|---:|---:|---:|---:|---:|---:|
| Ene.–Sep. 2024 | `252.937` | `60,48 %` (`0,20`) | `12.939,5k` | `61,37 %` | `13.128,5k` | `+0,88 pp` (`+189,1k`) |
| Ene.–Sep. 2025 | `258.338` | **`44,91 %`** (`0,20`) | **`10.212,1k`** | `54,05 %` | `12.288,5k` | **`+9,13 pp` (`+2.076,4k`)** |
| Ene.–Sep. 2026 | `257.233` | **`38,71 %`** (`0,19`) | **`9.053,5k`** | `40,58 %` | `9.489,6k` | `+1,87 pp` (`+436,2k`) |
| **Cambio 2026 vs. 2025** | `515.571` | **`-6,20 pp`** (`EE = 0,27`; *p* `< 0,0001`) | **`-1.158,7k`** | `-13,47 pp` (`EE = 0,28`; *p* `< 0,0001`) | `-2.798,9k` | **`-7,27 pp` (`-1.640,2k`)** |

- **Explicación:** entre may. y sep. de 2025 el IPC estaba por debajo de dic. 2025 (`98,60–99,48`), por lo que quienes ganaban exactamente `\$1.423.500` nominales quedaban entre `\$1.430.924` y `\$1.443.695` reales: sobre/en la vara fija `\$1.423.500`, pero artificialmente debajo de `\$1.449.169`, inflando en `+9,13 pp` (`2,08M` ocupados) la base de 2025 y en `-7,27 pp` la caída interanual.

---

## 3. Bloque 3 — Hojas de RELAB, exposición sectorial e independientes cotizantes (`src/03_disagg_and_pila.py`)

- **Tablas:** [`03_relab_high_low_exposure.csv`](tables/03_relab_high_low_exposure.csv), [`03_independientes_recomposicion.csv`](tables/03_independientes_recomposicion.csv).
- **Gráfico:** [`03_relab_exposure_and_indep_recomp.png`](charts/03_relab_exposure_and_indep_recomp.png).

### 3.1 Hojas disponibles en `data/external/anex-RELAB-empleo-ago2026.xlsx`

El libro (publicado el 29 de octubre de 2026) contiene **9 hojas**:
1. `Contenido`
2. `Actualización dependientes` (triángulos de maduración PILA hasta 12 meses)
3. `Actualización independiente`
4. `RL dep - ind` (totales observados, actualización a 1 mes y estimación 12 meses)
5. `RL dep público-privado` (dependientes por sector institucional y sexo)
6. **`RL dep sector`**: **sí contiene desagregación por las 14 grandes secciones CIIU Rev. 4 A.C.** (`2019-01` a `2026-08`, cobertura 99 % vía REE). No desagrega a 2 dígitos ni cubre independientes, incluye sector público en O–Q, y `2026-07/08` son cifras aún sin maduración plena a 12 meses (rezago común que se netea en la brecha Alta − Baja). Se complementa con el mismo cruce en GEIH hasta septiembre de 2026.
7. `RL dep & Apo dep Tamaño`
8. `RL dep ind EXPO`
9. `Aportantes dep EXPO`

### 3.2 Variación RELAB (jul.–ago. 2026) y GEIH (jul.–sep. 2026) por exposición al SMMLV (criterio RML-38 BanRep)

Clasificación sobre proporción 2025 de asalariados privados formales en `[0,95; 1,05] × SMMLV_2025` (promedio nacional = `34,07 %`):

| Rama / Grupo CIIU Rev. 4 | Exposición (`% 0,95–1,05 SMMLV` 2025; `n` 2025) | RELAB S1-2026 YoY | RELAB Jul-26 YoY | RELAB Ago-26 YoY | **RELAB Jul–Ago 26 YoY** | GEIH T3 (Jul–Sep 26) YoY (`n`; EE Δk; *p*) |
|---|---|---:|---:|---:|---:|---:|
| Agricultura, ganadería y pesca (`01–03`) | **Alta** (`54,35 %`; `2.523`) | +0,65 % | -3,85 % | -7,35 % | **-5,60 %** | -12,95 % (`1.179`; `30,1k`; `0,226`) |
| Comercio y rep. vehículos (`45–47`) | **Alta** (`41,57 %`; `21.086`) | +3,30 % | +0,76 % | -2,42 % | **-0,83 %** | +5,06 % (`10.463`; `51,6k`; `0,200`) |
| Actividades inmobiliarias (`68`) | **Alta** (`41,32 %`; `3.063`) | +3,81 % | +1,67 % | -2,80 % | **-0,57 %** | +2,48 % (`1.559`; `23,0k`; `0,784`) |
| Electricidad, gas y agua (`35–39`) | **Alta** (`38,31 %`; `3.093`) | +3,77 % | +0,33 % | -1,97 % | **-0,82 %** | -8,64 % (`1.669`; `17,9k`; `0,328`) |
| Industrias manufactureras (`10–33`) | **Alta** (`37,35 %`; `14.616`) | +2,18 % | -0,98 % | -3,65 % | **-2,31 %** | -1,95 % (`7.278`; `56,3k`; `0,639`) |
| Alojamiento y comida (`55–56`) | **Alta** (`34,69 %`; `6.126`) | +5,55 % | +3,38 % | -3,22 % | **+0,06 %** | +9,87 % (`3.208`; `26,5k`; `0,181`) |
| Artísticas y otros serv. (`90–99`) | **Alta** (`34,42 %`; `3.540`) | -0,60 % | +0,62 % | -3,17 % | **-1,28 %** | +4,67 % (`1.760`; `20,6k`; `0,602`) |
| Construcción (`41–43`) | **Baja** (`32,87 %`; `6.212`) | +1,26 % | -3,86 % | -6,75 % | **-5,29 %** | +1,27 % (`3.179`; `32,2k`; `0,847`) |
| Transporte y almacenamiento (`49–53`) | **Baja** (`32,25 %`; `6.737`) | +1,95 % | +0,23 % | -2,30 % | **-1,04 %** | +0,91 % (`3.440`; `34,3k`; `0,887`) |
| Admin. pública, educ. y salud (`84–88`) | **Baja** (`29,62 %`; `18.194`) | +3,90 % | +0,56 % | -1,59 % | **-0,53 %** | +4,41 % (`18.185`; `59,3k`; `0,147`) |
| Minas y canteras (`05–09`) | **Baja** (`27,91 %`; `1.365`) | -3,90 % | -1,24 % | -2,17 % | **-1,70 %** | +11,28 % (`666`; `13,3k`; `0,401`) |
| Profesionales y admin. (`69–82`) | **Baja** (`26,84 %`; `9.177`) | -0,24 % | -2,84 % | -5,22 % | **-4,03 %** | -2,23 % (`4.470`; `40,8k`; `0,673`) |
| Información y comunicaciones (`58–63`) | **Baja** (`22,09 %`; `3.548`) | +2,75 % | -1,93 % | -4,45 % | **-3,19 %** | +7,91 % (`1.791`; `25,7k`; `0,362`) |
| Financieras y seguros (`64–66`) | **Baja** (`15,10 %`; `4.248`) | +2,17 % | -0,34 % | -1,23 % | **-0,78 %** | -3,19 % (`2.260`; `29,6k`; `0,671`) |
| **Agregado Alta exposición (7 ramas)** | `39,98 %` (`54.047`) | **+2,51 %** | **-0,03 %** | **-3,45 %** | **`-1,74 %`** (`-73,4k`) | **`+0,96 %`** (`27.116`; `97,9k`; `0,696`) |
| **Agregado Baja exposición — Total (7 ramas)** | `27,69 %` (`49.481`) | **+1,50 %** | **-1,57 %** | **-3,87 %** | **`-2,72 %`** (`-173,3k`) | **`+2,24 %`** (`33.991`; `100,6k`; `0,311`) |
| **Agregado Baja — Sin Admin. Púb./Educ./Salud (6 ramas)** | `26,83 %` (`31.287`) | **+0,59 %** | **-2,37 %** | **-4,74 %** | **`-3,55 %`** (`-164,0k`) | **`+0,61 %`** (`15.806`; `78,0k`; `0,839`) |
| **Test WLS `Alta - Baja` (14 ramas)** | `N = 14` | — | — | — | **`+0,98 pp`** (`EE = 1,13`; *p* = `0,3827`) | — |
| **Test WLS `Alta - Baja` (13 ramas sin O–Q)** | `N = 13` | — | — | — | **`+1,82 pp`** (`EE = 0,87`; *p* = `0,0360`) | — |
| *(Robustez umbral total dep. `31,03 %`: 9 Alta vs. 5 Baja)* | `N = 14` | `+2,26 %` vs `+1,48 %` | `-0,59 %` vs `-1,39 %` | `-3,82 %` vs `-3,56 %` | **`-2,20 %` vs `-2,48 %`** (`+0,28 pp`; *p* = `0,837`) | `+0,99 %` vs `+2,59 %` |

### 3.3 Descomposición de independientes cotizantes (`+10,78 %` agrupado / `+11,42 %` media mensual, ene.–sep. 2026 vs. 2025)

| Dimensión | Categoría | `n` Indep. (25+26) | Indep. 2025 (k) | Indep. 2026 (k) | Δ Indep. k (EE; *p*) | YoY % Indep. | % del Δ total | Δ Asal. Priv. Formal k (EE; *p*; YoY %) | Diagnóstico |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Total** | Independientes cotizantes (`P6430 ∈ {4,5}`) | `40.625` | 1.592,6 | 1.764,4 | **`+171,7k`** (`33,2`; `<0,0001`) | **+10,78 %** | 100,0 % | `+239,2k` (`79,9`; `0,0028`; `+3,18 %`) | — |
| **Total** | Solo cuenta propia (`P6430 == 4`) | `36.337` | 1.405,6 | 1.554,4 | **`+148,8k`** (`30,9`; `<0,0001`) | **+10,58 %** | 86,6 % | `+239,2k` (`79,9`; `0,0028`; `+3,18 %`) | — |
| **Educación** | **≤ Bachillerato (`P3042 ∈ 1..6`)** | `9.581` | 463,6 | 442,0 | **`-21,6k`** (`16,4`; `0,1891`) | **-4,66 %** | **-12,6 %** | `-13,1k` (`52,3`; `0,8020`; `-0,37 %`) | Contracción indep. |
| **Educación** | **Superior (`Técnica/Univ./Posgrado`)** | `31.044` | 1.129,0 | 1.322,4 | **`+193,3k`** (`28,4`; `<0,0001`) | **+17,12 %** | **112,6 %** | `+252,4k` (`57,1`; `<0,0001`; `+6,33 %`) | Co-expansión calificada |
| *Detalle edu.* | Posgrado | `8.260` | 304,7 | 390,5 | **`+85,8k`** (`15,9`; `<0,0001`) | +28,16 % | 50,0 % | `+133,8k` (`24,3`; `<0,0001`; `+22,34 %`) | Co-expansión |
| *Detalle edu.* | Universitaria | `16.240` | 566,8 | 650,5 | **`+83,7k`** (`19,1`; `<0,0001`) | +14,76 % | 48,7 % | `+75,1k` (`37,5`; `0,0450`; `+4,08 %`) | Co-expansión |
| *Detalle edu.* | Técnica / Tecnológica | `6.493` | 256,0 | 279,2 | `+23,2k` (`12,4`; `0,0603`) | +9,07 % | 13,5 % | `+44,7k` (`31,3`; `0,1531`; `+2,90 %`) | Co-expansión |
| **Edad** | 18–28 (Jóvenes) | `5.644` | 220,3 | 229,5 | `+9,3k` (`11,7`; `0,4273`) | +4,20 % | 5,4 % | `+6,9k` (`37,3`; `0,8539`; `+0,37 %`) | Estable |
| **Edad** | **29–44 (Adultos jóvenes)** | `19.261` | 736,9 | 855,2 | **`+118,3k`** (`22,9`; `<0,0001`) | +16,05 % | **68,9 %** | `+148,6k` (`53,7`; `0,0056`; `+4,01 %`) | Co-expansión |
| **Edad** | 45–59 (Adultos maduros) | `13.029` | 541,1 | 577,3 | `+36,2k` (`18,4`; `0,0488`) | +6,70 % | 21,1 % | `+85,9k` (`34,5`; `0,0128`; `+4,92 %`) | Co-expansión |
| **Edad** | 60+ (Mayores) | `2.691` | 94,3 | 102,3 | `+8,0k` (`6,9`; `0,2517`) | +8,43 % | 4,6 % | `-2,6k` (`9,7`; `0,7903`; `-1,27 %`) | Menor |
| **Modalidad** | `P6765 == 1` (Solo / OPS sin negocio) | `25.374` | 896,5 | 1.038,4 | **`+142,0k`** (`24,9`; `<0,0001`) | +15,84 % | **82,7 %** | — | Modalidad OPS |
| **Rama 2D** | **CIIU 84: Admin. pública y defensa** | `9.093` | 276,1 | 346,2 | **`+70,2k`** (`13,8`; `<0,0001`) | +25,41 % | **40,9 %** | `-0,6k` (`8,0`; `0,9403`; `-0,59 %`) | **OPS estatal** |
| **Rama 2D** | **CIIU 86: Salud humana** | `5.361` | 189,0 | 223,4 | **`+34,4k`** (`11,2`; `0,0020`) | +18,22 % | **20,1 %** | `+46,8k` (`17,4`; `0,0072`; `+8,50 %`) | Co-expansión |
| **Rama 2D** | **CIIU 69: Jurídicas y contables** | `2.154` | 77,8 | 94,1 | **`+16,2k`** (`7,5`; `0,0294`) | +20,86 % | 9,5 % | `-4,2k` (`7,8`; `0,5912`; `-4,79 %`) | Bolsón OPS prof. |
| **Rama 2D** | **CIIU 71: Arquitectura e ingeniería** | `736` | 20,8 | 36,8 | **`+16,0k`** (`4,1`; `0,0001`) | +77,11 % | 9,3 % | `+13,7k` (`8,0`; `0,0850`; `+14,88 %`) | Co-expansión |
| **Rama 2D** | **CIIU 85: Educación** | `3.277` | 110,5 | 122,0 | `+11,5k` (`7,9`; `0,1461`) | +10,40 % | 6,7 % | `-26,2k` (`15,6`; `0,0936`; `-6,74 %`) | Bolsón sustitución |
| **Rama 2D** | **CIIU 47: Comercio al por menor** | `3.227` | 149,6 | 142,6 | `-7,1k` (`9,6`; `0,4593`) | -4,73 % | -4,1 % | `+34,8k` (`22,5`; `0,1209`; `+4,26 %`) | Sin sustitución |
| **Rama 1D** | **Manufactura (`10–33`)** | `1.472` | 86,5 | 78,4 | `-8,1k` (`7,4`; `0,2747`) | -9,33 % | -4,7 % | `+12,5k` (`31,9`; `0,6941`; `+0,97 %`) | Sin sustitución |
| **Correlación** | Entre 67 ramas `RAMA2D` (`66` sin CIIU 84) | `N = 67` | — | — | `r_niv = +0,092` (*p* = `0,457`) | `r_tasas = -0,036` (*p* = `0,771`) | — | Sin CIIU 84: `r_niv = +0,225` (*p* = `0,069`) | Sin sustitución sistémica |

---

## 4. Bloque 4 — Sensibilidad de *bunching* y DiD 23 ciudades con residuo de horas (`src/04_causal_bunching_did.py`)

- **Tablas:** [`04_bunching_sensitivity.csv`](tables/04_bunching_sensitivity.csv), [`04_bunching_low_edu.csv`](tables/04_bunching_low_edu.csv), [`04_did_23city_results.csv`](tables/04_did_23city_results.csv), [`04_event_study_pretrends.csv`](tables/04_event_study_pretrends.csv), [`04_event_study_quarterly.csv`](tables/04_event_study_quarterly.csv).
- **Gráficos:** [`04_bunching_sensitivity_caps.png`](charts/04_bunching_sensitivity_caps.png), [`04_event_study_hours_ley2101.png`](charts/04_event_study_hours_ley2101.png), [`04_bunching_formal_vs_informal.png`](charts/04_bunching_formal_vs_informal.png).

### 4.1 Sensibilidad del tope de acumulación — Total ocupados (mar.–jun. 2026 vs. 2025; salida fija `[$1,25M, $1,65M)`)

PET 15+ mensual media: `40,583M` (pre) y `41,132M` (post).

| Segmento (`n_pre / n_post`) | Ventana excedente | Masa faltante k (EE; *p*) | Masa excedente k (EE; *p*) | **Balance neto k (EE; *p*)** | Ratio Exc./Falt. (k) | **Neto pp PET (EE; *p*)** | Ratio Exc./Falt. (PET) | Placebo `[$3,0M, $4,5M)` pp PET (EE; *p*) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Formales** (`49.579 / 51.483`) | `[$1,65M, $2,15M)` | -3.756,5 (`59,4`; `<0,0001`) | +3.056,3 (`77,4`; `<0,0001`) | **`-700,2k`** (`99,6`; `<0,0001`) | 0,814 | **`-1,898 pp`** (`0,213`; `<0,0001`) | 0,795 | +0,335 (`0,106`; `0,0016`) |
| **Formales** (`49.579 / 51.483`) | `[$1,65M, $2,30M)` | -3.756,5 (`59,4`; `<0,0001`) | +3.156,4 (`80,8`; `<0,0001`) | **`-600,1k`** (`102,6`; `<0,0001`) | 0,840 | **`-1,662 pp`** (`0,218`; `<0,0001`) | 0,821 | +0,335 (`0,106`; `0,0016`) |
| **Formales** (`49.579 / 51.483`) | `[$1,65M, $2,50M)` | -3.756,5 (`59,4`; `<0,0001`) | +3.619,7 (`85,7`; `<0,0001`) | **`-136,8k`** (`106,7`; `0,1997`) | 0,964 | **`-0,544 pp`** (`0,225`; `0,0155`) | 0,941 | +0,335 (`0,106`; `0,0016`) |
| **Formales** (`49.579 / 51.483`) | `[$1,65M, $2,80M)` | -3.756,5 (`59,4`; `<0,0001`) | +3.585,0 (`90,7`; `<0,0001`) | **`-171,5k`** (`111,2`; `0,1228`) | 0,954 | **`-0,644 pp`** (`0,232`; `0,0055`) | 0,930 | +0,335 (`0,106`; `0,0016`) |
| **Informales** (`65.509 / 64.399`) | `[$1,65M, $2,15M)` | -225,7 (`50,5`; `<0,0001`) | +848,0 (`43,1`; `<0,0001`) | `+622,3k` (`67,5`; `<0,0001`) | 3,757 | `+1,410 pp` (`0,154`; `<0,0001`) | 3,278 | -0,007 (`0,047`; `0,8793`) |
| **Informales** (`65.509 / 64.399`) | `[$1,65M, $2,30M)` | -225,7 (`50,5`; `<0,0001`) | +927,1 (`44,8`; `<0,0001`) | `+701,4k` (`68,6`; `<0,0001`) | 4,107 | `+1,601 pp` (`0,156`; `<0,0001`) | 3,585 | -0,007 (`0,047`; `0,8793`) |
| **Informales** (`65.509 / 64.399`) | `[$1,65M, $2,50M)` | -225,7 (`50,5`; `<0,0001`) | +1.137,7 (`47,7`; `<0,0001`) | `+912,0k` (`70,7`; `<0,0001`) | 5,041 | `+2,110 pp` (`0,160`; `<0,0001`) | 4,407 | -0,007 (`0,047`; `0,8793`) |
| **Informales** (`65.509 / 64.399`) | `[$1,65M, $2,80M)` | -225,7 (`50,5`; `<0,0001`) | +1.120,8 (`49,5`; `<0,0001`) | `+895,1k` (`72,1`; `<0,0001`) | 4,966 | `+2,064 pp` (`0,163`; `<0,0001`) | 4,334 | -0,007 (`0,047`; `0,8793`) |
| **Total ocup.** (`115.088 / 115.882`) | `[$1,65M, $2,15M)` | -3.982,2 (`79,7`; `<0,0001`) | +3.904,3 (`89,9`; `<0,0001`) | `-77,9k` (`123,7`; `0,5288`) | 0,980 | `-0,487 pp` (`0,244`; `0,0462`) | 0,951 | +0,328 (`0,116`; `0,0048`) |
| **Total ocup.** (`115.088 / 115.882`) | `[$1,65M, $2,30M)` | -3.982,2 (`79,7`; `<0,0001`) | +4.083,5 (`94,0`; `<0,0001`) | `+101,3k` (`127,1`; `0,4257`) | 1,025 | `-0,062 pp` (`0,249`; `0,8041`) | 0,994 | +0,328 (`0,116`; `0,0048`) |
| **Total ocup.** (`115.088 / 115.882`) | `[$1,65M, $2,50M)` | -3.982,2 (`79,7`; `<0,0001`) | +4.757,4 (`99,9`; `<0,0001`) | `+775,2k` (`131,8`; `<0,0001`) | 1,195 | `+1,566 pp` (`0,254`; `<0,0001`) | 1,158 | +0,328 (`0,116`; `0,0048`) |
| **Total ocup.** (`115.088 / 115.882`) | `[$1,65M, $2,80M)` | -3.982,2 (`79,7`; `<0,0001`) | +4.705,8 (`105,4`; `<0,0001`) | `+723,6k` (`136,5`; `<0,0001`) | 1,182 | `+1,420 pp` (`0,260`; `<0,0001`) | 1,144 | +0,328 (`0,116`; `0,0048`) |

- **Rango mín–máx balance neto formal (Total):** **`[-700,2k, -136,8k]`** (**`[-1,898 pp, -0,544 pp]`** de PET 15+).

### 4.2 Sensibilidad restringida a educación ≤ bachillerato (`P3042 ∈ 1..6`)

PET 15+ con educación ≤ bachillerato: `28,642M` (pre) y `28,443M` (post, `-0,70 %`).

| Segmento (`n_pre / n_post`) | Ventana excedente | Masa faltante k (EE; *p*) | Masa excedente k (EE; *p*) | **Balance neto k (EE; *p*)** | Ratio Exc./Falt. (k) | **Neto pp PET subgrupo (EE; *p*)** | Ratio Exc./Falt. (PET) | Placebo `[$3,0M, $4,5M)` pp PET (EE; *p*) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Formales** (`19.940 / 19.532`) | `[$1,65M, $2,15M)` | -2.470,4 (`48,0`; `<0,0001`) | +2.120,7 (`59,5`; `<0,0001`) | **`-349,7k`** (`77,5`; `<0,0001`) | 0,858 | **`-1,141 pp`** (`0,244`; `<0,0001`) | 0,868 | +0,139 (`0,051`; `0,0062`) |
| **Formales** (`19.940 / 19.532`) | `[$1,65M, $2,30M)` | -2.470,4 (`48,0`; `<0,0001`) | +2.202,5 (`61,3`; `<0,0001`) | **`-267,9k`** (`79,0`; `0,0007`) | 0,892 | **`-0,851 pp`** (`0,248`; `0,0006`) | 0,901 | +0,139 (`0,051`; `0,0062`) |
| **Formales** (`19.940 / 19.532`) | `[$1,65M, $2,50M)` | -2.470,4 (`48,0`; `<0,0001`) | +2.405,3 (`63,9`; `<0,0001`) | **`-65,0k`** (`81,1`; `0,4226`) | 0,974 | **`-0,136 pp`** (`0,253`; `0,5906`) | 0,984 | +0,139 (`0,051`; `0,0062`) |
| **Formales** (`19.940 / 19.532`) | `[$1,65M, $2,80M)` | -2.470,4 (`48,0`; `<0,0001`) | +2.452,5 (`65,7`; `<0,0001`) | **`-17,9k`** (`82,7`; `0,8286`) | 0,993 | **`+0,033 pp`** (`0,257`; `0,8993`) | 1,004 | +0,139 (`0,051`; `0,0062`) |
| **Informales** (`53.932 / 52.406`) | `[$1,65M, $2,15M)` | -124,5 (`45,9`; `0,0067`) | +677,3 (`37,9`; `<0,0001`) | `+552,8k` (`60,3`; `<0,0001`) | 5,442 | `+2,006 pp` (`0,195`; `<0,0001`) | 6,089 | +0,032 (`0,049`; `0,5200`) |
| **Informales** (`53.932 / 52.406`) | `[$1,65M, $2,30M)` | -124,5 (`45,9`; `0,0067`) | +743,6 (`39,3`; `<0,0001`) | `+619,1k` (`61,2`; `<0,0001`) | 5,975 | `+2,240 pp` (`0,198`; `<0,0001`) | 6,683 | +0,032 (`0,049`; `0,5200`) |
| **Informales** (`53.932 / 52.406`) | `[$1,65M, $2,50M)` | -124,5 (`45,9`; `0,0067`) | +890,2 (`41,7`; `<0,0001`) | `+765,8k` (`62,9`; `<0,0001`) | 7,153 | `+2,757 pp` (`0,202`; `<0,0001`) | 7,996 | +0,032 (`0,049`; `0,5200`) |
| **Informales** (`53.932 / 52.406`) | `[$1,65M, $2,80M)` | -124,5 (`45,9`; `0,0067`) | +898,1 (`43,2`; `<0,0001`) | `+773,6k` (`64,0`; `<0,0001`) | 7,216 | `+2,787 pp` (`0,206`; `<0,0001`) | 8,071 | +0,032 (`0,049`; `0,5200`) |
| **Total ≤ Bach.** (`73.872 / 71.938`) | `[$1,65M, $2,15M)` | -2.594,8 (`67,2`; `<0,0001`) | +2.798,0 (`71,3`; `<0,0001`) | `+203,2k` (`100,1`; `0,0423`) | 1,078 | `+0,865 pp` (`0,287`; `0,0026`) | 1,096 | +0,170 (`0,071`; `0,0165`) |
| **Total ≤ Bach.** (`73.872 / 71.938`) | `[$1,65M, $2,30M)` | -2.594,8 (`67,2`; `<0,0001`) | +2.946,1 (`73,6`; `<0,0001`) | `+351,2k` (`101,9`; `0,0006`) | 1,135 | `+1,388 pp` (`0,291`; `<0,0001`) | 1,154 | +0,170 (`0,071`; `0,0165`) |
| **Total ≤ Bach.** (`73.872 / 71.938`) | `[$1,65M, $2,50M)` | -2.594,8 (`67,2`; `<0,0001`) | +3.295,5 (`77,1`; `<0,0001`) | `+700,7k` (`104,5`; `<0,0001`) | 1,270 | `+2,621 pp` (`0,295`; `<0,0001`) | 1,291 | +0,170 (`0,071`; `0,0165`) |
| **Total ≤ Bach.** (`73.872 / 71.938`) | `[$1,65M, $2,80M)` | -2.594,8 (`67,2`; `<0,0001`) | +3.350,6 (`79,5`; `<0,0001`) | `+755,7k` (`106,4`; `<0,0001`) | 1,291 | `+2,819 pp` (`0,298`; `<0,0001`) | 1,313 | +0,170 (`0,071`; `0,0165`) |

- **Rango mín–máx balance neto formal (`≤ bachillerato`):** **`[-349,7k, -17,9k]`** (**`[-1,141 pp, +0,033 pp]`** de PET ≤ bachillerato; `[-0,969 pp, -0,172 pp]` de PET nacional).

### 4.3 DiD y *Event Study* de 23 ciudades con `Bite_2025` sobre residuo de horas (`N = 759`, `23` clústeres)

| Resultado (`P6430 == 1`, exposición = `Bite_2025`) | `N` (`G`) | β S1-2026 (EE; *p*) | β T3-2026 (EE; *p*) | β Post-2026 total (EE; *p*) | Pre-tendencias `F` (`2024Q1–2025Q3 = 0`) | *p* pre-tendencia |
|---|---:|---:|---:|---:|---:|---:|
| Horas habituales observadas (referencia previa) | `759` (`23`) | -1,9399 (`1,5047`; `0,1973`) | **-5,4783** (`2,0195`; `0,0067`) | **-3,1194** (`1,4347`; `0,0297`) | 1,793 | `0,1394` |
| **(i) Residuo de horas (neto Ley 2101, base S1-2025)** | `759` (`23`) | **-0,8439** (`1,6372`; `0,6062`) | **-3,0199** (`1,5950`; `0,0583`) | **-1,5692** (`1,4415`; `0,2763`) | **0,779** | **`0,6115`** |
| *(i-rob) Residuo de horas (neto Ley 2101, base 2025 anual)* | `759` (`23`) | -1,7966 (`1,8143`; `0,3221`) | -3,9900 (`1,7753`; `0,0246`) | -2,5277 (`1,6389`; `0,1230`) | 1,181 | `0,3531` |
| **(ii) Proporción `<30h` asal. privados (pp)** | `759` (`23`) | **-1,1366** (`2,9193`; `0,6970`) | **+1,0181** (`4,3932`; `0,8167`) | **-0,4183** (`2,8934`; `0,8850`) | 1,255 | `0,3170` |
| **(iii) Proporción `<40h` asal. privados (pp)** | `759` (`23`) | **-6,0677** (`4,0776`; `0,1367`) | **-7,4632** (`7,8890`; `0,3441`) | **-6,5329** (`4,9011`; `0,1825`) | 2,364 | `0,0581` |

---

## 5. Diagnóstico integrado para la revisión del *policy brief*

1. **Residuo de horas y DiD frente a Ley 2101:**
   - **La evidencia micro (DDD individual + placebo) SÍ sobrevive con holgura:** frente a asalariados privados de ingresos medios (`$2,2M–$4,0M`) sometidos a la misma Ley 2101 (sin CIUO GG1), los trabajadores de bajos ingresos (`<= $1,8M`) recortan **`-1,27h` (S1)** y **`-1,56h` (T3)** (*p* `< 0,0001`), y elevan `<30h` en **`+1,96 pp` (S1) / `+4,07 pp` (T3)** y `<40h` en **`+3,28 pp` / `+5,71 pp`** (*p* `< 0,0001`), mientras el placebo S1 2024→2025 es estadísticamente cero (`-0,27h`, *p* = `0,267`; `<30h` `-0,20 pp`, *p* = `0,578`).
   - **El DiD urbano de 23 ciudades se atenúa sustancialmente:** al restar el recorte mecánico de Ley 2101 por ciudad (base limpia S1-2025), el efecto en T3 pasa de `-5,48h` (*p* = `0,007`) a `-3,02h` (*p* = `0,0583`, solo marginal al 10 %) y el efecto agrupado de 2026 cae de `-3,12h` (*p* = `0,030`) a `-1,57h` (*p* = `0,276`); además, `<30h` y `<40h` por ciudad no tienen significancia estadística (`p >= 0,14`).

2. **Rango final del *bunching* formal:**
   - **Total ocupados:** **`[-700,2k, -136,8k]`** (**`[-1,90 pp, -0,54 pp]`** de PET 15+). Al ampliar el tope a `\$2,50M–\$2,80M` para capturar *spillovers* hacia el nodo focal de `\$2,5M`, el déficit formal se reduce en ~75–80 % y deja de ser estadísticamente distinto de cero en miles (`-136,8k`, *p* = `0,200`; `-171,5k`, *p* = `0,123`).
   - **Educación ≤ bachillerato:** **`[-349,7k, -17,9k]`** (**`[-1,14 pp, +0,03 pp]`** de PET ≤ bachillerato), estadísticamente indistinguible de cero desde `\$2,50M` (`-65,0k`, *p* = `0,423`; `-17,9k`, *p* = `0,829`), con placebo `[$3,0M, $4,5M)` de solo `+0,14 pp`.

3. **Recomposición hacia independientes cotizantes (OPS) y RELAB sectorial:**
   - **Descartada para el segmento expuesto al SMMLV:** en educación `≤ bachillerato`, los independientes cotizantes **cayeron `-21,6k` (`-4,66 %`)**, y también retrocedieron en Comercio minorista (`-7,1k`) y Manufactura (`-8,1k`). No hay correlación negativa transversal entre las 67 ramas a 2 dígitos (`r = +0,092`, *p* = `0,457`).
   - **No descartable como fenómeno agregado calificado/estatal:** el `112,6 %` del crecimiento (`+193,3k`) provino de educación superior (`Posgrado +85,8k`, `Universitaria +83,7k`), liderado por OPS en **Administración pública (`CIIU 84`, `+70,2k`)** y co-expansión en **Salud (`CIIU 86`, `+34,4k`)**, con bolsones localizados de posible sustitución solo en **Educación privada (`CIIU 85`)** y **Jurídicas/contables (`CIIU 69`)**.
   - **RELAB jul.–ago. 2026:** las 7 ramas de alta exposición al SMMLV cayeron `-1,74 %` frente a `-2,72 %` en las 7 de baja exposición (`-3,55 %` sin O–Q; brecha Alta − Baja = `+1,82 pp`, *p* = `0,036`), por lo que la desaceleración reciente de RELAB tampoco se concentró en los sectores más expuestos al salario mínimo.
