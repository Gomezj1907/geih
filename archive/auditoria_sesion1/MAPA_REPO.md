# Mapa del repositorio `C:\dev\geih` — Tarea 5.1 (auditoría sin cambios)

> Rama: `audit-v1` · Fecha: 29-nov-2026 · Alcance: inventario, entradas/salidas, dependencias, vigencia y deuda técnica.
> **Método:** el código de `src/` se inspeccionó solo a nivel de estructura (imports, rutas de lectura/escritura, constantes de módulo, firmas de funciones), **sin leer su lógica analítica**, para no contaminar la réplica independiente (clean room) de la tarea 5.2. No se modificó ningún archivo existente.

---

## 1. Inventario

### 1.1 Raíz y control de versiones
| Elemento | Estado | Nota |
|---|---|---|
| `README.md` | versionado | Documenta solo la descarga de microdatos (`scripts/descargar_geih.py`). No describe `src/` ni el orden de ejecución. |
| `.gitignore` | versionado | Excluye `data/`, `_vendor/`, `.venv/`, `__pycache__/`, `outputs/processed/`. |
| `.venv/` | fuera de git | Python 3.12. Paquetes: pandas, numpy, scipy, statsmodels, pyarrow, matplotlib, seaborn, openpyxl, formulaic, patsy. **No hay `pyproject.toml`, `requirements.txt` ni `uv.lock`**: el entorno no es reproducible desde el repo. `requests` y `bs4` (que pide el descargador) no están en `.venv`; el descargador los declara en su cabecera PEP 723 y se corre con `uv run`. |
| `_vendor/pulso/` | fuera de git | Clon del registro de enlaces de [pulso](https://github.com/Stebandido77/pulso); solo lo usa el descargador. |
| Ramas | `main` (2 commits), `audit-v1` (esta sesión) | Commits: `cfab8ff` (pasos 01–05) y `1c6aab6` (pasos 06–09 + gráficos editoriales). |

### 1.2 `data/` (fuera de git, ~8,7 GB)
| Carpeta | Contenido | Lo leen |
|---|---|---|
| `data/raw/GEIH/` (4,4 GB) | ZIP mensuales del DANE: 2021 (marco 2005 y marco 2018 por semestre), 2022-01 a 2026-09; `manifest.csv` con URL, bytes, SHA-256 y validación. | `descargar_geih.py` (escribe), `08` (lee ZIP directamente para el chequeo crudo vs. panel) |
| `data/interim/GEIH/<YYYY-MM>/CSV/` (4,3 GB) | CSV extraídos, 8 módulos por mes (Características generales, Hogar y vivienda, Fuerza de trabajo, Ocupados, No ocupados, Migración, Otras formas de trabajo, Otros ingresos). | `01`, `07`, `08`, `09` |
| `data/external/` (2,8 MB) | `anex-GEIHEISS-jul-sep2026.xlsx` (informalidad DANE) → `01`, `07`; `anex-IPC-Indices-oct2026.xlsx` → `02`; `anex-RELAB-empleo-ago2026.xlsx` → `03`; `anex-GEIHFLE-2025.xlsx` → `08`; **`anex-IPC-oct2026.xlsx`: ningún script lo lee**; `bol-GEIHFLE-2025.pdf`: documentación, no lo lee código. | — |
| `data/processed/` | **No existe.** El panel procesado vive en `outputs/processed/` (ignorado por git). | — |

### 1.3 `outputs/`
| Carpeta | Contenido |
|---|---|
| `outputs/processed/` (ignorado) | `geih_panel.parquet` (50 MB, 2024-01 a 2026-09, generado por `01`); `geih_panel_2022_2023_demo.parquet` (16 MB, generado por `07`). |
| `outputs/tables/` | 74 CSV + 1 JSON con prefijo del paso (`00_`–`09_`). |
| `outputs/charts/` | 31 PNG técnicos (`02_`–`09_`). |
| `outputs/charts/editorial/` | 5 PNG para el brief (`fig01`–`fig05`), de `make_editorial_charts.py`. |
| `outputs/*.md` | 7 informes narrativos escritos a mano por el agente previo (ningún script genera `.md`): `summary_report.md` (pasos 01–04, inglés), `revision_externa_resultados.md` (02–04), `revision_horas_celdas_resultados.md` (05), `revision_celdas_demograficas_resultados.md` (06), `07_resumen_transicion_demografica.md`, `08_auditoria_llaves_educacion.md`, `09_muestra_vs_registro.md` (incluye la ficha para el DANE, sección 9). |

### 1.4 Brief (HTML/PDF) — **no está en el repo**
| Archivo | Ubicación | Fecha | Observación |
|---|---|---|---|
| `policy-brief-salario-minimo-2026.pdf` | `C:\Users\…\Downloads\` | 28-nov 16:30 | Anterior a los pasos 05–09. |
| `auditor_a_emp_rica_del_salario_m_nimo_2026_en_colombia.html` | `C:\Users\…\Downloads\` | 28-nov 19:15 | Anterior a los pasos 06–09. Sus títulos de sección incluyen dos hallazgos **ya descartados** (sección 3.2 del handoff): "El empleo nuevo fue para técnicos y universitarios…" y "El ajuste más limpio ocurrió en las horas trabajadas…". Gráficos embebidos como SVG (4), no como PNG del repo. |
| `handoff_salario_minimo_2026.md` | `Downloads\` | 28-nov 16:37 | Handoff previo. Cita cifras a rastrear en 5.3 (p. ej. "+17,2 pp" del Recuadro 1 del IPM; "+16,2 % ene.–sep."). |
| Documentación DANE (diccionarios 2025/2026, formulario, manual de recolección, control de cambios, `anex-GEIH-ene2026.xlsx`) | `Downloads\` | 29-nov | Fuera del repo; ningún script los lee. |

**Recomendación (para la sesión 2):** copiar el brief vigente y la documentación DANE a `docs/` o `data/external/` para que el proyecto sea autocontenido.

### 1.5 Código
| Archivo | Líneas | Funciones | Commit |
|---|---:|---:|---|
| `scripts/descargar_geih.py` | 587 | — | cfab8ff |
| `src/01_build_panel.py` | 609 | 7 | cfab8ff |
| `src/02_audit_cruz_ossa.py` | 1 212 | 9 | cfab8ff |
| `src/03_disagg_and_pila.py` | 1 005 | 14 | cfab8ff |
| `src/04_causal_bunching_did.py` | 785 | 8 | cfab8ff |
| `src/05_ddd_exposure_cells.py` | 950 | 9 | cfab8ff |
| `src/06_ddd_demographic_cells.py` | 1 204 | 16 | 1c6aab6 |
| `src/07_demographic_transition_tests.py` | 1 598 | 30 | 1c6aab6 |
| `src/08_audit_keys_education.py` | 1 901 | 32 | 1c6aab6 |
| `src/09_sample_vs_recording.py` | 2 990 | 53 | 1c6aab6 |
| `src/make_editorial_charts.py` | 640 | 12 | 1c6aab6 |

---

## 2. Ficha por script

Vigencia según la sección 3 del handoff: **V** = vigente (alimenta cifras en firme), **P** = parcialmente vigente, **D** = descartado / superado, **A** = auditoría de calidad de datos (no produce cifras del brief, pero respalda la narrativa).

### `scripts/descargar_geih.py` — V (infraestructura)
- **Entradas:** portal MERCLAB del DANE, `_vendor/pulso/data/sources.json`.
- **Salidas:** `data/raw/GEIH/**.zip`, `data/interim/GEIH/**/CSV`, `data/raw/GEIH/manifest.csv`.
- **Notas:** el único componente documentado en el README; valida SHA-256/CRC. Sin observaciones.

### `src/01_build_panel.py` — V (base de todo)
- **Entradas:** `data/interim/GEIH/2024-01…2026-09` (módulos Características, Fuerza de trabajo, Ocupados, No ocupados), `data/external/anex-GEIHEISS-jul-sep2026.xlsx`.
- **Salidas:** `outputs/processed/geih_panel.parquet`; `tables/00_data_inventory.csv`, `00_module_schemas.json`, `01_validation_gate_monthly.csv`.
- **Construye:** llaves `DIRECTORIO, SECUENCIA_P, ORDEN`; informalidad a la DANE (código STATA del anexo).
- **Vigencia:** su validación (ocupados/TD vs. DANE) es cifra a replicar en 5.2.

### `src/02_audit_cruz_ossa.py` — P
- **Entradas:** `geih_panel.parquet`, `data/external/anex-IPC-Indices-oct2026.xlsx`.
- **Salidas (tablas):** `02_cpi_monthly_2003_2026.csv` (**deflactor que consumen 03, 04, 05, 06, 09**), `02_ossa_monthly_bands.csv` (vara fija, mediana real; alimenta `fig01`), `02_deflactor_and_smmlv_consistency.csv`, `02_pradatos_vs_ossa_summary.csv`, `02_mechanical_vs_real_decomposition.csv`, `02_weighting_diagnostic.csv`, `02_hourly_wage.csv`, `02_intensive_margin_hours.csv`, `02_hours_ley2101_simulation.csv`, `02_hours_ddd_placebo.csv`. 5 gráficos `02_*.png`.
- **Vigente:** IPC/deflactor, vara fija con $1.423.500 (base dic. 2025), mediana real, aumento real del mínimo (17,0 % / 15,7 %).
- **Descartado:** todo el bloque de horas (`02_intensive_margin_hours`, `02_hours_*`, `02_ley2101_ddd_and_hourly_wage.png`) — sección 3.2.
- **Código muerto/peligroso:** la "sección B" (líneas ~690–760) sigue calculando y escribiendo la vara de **$1.449.169** (`bar_avg25`), la que infló el efecto en 7 pp. Debe quedar fuera de cualquier cifra del brief.
- **Pendiente 5.3:** `02_mechanical_vs_real_decomposition.csv` es candidato a la descomposición "+12 / −14 pp"; verificar si usa el deflactor corregido.

### `src/03_disagg_and_pila.py` — P
- **Entradas:** `geih_panel.parquet`, `tables/02_cpi_monthly_2003_2026.csv`, `data/external/anex-RELAB-empleo-ago2026.xlsx`.
- **Salidas:** `03_relab_high_low_exposure.csv` (**vigente**: RELAB por exposición), `03_geih_vs_relab_pila.csv`, `03_disagg_monthly_2024_2026.csv`, `03_disagg_jansep_2025_vs_2026.csv`, `03_independientes_recomposicion.csv` (**descartado**: mecanismo IBC/independientes). 4 gráficos.
- **Nota:** `03_disagg_jansep_2025_vs_2026.csv` lo reutilizan `07` (descomposición de los 75k, descartada) y `fig04` (gradiente educativo, descartado).

### `src/04_causal_bunching_did.py` — P
- **Entradas:** `geih_panel.parquet`, `tables/02_cpi_monthly_2003_2026.csv`.
- **Salidas:** bunching (`04_bunching_50k_bins`, `04_bunching_sensitivity`, `04_bunching_summary`, `04_bunching_low_edu`) — **vigente** (rango −700k a −137k); DiD 23 ciudades (`04_city_2025_bite_kaitz`, `04_city_month_panel`, `04_did_23city_results`, `04_event_study_quarterly`, `04_event_study_pretrends`) — **descartado en horas**; el componente de empleo debe revisarse en 5.2. 5 gráficos.
- **Parámetros:** topes superiores `[2,15; 2,30; 2,50; 2,80]` M y placebo `[3,0; 4,5]` M (líneas 187–188).

### `src/05_ddd_exposure_cells.py` — D (superado por 06 y 09)
- **Entradas:** `geih_panel.parquet`, `tables/02_cpi…csv`. **Salidas:** `05_cells_summary_and_balance`, `05_ddd_cells_main_and_robustness`, `05_ddd_cells_event_study`, `05_ddd_cells_placebo_2024_2025`; 2 gráficos.
- **Vigencia:** sirvió para refutar el efecto en horas; su `log_emp −0,129` está descartado (celdas con rama y PET).
- **Dependencia oculta:** `make_editorial_charts.py` lo **importa como módulo** (`importlib`) para `fig03`, ejecutando su código de nivel superior (modifica `plt.rcParams`).

### `src/06_ddd_demographic_cells.py` — P
- **Entradas:** `geih_panel.parquet`, `tables/02_cpi…csv`. **Salidas:** `06_demo_cells_summary`, `06_demo_cells_twfe_main`, `06_demo_cells_event_study`, `06_demo_cells_placebo_2024_2025`; 1 gráfico.
- **Vigencia:** "sin pérdida de empleo en tasas sobre PET" y primera etapa salarial; pero sus celdas incluyen educación (contaminada por el cambio de muestra). La versión limpia (celdas sin educación) está en `09` parte 3.
- `06_demo_cells_summary.csv` lo consume `07`.

### `src/07_demographic_transition_tests.py` — A / D
- **Entradas:** `data/interim/GEIH/2022-01…2023-12`, `geih_panel.parquet`, `anex-GEIHEISS-jul-sep2026.xlsx`, `tables/06_demo_cells_summary.csv`, `tables/03_disagg_jansep_2025_vs_2026.csv`.
- **Salidas:** **`outputs/processed/geih_panel_2022_2023_demo.parquet` (insumo obligatorio de `09`)**; `07_validation_2022_2023`, `07_test1_*`, `07_descriptivo_tasas_2022_2026`, `07_descomposicion_75k` (**descartada**), `07_test2a_*`, `07_test2b_decomposition`, `07_test2c_fex_jumps`; 3 gráficos.
- **Vigencia:** detectó el salto educativo de 2026, pero su interpretación ("tendencia demográfica") fue superada por `09`. Su única pieza imprescindible hoy es el panel 2022–2023.
- Usa `argparse` (único script de `src/` con CLI).

### `src/08_audit_keys_education.py` — A
- **Entradas:** `data/raw/GEIH/*.zip`, `data/interim/GEIH/`, `geih_panel.parquet`, `data/external/anex-GEIHFLE-2025.xlsx`, `tables/07_test2a_pseudocohorts_reg.csv`.
- **Salidas:** `08_v1_*` (llaves), `08_v2_*` (crudo vs. panel, chequeo externo 2025), `08_v3_*` (serie mensual 35–60), `08_v4_*` (informante); 5 gráficos.
- **Vigencia:** respalda "pipeline limpio". **Advertencia del handoff:** su sección 6 asumió sin probar que la discontinuidad solo afecta la educación.

### `src/09_sample_vs_recording.py` — V (núcleo de la corrección por cambio de muestra)
- **Entradas:** `geih_panel.parquet`, `geih_panel_2022_2023_demo.parquet`, `data/interim/GEIH/` (lee CSV crudos de vivienda/hogar), `tables/02_cpi…csv`, y su propia `09_p2a_socioecon_breaks.csv`.
- **Salidas:** `09_p1_*` (estacionalidad), `09_p2a_*` (indicadores socioeconómicos), `09_p2b_occupation_ciuo`, `09_p2c_p3042_vs_p3043_semesters`, `09_p2d_income_by_edu`, `09_p2e_verdict_matrix`, `09_p3_reweighting_brief_results` (**cifras repesadas del brief**), `09_p3_cells_no_edu_twfe` (**200 celdas sin educación**); 5 gráficos.
- **Estructura:** son **tres scripts concatenados** (bloques en líneas 1, ~806 y ~1673), cada uno con sus propios imports, `ROOT`, paleta, `pick_font`/`fmt_es` (definidos 3 veces) y constantes. Rutas **absolutas** `C:\dev\geih` en las líneas 36, 821 y 1686 (escritas de tres formas distintas).
- Bunching repesado con topes `[2,15; 2,50; 2,80]` M (sin el de 2,30 M que usa `04`).

### `src/make_editorial_charts.py` — P
- **Entradas:** `tables/02_ossa_monthly_bands`, `04_bunching_sensitivity`, `04_bunching_low_edu`, `05_cells_summary_and_balance`, `05_ddd_cells_main_and_robustness`, `03_disagg_jansep_2025_vs_2026`, `03_relab_high_low_exposure`, `03_independientes_recomposicion`; `geih_panel.parquet`; **importa `src/05` como módulo**.
- **Salidas:** `outputs/charts/editorial/fig01–fig05`.

| Figura | Contenido | Estado |
|---|---|---|
| `fig01_sec2_vara_fija` | Vara fija (serie **sin repesar**) | P — actualizar con la cifra repesada o mostrar ambas |
| `fig02_sec3_bunching_topes` | Bunching por tope; título "El supuesto déficit de 700.000…se desinfla" | V — revisar que comunique el rango |
| `fig03_sec5a_celdas_181` | Celdas de `05`; título afirma "contracción relativa en el empleo asalariado expuesto" | **D** (3.2) |
| `fig04_sec5b_gradiente_educativo` | "El empleo nuevo fue para técnicos y universitarios" | **D** (3.2) |
| `fig05_sec6_relab_y_ops` | RELAB por exposición + independientes | P — el panel de independientes está descartado |

---

## 3. Diagrama de dependencias

```mermaid
flowchart LR
  %% Fuentes
  DANE[(Portal DANE<br/>MERCLAB)] --> DL[scripts/descargar_geih.py]
  DL --> RAW[(data/raw/GEIH<br/>ZIP + manifest)]
  DL --> INT[(data/interim/GEIH<br/>CSV 2021–2026-09)]

  subgraph EXT[data/external]
    GEIHEISS[anex-GEIHEISS<br/>jul-sep2026]
    IPC[anex-IPC-Indices<br/>oct2026]
    RELAB[anex-RELAB<br/>ago2026]
    FLE[anex-GEIHFLE-2025]
    IPC2[anex-IPC-oct2026<br/>· sin uso]:::unused
  end

  INT --> S01[01_build_panel]
  GEIHEISS --> S01
  S01 --> PANEL[(geih_panel.parquet<br/>2024-01…2026-09)]

  PANEL --> S02[02_audit_cruz_ossa]
  IPC --> S02
  S02 --> CPI[/02_cpi_monthly.csv<br/>deflactor/]
  S02 --> T02[/02_ossa_monthly_bands<br/>vara fija, mediana/]

  PANEL --> S03[03_disagg_and_pila]
  CPI --> S03
  RELAB --> S03
  S03 --> T03R[/03_relab_high_low_exposure/]
  S03 --> T03D[/03_disagg_jansep/]
  S03 --> T03I[/03_independientes<br/>· descartado/]:::dead

  PANEL --> S04[04_causal_bunching_did]
  CPI --> S04
  S04 --> T04B[/04_bunching_*/]
  S04 --> T04D[/04_did y event study<br/>· horas descartado/]:::dead

  PANEL --> S05[05_ddd_exposure_cells]:::dead
  CPI --> S05
  S05 --> T05[/05_cells_*/]:::dead

  PANEL --> S06[06_ddd_demographic_cells]
  CPI --> S06
  S06 --> T06[/06_demo_cells_summary/]

  INT --> S07[07_demographic_transition_tests]
  PANEL --> S07
  GEIHEISS --> S07
  T06 --> S07
  T03D --> S07
  S07 --> PANEL23[(geih_panel_2022_2023_demo.parquet)]
  S07 --> T07[/07_test2a_pseudocohorts_reg/]

  RAW --> S08[08_audit_keys_education]
  INT --> S08
  PANEL --> S08
  FLE --> S08
  T07 --> S08

  PANEL --> S09[09_sample_vs_recording]
  PANEL23 --> S09
  INT --> S09
  CPI --> S09
  S09 --> T09[/09_p3_reweighting_brief_results<br/>09_p3_cells_no_edu_twfe/]

  T02 --> ED[make_editorial_charts]
  T04B --> ED
  T05 --> ED
  T03D --> ED
  T03R --> ED
  T03I --> ED
  PANEL --> ED
  S05 -. importlib .-> ED
  ED --> FIGS[/editorial fig01–fig05/]

  FIGS -. manual .-> BRIEF[[Brief HTML/PDF<br/>en Downloads, fuera del repo]]
  T09 -. manual .-> BRIEF

  classDef dead fill:#f5d5d0,stroke:#c0392b,color:#1b2733;
  classDef unused fill:#eeeeee,stroke:#8a9099,stroke-dasharray: 4 3;
```

**Orden mínimo de ejecución implícito** (no hay `run_all`): `descargar → 01 → 02 → {03, 04, 05, 06} → 07 → {08, 09} → make_editorial_charts`.
Puntos de acople que rompen la ejecución aislada: `02` produce el deflactor de todos; `07` produce el panel 2022–2023 que necesita `09`; `06 → 07 → 08` encadenan tablas; `make_editorial_charts` necesita `03`, `04`, `05` y ejecuta `05` como módulo.

---

## 4. Deuda técnica detectada

### 4.1 Rutas absolutas
| Archivo | Línea | Valor |
|---|---|---|
| `src/09_sample_vs_recording.py` | 36 | `pathlib.Path(r"C:\dev\geih")` |
| `src/09_sample_vs_recording.py` | 821 | `pathlib.Path(r"c:\dev\geih")` |
| `src/09_sample_vs_recording.py` | 1686 | `pathlib.Path("c:/dev/geih")` |
| `outputs/08_*.md`, `outputs/09_*.md` | encabezado | enlaces `file:///c:/dev/geih/...` |

El resto de scripts usa `Path(__file__).resolve().parents[1]` (correcto).

### 4.2 Semillas
No hay aleatoriedad en `src/` (sin `np.random`, bootstrap ni permutaciones). No aplica fijar semillas. Los errores estándar son analíticos (clusters); su número y nivel se revisan en 5.2.

### 4.3 Parámetros sueltos y duplicados
| Parámetro | Dónde se define | Riesgo |
|---|---|---|
| SMMLV 2024/2025/2026 | `02`, `03`, `04`, `05`, `06`, `07`, `09` (dos veces en el bloque 3: `SMMLV` dict y `SMMLV_20xx`) | 8 definiciones; hoy coinciden, sin fuente única. |
| Auxilio de transporte | solo `02` | — |
| `CITIES_23` | `04`, `05`, `06`, `07`, `08`, `09` (×3), como dict o set | 8 copias. |
| `MIN_N_2025` (tamaño mínimo de celda) | `05` = **200**, `06` = **250** | Inconsistente entre pasos. |
| Topes de bunching | `04`: 2,15/2,30/2,50/2,80 M; `09`: 2,15/2,50/2,80 M; `make_editorial` valida 4 topes | Las cifras repesadas no tienen la ventana de 2,30 M. |
| Vara $1.449.169 | `02` líneas ~690–760 (`bar_avg25`) | Código vivo de una definición descartada. |
| Mes base del deflactor (`"2025-12"`) | literal en `02:103`; el resto hereda vía CSV | Correcto si `02` es la única fuente. |
| Paleta y tipografía | `05`, `06`, `07`, `08`, `09` (×3), `make_editorial` | Cosmético. |
| `EDU_ORDER`, bandas de edad (`ADULT_BANDS`, `YOUTH_BANDS`) | `05`, `06`, `07`, `08` | Cambios no se propagan. |

### 4.4 Código duplicado
Funciones redefinidas en varios archivos (conteo de definiciones):
`pick_font` 5, `fmt_es` 5, `map_domain3` 5, `map_sex2` 4, `map_edu4` 4, `map_age4` 4, `detect_encoding_and_delim` 4, `weighted_quantile` 3, `fit_twfe_fwl` 3, `clean_ax` 3; y 2 veces: `wls_mean_and_se`, `wls_two_sample_diff`, `weighted_mean`, `read_geih_csv`, `read_geih_csv_raw`, `map_domain25`, `map_ciiu14`, `find_module_file`, `fast_wls_cluster`, `fast_wls_two_period`, `_assign_birth_band`, `_merge_band_label`.
Riesgo principal: que dos copias de `map_edu4` o `fit_twfe_fwl` hayan divergido; se revisa en 5.2 al comparar cifras.

### 4.5 Código muerto o superado
- `src/05_ddd_exposure_cells.py`: superado por `06`/`09`; solo vive porque `fig03` lo importa (y `fig03` está descartada).
- `src/02`: sección B ($1.449.169) y todo el bloque de horas/Ley 2101.
- `src/03`: bloque de independientes/IBC.
- `src/04`: DiD de horas por ciudades.
- `src/07`: descomposición de los 75k (`07_descomposicion_75k.csv`).
- `make_editorial_charts.py`: `fig03`, `fig04` y el panel de independientes de `fig05`.
- `data/external/anex-IPC-oct2026.xlsx`: sin uso.
- `src/__pycache__/`: bytecode obsoleto (ignorado por git; borrable).

### 4.6 Documentación desactualizada
- `outputs/summary_report.md` (pasos 01–04) y `outputs/revision_externa_resultados.md` mencionan cifras luego descartadas (p. ej. "3,0 millones", la vara de 1.449k, medio tiempo).
- `outputs/revision_horas_celdas_resultados.md` (paso 05): superado.
- El brief HTML/PDF es anterior a los pasos 06–09 y contiene dos secciones descartadas.

### 4.7 Puntos que pasan a la verificación (5.2), detectados solo por estructura
- El universo de la vara fija y de la mediana es "ocupados con `INGLABO > 0`" (`02` líneas 702–704, 795): confirmar que es la definición que usa el brief y cuántos ocupados excluye (ingreso cero o faltante).
- La formalidad se construye en `01` siguiendo el código STATA del anexo GEIHEISS: replicar desde cero.
- Número de clusters en `04` (23 ciudades), `05`/`06`/`09` (celdas) y `02` (3 dominios).

---

## 5. Resumen de vigencia

| Script | Estado | Qué conservar | Qué archivar |
|---|---|---|---|
| `descargar_geih.py` | V | todo | — |
| `01_build_panel` | V | todo | — |
| `02_audit_cruz_ossa` | P | IPC, vara fija $1.423.500, mediana, aumento real | horas, Ley 2101, vara $1.449.169 |
| `03_disagg_and_pila` | P | RELAB por exposición | independientes/IBC |
| `04_causal_bunching_did` | P | bunching | DiD/event study de horas |
| `05_ddd_exposure_cells` | D | — | todo |
| `06_ddd_demographic_cells` | P | TWFE sobre PET (como antecedente) | celdas con educación |
| `07_demographic_transition_tests` | A/D | construcción del panel 2022–2023 | pruebas de transición y descomposición 75k |
| `08_audit_keys_education` | A | todo (anexo de calidad de datos) | — |
| `09_sample_vs_recording` | V | todo; separar en 3 módulos y quitar rutas absolutas | — |
| `make_editorial_charts` | P | `fig01` (actualizar), `fig02`, `fig05` parcial | `fig03`, `fig04` |

Las recomendaciones definitivas de reorganización van en `docs/INFORME_AUDITORIA.md` (tarea 5.4), una vez la réplica de 5.2 confirme qué cifras sobreviven.
