---
title: "Consulta técnica: cambio de composición en la muestra urbana de la GEIH desde enero de 2026"
subtitle: "Evidencia con los microdatos públicos (ANDA), 2022-01 a 2026-09"
lang: es
---

**Para:** DANE, Dirección de Metodología y Producción Estadística (DIMPE), equipo de la Gran Encuesta Integrada de Hogares.

**Asunto:** consulta sobre una discontinuidad en la composición de la muestra de las 23 ciudades y áreas metropolitanas a partir de enero de 2026.

**Fuente:** microdatos mensuales de la GEIH publicados en ANDA (archivos ZIP, CSV), 2022-01 a 2026-09; factor de expansión `FEX_C18`. Las tablas, el código y el anexo técnico van adjuntos.

<!-- Cada cifra lleva su id de resultados/discontinuidad_2026/cifras_dane.csv en un comentario. -->

## 1. Lo que observamos

En las personas de **35 a 60 años**, que en su gran mayoría ya terminaron su formación, el porcentaje con **hasta bachillerato** (`P3042 ∈ 1–6`) cambia de nivel en **enero de 2026** y se mantiene en el nuevo nivel hasta septiembre.

- **Total nacional, ponderado:** pasa de 70,69 % en diciembre de 2025 <!-- D03 --> a 67,88 % en enero de 2026 <!-- D04 -->, es decir, −2,82 pp en un mes <!-- D05 -->. Sin ponderar, el salto es de −3,67 pp <!-- D06 -->.
- **Rango previo:** entre 2022 y 2025 la serie mensual ponderada se movió entre 69,29 % <!-- D79 --> y 73,56 % <!-- D80 -->. En 2026 se mueve entre 66,93 % <!-- D81 --> y 68,93 % <!-- D82 -->. Ninguno de los nueve meses de 2026 cae dentro del rango de 2022–2025 <!-- D11 -->.
- **23 ciudades y áreas metropolitanas** (`CLASE == 1` y `AREA` ∈ las 23 áreas): pasa de 60,57 % <!-- D07 --> a 57,52 % <!-- D08 --> (−3,05 pp ponderado <!-- D09 -->; −4,92 pp sin ponderar <!-- D10 -->). Ocho de los nueve meses de 2026 quedan por debajo del mínimo de 2022–2025 <!-- D12 -->.

**Escalón con tendencia.** Estimamos un modelo con tendencia lineal y un escalón en 2026-01. Como el tamaño del escalón depende de la ventana, reportamos dos:

| Dominio (ponderado) | Ventana 2022-01 a 2026-09 | Ventana 2024-01 a 2026-09 |
|---|---|---|
| 23 ciudades | −2,85 pp, p < 0,001 <!-- D14 --> | −3,91 pp, p < 0,001 <!-- D13 --> |
| 23 ciudades, sin ponderar | −3,39 pp <!-- D16 --> | −4,58 pp <!-- D15 --> |
| Resto urbano | −0,54 pp, no significativo <!-- D23 --> | −0,27 pp, p = 0,815 <!-- D21 --> <!-- D22 --> |
| Rural (`CLASE == 2`) | **−1,28 pp, p = 0,001** <!-- D19 --> <!-- D20 --> | −1,13 pp, p = 0,052 <!-- D17 --> <!-- D18 --> |

El cambio se concentra en las 23 ciudades. El rural también muestra un escalón, menor y significativo con la serie larga, así que no lo tratamos como nulo.

**El mes del quiebre no lo fijamos nosotros.** Una búsqueda sup-Wald recorre todos los meses posibles de quiebre, dejando al menos seis meses a cada lado. Probamos tres series (nacional, 23 ciudades y cabeceras), ponderadas y sin ponderar, en las dos ventanas: 12 combinaciones. En las 12, el mes con el mayor estadístico es **enero de 2026** <!-- D24 -->. Por ejemplo, en las 23 ciudades (ponderado, 2022–26) el estadístico es F = 27,6 <!-- D25 -->, frente a un valor crítico simulado al 1 % de 14,7 <!-- D26 -->.

## 2. Lo que hace improbable un cambio real de la población

1. **Las mismas cohortes de nacimiento ganan títulos de un año a otro.** Seguimos a las personas nacidas entre 1966 y 1986, que tienen entre 35 y 60 años en todo el periodo, comparando enero–septiembre de cada año.
   - En las 23 ciudades, su porcentaje con título universitario o de posgrado (`P3043 ∈ 7–10`) pasa de 22,95 % en 2025 <!-- D36 --> a 25,28 % en 2026 <!-- D37 -->.
   - Descontada la tendencia propia de esas cohortes, que era ligeramente negativa (−0,38 pp por año <!-- D38 -->), el salto de 2026 es de **+2,36 pp (p < 0,001)** <!-- D34 --> <!-- D35 -->.
   - En el resto urbano, el salto de las mismas cohortes es nulo (+0,00 pp <!-- D39 -->). En el rural es de +0,80 pp <!-- D40 -->.

   Un grupo fijo de adultos no obtiene en un mes más de dos puntos de títulos universitarios.
2. **No es estacionalidad, al menos en la serie ponderada.** Los saltos ponderados de diciembre a enero en los años anteriores fueron:
   - en el total nacional: +0,44 pp (2022→23 <!-- D27 -->), +0,55 pp (2023→24 <!-- D28 -->) y −0,20 pp (2024→25 <!-- D29 -->);
   - en las 23 ciudades: +0,94, +1,17 y +0,44 pp <!-- D30 --> <!-- D31 --> <!-- D32 -->.

   En la serie sin ponderar sí hubo un enero negativo antes, aunque menor: de diciembre de 2023 a enero de 2024, −1,57 pp en el total nacional <!-- D33 -->.
3. **El cambio aparece en casi todas las ciudades a la vez.** 19 de las 23 ciudades bajan entre enero–septiembre de 2025 y de 2026 <!-- D42 -->, y 12 muestran un escalón negativo significativo al 5 % <!-- D83 -->.

## 3. Lo que hace improbable un cambio en el registro de la educación

1. **Variables de otros módulos se mueven en el mismo mes y en la misma dirección.** Escalón en 2026-01, 23 ciudades, ventana 2024–26, ponderado:

   | Indicador | Variable | Escalón |
   |---|---|---|
   | Estrato 4–6 | `P4030S1A1` | +3,30 pp <!-- D43 --> |
   | Apartamento | `P4005 = 2` | +2,53 pp <!-- D46 --> |
   | Vivienda propia | `P5090 ∈ {1, 2}` | +2,26 pp <!-- D49 --> |
   | Crédito de vivienda | `P5222S4` | +2,20 pp <!-- D50 --> |
   | Tarjeta de crédito | `P5222S6` | +2,07 pp <!-- D51 --> |
   | Régimen contributivo o especial de salud | `P6100 ∈ {1, 2}` | +1,35 pp <!-- D52 --> |
   | Ocupados en los grandes grupos CIUO-08 1–3 | `OFICIO_C8` | +3,33 pp <!-- D54 --> |

   - Con la ventana 2022–26, el escalón es de +2,43 pp en estrato 4–6 <!-- D45 --> y de +3,19 pp en CIUO 1–3 <!-- D56 -->.
   - En apartamento, el escalón ponderado no es significativo al 5 % con la ventana larga (p = 0,078 <!-- D48 -->).
2. **El nivel declarado y el título se mueven juntos, y el resto de la educación no cambia.** En las 23 ciudades (ponderado):
   - el nivel universitario o más (`P3042 ∈ 10–13`) sube +3,66 pp <!-- D57 -->;
   - el título universitario o de posgrado (`P3043 ∈ 7–10`) sube +3,52 pp <!-- D58 -->: pasa de 23,77 % a 26,82 % entre enero–septiembre de 2025 y de 2026 <!-- D59 --> <!-- D60 -->;
   - entre quienes declaran nivel universitario (`P3042 = 10`), el porcentaje sin título se mantiene (11,98 % → 11,86 % <!-- D61 --> <!-- D62 -->), igual que los semestres aprobados (`P3042S1`: 9,455 → 9,460 <!-- D63 --> <!-- D64 -->).

   Con la clasificación CINE 11, aplicada con la sintaxis del DANE, en los adultos de 35–60 crecen el posgrado (+1,01 pp <!-- D65 -->) y la educación universitaria (+0,74 pp <!-- D66 -->).
3. **No cambió quién responde.** El autorreporte (`P6016 = ORDEN`) en las 23 ciudades fue de 98,33 % en 2025 <!-- D70 --> y de 98,36 % en 2026 <!-- D71 -->. Una descomposición de Kitagawa atribuye a la mezcla de informantes:
   - +0,028 pp del cambio nacional <!-- D72 -->, es decir, −1,17 % del cambio y con el signo contrario <!-- D73 -->;
   - −0,004 pp en las 23 ciudades <!-- D74 -->.
4. **Las preguntas y los códigos de educación y vivienda no cambiaron en 2026.** En 2026 el formulario sí cambió en otros puntos: 8 preguntas en periodo de prueba en Ocupados (8A, 12A y 30A–30F), excluidas de las bases anonimizadas, y 2 preguntas eliminadas en Micronegocios. En los microdatos de 2026-01 y en la documentación oficial del DANE (control de cambios del formulario 2022–2026, diccionarios de datos 2025 y 2026, formularios 2024 y 2026 y manuales de recolección v55 de 2025 y v56 de 2026):
   - `P3042`, `P3042S1`, `P3043`, `P6016`, `P6100` y las variables de vivienda y hogar (`P4030S1A1`, `P4005`, `P5090`, `P5222S*`) siguen en los mismos módulos, sin cambios sustantivos de enunciado, códigos ni instrucciones entre 2025 y 2026;
   - los códigos observados de `P3042` y `P3043` son los mismos de 2022–2025;
   - las 7 variables que aparecen en 2026-01 en Ocupados y en Otros ingresos e impuestos <!-- D78 --> corresponden a campos que ya estaban en el formulario desde 2023–2024 (respuestas abiertas de `P1879` y `P3363`, tenencia de RUT y personería jurídica en preguntas 46B y 47E, y la opción "No sabe, no informa" en ayudas en dinero), y la columna que desaparece en No ocupados (`P7440`) no tenía registros en diciembre de 2025 mientras `P7440S1` y `P7440S2` continúan publicándose. En la documentación disponible no figura información sobre la codificación en oficina a CIUO-08 ni sobre eventuales rotaciones de segmentos o actualizaciones de la muestra maestra en 2026.

## 4. Lo que descartamos de nuestro lado

1. **La lectura y el empalme de los archivos.** Leemos directamente los ZIP publicados para los 57 meses y comprobamos:
   - 0 llaves duplicadas en los cinco módulos usados <!-- D01 -->;
   - el empalme 1:1 entre módulos, sin registros sin par;
   - que `OCI + DSI + FFT = PET`;
   - que `DIRECTORIO` tiene 7 dígitos en todos los años.
2. **Las definiciones.** Con la sintaxis CINE 11 del anexo `anex-GEIHFLE-2025`, nuestros ocupados por nivel educativo de 2024 y 2025 cuadran con lo publicado por el DANE, con una diferencia máxima de 0,0004 miles de personas <!-- D02 -->.
3. **Una recalibración de los factores de expansión.** La suma de `FEX_C18` no salta en enero de 2026 en ninguna de las 24 celdas de edad × sexo × dominio <!-- D76 -->. El 96 % del cambio en las 23 ciudades ocurre **dentro** de las celdas de edad × sexo × área <!-- D77 -->, no entre ellas.
   - El escalón es **mayor sin ponderar** en educación (−4,58 frente a −3,91 pp <!-- D15 --> <!-- D13 -->), estrato 4–6 (+4,19 frente a +3,30 <!-- D44 -->), apartamento (+4,24 frente a +2,53 <!-- D47 -->), régimen de salud (+2,59 frente a +1,35 <!-- D53 -->) y CIUO 1–3 (+4,22 frente a +3,33 <!-- D55 -->).
   - En tarjeta de crédito, crédito de vivienda y vivienda propia ocurre lo contrario: el escalón ponderado es mayor.

## 5. Consulta

Con los microdatos públicos no podemos establecer la causa. La evidencia anterior es consistente con un cambio en los hogares encuestados en las 23 áreas desde enero de 2026, y difícil de conciliar con un cambio real de la población, con la estacionalidad o con un cambio en el registro de la educación. Por eso consultamos:

> **¿Hubo en enero de 2026 una rotación extraordinaria de la muestra, una actualización de la muestra maestra o una recalibración en las 23 ciudades y áreas metropolitanas de la GEIH?** De ser así, ¿hay documentación técnica sobre el cambio y una recomendación del DANE para empalmar las series 2025–2026?

Agradecemos cualquier orientación. Si es útil, compartimos el código completo y las tablas intermedias (anexo técnico adjunto).
