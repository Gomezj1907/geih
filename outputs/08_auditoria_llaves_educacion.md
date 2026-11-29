# Auditoría: llaves de archivo y salto educativo de 2026

> Script reproducible de auditoría: [08_audit_keys_education.py](file:///c:/dev/geih/src/08_audit_keys_education.py)

---

## 1. Veredicto

**En palabras simples:** El salto educativo de 2026 no proviene de un error de nuestro código ni de un cambio en los identificadores de hogar, tampoco de quién responde la encuesta: ya viene impreso dentro de los archivos crudos originales del DANE desde enero de 2026.

**Conclusión en una frase:** Se descartan fallas de empalme, cambios no manejados de llaves o sesgo por cambio de informante, por lo que el salto educativo de 2026 (`−1,55 pp` en cohortes adultas de 30–65 años y `−2,42 pp` en adultos de 35–60 años) corresponde a una discontinuidad presente en los microdatos crudos del DANE sin explicación documentada en el formulario, manual ni diccionario.

| Opción | Diagnóstico | ¿Aplica? | Evidencia decisiva |
| :--- | :--- | :---: | :--- |
| **(a)** | Error de nuestro pipeline (`src/01`–`07`) | **No** | Los archivos crudos sin uniones de *Características generales* reproducen [geih_panel.parquet](file:///c:/dev/geih/outputs/processed/geih_panel.parquet) con **diferencia exacta `0,000000 pp`** en todos los grupos/códigos `P3042` (`2024–2026`), en la serie mensual `35–60` y en las regresiones de pseudo-cohortes (`β_2026 = −1,5510 pp`). |
| **(b)** | Cambio de estructura del archivo DANE que el pipeline no manejaba | **No** | Pese a lo anunciado en el diccionario (`NUMBER(15)`/`NUMBER(4)`), en los **132 archivos crudos reales** (`2024-01` a `2026-09`) `DIRECTORIO` mantuvo exactamente **7 dígitos** (`7.655.976` a `8.744.302`) y `HOGAR` **1 dígito** (`1` a `7`), con **0 duplicados**, `DIRECTORIO` guardado como `int64` sin pérdida de precisión y uniones **100% `1:1`** (`right_only = 0`). |
| **(c)** | Cambio en la mezcla de informantes (`P6016`) | **No** | En adultos de 35–60 años, el auto-reporte (`P6016 == ORDEN`) apenas varió `−0,25 pp` (`97,76% → 97,52%`); en la descomposición exacta de Kitagawa, la mezcla de informantes aporta **`+0,0284 pp` (`−1,17%`, signo contrario)** y el **`101,17%`** de la caída (`−2,4477 pp`) ocurre *dentro* de los propios informantes directos. |
| **(d)** | **Discontinuidad presente en los datos crudos del DANE sin explicación en la documentación** | **Sí** | En los microdatos crudos sin unir aparece un **escalón estructural nítido en enero de 2026 (`2026-01`)** de `−2,40 pp` ($t = -4{,}48$, $p = 1{,}0 \times 10^{-4}$ en adultos 35–60), concentrado en **las 23 áreas metropolitanas** (`−3,91 pp`, $t = -5{,}77$; presente en 19 de las 23 ciudades) y desplazando registros desde primaria/secundaria/ninguno hacia universitaria, especialización, maestría y tecnológica. |

---

## 2. Llaves y estructura de archivos

**En palabras simples:** Las llaves reales de los archivos del DANE entre 2024 y septiembre de 2026 no sufrieron la expansión anunciada en el diccionario de datos, no presentan duplicados ni pérdidas al unirse entre módulos, y el panel construido por `src/01` conserva cada registro íntegro y sin pérdida de precisión.

Tablas de respaldo: [08_v1_schema_keys_monthly.csv](file:///c:/dev/geih/outputs/tables/08_v1_schema_keys_monthly.csv), [08_v1_directorio_overlap.csv](file:///c:/dev/geih/outputs/tables/08_v1_directorio_overlap.csv) y [08_v1_merge_diagnostics.csv](file:///c:/dev/geih/outputs/tables/08_v1_merge_diagnostics.csv).

### 2.1 Integridad crudo (ANDA ZIP) ↔ extraído (`data/interim/GEIH`)
- **33 de 33 meses (`2024-01` a `2026-09`) verificados 1-a-1:** el archivo `.extraido.sha256` coincide exactamente con el hash SHA-256 de cada `GEIH_YYYY-MM.zip` en `data/raw/GEIH/`.
- **Conteo y tamaño exacto en bytes de CSV:** coincidencia 100% en los 33 meses (`2024-03` y `2024-04` vienen empaquetados con un `CSV.zip` interno dentro del ZIP mensual, cuyos 8 CSV y tamaños exactos también coinciden 1-a-1; lo mismo verificado para los 24 meses `2022–2023`, donde 9 meses usan `CSV.zip` anidado).

### 2.2 Esquema real, longitudes de llave y cambios mensuales (132 archivos: 33 meses × 4 módulos)
- **Columnas de identificación (`PERIODO`, `MES`, `PER`, `REGIS`, `DIRECTORIO`, `SECUENCIA_P`, `ORDEN`, `HOGAR`):** todas presentes en los **132 de 132 archivos** (`2024-01` a `2026-09`). No aparecieron columnas de llave nuevas en 2026 frente a 2024–2025.
- **Longitudes reales en texto crudo y rangos numéricos (0 valores no numéricos):**
  - `DIRECTORIO`: **siempre 7 caracteres** (`min_len = 7`, `max_len = 7`) en los 132 archivos; `2024`: `7.655.976..8.086.871`; `2025`: `8.086.872..8.473.908`; `2026`: `8.473.909..8.744.302`. **Cero cambios de longitud.**
  - `SECUENCIA_P`: longitud `1..1`, valores `1..7` (`caracter`, `fuerza_trabajo`, `ocupados`) y `1..6` (`no_ocupados`).
  - `ORDEN`: longitud `1..2`, valores `1..25` (`caracter`), `1..24` (`fuerza_trabajo`, `no_ocupados`), `1..22` (`ocupados`).
  - `HOGAR`: longitud `1..1`, valores `1..7` (`caracter`, `fuerza_trabajo`, `ocupados`) y `1..6` (`no_ocupados`).
- **Meses donde cambia el esquema de columnas o formato (todos en enero o agosto de 2026):**
  - `caracter`: `67` cols (`2024-01`..`2024-12`) $\rightarrow$ `55` cols en **`2025-01`** (salen `P3147S1`..`P3147S11`, `P3147S10A1`); estable en `55` cols hasta `2026-09`.
  - `fuerza_trabajo`: `43` cols (`2024`) $\rightarrow$ `42` cols en **`2025-01`** (sale `P6290`); estable hasta `2026-09`.
  - `ocupados`: `200` cols (`2024`) $\rightarrow$ `202` cols en **`2025-01`** $\rightarrow$ `208` cols en **`2026-01`** (entran `P3363S1`, `P3560`..`P3563`, `P1879S1`).
  - `no_ocupados`: `37` cols (`2024–2025`) $\rightarrow$ `36` cols en **`2026-01`** (sale `P7440`).
  - **Cambios cosméticos desde `2026-08`:** la extensión pasa de `.CSV` a `.csv` minúscula en todos los módulos; los nombres de archivo de `Fuerza de trabajo` (y `Datos del hogar...`) incluyen espacio no rompible (`\xa0`), y en `AREA` los faltantes empiezan a venir como `'  '` (dos espacios) además de vacío, lo cual hizo cambiar la inferencia automática de `read_csv` de `float64` a `str` (manejado correctamente por [01_build_panel.py](file:///c:/dev/geih/src/01_build_panel.py#L173-L175) mediante `.str.strip()` + `pd.to_numeric`).

### 2.3 Unicidad, persistencia de `DIRECTORIO` y auditoría de `src/01_build_panel.py`
- **Duplicados por mes y módulo:** **0 duplicados** en los **132 de 132 archivos** tanto con la llave de 3 campos `(DIRECTORIO, SECUENCIA_P, ORDEN)` como con la de 4 campos `(DIRECTORIO, SECUENCIA_P, ORDEN, HOGAR)`, evaluado en texto crudo, en `int64/float64` y tras conversión simulada a `float32` (`0` colisiones; `max_abs_err = 0,0` porque `8.744.302 < 2^{24} = 16.777.216`).
- **Persistencia intermensual de `DIRECTORIO`:** **0 valores compartidos (`0,0000%` de solapamiento)** entre cualquier par de meses consecutivos (`2024-01→2024-02` hasta `2026-08→2026-09`) y **0 entre años** (`2024∩2025`, `2025∩2026`, `2024∩2026`). En los 3 años el conteo único anual es exactamente igual a la suma de únicos mensuales (`288.604` en 2024; `290.925` en 2025; `217.616` en ene.–sep. 2026; `797.145` en total). **`DIRECTORIO` no cambió de semántica en 2026**: siempre es un identificador único por encuesta/mes sin reutilización longitudinal.
- **Llaves, procedencia y tipos en [01_build_panel.py](file:///c:/dev/geih/src/01_build_panel.py) y [geih_panel.parquet](file:///c:/dev/geih/outputs/processed/geih_panel.parquet):**
  - Llaves de unión y chequeo de duplicados: `MERGE_KEYS = ["DIRECTORIO", "SECUENCIA_P", "ORDEN"]` ([L37](file:///c:/dev/geih/src/01_build_panel.py#L37)); valida duplicados lanzando `ValueError` ([L395-L398](file:///c:/dev/geih/src/01_build_panel.py#L395-L398), [L409-L411](file:///c:/dev/geih/src/01_build_panel.py#L409-L411)) y une con `how="left", validate="one_to_one"` ([L401](file:///c:/dev/geih/src/01_build_panel.py#L401), [L412](file:///c:/dev/geih/src/01_build_panel.py#L412)).
  - Procedencia de variables clave: `P6040`, `P3271`, `P3042`, `FEX_C18`, `CLASE`, `AREA` provienen directamente de **`CARACTER_COLS`** ([L40-L52](file:///c:/dev/geih/src/01_build_panel.py#L40-L52)); `OCI` de **`OCUPADOS_COLS`** ([L54-L91](file:///c:/dev/geih/src/01_build_panel.py#L54-L91)); `DSI`, `FFT` de **`NO_OCUPADOS_COLS`** ([L93-L100](file:///c:/dev/geih/src/01_build_panel.py#L93-L100)).
  - Tipos reales en `geih_panel.parquet` (`2.247.508` filas): `DIRECTORIO`, `SECUENCIA_P`, `ORDEN`, `HOGAR`, `P6040`, `P3271`, `CLASE` están en **`int64`** (0 nulos, **sin downcast a `float32`**); `FEX_C18` en **`float64`**; `P3042`, `AREA`, `OCI`, `DSI`, `FFT` en `float32`. *(Nota preventiva: en [L485-L490](file:///c:/dev/geih/src/01_build_panel.py#L485-L490), `DIRECTORIO` no está en `keep_float64` y solo evitó el downcast a `float32` porque llegó como `int64` sin nulos; si en el futuro superara `16,77 millones`, convendría añadir `DIRECTORIO` a `keep_float64` aunque hoy es 100% exacto).*
  - Consistencia de `FEX_C18` entre módulos: en los 33 meses, `FEX_C18` en `ocupados`, `no_ocupados` y `fuerza_trabajo` coincide con `caracter` con **`max_abs_diff = 0,0`**.

### 2.4 Tasas de emparejamiento entre módulos (`2024`, `2025`, `2026`)
En los **99 emparejamientos** (33 meses × 3 pares: `caracter ↔ ocupados`, `caracter ↔ no_ocupados`, `caracter ↔ fuerza_trabajo`):
- Multiplicidad **`1:1` en 99/99**, **`right_only = 0`** (`100,0000%` del módulo derecho empareja en `caracter`) y agregar `HOGAR` a la llave de unión **no cambia una sola fila** (`hogar_4key_differs = False` en 99/99).
- Cobertura estable en 2026 frente a 2024–2025:
  - `caracter ↔ ocupados`: `both` = `40,79%–43,67%` (2024), `41,73%–45,11%` (2025), `42,58%–44,61%` (2026).
  - `caracter ↔ no_ocupados`: `both` = `35,86%–38,11%` (2024), `35,10%–37,95%` (2025), `35,54%–37,57%` (2026).
  - `caracter ↔ fuerza_trabajo`: `both` = `78,80%–80,04%` (2024), `79,60%–80,32%` (2025), `80,03%–80,42%` (2026), con partición exacta `both(ocupados) + both(no_ocupados) == both(fuerza_trabajo)` en los 33 meses.

---

## 3. Educación sin uniones vs. panel

**En palabras simples:** Si leemos únicamente el archivo crudo de *Características generales* con su propio factor de expansión y sin unir ningún otro módulo, obtenemos exactamente los mismos números —hasta el último decimal— que arroja el panel unificado, incluido el salto de `−1,55 pp` en las cohortes adultas de 30–65 años.

Tablas y gráfico: [08_v2_p3042_raw_vs_panel.csv](file:///c:/dev/geih/outputs/tables/08_v2_p3042_raw_vs_panel.csv), [08_v2_pseudocohorts_raw_vs_panel.csv](file:///c:/dev/geih/outputs/tables/08_v2_pseudocohorts_raw_vs_panel.csv) y [08_v2_p3042_raw_vs_panel.png](file:///c:/dev/geih/outputs/charts/08_v2_p3042_raw_vs_panel.png).

### 3.1 Distribución de `P3042` en PET 18+ (ene.–sep. 2024, 2025 y 2026)
- **Muestra total (`1.381.586` observaciones en `P6040 >= 18`, 0 `NaN` en `P3042`):** diferencia máxima absoluta entre la versión cruda sin uniones y `geih_panel.parquet` a través de los 4 grupos, agregados y 14 códigos (`1–13` + `99`) en los 3 años:
  - `max |diff_n_unw| = 0`
  - `max |diff_pet_k| = 0,000000e+00` miles
  - `max |diff_share_pp| = 0,000000e+00` pp

| Grupo / Nivel (`P3042`) — PET 18+ ene.–sep. | 2024 (%) | 2025 (%) | 2026 (%) | Cambio `25→26` (miles) | Cambio `25→26` (pp) | Dif. crudo − panel |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Total PET 18+** (`miles`) | `37.503,75k` | `38.083,61k` | `38.668,18k` | **`+584,57k`** (`+1,54%`) | `—` | `0,000000` |
| **$\le$ Bachillerato (`1–6`)** | `69,2400%` | `69,1237%` | `67,4650%` | **`−237,33k`** (`−0,90%`) | **`−1,6587 pp`** | `0,000000` |
| — Primaria (`1–3`) | `26,6415%` | `26,3704%` | `25,0725%` | `−347,74k` (`−3,46%`) | **`−1,2979 pp`** | `0,000000` |
| — Bachillerato (`4–6`) | `42,5985%` | `42,7533%` | `42,3925%` | `+110,41k` (`+0,68%`) | `−0,3608 pp` | `0,000000` |
| **Superior (`7–13`)** | `30,7577%` | `30,8761%` | `32,5349%` | **`+821,93k`** (`+6,99%`) | **`+1,6588 pp`** | `0,000000` |
| — Técnica / Tecnol. (`7–9`) | `11,6895%` | `11,9083%` | `12,0003%` | `+105,20k` (`+2,32%`) | `+0,0920 pp` | `0,000000` |
| — Universitaria / Posgr. (`10–13`) | `19,0682%` | `18,9678%` | `20,5346%` | **`+716,73k`** (`+9,92%`) | **`+1,5668 pp`** | `0,000000` |
| **No informa (`99`)** | `0,0022%` | `0,0002%` | `0,0001%` | `−0,03k` | `−0,0001 pp` | `0,000000` |

Desglose por los 13 códigos + `99` en PET 18+ (`ene.–sep. 2025 → 2026`, `diff crudo − panel = 0`):
- **Pierden participación:** `3. Básica primaria` (`21,63% → 20,51%`, **`−1,1190 pp`**, `−306,24k`), `4. Básica secundaria` (`10,80% → 10,51%`, `−0,2869 pp`, `−47,83k`), `1. Ninguno` (`4,73% → 4,56%`, `−0,1742 pp`, `−39,70k`), `8. Técnica profesional` (`7,83% → 7,72%`, `−0,1054 pp`, `+4,99k`), `5. Media académica` (`29,55% → 29,49%`, `−0,0616 pp`, `+148,94k`), `7. Normalista` (`−0,0146 pp`), `6. Media técnica` (`−0,0123 pp`), `2. Preescolar` (`−0,0048 pp`), `99. No informa` (`−0,0001 pp`).
- **Ganan participación:** `10. Universitaria` (`14,65% → 15,43%`, **`+0,7809 pp`**, `+387,61k`), `11. Especialización` (`2,71% → 3,12%`, **`+0,4049 pp`**, `+172,42k`, `+16,69%`), `12. Maestría` (`1,42% → 1,77%`, **`+0,3527 pp`**, `+144,70k`, `+26,73%`), `9. Tecnológica` (`3,91% → 4,12%`, `+0,2121 pp`, `+104,86k`) y `13. Doctorado` (`0,18% → 0,21%`, `+0,0283 pp`, `+12,00k`, `+17,40%`).

![Comparativo crudo sin uniones vs. panel](file:///c:/dev/geih/outputs/charts/08_v2_p3042_raw_vs_panel.png)

### 3.2 Re-test de pseudo-cohortes (`run_test_2a` de `src/07`, ene.–sep. `2022–2026` sin uniones)
Replicando exactamente `run_test_2a` con `2.366.833` registros de PET 18+ leídos **únicamente** desde los CSV crudos de *Características generales* (`120` cohortes sin fusiones, `min_n = 594`), la comparación contra [07_test2a_pseudocohorts_reg.csv](file:///c:/dev/geih/outputs/tables/07_test2a_pseudocohorts_reg.csv) arroja **diferencia máxima `0,000e+00`** en todos los parámetros:

| Subgrupo (cohortes 2022, ponderado `PET 2022`) | $\theta$ tendencia (`pp/año`) | $\beta_{2026}$ crudo sin uniones (`pp`) | EE ($p$-valor) | $\beta_{2026}$ panel `src/07` | Diferencia |
| :--- | ---: | ---: | :---: | ---: | ---: |
| **Adultos 30–65 en 2022** (`72` cohortes) | `+0,2575` | **`−1,5510`** | `0,2870` (`6,50e−8`) | `−1,5510` | `0,000e+00` |
| **Adultos 30+ en 2022** (`96` cohortes) | `+0,2150` | **`−1,3282`** | `0,2521` (`1,38e−7`) | `−1,3282` | `0,000e+00` |
| **Adultos 66+ en 2022** (`24` cohortes) | `+0,0131` | `−0,2683` | `0,3380` (`0,427`) | `−0,2683` | `0,000e+00` |
| **Jóvenes 18–28 en 2022** (`24` cohortes) | `−0,5746` | `+0,1122` | `0,4860` (`0,817`) | `+0,1122` | `0,000e+00` |

### 3.3 Cuadre externo con el boletín DANE *«Fuerza laboral y educación 2025»* (`anex-GEIHFLE-2025.xlsx`)
Tabla de respaldo: [08_v2_external_check_2025.csv](file:///c:/dev/geih/outputs/tables/08_v2_external_check_2025.csv) (comparada contra [anex-GEIHFLE-2025.xlsx](file:///c:/dev/geih/data/external/anex-GEIHFLE-2025.xlsx), pestañas `Código_SAS` y `Nivel CINE 11`).

- **Definición oficial del DANE (`CINE 11` Marco 2018):** El boletín no usa `P3042` por sí sola, sino la clasificación `CINE 11` construida combinando **`P3042` (nivel) + `P3042S1` (grado aprobado) + `P3043` (título/diploma obtenido)** sobre la PET 15+ (año completo).
- **Cuadre exacto 2024 y 2025 (crudo sin uniones vs. DANE oficial):** Replicando exactamente la sintaxis de `Código_SAS` sobre nuestros CSV crudos de *Características generales* sin uniones, el empate con [anex-GEIHFLE-2025.xlsx](file:///c:/dev/geih/data/external/anex-GEIHFLE-2025.xlsx) es **milimétrico (`max |dif| = 0,0006 mil` personas; `0,0000 pp`)** en las 8 categorías tanto en 2024 (`40.120,257k` vs. `40.120,258k`) como en 2025 (`40.674,210k` vs. `40.674,210k`). Esto confirma que nuestros microdatos 2024–2025 son idénticos a los usados por el DANE y que **no hubo revisión retrospectiva** de 2025:

| Nivel `CINE 11` (PET 15+, año completo 2025) | Crudo sin uniones (miles) | DANE `anex-GEIHFLE-2025` (miles) | Diferencia (miles) | Participación (%) |
| :--- | ---: | ---: | ---: | ---: |
| **Total PET 15+ (2025)** | `40.674,210k` | `40.674,210k` | `+0,0004k` | `100,000%` |
| Ninguno (`CINE 1`) | `5.619,375k` | `5.619,375k` | `+0,0002k` | `13,816%` |
| Educación básica primaria (`CINE 2`) | `8.247,168k` | `8.247,168k` | `−0,0004k` | `20,276%` |
| Educación básica secundaria (`CINE 3`) | `3.052,918k` | `3.052,917k` | `+0,0005k` | `7,506%` |
| Educación media (`CINE 4`) | `14.297,665k` | `14.297,665k` | `+0,0002k` | `35,152%` |
| Técnica profesional y tecnológica (`CINE 5–6`) | `4.192,148k` | `4.192,148k` | `−0,0001k` | `10,307%` |
| Educación universitaria (`CINE 7`) | `3.767,664k` | `3.767,664k` | `+0,0002k` | `9,263%` |
| Postgrado (`CINE 8`) | `1.494,457k` | `1.494,457k` | `−0,0001k` | `3,674%` |
| No informa (`CINE 98–99`) | `2,816k` | `2,816k` | `+0,0001k` | `0,007%` |

- **Hallazgo adicional decisivo — ¿El salto de 2026 también ocurre bajo el `CINE 11` oficial (exigiendo título `P3043`)?** **Sí, con la misma magnitud.** Al aplicar la sintaxis oficial `CINE 11` en ene.–sep. `2024–2026`:
  - En **PET 18+**, `<= Media (CINE 1–4)` estuvo plana de `75,280%` (`2024`) a `75,244%` (`2025`) y cae **`−1,583 pp`** a **`73,661%`** en `2026` (`Superior CINE 5–8`: `+1,577 pp`, liderado por `Postgrado +0,696 pp` y `Universitaria +0,620 pp`).
  - En **adultos de 35–60 años**, `<= Media (CINE 1–4)` pasa de `72,141%` (`2024`) y `71,875%` (`2025`) a **`69,538%`** en `2026` (**`−2,336 pp`**), con un brinco de **`+1,007 pp` en `Postgrado`** (`5,713% → 6,720%`, un salto relativo de `+17,6%` en un solo año en diplomas `P3043` de posgrado), `+0,736 pp` en `Universitaria` y `+0,584 pp` en `Técnica/Tecnológica`, frente a caídas de `−1,194 pp` en `Básica primaria` y `−0,960 pp` en `Ninguno`. Esto descarta que el quiebre de 2026 sea solo un registro de estudios incompletos en `P3042`: **saltan simultáneamente `P3042`, `P3042S1` y los títulos obtenidos `P3043`**.

---

## 4. Serie mensual

**En palabras simples:** Entre adultos de 35 a 60 años —cuya escolaridad ya está terminada—, el porcentaje con hasta bachillerato estuvo plano alrededor de `70,5%` durante los 24 meses de 2024 y 2025 y cayó de golpe en **enero de 2026** a `67,9%`, un escalón concentrado casi por completo en las 23 ciudades principales.

Tablas y gráficos: [08_v3_monthly_35_60_hs.csv](file:///c:/dev/geih/outputs/tables/08_v3_monthly_35_60_hs.csv), [08_v3_monthly_35_60_codes.csv](file:///c:/dev/geih/outputs/tables/08_v3_monthly_35_60_codes.csv), [08_v3_monthly_35_60_domains_cities.csv](file:///c:/dev/geih/outputs/tables/08_v3_monthly_35_60_domains_cities.csv), [08_v3_monthly_hs_raw_vs_panel.png](file:///c:/dev/geih/outputs/charts/08_v3_monthly_hs_raw_vs_panel.png), [08_v3_monthly_p3042_codes.png](file:///c:/dev/geih/outputs/charts/08_v3_monthly_p3042_codes.png) y [08_v3_monthly_domains_cities.png](file:///c:/dev/geih/outputs/charts/08_v3_monthly_domains_cities.png).

### 4.1 Serie mensual 35–60 años (`2024-01` a `2026-09`) y contraste escalón vs. deriva
- **Identidad crudo vs. panel:** `max |diff_raw_minus_panel_pp| = 0,000000 pp` y `max |diff_n| = 0` en los 33 meses (`0` `NaN` en `P3042`; solo 7 casos con código `99` en 2024 y `0` en 2025–2026).
- **¿Escalón o deriva gradual?** **Escalón discreto e inequívoco en enero de 2026 (`2026-01`)**, no una deriva gradual:
  - Promedio 24 meses pre-quiebre (`2024-01` a `2025-12`): **`70,5359%`** (`2025-12 = 70,6939%`).
  - Salto en **`2026-01`**: cae a **`67,8764%`** ($\Delta_m = \mathbf{-2{,}8175\text{ pp}}$; $\Delta_{12} = -2{,}3429\text{ pp}$; $\Delta_{12}$ en feb. y mar. 2026 alcanza `-4,57` y `-4,91 pp`). Promedio 9 meses de 2026: **`67,9294%`** (`−2,6065 pp` frente a 2024–2025; `−2,4193 pp` ponderado ene.–sep. 2025→2026).
  - **Barrido estructural sup-Wald / Chow (`2024-07` a `2026-06`):**
    - Deriva lineal pura ($y \sim t$): $R^2 = 0{,}4376$, `AIC = 102,20`, pendiente `-0,0993 pp/mes`.
    - Modelo con escalón ($y \sim t + \mathbb{I}(t \ge m^*)$): el `argmax |t_d|` recae exactamente en **`2026-01`** con escalón **$d = -2{,}3955\text{ pp}$** (`EE = 0,5345`, **$t = -4{,}482$, $p = 1{,}00 \times 10^{-4}$**), **$R^2 = 0{,}6632$**, `AIC = 87,29`, mientras la pendiente lineal de fondo colapsa a **`−0,0128 pp/mes`** (`p = 0,6127`, estadísticamente nula).
    - También **`2026-01`** es el máximo en modelo con FE trimestrales ($d = -2{,}3725\text{ pp}$, $t = -3{,}747$), test de Chow intercepto+pendiente ($F = 10{,}207$, $p = 4{,}40 \times 10^{-4}$) y barrido sobre $\Delta_{12}$ ($d = -2{,}2660\text{ pp}$, $t = -3{,}848$, $p = 1{,}08 \times 10^{-3}$).

![Serie mensual 35-60 crudo vs. panel y variaciones](file:///c:/dev/geih/outputs/charts/08_v3_monthly_hs_raw_vs_panel.png)

### 4.2 Códigos de `P3042` que pierden y ganan en adultos 35–60 (`ene.–sep. 2025 → 2026`)
- **Códigos que pierden (`−2,4193 pp` netos en `1–6`):** `3. Básica primaria` (`23,33% → 21,73%`, **`−1,6001 pp`**; `−1,84 pp` vs. pre-2026), `4. Básica secundaria` (`10,66% → 10,23%`, **`−0,4273 pp`**), `1. Ninguno` (`3,75% → 3,45%`, **`−0,3030 pp`**) y `5. Media académica` (`30,45% → 30,32%`, `−0,1328 pp`).
- **Códigos que ganan (`+2,4193 pp` netos en `7–13`):** `10. Universitaria` (`12,03% → 12,86%`, **`+0,8312 pp`**), `11. Especialización` (`3,65% → 4,24%`, **`+0,5850 pp`**), `12. Maestría` (`2,11% → 2,59%`, **`+0,4748 pp`**), `9. Tecnológica` (`3,68% → 4,08%`, **`+0,4007 pp`**), `8. Técnica profesional` (`+0,1018 pp`), `6. Media técnica` (`+0,0506 pp`) y `13. Doctorado` (`+0,0315 pp`).

![Desplazamiento por códigos P3042 en adultos 35-60](file:///c:/dev/geih/outputs/charts/08_v3_monthly_p3042_codes.png)

### 4.3 Desagregación por dominio y 23 ciudades (`ene.–sep. 2025 → 2026`, adultos 35–60)
- **Por dominio:** el escalón de enero de 2026 ocurre abrumadoramente en **`23 ciudades`** (`59,92% → 56,40%`, **`−3,5237 pp`**; escalón en `2026-01`: **$d = -3{,}9145\text{ pp}$**, $t = -5{,}771$, $p < 10^{-5}$; `2025-12 = 60,57% → 2026-01 = 57,52% → 2026-02 = 54,39%`). En **`rural`** hay una caída leve/marginal (`93,02% → 91,78%`, `−1,2431 pp`; $d_{2026-01} = -1{,}1338\text{ pp}$, $p = 0{,}052$) y en **`resto urbano`** no existe quiebre en enero de 2026 (`72,76% → 71,62%`, `−1,1389 pp`; $d_{2026-01} = -0{,}2710\text{ pp}$, $p = 0{,}815$).
- **Por las 23 áreas metropolitanas:** el descenso es **generalizado en 19 de las 23 ciudades** (`ene.–sep. 2025 → 2026`), encabezado por Popayán (`−8,91 pp`), Bucaramanga (`−8,00 pp`), Armenia (`−7,27 pp`), Neiva (`−7,24 pp`), Tunja (`−7,12 pp`), Manizales (`−6,54 pp`), Villavicencio (`−5,98 pp`), Pasto (`−4,99 pp`), Montería (`−4,83 pp`), Cartagena (`−4,61 pp`), Pereira (`−4,60 pp`) y Quibdó (`−4,33 pp`), y presente también en Cali (`−3,11 pp`), Barranquilla (`−3,01 pp`), Ibagué (`−2,99 pp`), Medellín (`−2,95 pp`), Bogotá (`−2,93 pp`), Cúcuta (`−2,78 pp`) y Riohacha (`−2,17 pp`). Solo 4 ciudades suben (`Valledupar +0,24 pp`, `Sincelejo +1,00 pp`, `Santa Marta +1,50 pp`, `Florencia +2,57 pp`).

![Cobertura geográfica del quiebre por dominios y 23 ciudades](file:///c:/dev/geih/outputs/charts/08_v3_monthly_domains_cities.png)

---

## 5. Informante

**En palabras simples:** Casi el 98% de los adultos de 35 a 60 años responde la encuesta directamente por sí mismo tanto en 2025 como en 2026, y la caída educativa ocurre dentro de quienes responden por sí mismos, de modo que un cambio de informante no explica nada del fenómeno.

Tablas y gráfico: [08_v4_informant_key_validation.csv](file:///c:/dev/geih/outputs/tables/08_v4_informant_key_validation.csv), [08_v4_informant_monthly_35_60.csv](file:///c:/dev/geih/outputs/tables/08_v4_informant_monthly_35_60.csv), [08_v4_informant_annual_decomp.csv](file:///c:/dev/geih/outputs/tables/08_v4_informant_annual_decomp.csv) y [08_v4_informant_analysis.png](file:///c:/dev/geih/outputs/charts/08_v4_informant_analysis.png).

### 5.1 Validación de llaves para construir `P6016 == ORDEN`
- En los **33 meses (`2024-01` a `2026-09`)**: `0` valores faltantes en `P6016` ni en `ORDEN`, `0` valores fuera de rango (`P6016` entre `1` y `25`, sin `0` ni `99`), `SECUENCIA_P == HOGAR` en el **`100,0%`** de las filas, `0` duplicados por hogar-persona, y **`100,0000%` de coincidencia** de `P6016` contra un `ORDEN` existente dentro de `(DIRECTORIO, SECUENCIA_P)` (y con `+ HOGAR`). Las llaves de 2026 permiten construir `P6016 == ORDEN` sin ninguna ambigüedad.

### 5.2 Auto-reporte vs. tercero y descomposición de Kitagawa (adultos 35–60, `ene.–sep. 2025 → 2026`)
- **Proporción de auto-reporte (`P6016 == ORDEN`) ponderada:** `97,7627%` (`2024`), `97,7627%` (`2025`) y `97,5159%` (`2026`, cambio `−0,2468 pp`). En **`23 ciudades`** no cambió (`98,3346% → 98,3563%`, `+0,0217 pp`).
- **`% <= bachillerato` según tipo de informante:**
  - **Auto-reporte:** `70,4077%` (`2024`) $\rightarrow$ `70,1084%` (`2025`) $\rightarrow$ **`67,6267%` (`2026`, `−2,4817 pp`)**.
  - **Tercero (proxy):** `77,0691%` (`2024`) $\rightarrow$ `80,8732%` (`2025`) $\rightarrow$ **`79,8337%` (`2026`, `−1,0395 pp`)**.
- **Descomposición exacta de Kitagawa (`Δ_total = −2,4193 pp` en `2025 → 2026`):**
  - **Efecto mezcla de informantes:** **`+0,0284 pp` (`−1,1719%` del salto)** — va en dirección contraria porque los terceros reportan ~11–12 pp *más* baja escolaridad, de modo que la mínima caída de `−0,25 pp` en auto-reporte habría empujado el total levemente hacia *arriba*, no hacia abajo.
  - **Efecto intra-grupo (cambio educativo dentro de auto-reporte y proxy):** **`−2,4477 pp` (`101,1719%` del salto)**. En `23 ciudades`, donde el salto es de `−3,5237 pp`, la mezcla explica apenas `+0,11%` (`−0,0038 pp`) y el intra-grupo `−3,5200 pp` (`99,89%`).

![Análisis de informante P6016 y descomposición de Kitagawa](file:///c:/dev/geih/outputs/charts/08_v4_informant_analysis.png)

---

## 6. Qué resultados anteriores hay que volver a correr

**En palabras simples:** Como no hubo ningún error en nuestro código ni en las llaves de unión, no hay que volver a correr ningún script previo para corregir errores de procesamiento; sin embargo, sí conviene tener en cuenta cuáles tablas previas usan la variable de educación afectada en 2026 por los datos del DANE y cuáles quedan completamente intactas.

### 6.1 Por corrección de pipeline / llaves (`src/01`–`07`)
- **Ninguno.** [01_build_panel.py](file:///c:/dev/geih/src/01_build_panel.py) y [geih_panel.parquet](file:///c:/dev/geih/outputs/processed/geih_panel.parquet) reproducen con exactitud los microdatos crudos del DANE. No existe error de empalme ni de ponderación que corregir mediante re-ejecución de `src/01`–`07`.

### 6.2 Sensibilidad a la discontinuidad educativa cruda de 2026 (`P3042`)
1. **No afectados en absoluto (se mantienen intactos sin reservas):**
   - [01_build_panel.py](file:///c:/dev/geih/src/01_build_panel.py) y [02_audit_cruz_ossa.py](file:///c:/dev/geih/src/02_audit_cruz_ossa.py) (totales nacionales, informales, masa salarial y brechas salariales de la vara fija).
   - [03_disagg_and_pila.py](file:///c:/dev/geih/src/03_disagg_and_pila.py): tablas de rama CIIU, edad, posición ocupacional y cuadre PILA/RELAB (`03_relab_high_low_exposure.csv`, `03_geih_vs_relab_pila.csv`, y filas no educativas de `03_disagg_*` y `03_independientes_recomposicion.csv`).
   - [04_causal_bunching_did.py](file:///c:/dev/geih/src/04_causal_bunching_did.py): bunching sobre total de ocupados (`04_bunching_50k_bins.csv`, `04_bunching_sensitivity.csv`, `04_bunching_summary.csv`) y todo el bloque DiD/estudio de eventos de 23 ciudades (`04_city_2025_bite_kaitz.csv`, `04_city_month_panel.csv`, `04_did_23city_results.csv`, `04_event_study_quarterly.csv`, `04_event_study_pretrends.csv`).
   - [07_demographic_transition_tests.py](file:///c:/dev/geih/src/07_demographic_transition_tests.py): validación 2022–2023 (`07_validation_2022_2023.csv`) y series de `FEX_C18` por edad/dominio (`07_test2c_fex_jumps.csv`).

2. **Afectados por el salto crudo en `P3042` (requieren cautela interpretativa o eventual corrida de sensibilidad sin `P3042` / ajustando el salto de 2026):**
   - [03_disagg_and_pila.py](file:///c:/dev/geih/src/03_disagg_and_pila.py): filas de `education` en `03_disagg_monthly_2024_2026.csv`, `03_disagg_jansep_2025_vs_2026.csv` (incluyendo la caída aparente de `−75,4 mil` ocupados con $\le$ bachillerato) y bloques `education_broad`, `education_detail`, `edu_x_ciiu14` en `03_independientes_recomposicion.csv`.
   - [04_causal_bunching_did.py](file:///c:/dev/geih/src/04_causal_bunching_did.py): únicamente `04_bunching_low_edu.csv` (y Panel B de `04_bunching_sensitivity_caps.png`), al restringir por `P3042 in 1..6`.
   - [05_ddd_exposure_cells.py](file:///c:/dev/geih/src/05_ddd_exposure_cells.py): todas sus tablas (`05_cells_*`, `05_ddd_cells_*`), porque `P3042` define las celdas `Educación × Edad × Sector × Dominio` (aunque su enfoque principal en tasas/medias dentro de celda y en horas/salarios es mucho menos vulnerable que los niveles absolutos de empleo).
   - [06_ddd_demographic_cells.py](file:///c:/dev/geih/src/06_ddd_demographic_cells.py): todas sus tablas (`06_demo_cells_*`), porque `P3042` define las 93 celdas; los efectos en `log(PET)` y `log(AsalPriv)` mezclan el salto educativo crudo de 2026, mientras las tasas normalizadas por `PET` de la celda solo quedan sujetas a posible reordenamiento composicional.
   - [07_demographic_transition_tests.py](file:///c:/dev/geih/src/07_demographic_transition_tests.py): sus resultados (`07_test1_*`, `07_test2a_*`, `07_test2b_*`, `07_descomposicion_75k.csv`) siguen siendo válidos precisamente porque su función fue detectar y cuantificar esta anomalía educativa.

---

## 7. Limitaciones y pendientes

**En palabras simples:** Ya quedó comprobado con precisión exacta que nuestros datos de 2024 y 2025 coinciden al 100% con el boletín oficial de educación del DANE, pero sigue abierto por qué los microdatos crudos de las 23 ciudades saltaron en enero de 2026 tanto en nivel educativo como en diplomas obtenidos.

1. **Cuadre externo 2025 cerrado:** completado contra [anex-GEIHFLE-2025.xlsx](file:///c:/dev/geih/data/external/anex-GEIHFLE-2025.xlsx) (`max |dif| = 0,0006k` en las 8 categorías `CINE 11` de 2024 y 2025; ver [08_v2_external_check_2025.csv](file:///c:/dev/geih/outputs/tables/08_v2_external_check_2025.csv)). Queda pendiente, si el DANE publica un boletín o nota técnica de 2026, contrastar si reconocen oficialmente el salto de `CINE 11` en `2026`.
2. **Origen interno del quiebre en `2026-01` dentro del DANE:** esta auditoría demuestra de forma concluyente que la discontinuidad está en los CSV/ZIP crudos de *Características generales*, ocurre exactamente en `2026-01`, se concentra en `23 ciudades` (19 de 23 con caída) y afecta de forma coordinada a **`P3042`, `P3042S1` y `P3043` (`CINE 11`)**, sin deberse a llaves ni a `P6016`. Con los microdatos públicos solos no se puede distinguir si el origen en el DANE fue una renovación de muestra/marco en áreas metropolitanas en enero de 2026, un cambio operativo en campo/captura o una calibración interna no documentada en los diccionarios públicos.
3. **Decisión metodológica para el policy brief:** dado que tanto `P3042` como el `CINE 11` oficial (`P3042 + P3042S1 + P3043`) presentan un quiebre crudo de `−1,55` a `−2,34 pp` en adultos en `2026-01`, para el cierre de celdas demográficas en el brief convendría evaluar una especificación alternativa sin educación (p. ej. `Edad × Sexo × Dominio` o `25 dominios × Edad × Sexo`), o reportar explícitamente el artefacto educativo de los microdatos 2026 como hallazgo de calidad de datos.
