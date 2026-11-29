# Verificación independiente (clean room) de las cifras del brief

> Rama `audit-v1` · 29-nov-2026 · Estado: **completa (bloques 0–6)**. Entregable de la tarea 5.2 del `HANDOFF_1_auditoria.md`.
> Código de réplica: `audit/` (no importa nada de `src/`). Resultados: `audit/resultados/*.csv`. Comparación automática: `audit/a99_comparar.py` → `audit/cifras_verificadas.csv`.

## 0. Método

1. **Datos:** se leyeron directamente los ZIP crudos de `data/raw/GEIH/` (2022-01 a 2026-09). No se usó `data/interim/` ni el panel de `src/01`.
2. **Definiciones:** salen de documentos del DANE: el código STATA de informalidad (`anex-GEIHEISS`), la sintaxis SAS de CINE 11 (`anex-GEIHFLE-2025`) y los anexos de mercado laboral, IPC y RELAB. Las especificaciones que no son del DANE (ventanas, celdas, exposición) se tomaron de las descripciones metodológicas de `outputs/*.md`, sin leer el código.
3. **Comparación:** solo después de replicar se abrieron las tablas de `outputs/tables/`. La comparación es automática (`a99_comparar.py`), con tolerancia de |dif| < 0,05 pp en tasas, < 0,5 % en niveles y < 5 % relativo en coeficientes. Los p-valores se comparan por conclusión (≶ 0,05).
4. **Discrepancias:** al final se leyó `src/` solo para explicar cada discrepancia y para la revisión del punto 0b.4.

**Reproducir:** `a00_cargar` (5 min) → `a01` … `a07` → `a99_comparar`, todos con `.venv/Scripts/python.exe audit/<script>.py`.
**Calidad de la carga:** 57 meses, 0 llaves duplicadas, 0 registros sin pareja entre módulos, 0 personas sin hogar. La identidad OCI + DSI + FFT = 1 se cumple en el 100 % de la PET. Los ZIP del DANE traen estructuras irregulares (11 meses con ZIP anidado, "No ocupado.CSV" en 2024, "Capítulos de…" en 2026-04, separadores `;` y `,`); el cargador acepta todas.

**Resultado global** (58 comparaciones en `cifras_verificadas.csv`): **40 coinciden**, **12 coinciden en la conclusión** (p-valores), **3 no coinciden** (las tres explicadas o inmateriales) y **3 son cifras nuevas** sin valor previo.

---

## 1. Tabla de verificación

Leyenda: ✅ coincide · 🟰 misma conclusión, distinto p-valor · ⚠️ coincide la cifra pero cambia su lectura o falta precisarla · ❌ no coincide.

### 1.1 Validación contra el DANE

| Cifra | Previo | Replicado | ¿Coincide? | Nota |
|---|---|---|---|---|
| Ocupados, PET, desocupados y TD mensuales, 57 meses | "cuadra exacto" | máx. \|dif\| ocupados 0,0005 mil; TD 0,00005 pp | ✅ | Contra `anex-GEIH-sep2026`. |
| Ocupados jul.–sep. 2026 | 24.160,50k | 24.160,4959k | ✅ | DANE: 24.160,4959k. |
| Informalidad DANE jul.–sep. 2026 | 54,51 % | 54,5129 % | ✅ | DANE: 54,5129 %. `src/01` traduce bien la sintaxis STATA. *(Corrección a mi informe parcial: atribuí 0,15 pp a la semántica de faltantes de Stata. Era un error mío (`OFICIO_C8` rellenado a 8 dígitos); la semántica no cambia ningún caso.)* |
| CINE 11 de los ocupados, 2024 y 2025 | "coincide al milésimo" | máx. \|dif\| < 0,001 mil | ✅ | |

### 1.2 Salario mínimo e ingresos

| Cifra | Previo | Replicado | ¿Coincide? | Nota |
|---|---|---|---|---|
| Aumento real SMMLV ex ante (IPC dic. 2025 = 5,10 %) | 17,03 % | 17,03 % | ✅ | |
| Aumento real SMMLV a oct. 2026 (IPC anual = 6,30 %) | 15,71 % | 15,71 % | ✅ | |
| Vara fija 2025 → 2026 (% ocupados con INGLABO > 0 bajo $1.423.500 de dic. 2025) | 44,914 → 38,713 % | 44,914 → 38,713 % | ✅ | |
| Vara fija, cambio | −6,20 pp (EE 0,27) | −6,20 pp (EE 0,27) | ✅ | |
| Vara fija, personas | −1.158,7k | −1.158,7k | ✅ | |
| Vara fija repesada DFL-edu / raking edu + estrato | −5,44 / −5,40 pp | −5,42 / −5,39 pp | ✅ | Con las bandas de edad de `src/09` replica exacto: −5,4355 / −5,3961. |
| Mediana real (promedio de medianas mensuales) | +$219.836 | +$219.836 | ✅ | |
| Mediana real repesada (raking) | +$212.959 | +$212.959 | ✅ | |
| % bajo el SMMLV vigente, cambio | +3,71 pp | +3,71 pp | ✅ | |
| % bajo el SMMLV vigente, raking | +4,79 pp | +4,79 pp | ✅ | |
| % bajo el 95 % del SMMLV, nivel 2025 | 43,14 % | 43,08 % | ❌ (inmaterial) | Explicado: `src/02` promedia los 9 porcentajes mensuales y yo agrupo los 9 meses (agrupado da 43,08). No va al brief. **Ojo:** la tabla `09_p3_reweighting_brief_results.csv` mezcla las dos convenciones (la vara usa agrupado y el 95 % usa promedio mensual), y `02_pradatos_vs_ossa_summary.csv` muestra 44,96 % para la misma vara que en otra tabla es 44,91 %. Hay que unificar a agrupado. |
| Vara fija incluyendo INGLABO = 0 | — | −6,15 pp | (nuevo) | El filtro `INGLABO > 0` deja fuera ~3,8 % de los ocupados en 2025 y 3,2 % en 2026. No cambia la conclusión. |

### 1.3 Bunching formal (mar.–jun. 2026 vs. 2025)

| Cifra | Previo | Replicado | ¿Coincide? | Nota |
|---|---|---|---|---|
| Neto formal, topes $2,15 / 2,30 / 2,50 / 2,80 M | −700,2 / −600,1 / −136,8 / −171,5k | −700,2 / −600,1 / −136,8 / −171,5k | ✅ | Formal = cotiza a pensión (P6920 = 1). |
| Neto formal en pp de la PET, mismos topes | −1,898 / −1,662 / −0,544 / −0,644 | ídem | ✅ | |
| p-valor de los pp de la PET a $2,50 M / $2,80 M | 0,016 / 0,006 | 0,037 / 0,018 | 🟰 | Distinto método de EE (ver §3.5). Sigue < 0,05 en ambos. |
| Placebo $3,0–4,5 M (pp de la PET) | +0,335 | +0,335 | ✅ | |
| Total ocupados, topes 2,15 / 2,50 / 2,80 M | −77,9 / +775,2 / +723,6k | ídem | ✅ | |
| Neto formal repesado (raking), topes 2,15 / 2,50 / 2,80 M | −685,0 / −134,0 / −175,0k | −682,7 / −133,5 / −176,3k | ✅ / ✅ / ❌ (0,7 %) | **Explicado y verificado:** con las bandas de edad de `src/09` replica exacto (−685,0 / −134,0 / −175,0; DFL −693,0 / −143,8 / −185,3). |

**Robustez nueva (tope de $2,50 M) según la definición de formal:**

| Definición de formal | Neto k (p) | pp de la PET (p) |
|---|---|---|
| Cotiza a pensión, P6920 = 1 (la del proyecto) | −136,8k (0,200) | −0,544 (0,037) |
| P6920 ∈ {1, 3} (incluye pensionados) | −117,7k (0,273) | −0,501 (0,057) |
| **Informalidad oficial del DANE** | **−76,9k (0,469)** | **−0,398 (0,126)** |
| P6920 = 1, raking ampliado (tarea 5.3) | −188,9k (0,073) | −0,670 (0,009) |

### 1.4 RELAB por exposición

| Cifra | Previo | Replicado | ¿Coincide? | Nota |
|---|---|---|---|---|
| Exposición nacional | 34,07 % | 34,07 % | ✅ | |
| RELAB jul.–ago. 2026, alta / baja exposición | −1,74 / −2,72 % | −1,74 / −2,72 % | ✅ | |
| **Brecha alta − baja** | +0,98 pp | +0,98 pp | ⚠️ | La propia tabla de `src/03` trae la prueba entre ramas: **β = +0,98 pp, EE 1,13, p = 0,38 (N = 14)**. Sin el sector público: +1,82 pp, p = 0,036. La frase "las expuestas cayeron menos" es un estimador puntual; lo que se sostiene es **"el frenazo no se concentra en las ramas expuestas"**, no que caigan significativamente menos. |

### 1.5 Celdas sin educación (200 celdas edad × sexo × 25 dominios, TWFE 2024T1–2026T3)

| Cifra | Previo | Replicado | ¿Coincide? | Nota |
|---|---|---|---|---|
| Ocupados / PET, β (p) | +4,57 (0,128) | +4,25 (0,166) | ❌ (0,32 pp) / 🟰 | **No explicada.** No se debe al denominador de Bite (con el de `src/09` da +4,01) ni a las bandas de edad. No es significativa en ninguna versión; no cambia la conclusión. |
| Asalariados privados / PET | +3,12 (0,224) | +3,18 (0,226) | ✅ | |
| Independientes cotizantes / PET | +0,92 (0,375) | +0,90 (0,394) | ✅ | |
| log PET | −0,191 | −0,190 | ✅ | |
| p de pre-tendencias: ocupados / asalariados | 0,024 / 0,006 | 0,026 / 0,004 | 🟰 | Fallan: por eso se dice "no detectamos". |
| **Primera etapa: log salario real por hora** (log de la media, igual que `src/09`) | +0,165 (p = 0,138) | +0,160 (p = 0,157) | ✅ | **No significativa** en las celdas sin educación. |
| Primera etapa, variante media de logs (propia) | — | +0,206 (p = 0,006); **pre-tendencias p = 0,0002** | (nuevo) | Significativa, pero falla la prueba de pre-tendencias. |
| Primera etapa en celdas **con** educación (`src/06`, 93 y 652 celdas) | β 0,17–0,35, p ≤ 0,005 en las 10 especificaciones | no replicada | — | Ver §2, punto 1. |
| Distribución de Bite (ponderada por la PET 2025) | IQR 0,122 | p25 0,174 · p75 0,296 · IQR 0,122 | ✅ | Insumo de la tarea 5.3: efecto p75 vs. p25 = +1,8–2,5 % en salario/hora y +0,5 pp en ocupación (n.s.). |

### 1.6 Discontinuidad de 2026 y ficha para el DANE (§9 de `outputs/09_muestra_vs_registro.md`)

| Cifra de la ficha | Ficha | Replicado | ¿Coincide? | Nota |
|---|---|---|---|---|
| % hasta bachillerato, 35–60, nacional pond., promedios 2022–25 | 71,91 / 71,10 / 70,61 / 70,46 | ídem | ✅ | |
| dic. 2025 → ene. 2026; promedio ene.–sep. 2026; rangos | 70,69 → 67,88 (Δ −2,82); 67,93; 66,93–68,93 vs. 69,29–73,56 | ídem | ✅ | 0 de 9 meses de 2026 caen dentro del rango histórico. |
| z de Δ ponderado / sin ponderar | −2,05 / −4,93 | −2,09 / −4,96 | ✅ (convención de la desviación estándar) | |
| Nacional sin ponderar | 69,57 → 66,04 (Δ −3,67) | 69,58 → 66,04 | ✅ | |
| "23 Ciudades y A.M. (`CLASE == 1`)": 60,57 → 57,52 → 54,39; −3,52 | ídem | ídem | ⚠️ **rótulo incompleto** | El código (`src/09:187`) usa `CLASE == 1` **y** `AREA ∈ 23 ciudades` (en los datos equivale a `AREA ∈ 23`). El rótulo omite la condición de AREA; con solo `CLASE == 1` (todas las cabeceras) sale otra serie (64,97 → 61,59). Completar el rótulo. |
| Escalón 23 ciudades: −3,91 pp (t −5,77); rural −1,13 (p = 0,052); resto urbano −0,27 (p = 0,815) | ídem | ídem, **solo con la ventana 2024-01 a 2026-09** | ⚠️ **ventana** | La ficha no declara la ventana. Con la serie completa 2022–2026: 23 ciudades −2,85 (t −5,25); **rural −1,28 (p = 0,001)**; resto −0,55 (p = 0,56). Hay que declarar la ventana y no decir que el rural es nulo. |
| 19 de 23 ciudades con descenso; Popayán −8,91 … Bogotá −2,93 | ídem | ídem | ✅ | |
| Códigos P3042 (primaria −1,60 … tecnológica +0,40) | ídem | ídem (especialización +0,58) | ✅ | |
| CINE 8 posgrado +1,01 pp (5,71 → 6,72); CINE 7 +0,74 | ídem | +1,007; +0,736 | ✅ | |
| Estrato 4–6, 23 ciudades pond. / sin pond. | +3,28 (t 5,02) / +4,21 (t 8,68) | +3,30 (t 5,12) / +4,19 (t 8,71) | ✅ | |
| Estrato 4–6 nacional pond. | +2,13 | +2,06 | ⚠️ (0,07) | Probablemente por el denominador (solo estratos válidos 1–6). Inmaterial. |
| Apartamento +2,53 / +4,24; vivienda propia +2,26; crédito de vivienda +2,20; tarjeta +2,07 (t 6,57) | ídem | ídem | ✅ | |
| CIUO 1–3: +3,33 (t 5,13) / +4,22 (t 9,31) | ídem | ídem | ✅ | |
| Estacionalidad: los dic.→ene. previos "positivos o cercanos a cero" | ídem | pond.: +0,44 / +0,55 / −0,20 · **sin pond.: −0,22 / −1,57 / +0,39** | ⚠️ | Vale para la serie ponderada. Precisarlo, porque la ficha cita también cifras sin ponderar. |
| DIRECTORIO de 7 dígitos (8.473.909–8.744.302); 0 duplicados; empalme 1:1 | ídem | ídem | ✅ | |
| Autorreporte P6016: nacional 97,8 → 97,5 %; 23 ciudades 98,3 → 98,4 % | ídem | 97,70 → 97,52; 98,32 → 98,36 | ✅ | |
| Descomposición de Kitagawa del informante (−1,17 %) | ídem | **no replicada** | 🔲 | Retirar de la ficha o replicar. El dato de autorreporte estable ya basta para el argumento. |

---

## 2. Qué cambia para el brief

1. **Primera etapa salarial.** "El salario por hora sube más en grupos expuestos (robusto en todas las especificaciones)" solo es cierto en las celdas **con** educación (`src/06`).
   - En las 200 celdas sin educación, que son las limpias respecto al cambio de muestra en términos de PET, es n.s. (p = 0,14–0,16). En la variante que sí es significativa, falla la prueba de pre-tendencias.
   - Argumento a favor de usar `06` para salarios: al fijar la educación dentro de la celda, el cambio de composición educativa de 2026 afecta menos a los salarios medios de la celda.
   - Recomendación: presentar la primera etapa con las celdas de `06` y una nota que diga que en las celdas sin educación el signo se mantiene, pero sin significancia. **Pendiente para 5.3/5.4:** replicar las celdas de `06` de forma independiente antes de aprobar la cifra.
2. **RELAB.** Pasar de "las expuestas cayeron menos" a "el frenazo de jul.–ago. no se concentra en las ramas expuestas (la diferencia no es significativa: p = 0,38)".
3. **Bunching.** Se confirma la regla de presentar solo el rango [−700k ; −137k]. La versión en pp de la PET a $2,50 M (−0,54 pp) no debe presentarse como "significativa" sin matices: su p va de 0,009 a 0,126 según la definición de formal y el EE.
4. **Ficha para el DANE.** Antes de enviarla:
   - completar el rótulo `CLASE == 1` (añadir `AREA ∈ 23 ciudades`);
   - declarar la ventana del escalón y el resultado rural;
   - precisar la estacionalidad;
   - retirar la descomposición de Kitagawa o replicarla.
   Todo lo demás está replicado desde los crudos.
5. **Sin cambios:** validación DANE, aumento real 17,0 % / 15,7 %, vara fija −6,20 pp (−1,16 M; repesada −5,40 pp), mediana +$220k (+$213k), % bajo el SMMLV vigente +3,7 / +4,8 pp, placebo, celdas de empleo (n.s.).

## 3. Revisión de `src/` (protocolo 0b.4)

| # | Tema | Hallazgo | Impacto en el brief |
|---|---|---|---|
| 3.1 | Filtros silenciosos | `INGLABO > 0` en vara, mediana y bunching (explícito; ~3,8 % de los ocupados fuera). Edades: PET 15+ en el bunching, 18+ en celdas, 35–60 en educación; todas documentadas. P3042 = 99 o faltante → primaria (1 caso). `P6800` no se acota: el salario por hora en `log(media)` es sensible a horas muy bajas. | Ninguno. Declarar el universo `INGLABO > 0` en el anexo. |
| 3.2 | Pesos | `FEX_C18` en todos los scripts; no aparece `fex_c_2011` ni conteos sin ponderar como cifra principal. | Ninguno. |
| 3.3 | Deflactor y mes base | Una sola fuente: `02_cpi_monthly_2003_2026.csv`, base dic. 2025 (`src/02:103`), que consumen 03–06 y 09. Replicado desde el anexo IPC. **Código vivo de la vara descartada de $1.449.169** (`src/02:690–760`), que sigue escribiendo `share_bar_1449k_pct` en `02_deflactor_and_smmlv_consistency.csv`. | Ninguno si no se usa. Archivar en la reorganización. |
| 3.4 | Ventanas | Vara y mediana: ene.–sep. ✅. Bunching: mar.–jun. ✅ (documentado). Escalón de la ficha: 2024–2026 **sin declarar** ❌. | Corregir la ficha. |
| 3.5 | Errores estándar | Todos los EE "por UPM" agrupan en **vivienda × mes** (`DIRECTORIO`), porque la GEIH pública no trae el segmento ni el estrato de diseño. **Todos los p-valores a nivel persona probablemente están subestimados** (efecto de diseño omitido), los de `src/` y los míos. Los pp de la PET en el bunching: `src/04` usa una regresión con la PET estimada (p = 0,016); yo uso totales con la PET fija (p = 0,037). Celdas: 200 conglomerados (bien). DiD de 23 ciudades: 23 conglomerados (aceptable, pero ya descartado). Agrupación por dominio en `05`/`06`: 3–5 conglomerados (no confiable; el handoff ya lo advierte). Brecha de RELAB: N = 14 ramas. | Redactar los p-valores con cautela; nota técnica sobre el diseño muestral. |
| 3.6 | Pruebas múltiples | No hay ninguna corrección en `src/` (ni Bonferroni ni Holm ni FDR). Solo `09` parte 3 prueba 8 resultados × 4 pesos, y `06` prueba 15 resultados × 5 especificaciones. Con Bonferroni sobre los ~75 contrastes de `06` (umbral ≈ 0,0007), la primera etapa sobrevive en 9 de 10 especificaciones (falla Bite_2024 en ocupados, p = 0,0019). No sobreviven el bunching en pp de la PET a $2,50 M ni la brecha de RELAB sin sector público (p = 0,036). | Presentar pocos resultados preespecificados y no destacar p sueltos entre 0,01 y 0,05. |
| 3.7 | Duplicación con divergencia | Las bandas de edad del repesado (`map_age5` en `09`: 15–17, 18–28, 29–44, 45–59, 60+) no están documentadas en el `.md`. Hay dos convenciones de "proporción ene.–sep." (agrupado vs. promedio mensual) en tablas que van al brief. | Documentar y unificar. |
| 3.8 | `src/01` | La informalidad del DANE está bien traducida. | Ninguno. |
| 3.9 | §3.2 del handoff (descartados) | Confirmado que no entran en ninguna cifra replicada aquí. Siguen en `src/`: horas/Ley 2101 (`02`), independientes/IBC (`03`), DiD de horas (`04`), `05` entero, descomposición de los 75k (`07`), `fig03`/`fig04`. | Archivar. |

## 4. Insumos ya calculados para la tarea 5.3

- **Raking ampliado** (educación + estrato + apartamento + vivienda propia + tarjeta): vara fija **−5,15 pp** (83 % del efecto original; −0,24 pp frente al raking edu + estrato), mediana +$212,9k, % bajo el SMMLV +4,98 pp, bunching formal −725k / −635k / −189k / −235k.
- **Distribución de Bite** (200 celdas): p25 0,174, p75 0,296.
- Bajo las bandas de edad de `src/09` el repesado replica exacto; con mis bandas cambia < 1 %. Es robusto a esa elección.
