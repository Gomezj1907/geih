# `archive/`: material histórico (no se ejecuta ni se cita)

Esta carpeta guarda, sin borrar nada, todo lo que precedió al pipeline vigente. Se movió con `git mv`, así que `git log --follow <archivo>` muestra la historia completa de cada pieza.

**Regla:** nada de lo que hay aquí alimenta una cifra vigente. Las cifras salen solo de `resultados/cifras.csv`, que produce `python run_all.py` a partir de `src/comun/`, `src/brief/` y `src/discontinuidad_2026/`.

La única lectura que el código vigente hace de esta carpeta es `config.TABLAS_V0` (= `archive/outputs_v0/tables`). La usa `src/brief/` en el paso final de `cifras.csv`, solo para llenar la columna `valor_previo`, es decir, para comparar el valor del pipeline previo con el replicado. Ninguna cifra replicada depende de esas tablas.

| Carpeta | Qué hay | Estado |
|---|---|---|
| [`src_v0/`](src_v0/) | Pipeline previo: `01_build_panel.py` … `09_sample_vs_recording.py` y `make_editorial_charts.py`. Lo escribió un agente anterior (commits `cfab8ff` y `1c6aab6`; la etiqueta `v0-previo` marca ese estado). | Superado. Tiene los errores E1–E13 descritos abajo. |
| [`outputs_v0/`](outputs_v0/) | Salidas de `src_v0`: 74 tablas (`tables/`), 31 gráficos técnicos y 5 editoriales (`charts/`) y 7 informes narrativos `.md` escritos a mano. | Histórico. Contiene cifras descartadas; ver "Descartes". |
| [`auditoria_sesion1/`](auditoria_sesion1/) | Los cuatro documentos de la auditoría clean room (sesión 1): `INFORME_AUDITORIA.md`, `VERIFICACION_INDEPENDIENTE.md`, `ROBUSTEZ_5_3.md`, `MAPA_REPO.md`. | Vigentes en su contenido, condensados en [`docs/AUDITORIA_INTERNA.md`](../docs/AUDITORIA_INTERNA.md). Las rutas que citan (`audit/aNN_*.py`, `audit/resultados/`, `audit/cifras_verificadas.csv`) son las de antes de la reorganización. |
| [`handoffs/`](handoffs/) | Instrucciones entre sesiones de trabajo ([`HANDOFF_1_auditoria.md`](handoffs/HANDOFF_1_auditoria.md) y [`HANDOFF_2_brief.md`](handoffs/HANDOFF_2_brief.md)). | Contexto de gestión, no metodología. |
| [`brief_v1/`](brief_v1/) | Primer borrador del policy brief (PDF y HTML). | **Superado**: incluye hallazgos descartados. Ver [`brief_v1/README.md`](brief_v1/README.md). |

## Equivalencias: de la ruta anterior a la actual

| Antes | Ahora |
|---|---|
| `audit/a00_cargar.py`, `audit/comun.py` | `src/comun/` |
| `audit/a01`–`a06`, `a08`–`a11` | `src/brief/` (un script por cifra) |
| `audit/a07_celdas_discontinuidad.py` | celdas sin educación → `src/brief/`; series, indicadores y CINE → `src/discontinuidad_2026/` |
| `audit/a99_comparar.py` | `src/brief/` (script de cifras, último paso de `run_all.py`) |
| `audit/cifras_verificadas.csv` | `resultados/cifras.csv` |
| `audit/resultados/` | `resultados/brief/` y `resultados/discontinuidad_2026/` |
| `outputs/` | `archive/outputs_v0/` |
| `src/01`–`09`, `make_editorial_charts.py` | `archive/src_v0/` |

Los nombres de archivo dentro de `src/brief/` y `src/discontinuidad_2026/` todavía se están ordenando (frentes F1 y F2 de la reorganización). Por eso aquí se enlaza a nivel de carpeta.

## Qué hacía cada script de `src_v0/` y qué estaba mal

Vigencia según la auditoría: **P** = parcialmente correcto, **D** = descartado, **A** = calidad de datos.

| Script | Qué hacía | Problemas | Dónde quedó lo correcto |
|---|---|---|---|
| `01_build_panel.py` | Panel 2024-01…2026-09 desde `data/interim`; informalidad DANE. | **Sin error.** Traduce bien la sintaxis STATA del DANE. | Reemplazado por un cargador propio desde los ZIP crudos: `src/comun/` (cargador y `definiciones.py`). |
| `02_audit_cruz_ossa.py` (P) | Deflactor, vara fija, mediana, Shapley, horas y Ley 2101. | E1 (Shapley con líneas promediadas), E2 (vara descartada de $1.449.169 aún viva), E3 (dos convenciones de proporción ene.–sep.); bloque de horas descartado. | `src/comun/deflactor.py`; vara, mediana y Shapley en `src/brief/` (ids M01–M02, I01–I11, S01–S05). |
| `03_disagg_and_pila.py` (P) | RELAB por exposición; independientes cotizantes (IBC). | E12 (lectura de RELAB); bloque de independientes descartado. | `src/brief/` (ids R01–R02). |
| `04_causal_bunching_did.py` (P) | Bunching formal; DiD de horas por ciudades. | E10 (EE de los pp de la PET); DiD de horas descartado. | `src/brief/` (ids B*, BP*, BR*, BA*, BPL). |
| `05_ddd_exposure_cells.py` (D) | DDD por ingreso actual (horas, log empleo). | Grupos definidos con el tratamiento (composición); log_emp −0,129 descartado; E11. | Sustituido por celdas con exposición predeterminada: `src/brief/` (ids C*, F*, P*). |
| `06_ddd_demographic_cells.py` (P) | Celdas con educación (TWFE). | E11 (≈ 75 contrastes sin corrección). La primera etapa replica exacta. | `src/brief/` (ids F01–F05). |
| `07_demographic_transition_tests.py` (A/D) | Panel 2022–23; pseudo-cohortes; descomposición de los "75,4k". | Descomposición de 75k descartada (artefacto del cambio de muestra). | El cargador vigente ya lee 2022–2023. Las pseudo-cohortes (prueba T7) las replica el paquete DANE en `src/discontinuidad_2026/`. |
| `08_audit_keys_education.py` (A) | Llaves, crudo vs. panel, informante, revisión documental. | E9 (ventana del escalón sin declarar). | `src/discontinuidad_2026/` y `docs/dane_2026/` (en preparación). |
| `09_sample_vs_recording.py` (A) | Discontinuidad de 2026, repesado, ficha DANE. Son tres scripts pegados. | E3, E8 (rutas absolutas, funciones definidas 3 veces), E9, E11, E13. | Repesado: `src/brief/`. Series e indicadores: `src/discontinuidad_2026/`. |
| `make_editorial_charts.py` (P) | `fig01`–`fig05` del brief v1. | E4 (`fig04` escalera eliminada), E5 (`fig03` hallazgo descartado), E6 (`fig01` sin repesado), E7 (panel IBC en `fig05`). | No se regeneran. Los gráficos del brief v2 se harán desde `resultados/`. |

## Errores encontrados en el código previo (E1–E13)

Resumen de la §2 de [`auditoria_sesion1/INFORME_AUDITORIA.md`](auditoria_sesion1/INFORME_AUDITORIA.md). Las líneas se refieren a los archivos ya movidos a `src_v0/`.

| # | Dónde | Problema | Corrección vigente |
|---|---|---|---|
| E1 | `02:906–937` | Shapley con las líneas medias ene.–sep. ($1.449.169 / $1.684.446): la masa que gana exactamente el mínimo cae debajo o encima según el mes. Daba +12,34 / −14,55 pp (Δ −2,20). | Cada mes contra su propio mínimo: línea +15,1 pp, ingresos −11,4 pp, Δ +3,71 (ids S01–S03); repesado +15,2 / −10,5 (S04–S05). |
| E2 | `02:598–599, 690–760` | Cálculo vivo de la vara descartada de $1.449.169 (columnas `*_1449k`). | Vara única `config.VARA` = $1.423.500 de dic. 2025 (I01–I04). La cifra "casi 3,0 millones" se reemplaza por −1,16 M (I04). |
| E3 | `02:879–901`, `09:2657–2659` | Dos convenciones de proporción ene.–sep. (promedio de porcentajes mensuales vs. agrupado): 44,96 % vs. 44,91 % para la misma vara. | Siempre agrupando los 9 meses (I01; I11 documenta la diferencia de convención). |
| E4 | `make_editorial_charts.py:447–505` | `fig04` dibuja la escalera educativa eliminada (fijada con `assert`). | Gráfico retirado; la escalera se documenta como descarte (X01–X04). |
| E5 | `make_editorial_charts.py:379–445` | `fig03` titula una "contracción relativa del empleo asalariado expuesto" (descartada) e importa `src/05`. | Gráfico retirado. |
| E6 | `make_editorial_charts.py:162–243` | `fig01` muestra solo la vara sin repesar. | La vara repesada es cifra aprobada (I05, I06, I12). |
| E7 | `make_editorial_charts.py:557–630` | `fig05` incluye el panel de independientes cotizantes (mecanismo IBC, descartado). | Panel retirado. |
| E8 | `09:36, 821, 1686` | Rutas absolutas `C:\dev\geih`; tres scripts pegados con funciones repetidas. | Rutas en `config.py` con `GEIH_DATA`; código compartido en `src/comun/`. |
| E9 | `08` (modelo A), `09:481–517, 536` | Escalón de 2026-01 estimado solo en 2024–2026 sin declarar la ventana. | Se reportan las dos ventanas: 23 ciudades −3,91 pp (2024–26, E03) y −2,85 pp (2022–26, E04). Con la ventana larga, el rural es −1,28 pp (p = 0,001). |
| E10 | `04:151–155`, `02:695–699`, `09` | El "PSU" es vivienda × mes: la GEIH pública no trae UPM ni estrato de diseño. El EE de los pp de la PET difiere entre métodos (p 0,016 vs. 0,037). | Sigue siendo una limitación (también de la réplica): ver [`LIMITACIONES.md`](../LIMITACIONES.md). BP2.50M queda como condicional. |
| E11 | `05`, `06`, `09` | Ninguna corrección por pruebas múltiples (≈ 75 contrastes en `06`). | Se privilegian rangos y signo; ver [`LIMITACIONES.md`](../LIMITACIONES.md). |
| E12 | `outputs_v0/revision_externa_resultados.md` §3.2 | "Las ramas expuestas cayeron MENOS", cuando la propia tabla trae p = 0,38 (N = 14). | Redacción: "el frenazo no se concentra en las ramas expuestas" (R01–R02). |
| E13 | Handoff previo §3.1 | "Primera etapa robusta en todas las especificaciones": en las celdas sin educación es n.s. | Primera etapa apoyada en las celdas con educación (F01–F04); sin educación, signo igual y n.s. (C_log_mean_hw). |

## Descartes: afirmaciones que aparecen en `outputs_v0/` o `brief_v1/` y no deben usarse

| Afirmación | Por qué se descartó | Dónde sigue escrita |
|---|---|---|
| Recorte de horas / auge del medio tiempo | Composición y Ley 2101; con exposición predeterminada da cero. | `src_v0/02`, `04`, `05`; brief v1, sección 4 |
| "El empleo nuevo fue para técnicos y universitarios; la baja escolaridad perdió 75,4k" y la escalera 8,80 / 2,34 / 1,25 / −7,46 % | Artefacto del cambio de muestra de 2026: con repesado, ≈ 0 % en todos los niveles (X01–X04). | `src_v0/07`, `fig04`; brief v1, sección 3 |
| Contracción relativa del empleo asalariado (log_emp −0,129) | Venía de la rama en las celdas y del denominador PET. | `src_v0/05`, `fig03` |
| Caída de independientes cotizantes / mecanismo IBC | Nulo en celdas sin educación; la mitad del agregado era composición. | `src_v0/03`, `fig05` |
| "Casi 3,0 millones fuera del antiguo mínimo" | Artefacto del deflactor ($1.449.169). La cifra correcta es −1,16 M (I04). | `src_v0/02` sección B, `outputs_v0/summary_report.md` |
| DiD de horas por ciudades como evidencia causal | Descartado en la revisión previa a la auditoría (lista de descartes del handoff, §2.2); no se reanalizó. | `src_v0/04` |
| Shapley +12,34 / −14,55 pp | E1. | `outputs_v0/tables/02_mechanical_vs_real_decomposition.csv` |
| "Las ramas expuestas cayeron menos" | E12. | `outputs_v0/revision_externa_resultados.md` |
| "Primera etapa robusta en todas las especificaciones" | E13. | handoff previo |
| "No significativo desde $2,50 M" / "inalterado por el repesado" | Con el raking ampliado, $2,80 M = −235k (p = 0,033; BA2.80M, BAp2.80M). | `outputs_v0/09_muestra_vs_registro.md` |
| "−0,54 pp de la PET a $2,50 M es significativo (p = 0,016)" | El p va de 0,009 a 0,126 según la definición de formal y el EE (BP2.50M, BPp2.50M). | `outputs_v0/`, brief v1 |

Los informes narrativos de `outputs_v0/` (`summary_report.md`, `revision_externa_resultados.md`, `revision_horas_celdas_resultados.md`, `revision_celdas_demograficas_resultados.md`, `07_resumen_transicion_demografica.md`) son históricos y contienen varias de estas cifras. `09_muestra_vs_registro.md` §9 era la ficha para el DANE. La versión corregida se prepara en `docs/dane_2026/`.

## Nota práctica

`archive/outputs_v0/processed/` (paneles parquet del pipeline previo) está en `.gitignore`. En el checkout principal puede quedar una carpeta `outputs/processed/` sin versionar después de unir esta rama: es residuo local y se puede borrar a mano.
