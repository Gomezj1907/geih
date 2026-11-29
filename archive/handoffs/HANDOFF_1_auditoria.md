# HANDOFF 1/2 — AUDITORÍA Y VERIFICACIÓN (repo `C:\dev\geih`)

> Sesión 1 de 2. Esta sesión **solo audita y verifica**: no reorganiza el repo ni redacta el brief. Eso es la sesión 2, que arrancará en limpio con tu informe como insumo.

---

## 0. Reglas de esta sesión
1. **Solo lectura sobre lo existente.** No modifiques `src/`, `outputs/`, `data/` ni el HTML/PDF del brief.
2. Todo lo que escribas va a carpetas nuevas: `audit/` (código de réplica) y `docs/` (informes). Trabaja en la rama `audit-v1`.
3. **Anclaje:** las cifras de la sección 3 sirven para comparar DESPUÉS de replicar. Calcula primero tus números desde los datos crudos y solo entonces ábrelas.
4. Idioma: español. Antes de cada paso grande, muestra el plan y espera aprobación.

## 0b. Postura frente al trabajo previo: escepticismo con método

Todo el código y los resultados de `src/01`–`09` los produjo otro agente (Antigravity). **Trátalos como hipótesis, no como hechos.** Ese agente cometió errores reales en este proyecto, que se detectaron en la revisión:
- Usó un deflactor/vara mal definida ($1.449.169) que infló la mejora de 2025 → 2026 en 7 pp.
- Presentó como "resultado más sólido" un efecto en horas que era sesgo de composición (grupos definidos por el ingreso actual).
- Atribuyó a una "tendencia demográfica secular" una caída de la PET que en realidad era un cambio de muestra en 2026.
- Declaró "estadísticamente indistinguible de cero" el déficit formal de −137k, cuando normalizado por la PET es significativo.
- Asumió, sin probarlo, que la discontinuidad de 2026 solo afectaba la variable de educación (la sección 6 de `08`).
- Redactó "frases para el brief" que afirman más causalidad de la que sostienen los datos.
- Muchas de sus validaciones son autoverificaciones ("diferencia = 0,000000" entre dos salidas de su propio código).

**Protocolo:**
1. **Réplica independiente (clean room) de las cifras que van al brief.** Escribe código nuevo desde los microdatos crudos (`data/raw/`) y desde los documentos del DANE, **sin leer primero el código de `src/`**. Solo después compara con las tablas existentes. Tolerancia: diferencias < 0,05 pp o < 0,5% en niveles. Toda discrepancia se reporta y se explica.
2. **Cifras a replicar como mínimo:** validación de ocupados/TD contra el DANE; vara fija (original y repesada); mediana real; aumento real del mínimo (17,0% / 15,7%); % bajo el SMMLV vigente; bunching formal en las tres ventanas, incluida la versión en pp de PET; RELAB por exposición; primera etapa salarial y tasa de ocupación en celdas sin educación; serie mensual de educación 35–60 (2022–2026) y los indicadores de estrato/CIUO/P3043 de la discontinuidad de 2026.
3. **Máximo rigor con la ficha para el DANE** (sección 9 de `outputs/09_muestra_vs_registro.md`): cada cifra se replica desde los archivos crudos antes de que Jorge la envíe.
4. **Revisa el código de `src/` buscando:** filtros silenciosos (edad, `INGLABO > 0`, códigos 99), uso consistente de FEX_C18, deflactores y meses base, definiciones de ventanas, errores estándar (clusters muy pocos), y resultados que se reportan con p-valores sin corrección por pruebas múltiples.
5. **Escepticismo con freno:** no rehagas los análisis ya descartados (sección 3.2); solo confirma que no se usan. Si una cifra replica bien, se acepta y se sigue. El objetivo es un brief correcto, no rehacer el proyecto.
6. Entregable de esta fase: `docs/VERIFICACION_INDEPENDIENTE.md` con una tabla cifra | valor previo | valor replicado | ¿coincide? | nota.

---

## 1. La pregunta y la tesis

**Pregunta:** ¿el aumento del salario mínimo de 2026 (+23% nominal: $1.423.500 → $1.750.905; Decreto 1469/2025, sostenido por el Decreto 159/2026) empobreció a la gente o destruyó empleo, como sugería la "cifra escandalosa" de que cada vez más gente gana menos de un mínimo?

**Tesis del brief ("ni colapso ni almuerzo gratis"):** el aumento subió el ingreso real de quienes conservaron su puesto. La cifra escandalosa es, sobre todo, la línea del mínimo moviéndose. No hay evidencia robusta de destrucción de empleo formal en nueve meses. Y el problema de fondo es estructural: un mínimo que casi la mitad de los ocupados no alcanza no es un piso, es la tarifa de entrada al empleo formal ("un mínimo de papel").

---

## 2. Cronología de los análisis (`src/01`–`src/09`)

| Script | Qué hizo | Resultado clave |
|---|---|---|
| `01_build_panel.py` | Panel GEIH 2024-01 a 2026-09 (2,25M registros), validado contra el DANE | Ocupados y TD cuadran exacto con los boletines |
| `02_audit_cruz_ossa.py` | Vara fija, deflactores, horas con Ley 2101, DDD por ingreso | Vara fija −6,20 pp; las horas confundidas con la Ley 2101 |
| `03_disagg_and_pila.py` | Desagregación, RELAB/PILA por exposición, independientes | El frenazo de RELAB jul.–ago. NO se concentra en las ramas expuestas |
| `04_causal_bunching_did.py` | Bunching (Cengiz et al.), DiD de 23 ciudades | Formal neto entre −700k y −137k según la ventana |
| `05_ddd_exposure_cells.py` | DDD con celdas educ × edad × rama × dominio | El efecto en horas desaparece; log(empleo) negativo (luego descartado) |
| `06_ddd_demographic_cells.py` | Celdas demográficas, tasas sobre PET | Sin pérdida de empleo; el log negativo venía del denominador PET |
| `07_demographic_transition_tests.py` | Tendencias, pseudo-cohortes, descomposición | Salto educativo abrupto en 2026 en adultos (−1,55 pp) |
| `08_audit_keys_education.py` | Auditoría de llaves, crudo vs. panel, informante | Pipeline limpio; la discontinuidad está en los microdatos del DANE desde 2026-01 |
| `09_sample_vs_recording.py` | Estacionalidad, muestra vs. registro, repesado | **Cambio de muestra urbana en 2026-01**; los resultados centrales sobreviven al repesado |

Los resúmenes de cada paso están en `outputs/*.md` (`revision_externa_resultados.md`, `revision_celdas_demograficas_resultados.md`, `07_resumen_transicion_demografica.md`, `08_auditoria_llaves_educacion.md`, `09_muestra_vs_registro.md`).

---

## 3. Qué quedó en firme y qué se cayó

### 3.1 En firme (cifras con repesado de `src/09` entre paréntesis)
- **Vara fija** (ocupados bajo $1.423.500 en pesos de dic. 2025, ene.–sep.): 44,91% → 38,71%, −6,20 pp, unos −1,16M personas. **Repesado: −5,40 pp** (87% del efecto, p < 0,0001). Usar la cifra repesada como principal, o las dos.
- **Mediana del ingreso laboral real:** +$220k (**repesado: +$213k**).
- **Aumento real del mínimo:** 17,0% decretado (IPC dic. 2025 = 5,10%); 15,7% a octubre de 2026 (IPC anual 6,30%). Reportar las dos cifras y explicar la erosión.
- **Cifra escandalosa = efecto vara.** El % bajo el SMMLV vigente sube porque la línea subió más rápido que los ingresos (+3,7 pp; repesado +4,8 pp).
- **Bunching formal:** rango [−700k ; −137k] según la ventana ($2,15M a $2,50M); no significativo desde $2,50M. Inalterado por el repesado. **Nunca presentar −700k como cifra única.** Ojo: normalizado por la PET, en $2,5M sigue siendo significativo (−0,54 pp, p = 0,016), y la ventana ancha capta crecimiento general (placebo $3,0–4,5M = +0,34 pp). Lo honesto es el rango.
- **RELAB jul.–ago. 2026:** las ramas expuestas cayeron MENOS que las no expuestas → el frenazo no es del mínimo.
- **Primera etapa salarial:** el salario por hora sube más en grupos expuestos (robusto en todas las especificaciones).
- **Sin evidencia robusta de pérdida de empleo** en tasas sobre PET. Redactarlo como "no detectamos", no "no hubo".
- **Estructural (antes del cambio de muestra):** en 2025, el 44,91% de los ocupados ganaba menos que el mínimo de ese año.

### 3.2 Se cayó — NO usar en el brief
- **Recorte de horas / auge del medio tiempo:** era composición (la gente cambiaba de grupo de ingreso) más la Ley 2101. Con exposición predeterminada da cero.
- **"El empleo nuevo fue para técnicos y universitarios; la baja escolaridad perdió 75,4k":** artefacto del cambio de muestra de 2026. Quitar la sección y su gráfico.
- **Contracción relativa del empleo asalariado** (log_emp −0,129 en `src/05`): venía de la rama en las celdas y del denominador PET.
- **Caída de independientes cotizantes / mecanismo del IBC:** dependía de celdas con educación (contaminadas). En celdas sin educación es nulo; en el agregado, la mitad del aumento era composición.
- **"Casi 3,0 millones fuera del antiguo mínimo":** artefacto del deflactor. La cifra correcta es −1,16M (o la repesada).
- **El DiD de horas por ciudades** como evidencia causal.

### 3.3 Calidad de datos: discontinuidad GEIH 2026-01
- Desde enero de 2026, la muestra de las **23 ciudades** muestra hogares de mayor nivel socioeconómico: estrato 4–6 (+3,3 pp), apartamento, vivienda propia, tarjeta y créditos, ocupaciones CIUO 1–3 (+3,3 pp), títulos universitarios en P3043 (+3,5 pp). Semestres y "% sin título" planos → es cambio de muestra, no de registro.
- No es estacionalidad: los cambios dic.→ene. de 2022–23, 23–24 y 24–25 son ~0 o positivos; ningún mes de 2026 cae dentro del rango 2022–2025.
- Descartado: pipeline (crudo = panel al decimal), llaves (en los CSV reales DIRECTORIO sigue con 7 dígitos aunque el diccionario 2026 diga NUMBER(15)), informante (P6016).
- Formulario, manual de recolección (capítulo G) y diccionario de P3042/P3043: sin cambios 2025→2026 (verificado contra la documentación oficial del DANE).
- **Redacción para el brief:** "Los datos de 2026 muestran un cambio en la composición de la muestra urbana, consistente con hogares de mayor nivel socioeconómico. Lo corregimos repesando 2026 a la estructura de educación y estrato de 2025, y consultamos al DANE." No afirmar la causa interna.
- La ficha para el DANE está en la sección 9 de `outputs/09_muestra_vs_registro.md`.

---

## 4. Lecciones metodológicas (para el anexo técnico)
La regla general: **lo que define una comparación no puede moverse con el tratamiento.** Cada trampa del proyecto la rompió de una forma distinta:
1. **Línea que se mueve** → vara fija ajustada por inflación.
2. **Grupos que se mueven** (DDD por ingreso actual) → exposición predeterminada en celdas.
3. **Base que se mueve** (rama mutable, log de niveles, PET que encoge) → tasas sobre la PET, sin rama.
4. **Muestra que se mueve** (GEIH 2026) → repesado DFL/raking a la estructura de 2025.

Diseño causal: DiD con tratamiento continuo (diseño de "bite", Card 1992):
y_ct = α_c + δ_t + β(Bite_c × Post_t) + γ(LeyExp_c × Post_t) + ε_ct.
Cautelas: con 3 dominios, el p por dominio no es confiable (3 clusters); efectos heterogéneos por dosis (Callaway, Goodman-Bacon y Sant'Anna 2024) — va como nota al pie. En las celdas sin educación (200 celdas) fallan las pre-tendencias (p = 0,024 y 0,006): por eso "no detectamos" y no "no hubo".

---

## 5. Tareas de esta sesión

Orden: 5.1 → 5.2 → 5.3 → 5.4. No pases a la siguiente sin aprobación.

### 5.1 Auditoría y mapa (sin cambios)
- Inventario de `src/`, `data/`, `outputs/` (tables, charts, processed), HTML/PDF del brief y documentación.
- Para cada script: entradas, salidas, dependencias y si sus resultados siguen vigentes según la sección 3.
- Detecta código muerto, duplicado, rutas absolutas, semillas y parámetros sueltos.
- Entregable: `docs/MAPA_REPO.md` con un diagrama de dependencias (Mermaid).

### 5.2 Verificación independiente
Ejecuta el protocolo de la sección 0b. Entregable: `docs/VERIFICACION_INDEPENDIENTE.md`.

### 5.3 Robustez pendiente
- **Repesado ampliado:** raking que agregue apartamento, tarjeta de crédito y vivienda propia a educación + estrato. Si la vara fija se mantiene cerca de −5,4 pp, queda cerrado.
- Mapa de distribución del Bite y efecto p75 vs. p25 para reportar magnitudes interpretables.
- Verificar si el **Shapley** (+12 / −14 pp) se volvió a correr con el deflactor corregido; si no, volver a correrlo, con y sin repesado.
- Verificar dos cifras de un borrador anterior que no aparecen en los resultados: los "200 pb" del Recuadro 1 del IPM de enero de 2026 y la escalera de asalariados por educación (8,80% / 2,34% / 1,25% / −7,46%). Si no se pueden rastrear, se eliminan.

### 5.4 Informe final de auditoría
`docs/INFORME_AUDITORIA.md`, autocontenido (la sesión 2 no verá esta conversación):
- **Veredicto por cifra:** confirmada / corregida (con el valor nuevo) / no verificable.
- **Errores encontrados en `src/`:** archivo, línea, impacto y si cambia alguna cifra del brief.
- **Lista final de cifras aprobadas para el brief**, cada una con el script de réplica y la tabla de origen (`audit/cifras_verificadas.csv`).
- **Estado de la ficha para el DANE:** cada cifra replicada o marcada.
- **Qué de la sección 3.2 sigue descartado**, y si apareció algo nuevo que descartar.
- Recomendaciones para la reorganización: qué scripts conservar, cuáles archivar y por qué.
