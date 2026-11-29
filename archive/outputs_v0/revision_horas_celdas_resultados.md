# Resultados Parte A — Identificación Causal de Horas y Medio Tiempo con Celdas Predeterminadas (`2024Q1–2026Q3`)

**Fecha de generación:** 28 de noviembre de 2026  
**Alcance:** Creación y ejecución de [`src/05_ddd_exposure_cells.py`](../src/05_ddd_exposure_cells.py) sobre [`outputs/processed/geih_panel.parquet`](processed/geih_panel.parquet) (`2024-01` a `2026-09`) para eliminar el sesgo de composición del DDD individual por bandas de ingreso actual. *(No se han modificado el HTML/PDF del policy brief ni los scripts previos.)*

**Entregables generados:**
- **Tablas:** [`05_cells_summary_and_balance.csv`](tables/05_cells_summary_and_balance.csv), [`05_ddd_cells_main_and_robustness.csv`](tables/05_ddd_cells_main_and_robustness.csv), [`05_ddd_cells_event_study.csv`](tables/05_ddd_cells_event_study.csv), [`05_ddd_cells_placebo_2024_2025.csv`](tables/05_ddd_cells_placebo_2024_2025.csv).
- **Gráficos:** [`05_event_study_hours_parttime_cells.png`](charts/05_event_study_hours_parttime_cells.png), [`05_cells_dose_response_and_balance.png`](charts/05_cells_dose_response_and_balance.png).

---

## 1. Construcción de celdas predeterminadas y regla de fusión (`n_2025 >= 200`)

- **Muestra estricta:** asalariados privados (`P6430 == 1`, `OCI == 1`) de 18+ años (`P6040 >= 18`), **sin filtrar por ingreso**: `408.552` observaciones totales (`146.826` en 2024; `149.602` en 2025; `112.124` en ene.–sep. 2026). *(Nota técnica: se retuvo el 100 % de las observaciones; 1 observación con `P3042 == 99` en agricultura se asignó a `<= primaria` y 18 observaciones con `RAMA2D_R4 == 00` a `R-U / Servicios` para no descartar registros.)*
- **Cruce inicial (4 dimensiones):** Educación (`4`) × Edad (`4`) × Rama CIIU Rev. 4 A.C. (`14` grandes secciones) × Dominio geográfico (`23 ciudades`, `resto urbano`, `rural`) → **`667` celdas iniciales no vacías** (`161` con `n_2025 >= 200` y `506` con `n_2025 < 200`).

### Secuencia determinística de fusión aplicada

| Paso | Regla aplicada | Celdas resultantes | Celdas finales originadas en este paso |
|---|---|---:|---:|
| 0 | Cruce inicial (`Edu × Edad × CIIU-14 × Dominio`) | `667` | `60` *(sin fusión)* |
| 1a | Dominio: `resto urbano + rural → resto_pais` | `458` | `36` |
| 1b | Dominio: colapso de los 3 dominios → `nacional` | `279` | `46` |
| 2a | Edad adyacente: `60+ + 45–59 → 45+` | `234` | `10` |
| 2b | Edad adyacente: `18–28 + 29–44 → 18–44` | `213` | `6` |
| 3 | Rama: agrupación en `6` macro-sectores dentro del mismo nivel educativo | `183` | `22` |
| 4 | Residual: absorción en categoría educativa adyacente dentro del mismo macro-sector | **`181`** | `1` |

- **Panel final balanceado:** **`181` celdas × `11` trimestres (`2024Q1–2026Q3`) = `1.991` observaciones celda-trimestre** (`n_2025` mínimo = `201`, mediana = `561`, máximo = `5.957`; `n` muestral por celda-trimestre: mínimo = `30`, p5 = `55`, mediana = `137`).

### Distribución de exposición predeterminada (`Bite_c`) y control de Ley 2101 (`LeyExp_c`)

Todas las medidas ponderadas con `FEX_C18` (estadísticos transversales ponderados por población expandida de la celda en 2025):

| Variable | Definición | Media pond. | DE pond. | Mín. | p25 | p75 | Máx. |
|---|---|---:|---:|---:|---:|---:|---:|
| **`Bite_2025`** (principal) | `%` en `[0,95 × $1.423.500 ; $1.750.905)` en 2025 | `43,94 %` | `17,70 pp` | `6,51 %` | `31,28 %` | `55,27 %` | `74,08 %` |
| **`Bite_2024`** (rob. a) | `%` en `[0,95 ; 1,23) × $1.300.000` en 2024 | `43,37 %` | `18,18 pp` | `5,98 %` | `30,76 %` | `55,63 %` | `73,68 %` |
| **`Bite_2025_band`** (rob. b) | `%` en `[0,95 ; 1,05] × $1.423.500` en 2025 | `28,38 %` | `13,07 pp` | `4,10 %` | `19,08 %` | `37,05 %` | `62,19 %` |
| **`LeyExp_2025`** (control) | `%` con `P6800 > 44h` en 2025 | `65,39 %` | `10,01 pp` | `31,34 %` | `58,22 %` | `72,94 %` | `83,01 %` |
| **`LeyExp_2024`** (placebo) | `%` con `P6800 > 44h` en 2024 | `79,79 %` | `10,20 pp` | `37,87 %` | `72,41 %` | `86,34 %` | `95,61 %` |

- `Corr(Bite_2025, Bite_2024) = 0,9573` (alta estabilidad intertemporal de la exposición predeterminada).
- `Corr(Bite_2025, LeyExp_2025) = 0,5577` (confirma que las celdas más expuestas al SMMLV también estaban más expuestas a la Ley 2101, haciendo indispensable el control `LeyExp_c × Post_t` / `LeyExp_c × Trimestre_t`).

---

## 2. Resultados TWFE principales y sensibilidad (`N = 1.991`, `G_celda = 181`, `G_dom = 5`, `G_rama×dom = 42`)

Modelo estimado por WLS ponderado por la población expandida de la celda en 2025, con efectos fijos de celda (`alpha_c`) y trimestre (`delta_t`), e interacción `LeyExp_2025 × Post_t` en todas las especificaciones. Los coeficientes reflejan el efecto por un cambio de `100 pp` (`0 → 1`) en `Bite_c`.

### 2.1 Especificación principal (`Bite_2025`)

| Resultado | `N` (`G_celda`) | β S1-2026 (EE celda; *p*) | β T3-2026 (EE celda; *p*) | **β 2026 total (EE celda; *p*)** | EE dom. (*p* dom.)† | EE rama×dom (*p* rama×dom) | γ `LeyExp_25 × 2026` (*p*) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **1. Horas habituales medias (`P6800`)** | `1.991` (`181`) | `+0,1794` (`0,5475`; `0,7432`) | `-1,1350` (`0,8643`; `0,1891`) | **`-0,2587`** (`0,5354`; `0,6289`) | `0,2414` (`0,2839`) | `0,5772` (`0,6540`) | `-1,4780` (`0,1172`) |
| **2. Proporción `<30h` (pp)** | `1.991` (`181`) | `-1,2921` (`1,0976`; `0,2391`) | `-0,0677` (`1,6082`; `0,9664`) | **`-0,8839`** (`1,0245`; `0,3883`) | `0,5477` (`0,1066`) | `1,2493` (`0,4792`) | `+0,6193` (`0,7434`) |
| **3. Proporción `<40h` (pp)** | `1.991` (`181`) | `-1,9519` (`1,3958`; `0,1620`) | `-1,1241` (`2,1457`; `0,6003`) | **`-1,6760`** (`1,3107`; `0,2010`) | `0,5475` (`0,0022`) | `1,3724` (`0,2220`) | `+1,9374` (`0,4102`) |
| **4. Residuo horas neto Ley 2101 (h)** | `1.991` (`181`) | `+0,3939` (`0,5364`; `0,4627`) | `-0,7594` (`0,8566`; `0,3754`) | **`+0,0095`** (`0,5218`; `0,9855`) | `0,2096` (`0,9639`) | `0,5470` (`0,9861`) | `+0,3463` (`0,7116`) |
| **5a. Salario real/hora (COP dic. 2025)** | `1.991` (`181`) | `+822,0` (`762,3`; `0,2809`) | `+863,4` (`1.794,4`; `0,6304`) | **`+835,8`** (`650,5`; `0,1989`) | `275,3` (`0,0024`) | `613,4` (`0,1730`) | `-98,4` (`0,9036`) |
| **5b. `log` Salario real/hora** | `1.991` (`181`) | **`+0,2299`** (`0,0341`; `<0,0001`) | **`+0,2558`** (`0,0769`; `0,0009`) | **`+0,2385`** (`0,0336`; `<0,0001`) | `0,0293` (`<0,0001`) | `0,0299` (`<0,0001`) | `+0,1387` (`0,0097`) |
| **6. `log` Empleo expandido de la celda** | `1.991` (`181`) | `-0,0933` (`0,0784`; `0,2341`) | **`-0,2004`** (`0,0910`; `0,0276`) | **`-0,1290`** (`0,0651`; `0,0476`) | `0,0993` (`0,1941`) | `0,0737` (`0,0803`) | `-0,0996` (`0,4379`) |
| **7. Formalidad pensión (pp)** | `1.991` (`181`) | `+0,2730` (`2,1868`; `0,9006`) | `-0,7828` (`2,8681`; `0,7849`) | **`-0,0789`** (`1,8149`; `0,9653`) | `2,0784` (`0,9697`) | `1,9856` (`0,9683`) | `-2,0152` (`0,6013`) |

*†Nota sobre agrupación por dominio:* al existir solo `G_dom = 5` grupos de dominio (`23_ciudades`, `resto_urbano`, `rural`, `resto_pais`, `nacional`), los EE por dominio tienden a subestimar la incertidumbre por pocos clústeres; el clúster `rama × dominio` (`G = 42`) ofrece una inferencia mucho más confiable y coincide estrechamente con el clúster por celda (`G = 181`).

### 2.2 Robustez con `Bite_2024` y `Bite_2025_band` (EE agrupados por celda, `N = 1.991`, `G = 181`)

| Resultado | **Robustez (a) `Bite_2024`**: β S1-26 (EE; *p*) | β T3-26 (EE; *p*) | β 2026 total (EE; *p*) | **Robustez (b) `Bite_2025_band`**: β S1-26 (EE; *p*) | β T3-26 (EE; *p*) | β 2026 total (EE; *p*) |
|---|---:|---:|---:|---:|---:|---:|
| **Horas habituales (`P6800`)** | `-0,1357` (`0,5460`; `0,8038`) | `-1,2083` (`0,8460`; `0,1532`) | `-0,4932` (`0,5322`; `0,3541`) | `+0,0579` (`0,7423`; `0,9379`) | `-1,0086` (`1,1280`; `0,3712`) | `-0,2976` (`0,7427`; `0,6886`) |
| **Proporción `<30h` (pp)** | `-0,7726` (`1,0050`; `0,4420`) | `+0,2557` (`1,5423`; `0,8683`) | `-0,4298` (`0,9598`; `0,6543`) | `-0,7849` (`1,5431`; `0,6110`) | `+0,5130` (`2,2050`; `0,8160`) | `-0,3522` (`1,4808`; `0,8120`) |
| **Proporción `<40h` (pp)** | `-1,5774` (`1,3405`; `0,2393`) | `-0,8417` (`2,0480`; `0,6811`) | `-1,3322` (`1,2505`; `0,2868`) | `-2,0182` (`1,8389`; `0,2724`) | `-2,0520` (`2,9648`; `0,4888`) | `-2,0295` (`1,7999`; `0,2595`) |
| **Residuo horas neto Ley 2101** | `+0,0600` (`0,5370`; `0,9110`) | `-0,8724` (`0,8358`; `0,2966`) | `-0,2508` (`0,5198`; `0,6295`) | `+0,3222` (`0,7265`; `0,6574`) | `-0,5147` (`1,1155`; `0,6445`) | `+0,0433` (`0,7235`; `0,9523`) |
| **`log` Salario real/hora** | **`+0,2138`** (`0,0329`; `<0,0001`) | **`+0,2449`** (`0,0671`; `0,0003`) | **`+0,2242`** (`0,0322`; `<0,0001`) | **`+0,2505`** (`0,0441`; `<0,0001`) | **`+0,2900`** (`0,0970`; `0,0028`) | **`+0,2637`** (`0,0455`; `<0,0001`) |
| **`log` Empleo expandido** | `-0,0837` (`0,0750`; `0,2639`) | `-0,1558` (`0,0900`; `0,0835`) | `-0,1078` (`0,0613`; `0,0786`) | `-0,0938` (`0,0965`; `0,3313`) | `-0,2359` (`0,1258`; `0,0607`) | `-0,1411` (`0,0836`; `0,0915`) |
| **Formalidad pensión (pp)** | `+0,5212` (`1,9303`; `0,7871`) | `-1,5400` (`2,6934`; `0,5675`) | `-0,1659` (`1,7161`; `0,9230`) | `+0,6984` (`2,8426`; `0,8059`) | `-3,6300` (`3,7815`; `0,3371`) | `-0,7444` (`2,3365`; `0,7500`) |

---

## 3. *Event Study* trimestral (`base = 2025Q4`) y prueba F conjunta de pre-tendencias

Controlando por `LeyExp_2025 × Trimestre_t` (`N = 1.991`, `G = 181` celdas):

| Resultado (`Bite_2025`) | Pre-tend. `F` (`2024Q1–2025Q3 = 0`) | *p* pre-tend. | β `2026Q1` (EE; *p*) | β `2026Q2` (EE; *p*) | β `2026Q3` (EE; *p*) |
|---|---:|---:|---:|---:|---:|
| **Horas habituales (`P6800`)** | `2,768` | `0,0093` | `+1,9021` (`0,9291`; `0,0406`) | `+0,3008` (`0,9447`; `0,7502`) | `-0,2130` (`1,1498`; `0,8530`) |
| **Proporción `<30h` (pp)** | `0,705` | `0,6679` | `-3,2944` (`1,8109`; `0,0689`) | `+0,2488` (`1,8506`; `0,8931`) | `-0,2985` (`2,1517`; `0,8897`) |
| **Proporción `<40h` (pp)** | `1,059` | `0,3918` | `-4,9127` (`2,4949`; `0,0489`) | `+2,5644` (`2,6890`; `0,3403`) | `-0,3463` (`2,9405`; `0,9062`) |
| **Residuo horas neto Ley 2101** | `2,322` | `0,0272` | `+1,9021` (`0,9291`; `0,0406`) | `+0,3008` (`0,9447`; `0,7502`) | `-0,0519` (`1,1609`; `0,9644`) |
| **Salario real/hora (COP)** | `1,257` | `0,2744` | `-139,4` (`2.278,7`; `0,9512`) | `+1.625,9` (`1.419,4`; `0,2520`) | `+784,6` (`1.826,4`; `0,6675`) |
| **`log` Salario real/hora** | `2,389` | `0,0232` | `+0,1360` (`0,0933`; `0,1450`) | **`+0,1943`** (`0,0662`; `0,0033`) | **`+0,1911`** (`0,0870`; `0,0281`) |
| **`log` Empleo expandido** | `0,907` | `0,5022` | `-0,2787` (`0,1434`; `0,0520`) | `-0,1761` (`0,1308`; `0,1783`) | **`-0,3345`** (`0,1267`; `0,0083`) |
| **Formalidad pensión (pp)** | `0,830` | `0,5634` | `-1,1535` (`3,7658`; `0,7594`) | `-3,9957` (`3,3274`; `0,2298`) | `-3,6303` (`3,7504`; `0,3331`) |

- En `<30h` (`F = 0,71`, *p* = `0,668`) y `<40h` (`F = 1,06`, *p* = `0,392`), las pre-tendencias son planas y ningún trimestre de 2026 muestra un aumento del trabajo parcial (en `2026Q1` incluso cae ligeramente y en `2026Q2–Q3` es cero).
- En horas y residuo de horas, la prueba F detecta una ligera pendiente pre-tratamiento (`p = 0,009` / `0,027`) asociada a la entrada del tope de 44h en `2025Q3–Q4`, pero en `2026Q1–Q3` no hay ninguna caída adicional (`+1,90h`, `+0,30h`, `-0,05h` en residuo).
- En `log_emp`, las pre-tendencias son limpias (`F = 0,91`, *p* = `0,502`) y la contracción relativa aparece en 2026, culminando en **`-0,3345`** (*p* = `0,0083`) en `2026Q3`.

---

## 4. Placebo `2024 vs. 2025` (`2024Q1–2025Q4`, `N = 1.448`, `G = 181`)

Estimado con `Post = 2025` y exposición/control medidos en 2024 (`Bite_2024`, `LeyExp_2024`), ponderado por población expandida de 2024:

| Resultado | `N` (`G`) | **β Placebo 2025 (EE celda; *p*)** | EE rama×dom (*p*) | β S1-2025 (EE; *p*) | β S2-2025 (EE; *p*) | γ `LeyExp_24 × 2025` (*p*) |
|---|---:|---:|---:|---:|---:|---:|
| **Horas habituales (`P6800`)** | `1.448` (`181`) | `+1,0125` (`0,4156`; `0,0148`) | `0,3364` (`0,0026`) | `+0,6801` (`0,4786`; `0,1553`) | `+1,3450` (`0,4726`; `0,0044`) | `-3,5048` (`0,0007`) |
| **Proporción `<30h` (pp)** | `1.448` (`181`) | `-0,6269` (`0,8233`; `0,4464`) | `0,6538` (`0,3377`) | `-0,1438` (`1,0044`; `0,8862`) | `-1,1101` (`0,8631`; `0,1984`) | `+1,7497` (`0,4030`) |
| **Proporción `<40h` (pp)** | `1.448` (`181`) | `-2,3407` (`1,1396`; `0,0400`) | `0,9336` (`0,0122`) | `-1,5940` (`1,4025`; `0,2557`) | `-3,0873` (`1,1782`; `0,0088`) | `+3,7861` (`0,1294`) |
| **Residuo horas neto Ley 2101** | `1.448` (`181`) | `+1,2455` (`0,4391`; `0,0046`) | `0,3629` (`0,0006`) | `+0,8159` (`0,4887`; `0,0950`) | `+1,6750` (`0,5015`; `0,0008`) | `-2,5472` (`0,0176`) |
| **Salario real/hora (COP)** | `1.448` (`181`) | `+221,2` (`1.065,9`; `0,8356`) | `1.029,3` (`0,8298`) | `+847,5` (`1.389,9`; `0,5420`) | `-405,1` (`1.371,1`; `0,7677`) | `+2.709,0` (`0,0445`) |
| **`log` Salario real/hora** | `1.448` (`181`) | `+0,1219` (`0,0405`; `0,0026`) | `0,0382` (`0,0014`) | `+0,1221` (`0,0531`; `0,0216`) | `+0,1217` (`0,0470`; `0,0096`) | `+0,0749` (`0,2486`) |
| **`log` Empleo expandido** | `1.448` (`181`) | `+0,0473` (`0,0566`; `0,4032`) | `0,0731` (`0,5175`) | `+0,0428` (`0,0628`; `0,4954`) | `+0,0518` (`0,0757`; `0,4940`) | `-0,0078` (`0,9419`) |
| **Formalidad pensión (pp)** | `1.448` (`181`) | `+0,6183` (`1,9626`; `0,7527`) | `2,0456` (`0,7624`) | `+1,0251` (`2,0079`; `0,6097`) | `+0,2116` (`2,3576`; `0,9285`) | `-0,7914` (`0,8435`) |

- El placebo de `log` salario/hora (`+0,1219`, *p* = `0,0026`) refleja el aumento real del SMMLV en 2025 (`+9,5 %` nominal vs. `~5,2 %` IPC), aproximadamente la mitad del choque salarial observado en 2026 (`+0,2385`, *p* `< 0,0001`).
- El placebo de empleo (`+0,0473`, *p* = `0,4032`) y formalidad (`+0,62 pp`, *p* = `0,7527`) es estadísticamente nulo.
- En horas (`+1,01h`, *p* = `0,0148`), el control `LeyExp_24 × 2025` absorbe una caída fuerte (`-3,50h`, *p* = `0,0007`) por la reducción de 46h a 44h en S2-2025, dejando una ligera pendiente positiva en `Bite_2024` (opuesta a cualquier recorte de jornada).

---

## 5. Diagnóstico de estabilidad de composición de las celdas (`ene.–sep. 2026 vs. ene.–sep. 2025`)

Se comparó el tamaño muestral (`n`) y expandido (`emp_mo`) de cada una de las `181` celdas en ventanas estacionales idénticas (`ene.–sep. 2025` vs. `ene.–sep. 2026`; total asalariados privados 18+: `10.394,8k → 10.652,3k`, `+2,48 %`; muestra `111.402 → 112.124`, `+0,65 %`):

| Medida de exposición | Métrica de estabilidad de celda | Pendiente WLS (EE HC1; *p*) | Pendiente OLS (EE HC1; *p*) | *r* de Pearson |
|---|---|---:|---:|---:|
| **`Bite_2025`** | `Δ log(Empleo expandido)` | **`-0,1720`** (`0,0481`; `0,0004`) | `-0,1460` (`0,0627`; `0,0199`) | `-0,1577` |
| **`Bite_2025`** | `Δ % n muestral sin ponderar` | **`-35,74 %`** (`3,39`; `<0,0001`) | `-32,22 %` (`4,05`; `<0,0001`) | `-0,4752` |
| **`Bite_2025`** | `Δ Participación en empleo (pp)` | **`-0,1660`** (`0,0546`; `0,0024`) | `-0,1193` (`0,0348`; `0,0006`) | `-0,2873` |
| **`Bite_2024`** | `Δ log(Empleo expandido)` | **`-0,1648`** (`0,0458`; `0,0003`) | `-0,1436` (`0,0588`; `0,0146`) | `-0,1610` |
| **`Bite_2025_band`** | `Δ log(Empleo expandido)` | **`-0,2335`** (`0,0683`; `0,0006`) | `-0,2098` (`0,0847`; `0,0133`) | `-0,1768` |

**Reporte explícito de inestabilidad de composición:** **sí existe un cambio significativo de tamaño relativo de las celdas correlacionado negativamente con `Bite_c`** (*p* = `0,0004` en empleo expandido y *p* `< 0,0001` en `n` muestral). Este patrón proviene de un marcado gradiente educativo entre ene.–sep. 2025 y ene.–sep. 2026:
- `<= primaria` (`Bite_2025` medio `43,9 %`): empleo expandido **`-7,46 %`** (`1.016,4k → 940,5k`), muestra `-8,37 %`.
- `bachillerato` (`Bite_2025` medio `52,7 %`): empleo expandido **`+1,25 %`** (`4.796,6k → 4.856,6k`), muestra `-2,06 %`.
- `técnica/tecnológica` (`Bite_2025` medio `48,0 %`): empleo expandido **`+2,34 %`** (`1.824,0k → 1.866,7k`), muestra `-2,49 %`.
- `universitaria+` (`Bite_2025` medio `21,8 %`): empleo expandido **`+8,80 %`** (`2.697,2k → 2.934,6k`), muestra `+11,72 %`.

Esta inestabilidad tiene una doble lectura crucial:
1. Confirma el resultado de margen extensivo del TWFE (`log_emp`: `-0,1290`, *p* = `0,0476` en 2026 total; `-0,2004`, *p* = `0,0276` en T3-2026): las celdas más expuestas al SMMLV perdieron peso relativo en el empleo asalariado privado.
2. Introduce una cautela interpretativa sobre el cero en horas: si quienes salieron de las celdas de alto `Bite_c` tenían jornadas más cortas (selección extensiva), el promedio de horas entre quienes permanecieron ocupados podría sesgarse ligeramente hacia arriba; sin embargo, esto de ninguna manera rescata el artefacto del DDD por ingreso actual (`+2` a `+4 pp` en `<30h`), que operaba en dirección opuesta por truncamiento del umbral de `$1,8M`.

---

## 6. Veredicto explícito

> **Veredicto: NO sobrevive el efecto en horas ni en trabajo de medio tiempo (`<30h` / `<40h`) cuando se elimina el sesgo de composición por ingreso actual mediante celdas predeterminadas y se controla por exposición a la Ley 2101.**

**Sustento cuantitativo exacto:**
1. **El diseño sí tiene primera etapa potente (no es un falso negativo por falta de poder):** las celdas con mayor `Bite_2025` registran un aumento altamente significativo del salario real por hora (`log_real_hourly_wage`: **`+0,2385`**, `EE = 0,0336`, *p* `< 0,0001` en 2026 total; `+0,2299` en S1 y `+0,2558` en T3), robusto con `Bite_2024` (`+0,2242`, *p* `< 0,0001`) y `Bite_2025_band` (`+0,2637`, *p* `< 0,0001`).
2. **Cero estadístico robusto en todo el margen intensivo:**
   - **Horas habituales (`P6800`):** β 2026 = **`-0,2587h`** (`EE = 0,5354`; *p* = `0,6289`; S1 = `+0,1794h`, *p* = `0,7432`; T3 = `-1,1350h`, *p* = `0,1891`).
   - **Residuo neto de Ley 2101:** β 2026 = **`+0,0095h`** (`EE = 0,5218`; *p* = `0,9855`; S1 = `+0,3939h`, *p* = `0,4627`; T3 = `-0,7594h`, *p* = `0,3754`).
   - **Medio tiempo `<30h`:** β 2026 = **`-0,8839 pp`** (`EE = 1,0245`; *p* = `0,3883`; S1 = `-1,2921 pp`, *p* = `0,2391`; T3 = `-0,0677 pp`, *p* = `0,9664`; pre-tendencias *p* = `0,6679`).
   - **Jornada parcial `<40h`:** β 2026 = **`-1,6760 pp`** (`EE = 1,3107`; *p* = `0,2010`; S1 = `-1,9519 pp`, *p* = `0,1620`; T3 = `-1,1241 pp`, *p* = `0,6003`; pre-tendencias *p* = `0,3918`).
   - Todos estos ceros se mantienen inalterados al reemplazar `Bite_2025` por `Bite_2024` o `Bite_2025_band` y al agrupar los errores estándar por `rama × dominio` (*p* entre `0,222` y `0,986`).
3. **Implicación directa para el *policy brief*:** el fuerte aumento de `<30h` (`+1,96 pp` S1 / `+4,07 pp` T3) y el recorte de horas (`-1,27h` / `-1,56h`) obtenidos en el DDD individual de `src/02_audit_cruz_ossa.py` eran un **artefacto de selección endógena del corte de ingreso actual (`<= $1,8M`)**: al subir el SMMLV `+23 %` nominal, los trabajadores de tiempo completo salieron de la banda `<= $1,8M`, dejando mecánicamente sobrerrepresentados allí a quienes trabajan menos horas. En cambio, en celdas predeterminadas, el ajuste estadísticamente detectable no ocurre en la jornada laboral ni en la formalidad (`-0,08 pp`, *p* = `0,965`), sino en una **contracción relativa del empleo asalariado privado de la celda** (`log_emp`: **`-0,1290`**, *p* = `0,0476` en 2026 total; **`-0,2004`**, *p* = `0,0276` en T3-2026, con pre-tendencias limpias *p* = `0,502` y placebo 2024–2025 nulo *p* = `0,403`).
