# Tarea 5.3 — Robustez pendiente

> Rama `audit-v1` · 29-nov-2026. Código: `audit/a04`, `a08`–`a11`. Resultados: `audit/resultados/`.
> Todo se calculó con el cargador independiente de `audit/` (desde los ZIP crudos), no con `src/`.

## Resumen

| Punto | Veredicto | Cifra para el brief |
|---|---|---|
| 1. Repesado ampliado | **Cerrado, con una matización sobre el bunching** | Vara fija −5,15 pp (−6,20 original; −5,39 raking edu + estrato) |
| 2. Distribución de Bite y efecto p75 vs. p25 | **Hecho** | Salario por hora: +5,4 % (ocupados) y +8,4 % (asalariados). Empleo: n.s. |
| 3. Shapley "+12 / −14 pp" | **Corregida: no se había vuelto a correr** | Línea **+15,1 pp**, ingresos **−11,4 pp**, neto +3,7 pp. Repesado: +15,2 / −10,5 |
| 4a. "200 pb" del Recuadro 1 del IPM | **Rastreado (fuente externa)** | Usar solo con su definición: contribución estimada por modelo, no observada |
| 4b. Escalera 8,80 / 2,34 / 1,25 / −7,46 % | **Rastreada y eliminada** | Ninguna: es un artefacto del cambio de muestra |

---

## 1. Repesado ampliado (raking: educación + estrato + apartamento + vivienda propia + tarjeta)

**Construcción** (`a04_repesado.py`, peso `FEX_RAKE_AMP`):
- Raking (IPF) por mes × edad(5) × sexo × dominio(3), con metas iguales a las participaciones de ene.–sep. 2025 en cada celda. Se conserva la PET de cada celda (error < 1e-9).
- Márgenes alcanzados con error < 1e-10, salvo el estrato en 4 celdas-mes rurales sin casos de estrato 4–6 en 2026 (meta perdida ≤ 0,6 %; ver `a04_categorias_faltantes.csv`).

Participación en la PET 15+ (%):

| Indicador | 2025 | 2026 original | Raking edu + estrato | **Raking ampliado** |
|---|---|---|---|---|
| Universitaria | 18,07 | 19,59 | 18,03 | 18,03 |
| Estrato 4–6 | 8,44 | 9,58 | 8,47 | 8,47 |
| Apartamento | 46,18 | 48,26 | **47,95** | 46,16 |
| Tarjeta de crédito | 6,12 | 6,94 | **6,73** | 6,12 |
| Vivienda propia | 37,34 | 37,32 | 37,08 | 37,46 |

El raking de educación + estrato no corregía apartamento ni tarjeta (quedaba +1,8 y +0,6 pp de exceso); el ampliado sí los corrige.

**Resultados** (ene.–sep. 2026 vs. 2025):

| Cifra | Original | DFL-edu | Raking edu + estrato | **Ampliado** |
|---|---|---|---|---|
| Vara fija (pp) | −6,20 | −5,42 | −5,39 | **−5,15** (EE 0,27) |
| Vara fija (personas) | −1,16 M | −1,01 M | −1,00 M | **−0,97 M** |
| Mediana real | +$219,8k | +$213,0k | +$213,0k | **+$212,9k** |
| % bajo el SMMLV vigente (pp) | +3,71 | +4,67 | +4,79 | **+4,98** |
| Bunching formal, tope $2,15 M | −700k | −694k | −683k | **−725k** |
| Bunching formal, tope $2,50 M (p) | −137k (0,20) | −146k (0,17) | −134k (0,21) | **−189k (0,073)** |
| Bunching formal, tope $2,80 M (p) | −172k (0,12) | −188k (0,09) | −176k (0,11) | **−235k (0,033)** |

**Veredicto:**
- La vara fija se mueve 0,24 pp respecto al raking de educación + estrato (−5,39 → −5,15) y conserva el 83 % del efecto original. **El repesado queda cerrado**: la mejora del ingreso real no se explica por el cambio de muestra.
- **La matización:** con el raking ampliado, el déficit formal en las ventanas anchas crece y a $2,80 M pasa a ser significativo al 5 %. El rango del brief debería quedar como **[−725k ; −137k]**. Hay que dejar de decir "no significativo desde $2,50 M" y decir "en las ventanas anchas el déficit es pequeño y su significancia depende del repesado".

## 2. Distribución de Bite y magnitudes interpretables

Gráfico: `audit/resultados/a11_bite_distribucion.png`. Tablas: `a11_bite_resumen.csv` y `a11_magnitudes_p75_p25.csv`.

| Grilla | Celdas | Media pond. | p10 | p25 | Mediana | p75 | p90 |
|---|---|---|---|---|---|---|---|
| Sin educación (edad × sexo × 25 dominios) | 200 | 24,3 % | 10,4 % | 17,4 % | 26,5 % | 29,6 % | 36,3 % |
| Con educación (edu × edad × sexo × 3 dominios) | 93 | 25,0 % | 8,9 % | 13,3 % | 24,3 % | 36,5 % | 41,6 % |

Efecto de pasar de una celda en p25 a una en p75 de exposición (TWFE 2024T1–2026T3, EE agrupados por celda):

| Grilla | Resultado | β | p | p pre-tendencias | **p75 vs. p25** |
|---|---|---|---|---|---|
| Con educación (93) | log salario real/hora, ocupados | 0,227 | 0,0003 | 0,48 | **+5,4 %** |
| Con educación (93) | log salario real/hora, asalariados privados | 0,348 | < 0,0001 | 0,42 | **+8,4 %** |
| Con educación (93) | ocupados / PET | 3,42 | 0,099 | 0,39 | +0,79 pp (n.s.) |
| Sin educación (200) | log salario real/hora (log de la media) | 0,160 | 0,157 | 0,15 | +2,0 % (n.s.) |
| Sin educación (200) | ocupados / PET | 4,25 | 0,166 | **0,026** | +0,52 pp (n.s.) |
| Sin educación (200) | asalariados privados / PET | 3,18 | 0,226 | **0,004** | +0,39 pp (n.s.) |

**Réplica independiente de `src/06`** (`a10_celdas_con_educacion.py`): coincide al decimal (0,2268; 0,3476; 3,4202). Con el raking de educación + estrato: 0,247 / 0,378 (p < 0,001).

**Lectura para el brief:**
- **Primera etapa:** donde el mínimo muerde más, el salario por hora real subió más; entre una celda poco expuesta y una muy expuesta, la diferencia es de 5 a 8 %. Se apoya en las celdas con educación, que pasan la prueba de pre-tendencias y aguantan el repesado. En las celdas sin educación el signo es el mismo, pero no es significativo.
- **Empleo:** no se detecta efecto, ni positivo ni negativo, y en las celdas sin educación fallan las pre-tendencias. Por eso se dice "no detectamos".

## 3. Descomposición de Shapley ("+12 / −14 pp")

**Diagnóstico:** `outputs/tables/02_mechanical_vs_real_decomposition.csv` se reproduce exacto (F = 54,05 / 67,47 / 40,58 / 51,84; −2,20 = +12,34 − 14,55). **No se volvió a correr con la vara corregida.** Usa líneas medias ene.–sep. en pesos reales ($1.449.169 para 2025 y $1.684.446 para 2026), con dos problemas:
1. $1.449.169 es la vara descartada.
2. El cambio observado (−2,2 pp) contradice el +3,7 pp del brief. Una línea promediada en el año clasifica mal a la gran masa que gana exactamente el mínimo: según el mes, la cuenta debajo o encima.

**Rehecho** (`a08_shapley.py`): Δ = línea + ingresos, con promedio de Shapley sobre los dos órdenes.

| Convención | Peso | Δ observado | **Componente línea** | **Componente ingresos** |
|---|---|---|---|---|
| Previa (src/02) | original | −2,20 | +12,34 | −14,55 |
| **A: mínimo vigente (recomendada)** | original | **+3,71** | **+15,14** | **−11,43** |
| A | raking edu + estrato | +4,79 | +15,24 | −10,46 |
| A | raking ampliado | +4,98 | +15,22 | −10,24 |
| B: líneas fijas en pesos de dic. 2025 | original | +13,16 | +21,86 | −8,70 |

- **Convención A:** cada año se compara con su SMMLV nominal, así que el Δ coincide con el "% bajo el SMMLV vigente" del brief. Los contrafactuales usan el valor real de la otra línea en el mismo mes calendario. Es la coherente con el brief.
- **Convención B:** se muestra solo como sensibilidad. Trata $1.750.905 como constante en pesos de dic. 2025 durante todo 2026, lo que exagera la línea.
- **Frase para el brief:** "Si los ingresos no hubieran cambiado, subir la línea habría sumado unos 15 pp a la proporción bajo el mínimo; el aumento de los ingresos reales restó unos 11 pp; el neto observado es +3,7 pp." Con repesado: +15 / −10,5 / +4,8.

## 4. Cifras de un borrador anterior

### 4a. "200 pb" — Recuadro 1 del IPM de enero de 2026 (Banco de la República)

- **Origen:** `Recuadro_1.pdf` (en Descargas, fuera del repo), p. 45: *"Posibles efectos macroeconómicos del aumento del salario mínimo"*, Ávila-Montealegre, Grajales-Olarte, Ramos-Velosa y Ospina-Tejeiro.
- **Qué dice:** en un modelo de equilibrio general, el aumento contribuye con cerca de 200 pb a la inflación anual de 2026, y la tasa de política responde en ~200 pb. El propio recuadro advierte que no es una proyección ("no debe interpretarse como que la inflación aumentará mecánicamente del 5,1 % al 7,1 %"): es la contribución aislada del choque.
- **Veredicto:** se puede usar **con atribución y con esa interpretación**. No es cifra nuestra ni sale de la GEIH, así que no entra en `cifras_verificadas.csv` como verificada, sino como "fuente externa citada".
- **Cuidado:** el "+17,2 pp" del recuadro es el **exceso del aumento sobre inflación + productividad**, no el aumento real del mínimo (17,03 % con IPC dic. 2025). El handoff anterior los mezclaba ("choque real de +17,2 pp"); no confundirlos en el brief.
- Recomendación: copiar el PDF a `docs/fuentes/` en la reorganización.

### 4b. Escalera de asalariados por educación (8,80 / 2,34 / 1,25 / −7,46 %)

- **Origen:** `outputs/revision_horas_celdas_resultados.md:136–139` (diagnóstico de composición de `src/05`). Está fija con `assert` en `src/make_editorial_charts.py:458–461` para dibujar `fig04` ("El empleo nuevo fue para técnicos y universitarios").
- **Réplica** (`a09_escalera_educativa.py`; asalariados privados 18+, promedio mensual ene.–sep.):

| Nivel | Previo | Replicado (original) | DFL-edu | Raking edu + estrato | Raking ampliado |
|---|---|---|---|---|---|
| Universitaria | +8,80 % | +8,77 % | +0,20 % | +0,07 % | −0,51 % |
| Técnica | +2,34 % | +2,41 % | +1,43 % | +1,17 % | +0,71 % |
| Bachillerato | +1,25 % | +1,07 % | +2,67 % | +2,85 % | +2,10 % |
| Primaria o menos | −7,46 % | −7,46 % | −0,63 % | +0,10 % | −1,02 % |

  (Las diferencias menores en técnica y bachillerato vienen de cómo se agrupan los niveles 7–9.)
- **Veredicto: eliminar.** Al devolver a 2026 la estructura educativa de 2025, la escalera desaparece (primaria pasa de −7,5 % a ≈ 0 %; universitaria, de +8,8 % a ≈ 0 %). Es el cambio de muestra, ya catalogado en la §3.2 del handoff. Archivar `fig04` y su `assert`.

---

## Archivos nuevos

| Script | Salida |
|---|---|
| `audit/a04_repesado.py` (peso `FEX_RAKE_AMP`) | `a04_participaciones.csv`, `a04_vara_mediana_repesado.csv`, `a04_categorias_faltantes.csv` |
| `audit/a08_shapley.py` | `a08_shapley.csv` |
| `audit/a09_escalera_educativa.py` | `a09_escalera_educativa.csv` |
| `audit/a10_celdas_con_educacion.py` | `a10_celdas_edu_twfe.csv`, `a10_celdas_edu_exposicion.csv` |
| `audit/a11_bite_distribucion.py` | `a11_bite_distribucion.png`, `a11_bite_resumen.csv`, `a11_magnitudes_p75_p25.csv` |
