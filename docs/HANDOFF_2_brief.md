# HANDOFF 2/2 — REORGANIZACIÓN, PAQUETE DANE Y BRIEF V2 (repo `C:\dev\geih`)

> Sesión 2 de 2. Arranca en una sesión NUEVA de Claude Code, distinta de la que hizo la auditoría (versión revisada, 29-nov-2026).
> **Insumos:** `docs/INFORME_AUDITORIA.md` y `audit/cifras_verificadas.csv` (sesión 1). **Si una cifra de este documento difiere de `cifras_verificadas.csv`, manda el CSV.**
> **Objetivo inmediato:** dejar el repo listo para que lo revise un auditor externo y armar el paquete para el DANE. El brief v2 viene después.

---

## Estado tras el F0 (ya hecho, rama `reorg`)

- `audit-v1` commiteada; `main` etiquetada como `v0-previo`; rama `reorg` creada.
- `audit/` ya no existe. Su código está en:
  - `src/comun/`: `cargar_microdatos.py`, `deflactor.py`, `estadistica.py` (incluye `twfe`), `definiciones.py` (incluye `informalidad_dane`, `edu4`, `edad5`, `dominio3`, `dom25`, `estrato4`);
  - `src/brief/`: un script por cifra; `cifras.py` es la antigua `a99`;
  - `src/discontinuidad_2026/heredado_series_indicadores_cine.py`: partes B–D de la antigua `a07`, que F2 reparte en t01…t16.
- Los parámetros y las rutas están en `config.py`. `audit/cifras_verificadas.csv` pasó a `resultados/cifras.csv`. Las tablas están en `resultados/brief/` y `resultados/discontinuidad_2026/` (todavía con los nombres `aNN_*`; F1 y F2 los limpian).
- La caché de microdatos se movió a `data/cache/`, fuera de git.
- **Los datos se ubican con `GEIH_DATA`.** En un worktree, antes de correr cualquier cosa:
  `$env:GEIH_DATA = "C:\dev\geih\data"`.
  Usar el Python del checkout principal: `C:\dev\geih\.venv\Scripts\python.exe` (o `uv sync` cuando F1 cree `pyproject.toml`).
- `python run_all.py` reproduce las 80 cifras idénticas a la auditoría (verificado: diferencia máxima 0,0). Con la caché tarda 3,5 min; `--forzar` relee los 57 ZIP.
- El `src/01`–`09` original y `outputs/` siguen en su sitio hasta que F3 los mueva a `archive/`. `src/brief/cifras.py` lee las tablas previas desde `config.TABLAS_V0`: **F3 debe actualizar esa ruta al mover `outputs/`**.

---

## 0. Reglas de esta sesión

1. **Antes de tocar nada:**
   1. commitear la rama `audit-v1` tal como está;
   2. etiquetar `main` como `v0-previo`;
   3. crear la rama `reorg` desde `audit-v1`.
2. **El código base es `audit/`, no `src/`.** `audit/` es la réplica independiente que lee los ZIP crudos, cuadra con el DANE y produce todas las cifras aprobadas. El `src/` actual (pasos 01–09 y `make_editorial_charts.py`) se consulta, pero va a `archive/` y no se ejecuta.
3. Nunca reescribas `data/raw/` ni `data/interim/`. No borres nada: muévelo con `git mv` a `archive/`.
4. **Solo entran al brief y a la nota al DANE las cifras de `resultados/cifras.csv`** (hoy `audit/cifras_verificadas.csv`) con `aprobada_brief = si`, o `condicional` usando la redacción de su columna `nota`. Una cifra nueva se calcula con código reproducible y se registra con su script y su tabla antes de usarla.
5. Idioma: español. Brief en lenguaje no técnico, con lo técnico en recuadros o anexos. Gráficos en la paleta del brief (azules sobre crema).
6. Antes de cada paso grande, muestra el plan y espera la aprobación de Jorge.

## 1. La pregunta y la tesis

**Pregunta:** ¿el aumento del salario mínimo de 2026 (+23 % nominal: $1.423.500 → $1.750.905; Decreto 1469/2025, sostenido por el Decreto 159/2026) empobreció a la gente o destruyó empleo, como sugería la "cifra escandalosa" de que cada vez más gente gana menos de un mínimo?

**Tesis del brief ("ni colapso ni almuerzo gratis"):**
- El aumento subió el ingreso real típico de quienes conservaron su puesto.
- La cifra escandalosa es, sobre todo, la línea del mínimo moviéndose.
- No detectamos destrucción de empleo formal en nueve meses; el balance cerca del mínimo es un rango que va de pequeño a moderado.
- El problema de fondo es estructural: un mínimo que casi la mitad de los ocupados no alcanza no es un piso, es la tarifa de entrada al empleo formal ("un mínimo de papel").

---

## 2. Cifras auditadas (resumen; el detalle y los ids están en `cifras_verificadas.csv`)

### 2.1 Aprobadas

| Cifra | Valor | id en el CSV | Cómo decirlo |
|---|---|---|---|
| Aumento real del mínimo | 17,0 % ex ante (IPC dic. 2025 = 5,10 %); 15,7 % a oct. 2026 (IPC anual 6,30 %) | M01, M02 | Reportar las dos y explicar la erosión. |
| Vara fija (ocupados con INGLABO > 0 bajo $1.423.500 de dic. 2025, ene.–sep.) | 44,9 % → 38,7 %, **−6,2 pp**, −1,16 M | I01–I04 | Declarar el universo (INGLABO > 0). |
| Vara fija repesada | **−5,4 pp** (raking edu + estrato); −5,15 pp (raking ampliado) | I06, I12 | Cifra principal, o junto a la original. |
| Mediana del ingreso laboral real | +$220k (repesada +$213k) | I07, I08 | |
| % bajo el SMMLV vigente ("cifra escandalosa") | +3,7 pp (repesado +4,8) | I09, I10 | |
| **Shapley de la cifra escandalosa** | **línea +15 pp, ingresos −11 pp, neto +3,7** (repesado +15 / −10,5) | S01–S05 | "Subir la línea habría sumado ~15 pp; el alza de los ingresos reales restó ~11 pp." |
| Bunching formal (cotizantes a pensión), mar.–jun. | rango **[−725k ; −137k]** según la ventana y el repesado | B2.15M, B2.50M, BA2.15M | **Nunca −700k sola.** En las ventanas anchas el déficit es pequeño y su significancia depende del repesado. |
| Placebo $3,0–4,5 M | +0,34 pp de la PET | BPL | La ventana ancha capta crecimiento general. |
| RELAB jul.–ago. 2026 | ramas de alta exposición −1,74 %, de baja −2,72 % | R01, R02 | "El frenazo no se concentra en las ramas expuestas" (la diferencia tiene p = 0,38). |
| **Primera etapa salarial** (celdas con educación) | β 0,227 (ocupados) y 0,348 (asalariados), p < 0,001, pre-tendencias OK | F01–F04 | "Donde el mínimo muerde más, el salario real por hora subió **5–8 % más**" (p75 vs. p25 de exposición: +5,4 % / +8,4 %, ids P01–P02). En las celdas sin educación el signo es el mismo, pero n.s. |
| Empleo en tasas sobre la PET | n.s. en celdas con y sin educación; las pre-tendencias fallan sin educación | F05, C_occ_pet, Cpre_* | "**No detectamos**", nunca "no hubo". |
| Estructural | en 2025, el 44,9 % de los ocupados ganaba menos que el mínimo de ese año (en pesos de dic. 2025) | I01 | |
| Contribución del mínimo a la inflación 2026 | ~200 pb (BanRep, IPM ene. 2026, Recuadro 1, p. 45) | Z01 | **Cita externa:** es una contribución estimada por modelo, no una proyección. El "17,2 pp" del recuadro es el exceso sobre inflación + productividad, no el aumento real. |

### 2.2 Descartadas — NO usar

| Afirmación | Por qué |
|---|---|
| Recorte de horas / auge del medio tiempo | Composición + Ley 2101; con exposición predeterminada da cero. |
| "El empleo nuevo fue para técnicos y universitarios; la baja escolaridad perdió 75,4k" y la **escalera 8,80 / 2,34 / 1,25 / −7,46 %** | Artefacto del cambio de muestra de 2026: con repesado, ≈ 0 % en todos los niveles. |
| Contracción relativa del empleo asalariado (log_emp −0,129) | Venía de la rama en las celdas y del denominador PET. |
| Caída de independientes cotizantes / mecanismo IBC | Nulo en celdas sin educación; la mitad del agregado era composición. |
| "Casi 3,0 millones fuera del antiguo mínimo" | Artefacto del deflactor ($1.449.169). La cifra correcta es −1,16 M. |
| DiD de horas por ciudades como evidencia causal | |
| **Shapley +12,34 / −14,55 pp** (Δ −2,2) | Usaba líneas promediadas ($1.449.169 / $1.684.446). Reemplazado por +15 / −11. |
| **"Las ramas expuestas cayeron MENOS"** | La diferencia no es significativa (p = 0,38, N = 14). |
| **"Primera etapa robusta en todas las especificaciones"** | Solo en celdas con educación. |
| **"No significativo desde $2,50 M" / "inalterado por el repesado"** | Con el raking ampliado, $2,80 M = −235k (p = 0,033). |
| **"−0,54 pp de la PET a $2,50 M es significativo (p = 0,016)"** | El p va de 0,009 a 0,126 según la definición de formal y el EE. |

### 2.3 Calidad de datos: discontinuidad de la GEIH en 2026-01

- Desde enero de 2026, la muestra de las **23 ciudades (definidas por `AREA`)** trae hogares de mayor nivel socioeconómico. Escalones en 23 ciudades, ponderados, con la ventana 2024–26:
  - estrato 4–6 +3,3 pp;
  - apartamento +2,5 pp;
  - vivienda propia +2,3 pp;
  - crédito de vivienda +2,2 pp;
  - tarjeta +2,1 pp;
  - CIUO 1–3 +3,3 pp;
  - títulos universitarios y posgrado.
- No es estacionalidad: los saltos dic.→ene. de 2022–23, 23–24 y 24–25 son ~0 o positivos **en la serie ponderada**. En la serie sin ponderar, dic. 2023 → ene. 2024 fue −1,57 pp.
- **El escalón depende de la ventana:**
  - con 2024-01 a 2026-09: 23 ciudades −3,91 pp, rural −1,13 (p = 0,052), resto urbano −0,27;
  - con 2022-01 a 2026-09: 23 ciudades −2,85 pp y **rural −1,28 (p = 0,001)**.
  - Declarar siempre la ventana y no decir que el rural es nulo.
- Descartado: el pipeline (la réplica lee los ZIP crudos), las llaves (DIRECTORIO de 7 dígitos, 0 duplicados) y el informante (autorreporte estable).
- **Redacción para el brief:** "Los datos de 2026 muestran un cambio en la composición de la muestra urbana, consistente con hogares de mayor nivel socioeconómico. Lo corregimos repesando 2026 a la estructura de 2025 y consultamos al DANE." No afirmar la causa interna.

---

## 3. Lecciones metodológicas (para el anexo técnico)

La regla general: **lo que define una comparación no puede moverse con el tratamiento.** Cada trampa del proyecto la rompió de una forma distinta:

1. **Línea que se mueve** → vara fija ajustada por inflación.
2. **Línea promediada** → una línea promediada en el año clasifica mal a la gran masa que gana exactamente el mínimo (eso rompió el Shapley); cada mes se compara con su propia línea.
3. **Grupos que se mueven** (DDD por ingreso actual) → exposición predeterminada en celdas.
4. **Base que se mueve** (rama mutable, log de niveles, PET que encoge) → tasas sobre la PET, sin rama.
5. **Muestra que se mueve** (GEIH 2026) → repesado DFL/raking a la estructura de 2025, incluido un raking ampliado con vivienda y tarjeta.

**Diseño causal:** DiD con tratamiento continuo (diseño de "bite", Card 1992):
y_ct = α_c + δ_t + β(Bite_c × Post_t) + γ(LeyExp_c × Post_t) + ε_ct.
Reportar el contraste **p75 vs. p25** de Bite, no β por unidad.

**Cautelas que van al anexo:**
- Los errores estándar no incorporan el diseño muestral (la GEIH pública no trae las UPM): los p-valores son aproximados y probablemente optimistas.
- No hay corrección por pruebas múltiples: se privilegian los rangos y el signo.
- Con 3 dominios, el p por dominio no es confiable.
- Efectos heterogéneos por dosis (Callaway, Goodman-Bacon y Sant'Anna 2024), como nota al pie.
- En las celdas sin educación fallan las pre-tendencias (p = 0,026 y 0,004).

---

## 4. Estructura objetivo del repo

```
geih/
├── README.md                  ← empieza aquí: pregunta, hallazgos, cómo reproducir, mapa
├── LIMITACIONES.md
├── pyproject.toml · uv.lock
├── run_all.py                 ← crudos → cifras → paquete DANE → chequeo final (falla si algo no cuadra)
├── config.py                  ← SMMLV, IPC base, ventanas, topes, bandas de edad, 23 ciudades
├── scripts/  descargar_geih.py · empaquetar_dane.py
├── src/
│   ├── comun/                 ← cargar_microdatos.py, deflactor.py, estadistica.py
│   ├── brief/                 ← 01_validacion_dane … 08_celdas_exposicion, 99_cifras.py
│   └── discontinuidad_2026/   ← t01 … t16 (sección 5)
├── resultados/
│   ├── cifras.csv             ← fuente única (la escribe 99_cifras.py uniendo los fragmentos)
│   ├── brief/          (tablas/ figuras/ cifras_brief.csv)
│   └── discontinuidad_2026/  (tablas/ figuras/ cifras_dane.csv)
├── docs/
│   ├── METODOLOGIA.md · AUDITORIA_INTERNA.md
│   ├── dane_2026/  NOTA_DANE_2026.md · ANEXO_TECNICO.md
│   └── fuentes/               ← Recuadro_1 BanRep, anexos y diccionarios DANE 2025/2026, formulario, manual
├── data/README.md             ← cómo obtener los datos (descargador + manifest con SHA-256); data/ fuera de git
└── archive/                   ← nada aquí se ejecuta ni se cita
    ├── README.md              ← qué hay, qué estaba mal, dónde se corrigió
    ├── src_v0/  outputs_v0/  brief_v1/  handoffs/  auditoria_sesion1/
```

**Mapa de lo actual a lo nuevo:**

| Hoy | Destino |
|---|---|
| `audit/a00_cargar.py`, `audit/comun.py` | `src/comun/` (separar cargador, deflactor y estadística) |
| `audit/a01`–`a06`, `a08`, `a10`, `a11` | `src/brief/` con nombres claros |
| `audit/a99_comparar.py` | `src/brief/99_cifras.py` (une los fragmentos y hace el chequeo) |
| `audit/a07_celdas_discontinuidad.py` | celdas sin educación → `src/brief/08_celdas_exposicion.py`; series, indicadores y CINE → `src/discontinuidad_2026/` |
| `audit/a09_escalera_educativa.py` | `archive/auditoria_sesion1/` (evidencia de un descarte) |
| `audit/cifras_verificadas.csv` | `resultados/cifras.csv` |
| `src/01`–`09`, `make_editorial_charts.py` | `archive/src_v0/` |
| `outputs/` | `archive/outputs_v0/` |
| `docs/MAPA_REPO.md`, `VERIFICACION_INDEPENDIENTE.md`, `ROBUSTEZ_5_3.md`, `INFORME_AUDITORIA.md` | se condensan en `docs/AUDITORIA_INTERNA.md`; los originales van a `archive/auditoria_sesion1/` |
| `docs/HANDOFF_1_auditoria.md`, este archivo | `archive/handoffs/` al cerrar la sesión |
| Brief v1 (HTML/PDF en Descargas de Jorge) | `archive/brief_v1/`, marcado como superado |

**Convenciones:**
- Todos los parámetros salen de `config.py`: nada de SMMLV ni de listas de ciudades escritos dentro de los scripts. Las bandas de edad del repesado se fijan ahí y se documentan; la réplica usó 15–24/25–34/35–44/45–59/60+ y `src/09` usó 15–17/18–28/29–44/45–59/60+, con diferencias < 1 %.
- Las proporciones ene.–sep. se calculan siempre agrupando los 9 meses, nunca como promedio de porcentajes mensuales.
- No usar rutas absolutas.
- Cada script expone `main()`, y solo `run_all.py` los encadena.

---

## 5. Paquete para el DANE (prioridad alta)

**Lógica:** no pedirle al DANE que crea en un cambio de muestra, sino mostrar que fallan las explicaciones alternativas.
- **H0** error nuestro;
- **H1** cambio real (tendencia o estacionalidad);
- **H2** cambio de registro (formulario, recolección, codificación);
- **H3** cambio de muestra.

| # | Prueba | Descarta | Estado al iniciar |
|---|---|---|---|
| T1 | Integridad: lectura directa de los ZIP, llaves, duplicados, empalme 1:1, identidad OCI + DSI + FFT | H0 | hecha (`audit/a00`) |
| T2 | Cuadre con el DANE publicado: ocupados, TD, informalidad, CINE 2024–2025 | H0 | hecha (`a01`, `a07` parte d) |
| T3 | Serie mensual de "hasta bachillerato", 35–60, 2022–2026, con y sin ponderar | H1 | hecha (`a07`) |
| T4 | Escalón con tendencia en 2026-01, **dos ventanas** | H1 | hecha (`a07`) |
| T5 | Fecha del quiebre sin fijarla (sup-Wald): ¿sale 2026-01? | H1 | **por replicar** (existe en `src/09:481–517`) |
| T6 | Estacionalidad dic.→ene. | H1 | hecha (precisar que vale solo con ponderación) |
| T7 | **Pseudo-cohortes:** las mismas cohortes de nacimiento no pueden ganar títulos después de los 35 | H1 | **por replicar** (`src/07`, test 2a) — la prueba más contundente |
| T8 | Geografía: 23 ciudades / resto urbano / rural; ciudad por ciudad | H2 | hecha |
| T9 | Otros módulos: estrato, apartamento, vivienda propia, créditos, tarjeta (y régimen de salud) | H2 | hecha (salvo régimen de salud) |
| T10 | Ocupación CIUO 1–3 | H2 | hecha |
| T11 | Coherencia de la educación: P3042 vs. títulos P3043 vs. semestres P3042S1 vs. "% sin título" | H2 | **completar** (faltan semestres y "% sin título"; ver `src/09` parte 2c) |
| T12 | Ingreso real por nivel educativo (con un cambio de registro, el de los "universitarios" caería) | H2 | **por replicar** (`src/09` parte 2d) |
| T13 | Informante P6016 + descomposición de Kitagawa | H2 | **completar** (Kitagawa; si no se replica, se retira) |
| T14 | Pesos: saltos de FEX_C18 por celda; el cambio es mayor sin ponderar | recalibración | **completar** (`src/07`, test 2c) |
| T15 | Documental: formulario, manual (cap. G) y diccionario P3042/P3043 sin cambios 2025→2026, con páginas citadas | H2 | **documentar** (lo hizo `src/08`; guardar los PDF en `docs/fuentes/`) |
| T16 | Matriz de veredicto: predicción de H0–H3 vs. resultado de T1–T15 | síntesis | **rehacer** (`src/09` parte 2e) |

**Entregables:**
- `docs/dane_2026/NOTA_DANE_2026.md`: 2–3 páginas con el hallazgo, lo descartado y la consulta.
- `ANEXO_TECNICO.md`: una ficha por prueba con hipótesis, predicción, resultado, tabla y script.
- `scripts/empaquetar_dane.py`: arma un zip con la nota en PDF, el anexo, las tablas, las figuras y el código mínimo para reproducir con los archivos públicos de ANDA.

**Reglas para la nota:**
- Solo hechos verificables con los microdatos públicos, con los nombres exactos de variables y periodos.
- No afirmar la causa. Cerrar con la pregunta: "¿hubo una rotación extraordinaria, actualización de la muestra maestra o recalibración en las 23 áreas en enero de 2026?".
- Correcciones obligatorias respecto a la ficha anterior (`outputs/09_muestra_vs_registro.md` §9):
  1. el rótulo "23 Ciudades (`CLASE == 1`)" debe decir `CLASE == 1` y `AREA ∈ 23 ciudades`;
  2. declarar la ventana del escalón y reportar también la serie larga (el rural es significativo);
  3. la estacionalidad "positiva o ≈ 0" solo vale ponderada;
  4. Kitagawa solo si se replica.
- Al frente, lo más contundente: el escalón de enero, las pseudo-cohortes, los otros módulos moviéndose el mismo mes y que sea mayor sin ponderar.

---

## 6. Brief v2 (después del repo y del paquete DANE, salvo que Jorge diga otra cosa)

Mismo formato del brief actual (HTML/PDF). Estructura propuesta:
1. **Las dos caricaturas:** la cifra viral vs. "salió gratis".
2. **El espejismo de la casilla y la vara fija.** Cifra principal: vara fija repesada (−5,4 pp) y el Shapley (+15 / −11).
3. **¿Se perdieron empleos?** Bunching como rango [−725k ; −137k]; RELAB ("no se concentra en las expuestas"); celdas: "no detectamos".
4. **Lo que sí se movió:** salario real por hora, 5–8 % más donde el mínimo muerde más.
5. **La trampa de las horas** (recuadro: cómo un resultado limpio resultó ser composición).
6. **Nota de calidad de datos GEIH 2026:** el cambio de muestra, cómo se corrigió y que se consultó al DANE.
7. **Un mínimo de papel:** cierre normativo, separado de los hallazgos.
8. **Anexo técnico:** diseño, especificaciones, robustez, lecciones de la sección 3, limitaciones.

**Afirmaciones que la auditoría NO cubrió.** Calcularlas, registrarlas en `cifras.csv` y solo entonces usarlas; si no se pueden verificar, quitarlas:
- **Redondeo en la casilla:** respuestas de exactamente $1.750.000, $1.610.833 (neto) o $2.000.000 (con auxilio). Nunca se midió.
- **"Inflación de servicios consistente con el traslado de costos":** ningún script lee `data/external/anex-IPC-oct2026.xlsx`. Formularlo sin afirmar causalidad.
- **"Salud (+34,4k independientes)":** sale del bloque de independientes, que está descartado. Verificar o quitar. En todo caso, salud no es contratación estatal.

**Correcciones obligatorias que vienen del borrador anterior:**
- Bunching: siempre el rango; no llamar "significativa" a la versión en pp de la PET ni decir que −137k es "indistinguible de cero" sin matiz.
- Ejemplo del "corral": $1.750.905 nominal ≈ $1,65 M en pesos de dic. 2025 a octubre (verificado), es decir, sigue DEBAJO de $1,8 M. Solo sale quien reporta $2,0 M con auxilio o quien ganaba algo más del mínimo.
- β por unidad de Bite ≠ "las más expuestas vs. las menos": usar p75 vs. p25 (+5,4 % / +8,4 %).
- "Rama" no es una característica fija.
- Escribir la identidad contable: Nómina = W × H × L.
- El ejemplo de $1,5 M → $2,3 M (+53 %) no es creíble; usar la compresión de la escala salarial ($1,8–2,0 M → $2,2–2,5 M).
- RELAB: no decir "cayeron menos".

**Texto de cierre** (ajustado: la auditoría respalda el ingreso típico, no el de cada persona; Jorge puede editarlo):
> **Un mínimo de papel.** Que más personas aparezcan por debajo del mínimo no prueba que se hayan empobrecido: con una vara fija, menos gente está por debajo que hace un año. Lo grave es otra cosa. Antes del aumento, casi la mitad de los trabajadores ya ganaba menos de un mínimo. Un piso que la mitad no alcanza no es un piso: es la tarifa de entrada al empleo formal. El aumento de 2026 subió el ingreso real típico de quienes conservaron su puesto, pero puso esa puerta más lejos de quienes siempre han estado afuera. Es un mínimo de papel.

---

## 7. Plan de trabajo en frentes paralelos

```
F0 Base (secuencial) ──┬── F1 Pipeline del brief ──────┬── F4 Brief v2 ──┐
                       ├── F2 Paquete DANE ────────────┤                 ├── F5 Cierre
                       └── F3 Archivo y documentación ─┘─────────────────┘
```

| Frente | Qué incluye | Escribe solo en | Depende de |
|---|---|---|---|
| **F0 Base** (primero, ~30 min) | Commit + etiqueta + rama `reorg`; mover `audit/` a `src/comun` y `src/brief`; `config.py`; esqueleto de `run_all.py`; convención de fragmentos de cifras | `src/comun/`, `config.py`, `run_all.py` | — |
| **F1 Pipeline del brief** | Renombrar y limpiar `src/brief/`; `99_cifras.py`; `pyproject.toml` + `uv.lock`; prueba en un clon limpio | `src/brief/`, `resultados/brief/`, `pyproject.toml` | F0 |
| **F2 Paquete DANE** | T1–T16 (replicar T5, T7, T12; completar T11, T13, T14; rehacer T16), nota, anexo, `empaquetar_dane.py` | `src/discontinuidad_2026/`, `resultados/discontinuidad_2026/`, `docs/dane_2026/`, `scripts/empaquetar_dane.py` | F0 |
| **F3 Archivo y documentación** | `git mv` a `archive/` + README; README raíz, `METODOLOGIA.md`, `LIMITACIONES.md`, `AUDITORIA_INTERNA.md`; `docs/fuentes/`; `data/README.md` | `archive/`, `docs/` (salvo `dane_2026/`), `README.md`, `LIMITACIONES.md` | F0 |
| **F4 Brief v2** | Cifras nuevas de la sección 6, gráficos, texto, HTML/PDF | `src/brief/1x_*.py` (archivos nuevos), `resultados/brief/` (sus fragmentos), `brief_v2/` | F1 |
| **F5 Cierre** | Unir fragmentos en `cifras.csv`; chequeo automático brief ↔ cifras y nota DANE ↔ cifras; `run_all.py` en un clon limpio; README final | todo | F1–F4 |

**Reglas para que los frentes no choquen:**
- Cada frente escribe solo en sus carpetas.
- Nadie edita `resultados/cifras.csv` a mano: F1, F2 y F4 escriben su fragmento (`cifras_brief.csv`, `cifras_dane.csv`) y `99_cifras.py` los une.
- `run_all.py` y `config.py` son de F0/F5. Si otro frente necesita un parámetro nuevo, lo pide o lo agrega en un bloque marcado con su nombre.
- F1, F2 y F3 pueden correr en sesiones paralelas, cada una en su propio worktree, después de F0.

**Prioridad si el auditor externo llega mañana:** F0 → (F1, F2, F3 en paralelo) → un F5 parcial (sin brief). F4 cuando Jorge lo pida.

## 8. Entregables finales

- Rama `reorg` con la estructura de la sección 4, `run_all.py` reproducible desde un clon limpio y `resultados/cifras.csv` completo.
- `docs/dane_2026/` (nota + anexo) y el zip generado por `scripts/empaquetar_dane.py`.
- `README.md`, `LIMITACIONES.md`, `docs/METODOLOGIA.md`, `docs/AUDITORIA_INTERNA.md`.
- Cuando se haga el brief v2: `brief_v2/` (HTML/PDF) y `resultados/brief/cifras_brief.csv`, donde cada número del brief tenga su fila en `cifras.csv`, verificado por un chequeo automático.
