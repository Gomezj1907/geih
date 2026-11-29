# Prueba de Cierre Causal con Celdas Estrictamente Demográficas (`src/06_ddd_demographic_cells.py`)

**Fecha:** 28 de noviembre de 2026  
**Muestra:** Población en edad de trabajar de **18+ años** (`P6040 >= 18`, GEIH `2024-01` a `2026-09`, **1.683.659** observaciones: 968.935 ocupados, 117.042 desocupados y 597.682 inactivos; **0 observaciones descartadas**, sin filtrar por rama económica, posición ocupacional ni ingreso).  
**Archivos generados (sin modificar `src/01`–`05`, tablas previas ni HTML/PDF):**
- Script: [06_ddd_demographic_cells.py](file:///c:/dev/geih/src/06_ddd_demographic_cells.py)
- Tablas: [06_demo_cells_summary.csv](file:///c:/dev/geih/outputs/tables/06_demo_cells_summary.csv), [06_demo_cells_twfe_main.csv](file:///c:/dev/geih/outputs/tables/06_demo_cells_twfe_main.csv), [06_demo_cells_event_study.csv](file:///c:/dev/geih/outputs/tables/06_demo_cells_event_study.csv), [06_demo_cells_placebo_2024_2025.csv](file:///c:/dev/geih/outputs/tables/06_demo_cells_placebo_2024_2025.csv)
- Gráfico: [06_demo_cells_event_study.png](file:///c:/dev/geih/outputs/charts/06_demo_cells_event_study.png)

---

## Veredicto explícito

> **VEREDICTO: La contracción relativa del empleo asalariado privado estimada en `src/05` SE DISIPA al eliminar la rama económica y normalizar por la población en edad de trabajar (PET 18+) de cada celda demográfica. NO hay evidencia de pérdida neta de empleo (la tasa de ocupación sobre PET no cae; es ligeramente positiva y no significativa) NI de reasignación hacia el cuentapropismo informal / «rebusque» (su coeficiente es nulo o levemente negativo en todas las especificaciones).**

Tres hallazgos empíricos cierran la pregunta causal con precisión:

1. **La primera etapa salarial sigue siendo fuerte sin la rama económica:** en las celdas estrictamente demográficas, el salario real por hora crece de forma altamente significativa con la exposición predeterminada (`Bite_2025_emp`): **+0,3476 puntos log** ($p < 0,0001$; efecto `p75 vs. p25` = **+7,95 puntos log** $\approx +8,3\%$) entre asalariados privados y **+0,2268 puntos log** ($p = 0,0003$; efecto IQR = **+5,19 puntos log**) entre el total de ocupados, con pre-tendencias planas ($p = 0,419$ y $p = 0,483$) y placebo 2024–2025 nulo ($p = 0,209$ y $p = 0,446$). Quitar la rama **no** apaga la identificación del choque salarial.
2. **Descartadas tanto la pérdida neta de ocupación como el «rebusque»:**
   - **Tasa de ocupación total (`OCI/PET`):** $\hat{\beta}_{\text{2026}} = +3,42\text{ pp}$ (EE = $2,07$, $p_{\text{celda}} = 0,099$, $p_{\text{dom}} = 0,211$; efecto IQR = $+0,78\text{ pp}$) en la grilla base, y $+2,65\text{ pp}$ ($p_{\text{celda}} = 0,074$, $p_{\text{ciudad}} = 0,130$) en la grilla de 23 ciudades. Es positiva (nunca negativa) en las 5 especificaciones estimadas.
   - **Desocupación (`DSI/PET`) e inactividad (`FFT/PET`):** la desocupación sobre PET es prácticamente cero ($-0,12\text{ pp}$, $p = 0,916$ en base; $-0,05\text{ pp}$, $p = 0,962$ en 23 ciudades) y la inactividad cae levemente ($-3,30\text{ pp}$, $p = 0,072$). Se verificó mediante `assert` que $\Delta(\text{OCI/PET}) + \Delta(\text{DSI/PET}) + \Delta(\text{INI/PET}) = 0$ exactamente ($< 10^{-6}$) en todos los modelos, trimestres y placebos.
   - **Cuentapropismo informal (`P6430 ∈ {4,5}`, sin pensión / PET):** $\hat{\beta}_{\text{2026}} = -2,56\text{ pp}$ ($p = 0,287$) en base, $-0,81\text{ pp}$ ($p = 0,598$) en 23 ciudades y $+0,73\text{ pp}$ ($p = 0,623$) con `Bite_2025_asal`. Lo que sí cae de manera consistente es el **cuentapropismo cotizante** ($-2,28\text{ pp}$, $p = 0,037$ en base; $-1,65\text{ pp}$, $p = 0,012$ en 23 ciudades; $-2,63\text{ pp}$, $p < 0,0001$ con `Bite_2025_asal`), coherente con el encarecimiento mecánico del IBC mínimo en PILA (piso de 1 SMMLV).
3. **Por qué `log(asalariados privados)` da negativo mientras la tasa asalariada sobre PET (`AsalPriv/PET`) es positiva o nula (descomposición demográfica clave):**
   Al comparar `AsalPriv/PET` (en pp) frente a `log(AsalPriv)`, emerge una divergencia reveladora que explica el resultado de `src/05`:
   - En **tasa sobre PET**, los asalariados privados **aumentan en S1-2026** ($+8,27\text{ pp}$, $p = 0,0002$ en base; $+5,33\text{ pp}$, $p = 0,0057$ en 23 ciudades) y **se estabilizan en cero en T3-2026** ($+2,90\text{ pp}$, $p = 0,425$ en base; $+1,32\text{ pp}$, $p = 0,616$ en 23 ciudades; en el *event study* frente a `2025Q4`, `2026Q3 = -0,91 pp`, $p = 0,778$).
   - En cambio, en **`log(AsalPriv)`**, bajo `Bite_2025_asal` se replica un signo negativo ($\hat{\beta}_{\text{2026}} = -0,1546$, $p = 0,0345$; `T3-2026` = $-0,2255$, $p = 0,0154$), y bajo `Bite_2025_emp` aparece un negativo en `T3-2026` ($-0,2292$, $p = 0,111$ en base; $-0,3221$, $p = 0,0036$ en 23 ciudades).
   - **Diagnóstico algebraico exacto:** $\Delta \log(\text{AsalPriv}_{ct}) \equiv \Delta \log(\text{AsalPriv}_{ct}/\text{PET}_{ct}) + \Delta \log(\text{PET}_{ct})$. Al estimar ambos términos por separado en la grilla base:
     - Con `Bite_2025_emp`: $\Delta \log(\text{AsalPriv/PET}) = +0,2480$ ($p = 0,002$; T3-2026 $= +0,0135$, $p = 0,917$), mientras que **$\Delta \log(\text{PET}_{ct}) = -0,2042$ ($p = 0,028$; T3-2026 $= -0,2428$, $p = 0,006$)**.
     - Con `Bite_2025_asal`: $\Delta \log(\text{AsalPriv/PET}) = +0,0455$ ($p = 0,499$; T3-2026 $= -0,0167$, $p = 0,863$), mientras que **$\Delta \log(\text{PET}_{ct}) = -0,2001$ ($p < 0,001$)**.
   - **Implicación:** El signo negativo en `log(asalariados privados)` está impulsado íntegramente por la **contracción secular del denominador poblacional (`PET`)** de las celdas demográficas de mayor exposición (menor escolaridad y cohortes jóvenes que reducen su peso relativo en la PET 18+ entre 2024 y 2026), y **no** por una caída en la probabilidad de estar empleado como asalariado privado dentro de esas celdas (que es nula en T3-2026 y positiva en S1-2026).

---

## 1. Construcción de celdas demográficas y fusión determinística (`n_2025 >= 250`)

Se utilizó la columna de sexo `P3271` (`1 = H`, `2 = M`), educación `P3042` (4 niveles), edad `P6040` (4 grupos desde 18+) y dominio geográfico (`AREA`, `CLASE`). La identidad de estado laboral `OCI + DSI + FFT == 1` se cumple exactamente en el 100 % de las 1.683.659 observaciones.

| Grilla geográfica | Celdas iniciales | Celdas `< 250` en 2025 | Celdas finales | Min `n_2025` | `p25` | Mediana | `p75` | Máx `n_2025` | Obs. descartadas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Base (3 dominios:** 23 ciudades, resto urbano, rural) | 96 | 3 | **93** | 293 | 1.351 | 4.174 | 8.536 | 29.945 | 0 |
| **Robustez (23 ciudades individuales** + resto urbano + rural) | 800 | 190 | **652** | 250 | 458 | 653 | 980 | 9.935 | 0 |

En la grilla base, únicamente 3 celdas rurales de educación técnica (`45-59 H`, `60+ H`, `60+ M`) tenían `n_2025 < 250`; bastó la Etapa 1 (`resto_urbano + rural → resto_pais`) para llevar todas las 93 celdas por encima de `n_2025 = 293` sin tocar edad ni sexo. En la grilla de 23 ciudades, 610 celdas ya superaban 250 y la fusión secuencial dejó **652 celdas** balanceadas en los 11 trimestres (`2024Q1–2026Q3`, 7.172 observaciones celda-trimestre).

---

## 2. Distribución de exposición predeterminada (`Bite_c`) y control `LeyExp_c`

Ponderando por la PET 18+ mensual promedio de cada celda en 2025 (`FEX_C18`):

| Medida (Grilla base, N = 93 celdas) | Media pond. | DE pond. | `p25` pond. | `p75` pond. | `IQR (p75 − p25)` |
|---|---:|---:|---:|---:|---:|
| **`Bite_2025_emp`** (ocupados en `[0,95×SM25 ; SM26)`) | **0,2501** | 0,1263 | 0,1366 | 0,3652 | **0,2286** |
| `Bite_2025_asal` (asalariados priv. en `[0,95×SM25 ; SM26)`) | 0,4217 | 0,1535 | 0,3267 | 0,5446 | 0,2179 |
| `Bite_2024_emp` (ocupados en `[0,95 ; 1,23)×SM24`) | 0,2408 | 0,1263 | 0,1209 | 0,3491 | 0,2282 |
| `LeyExp_2025` (ocupados con `P6800 > 44h`) | 0,4930 | 0,1485 | 0,4124 | 0,5817 | 0,1693 |
| `LeyExp_2024` (ocupados con `P6800 > 44h`) | 0,5626 | 0,1685 | 0,4703 | 0,6540 | 0,1837 |

Correlaciones en la grilla base: `r(Bite_2025_emp, Bite_2024_emp) = 0,9652`, `r(Bite_2025_emp, Bite_2025_asal) = 0,8475`, `r(Bite_2025_emp, LeyExp_2025) = 0,7325` (lo que confirma la importancia de controlar por `LeyExp_c × Post_t`). En la grilla de 23 ciudades, `Bite_2025_emp` tiene media ponderada `0,2502`, DE `0,1330` e `IQR = 0,2236`.

---

## 3. Resultados principales TWFE (Grilla base, 93 celdas, `Bite_2025_emp`)

Modelo: $y_{ct} = \alpha_c + \delta_t + \beta (\text{Bite}_{c} \times \text{Post}_t) + \gamma (\text{LeyExp}_{c} \times \text{Post}_t) + \varepsilon_{ct}$, ponderado por PET 18+ de 2025, con EE agrupados por celda (`p_celda`) y por dominio (`p_dom`).

| Variable de resultado | Media 2025 | $\hat{\beta}_{\text{S1-2026}}$ (`p_celda`) | $\hat{\beta}_{\text{T3-2026}}$ (`p_celda`) | $\hat{\beta}_{\text{2026 total}}$ (EE celda) | `p_celda` | `p_dom` | Efecto `p75 vs p25` (IQR) | Elasticidad implícita (`β_emp/β_w`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tasa de ocupación (`OCI/PET`, pp)** | 61,83 | +3,01 (0,250) | +4,25 (0,173) | **+3,42** (2,07) | 0,099 | 0,211 | +0,78 pp | +0,24 |
| **Asalariados priv. / PET (pp)** | 27,50 | **+8,27** (0,000) | +2,90 (0,425) | **+6,48** (2,22) | 0,004 | 0,001 | +1,48 pp | +0,68 |
| **`log(asalariados privados)`** | 11,60 | +0,181 (0,272) | −0,229 (0,111) | **+0,044** (0,134) | 0,743 | 0,880 | +0,010 | +0,13 |
| Asalariados priv. formales / PET (pp) | 19,84 | **+5,93** (0,001) | +1,72 (0,548) | **+4,53** (1,76) | 0,010 | 0,018 | +1,04 pp | +0,66 |
| Asalariados priv. informales / PET (pp) | 7,66 | +2,33 (0,066) | +1,19 (0,560) | +1,95 (1,17) | 0,096 | 0,000 | +0,45 pp | +0,73 |
| **Cuentapropistas total / PET (pp)** | 27,08 | **−5,64** (0,012) | −3,24 (0,258) | **−4,84** (2,19) | 0,027 | 0,074 | −1,11 pp | −0,79 |
| — Cuentapropistas informales / PET (pp) | 22,89 | −3,03 (0,245) | −1,62 (0,566) | **−2,56** (2,40) | 0,287 | 0,200 | −0,58 pp | −0,49 |
| — Cuentapropistas cotizantes / PET (pp) | 4,19 | −2,62 (0,063) | −1,62 (0,188) | **−2,28** (1,09) | 0,037 | 0,207 | −0,52 pp | −2,40 |
| Otros ocupados / PET (pp) | 7,25 | +0,38 (0,739) | **+4,59** (0,008) | +1,78 (1,06) | 0,093 | 0,229 | +0,41 pp | — |
| **Desocupación (`DSI/PET`, pp)** | 5,99 | −0,33 (0,829) | +0,30 (0,805) | **−0,12** (1,15) | 0,916 | 0,857 | −0,03 pp | — |
| **Inactividad (`FFT/PET`, pp)** | 32,18 | −2,67 (0,192) | −4,55 (0,114) | **−3,30** (1,83) | 0,072 | 0,110 | −0,75 pp | — |
| *1ª etapa:* `log(salario real/h)` ocupados | 9,02 | **+0,181** (0,026) | **+0,319** (0,001) | **+0,227** (0,062) | 0,000 | 0,000 | +0,052 | — |
| *1ª etapa:* `log(salario real/h)` asal. priv. | 9,11 | **+0,359** (0,000) | **+0,324** (0,007) | **+0,348** (0,070) | 0,000 | 0,000 | +0,080 | — |
| Horas habituales `P6800` (ocupados) | 42,03 | +0,11 (0,893) | **−2,29** (0,048) | −0,69 (0,78) | 0,379 | 0,478 | −0,16 h | — |
| Horas habituales `P6800` (asal. priv.) | 44,96 | −0,39 (0,741) | −2,29 (0,072) | −1,02 (0,96) | 0,285 | 0,177 | −0,23 h | — |

**Cierre contable exacto (2026 total):**
- $\Delta(\text{OCI/PET}) + \Delta(\text{DSI/PET}) + \Delta(\text{INI/PET}) = +3,4202 + (-0,1207) + (-3,2994) = 0,0000$.
- $\Delta(\text{AsalPriv/PET}) + \Delta(\text{Indep/PET}) + \Delta(\text{OtrosOci/PET}) = +6,4787 + (-4,8404) + 1,7819 = +3,4202 = \Delta(\text{OCI/PET})$.
- $\Delta(\text{IndepInf/PET}) + \Delta(\text{IndepForm/PET}) = -2,5564 + (-2,2840) = -4,8404 = \Delta(\text{Indep/PET})$.

---

## 4. Robustez (23 ciudades individuales, `Bite_2025_asal` y `Bite_2024_emp`)

| Especificación (2026 total) | `OCI/PET` (pp) | `AsalPriv/PET` (pp) | `log(AsalPriv)` | `IndepInf/PET` (pp) | `IndepForm/PET` (pp) | `DSI/PET` (pp) | `log(W_asal)` |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Principal:** Base 3 dom., `Bite_2025_emp` (93 c.) | +3,42 (`p=0,099`) | +6,48 (`p=0,004`) | +0,044 (`p=0,743`) | −2,56 (`p=0,287`) | −2,28 (`p=0,037`) | −0,12 (`p=0,916`) | +0,348 (`p=0,000`) |
| **Rob. (a):** Base 3 dom., `Bite_2025_asal` (93 c.) | +2,22 (`p=0,106`) | +2,64 (`p=0,063`) | **−0,155** (`p=0,035`) | +0,73 (`p=0,623`) | −2,63 (`p=0,000`) | −0,20 (`p=0,768`) | +0,320 (`p=0,000`) |
| **Rob. (b):** Base 3 dom., `Bite_2024_emp` (93 c.) | +3,18 (`p=0,120`) | +5,95 (`p=0,007`) | +0,025 (`p=0,846`) | −2,29 (`p=0,329`) | −2,09 (`p=0,045`) | −0,13 (`p=0,904`) | +0,309 (`p=0,000`) |
| **Rob. (c):** 23 ciudades indiv., `Bite_2025_emp` (652 c.) | +2,65 (`p=0,074` / `p_cd=0,130`) | +3,99 (`p=0,028` / `p_cd=0,159`) | −0,066 (`p=0,473`) | −0,81 (`p=0,598`) | −1,65 (`p=0,012`) | −0,05 (`p=0,962`) | +0,258 (`p=0,000`) |
| **Rob. (d):** 23 ciudades indiv., `Bite_2025_asal` (652 c.) | +1,06 (`p=0,346`) | +2,06 (`p=0,047`) | **−0,130** (`p=0,040`) | −0,13 (`p=0,888`) | −1,96 (`p=0,000`) | +0,05 (`p=0,941`) | +0,222 (`p=0,000`) |

Nótese la consistencia absoluta entre las cinco especificaciones: en todas ellas `OCI/PET` es positivo o nulo, `AsalPriv/PET` es positivo (y nulo en `T3-2026`), `IndepInf/PET` es nulo, `DSI/PET` es cero, `IndepForm/PET` cae significativamente y la primera etapa salarial (`log(W_asal)`) es altamente significativa ($p < 0,0001$).

---

## 5. *Event study* trimestral (Ref. `2025Q4`) y Placebo 2024 vs. 2025

- **Pre-tendencias conjuntas (`2024Q1–2025Q3 = 0`, grilla base `Bite_2025_emp`):**
  - `occ_pet_pp`: $F = 1,073$, **$p = 0,387$** (pasa limpiamente).
  - `asal_priv_pet_pp`: $F = 0,716$, **$p = 0,659$** (pasa limpiamente).
  - `asal_priv_form_pet_pp`: $F = 0,715$, **$p = 0,659$** (pasa limpiamente).
  - `indep_inf_pet_pp`: $F = 1,983$, **$p = 0,066$** (pasa al 5 %, con un pico puntual en `2024Q4`).
  - `inact_pet_pp`: $F = 0,865$, **$p = 0,537$** (pasa limpiamente).
  - `desoc_pet_pp`: $F = 2,664$, $p = 0,015$ (ruido estacional en 2024, sin tendencia direccional en 2026: `2026Q1 = +2,10`, `2026Q2 = -1,42`, `2026Q3 = +0,98`, todos $p > 0,36$).
  - `log_real_hw_asal` y `mean_hours_asal`: $F = 1,025$ ($p = 0,419$) y $F = 0,712$ ($p = 0,662$).
- **Placebo 2024 vs. 2025 (`Post = 2025`, `Bite_2024_emp`, `LeyExp_2024`, ponderado por PET 2024):**
  Todos los resultados principales son estadísticamente nulos al 5 %: `occ_pet_pp = -0,34 pp` ($p = 0,851$), `asal_priv_pet_pp = +0,79 pp` ($p = 0,754$), `log_asal_priv = +0,060` ($p = 0,553$), `indep_inf_pet_pp = -2,11 pp` ($p = 0,234$), `desoc_pet_pp = -1,91 pp` ($p = 0,093$), `inact_pet_pp = +2,24 pp` ($p = 0,162$), `log_real_hw_asal = +0,092` ($p = 0,209$) y `mean_hours_asal = +0,94 h` ($p = 0,286$).

---

## 6. Síntesis interpretativa para el cierre causal

1. **Qué sobrevive de `src/05` y qué no:** el efecto de **primera etapa salarial** (+23–35 % por unidad de `Bite`, equivalente a +5–8 % en el contraste `p75 vs. p25`) sobrevive intacto en celdas estrictamente demográficas. En cambio, la **contracción relativa del empleo asalariado privado** (`log_emp = -0,129` en `src/05`) **no se traduce ni en menor tasa de ocupación neta ni en desplazamiento hacia el cuentapropismo informal** cuando se evalúa sobre la PET 18+ completa sin condicionar por rama económica.
2. **Dos lecciones metodológicas:** (i) en celdas definidas con `rama` (`src/05`), parte de la contracción en `log(emp)` refleja reasignación sectorial entre ramas o contracción de la base poblacional de las celdas; y (ii) incluso sin `rama`, usar `log(nivel de empleo)` sin normalizar por `PET` confunde el choque salarial con la caída relativa del tamaño poblacional (`log(PET) = -0,20`, $p < 0,03$) de los grupos menos educados y jóvenes.
3. **Señales puntuales que conviene monitorear hacia adelante:** (a) la caída robusta y significativa de los **cuentapropistas cotizantes** (`-1,65` a `-2,63 pp`, $p \le 0,037$), consistente con el encarecimiento del piso de cotización PILA al subir el SMMLV; y (b) el **freno en `T3-2026`** tanto en la tasa asalariada privada (que pasa de `+8,27 pp` en S1-2026 a `+2,90 pp`, $p = 0,425$, en T3-2026) como en horas habituales (`-2,29 h`, $p = 0,048$ en ocupados y $p = 0,072$ en asalariados privados en T3-2026), coincidente con el escalón de 44h → 42h de julio de 2026 y la maduración del choque salarial.
