[Ciudad], [día] de [mes] de 2026

Señores
**DEPARTAMENTO ADMINISTRATIVO NACIONAL DE ESTADÍSTICA – DANE**
Dirección de Metodología y Producción Estadística (DIMPE)
Equipo temático de la Gran Encuesta Integrada de Hogares (GEIH)
Bogotá D.C.

**Referencia:** Derecho de petición de información, documentos y consulta sobre un posible cambio en la muestra de la GEIH en las 23 ciudades y áreas metropolitanas desde enero de 2026.

[NOMBRE COMPLETO], identificado(a) con cédula de ciudadanía n.º [NÚMERO] de [CIUDAD], en ejercicio del derecho fundamental de petición y del derecho de acceso a la información pública, respetuosamente presento la siguiente petición.

---

## I. En pocas palabras

La GEIH es la encuesta con la que el DANE mide el empleo, el desempleo y las condiciones de vida de los hogares. Al analizar sus microdatos públicos encontré que, **desde enero de 2026, los adultos encuestados en las grandes ciudades aparecen de un mes a otro con más educación, mejores viviendas y mejores empleos** que los encuestados hasta diciembre de 2025.

Un cambio así no ocurre en la realidad en un solo mes. La encuesta renueva una parte de los hogares cada año por diseño, pero las renovaciones anteriores no produjeron saltos parecidos. Por eso pregunto si la renovación de 2026 fue distinta y pido la documentación que lo explique. Esto importa porque, si la muestra cambió, comparar cifras de 2025 con cifras de 2026 podría llevar a conclusiones equivocadas sobre cómo le va al país.

## II. Hechos

**Primero.** Analicé los microdatos mensuales de la GEIH publicados por el DANE en el Archivo Nacional de Datos (ANDA) entre enero de 2022 y septiembre de 2026 (57 meses), con el factor de expansión `FEX_C18`. Las cifras de esta petición salen de esos archivos públicos y pueden reproducirse con el código que adjunto.

**Segundo.** Entre las personas de 35 a 60 años, que en su gran mayoría ya terminaron de estudiar, el porcentaje que llegó como máximo a bachillerato (pregunta P3042, opciones 1 a 6) cayó de golpe en enero de 2026 y se mantuvo en el nuevo nivel hasta septiembre:

| | Diciembre 2025 | Enero 2026 | Cambio |
|---|---|---|---|
| Total nacional | 70,69 % | 67,88 % | −2,82 puntos porcentuales |
| 23 ciudades y áreas metropolitanas | 60,57 % | 57,52 % | −3,05 puntos porcentuales |

**Dicho en personas:** con los factores de expansión de la propia encuesta, en las 23 ciudades hay unos 8,8 millones de adultos de 35 a 60 años. La caída de 3,05 puntos equivale a **unas 270.000 personas** que, de un mes a otro, la encuesta deja de contar con educación hasta bachillerato. En el total nacional, con unos 17,2 millones de adultos de esa edad, los 2,82 puntos equivalen a unas 480.000 personas. No se trata de personas que hayan cambiado de verdad su nivel educativo. Es el tamaño del cambio en lo que la encuesta estima.

En el total nacional, ninguno de los nueve meses de 2026 cae dentro del rango observado entre 2022 y 2025 (69,29 % a 73,56 %). En las 23 ciudades, ocho de los nueve meses quedan por debajo del mínimo de ese periodo.

**Tercero.** Un modelo estadístico que tiene en cuenta la tendencia previa confirma el salto en las 23 ciudades: −2,85 puntos con la serie 2022–2026 y −3,91 puntos con la serie 2024–2026, ambos con p < 0,001. Eso equivale a entre 250.000 y 345.000 personas, según el periodo. Esto significa que, si la serie no hubiera tenido ningún quiebre, sería muy improbable observar un salto de ese tamaño. En el resto de cabeceras el salto no es significativo (−0,54 y −0,27 puntos). En la zona rural hay un salto menor (−1,28 puntos, p = 0,001, con la serie larga). Una prueba que busca el mes de quiebre sin fijarlo de antemano (sup-Wald) señala enero de 2026 en las 12 combinaciones analizadas.

**Cuarto.** Descarté, hasta donde permiten los datos públicos, las explicaciones alternativas:

1. **Error en el procesamiento.** No hay registros duplicados ni sin pareja entre módulos. Con la clasificación CINE 11 y la sintaxis publicada por el DANE, las cifras de ocupados por nivel educativo de 2024 y 2025 coinciden con las oficiales (diferencia máxima de 0,0004 miles de personas).
2. **Cambio real de la población.** Las mismas cohortes, personas nacidas entre 1966 y 1986, muestran en las 23 ciudades un aumento de +2,36 puntos en títulos universitarios o de posgrado en 2026 (p < 0,001), cuando su tendencia previa era de −0,38 puntos por año. En el resto de cabeceras, las mismas cohortes no cambian (+0,00). Los eneros anteriores no tuvieron caídas comparables en la serie ponderada.
3. **Cambio en la forma de preguntar o registrar.** Según el control de cambios del formulario 2022–2026, los diccionarios de datos 2025 y 2026, los formularios y los manuales de recolección v55 (2025) y v56 (2026), las preguntas de educación (P3042, P3042S1, P3043), informante (P6016), salud (P6100) y vivienda (P4030S1A1, P4005, P5090, P5222) no cambiaron de texto, opciones ni instrucciones. El porcentaje de autorreporte se mantuvo (98,33 % a 98,36 %).
4. **Solo un ajuste de los factores de expansión.** La suma de `FEX_C18` por edad, sexo y dominio no salta en enero de 2026 en ninguna de las 24 celdas, el 96 % del cambio ocurre dentro de esas celdas y en educación el salto es mayor en los datos sin ponderar (−4,58 frente a −3,91 puntos).

**Quinto.** En la misma fecha y en las mismas 23 ciudades también suben, en preguntas de otros módulos, el estrato 4 a 6 (+3,30 puntos), la vivienda en apartamento (+2,53), la vivienda propia (+2,26), el crédito de vivienda (+2,20), la tarjeta de crédito (+2,07), el régimen de salud contributivo o especial (+1,35) y los ocupados en ocupaciones directivas, profesionales y técnicas (CIUO-08, grupos 1 a 3: +3,33). Este patrón es el esperable si cambian los hogares encuestados, y difícil de explicar de otra forma.

**Sexto.** El catálogo de la "Gran Encuesta Integrada de Hogares – GEIH – 2026" en ANDA (creado el 19 de noviembre de 2026), en la sección "Materiales relacionados" y en el apartado "Documentación técnica", publica como ficha metodológica el documento DSO-GEIH-FME-001, **versión 11 del 14 de junio de 2023**. Es decir, la documentación que acompaña los microdatos de 2026 es anterior a 2026 y no podría describir un cambio ocurrido ese año. Esa ficha establece lo siguiente:

- **Diseño:** muestreo probabilístico en dos etapas. Primero se seleccionan municipios, sin reemplazo y con probabilidad proporcional al tamaño. Después, segmentos de unas 10 viviendas contiguas, por selección sistemática, sobre el marco del Censo Nacional de Población y Vivienda (CNPV) 2018.
- **Renovación anual.** En la sección "Mantenimiento de la muestra", la ficha dice que la muestra se mantiene mediante una rotación que consiste en encuestar cada año una medida de tamaño vecina que no haya sido encuestada en al menos los dos años anteriores, y que con la información del recuento se va actualizando el marco de las medidas de tamaño.
- **Tamaño:** unos 25.470 hogares al mes (18.500 en las 32 ciudades capitales y 6.970 en el resto) y unos 315.000 al año. Los manuales de recolección v55 (2025) y v56 (2026) hablan de unos 373.000 hogares anuales.

En palabras sencillas: **cada año entran hogares nuevos a la encuesta por diseño**. Sin embargo, las renovaciones de 2023, 2024 y 2025 no produjeron saltos parecidos. En las 23 ciudades, los cambios de diciembre a enero en esos años fueron de +0,94, +1,17 y +0,44 puntos, en la dirección contraria a la de 2026. Por eso la pregunta no es si hubo renovación, sino si la de 2026 fue distinta.

No encontré documentación pública sobre la rotación de 2026, sobre el mes en que entran los segmentos nuevos ni sobre cambios en la codificación de ocupaciones. Tampoco encontré publicado el documento metodológico `DSO-GEIH-MET-001`, al que remite el control de cambios del formulario.

**Séptimo.** Reconozco los límites de mi análisis: con los microdatos públicos no puedo establecer la causa, y un análisis de ingresos por nivel educativo resultó no concluyente por el aumento del salario mínimo en la misma fecha. Por eso acudo al DANE, que es la única entidad que conoce el diseño y la operación de la encuesta.

## III. Peticiones

Solicito que cada punto se responda por separado, de forma clara y de fondo. Si alguna información no existe, pido que se diga expresamente. Si se considera reservada, pido que se indique la norma que lo sustenta y se entregue la parte que no lo sea.

### A. Información y documentos

1. **¿La muestra de la GEIH en las 23 ciudades y áreas metropolitanas cambió a partir de enero de 2026 de una forma distinta a la rotación anual descrita en la ficha metodológica?** Pido indicar cuál o cuáles de las siguientes situaciones ocurrieron, o si no ocurrió ninguna:
   - a) una rotación de segmentos mayor, adelantada o con un criterio distinto al de años anteriores;
   - b) una actualización de la muestra maestra, del marco de municipios o de medidas de tamaño (incluidas las actualizaciones por recuento) o de la cartografía;
   - c) un cambio en el número, la distribución o la selección de segmentos por ciudad o por estrato;
   - d) una recalibración o un cambio en el método de cálculo de los factores de expansión (`FEX_C18`) o en las proyecciones de población que los sustentan;
   - e) un cambio en la operación de campo: operador o contratista, modalidad de entrevista (presencial o telefónica), reglas de reemplazo de viviendas, manejo de la no respuesta o supervisión;
   - f) un cambio en la codificación en oficina de la ocupación (CIUO-08, variable `OFICIO_C8`);
   - g) otra circunstancia que el DANE considere relevante.
2. Si ocurrió alguna de esas situaciones, **copia de la documentación técnica que la describa**: fecha, ciudades afectadas y proporción de la muestra involucrada.
3. **Sobre la rotación anual** descrita en la ficha metodológica (DSO-GEIH-FME-001 v11, "Mantenimiento de la muestra"):
   - a) ¿en qué mes o meses del año entran los segmentos nuevos?
   - b) ¿qué proporción de los segmentos de cada una de las 23 ciudades y áreas metropolitanas se renovó en 2023, 2024, 2025 y 2026?
   - c) ¿cuándo se actualizó por última vez el marco de medidas de tamaño con los recuentos, y en qué ciudades?
4. **Tamaño de la muestra:** número de hogares y de segmentos programados y efectivamente encuestados por ciudad o área metropolitana, mensual o trimestral, para 2024, 2025 y 2026. Pido también aclarar la diferencia entre los cerca de 315.000 hogares anuales de la ficha de 2023 y los cerca de 373.000 de los manuales de 2025 y 2026.
5. **Tasas de respuesta y de cobertura** de la GEIH por ciudad o área metropolitana, mensuales o trimestrales, para 2025 y 2026, o indicar dónde están publicadas.
6. **Copia del documento metodológico `DSO-GEIH-MET-001`** en su versión vigente, al que remite el control de cambios del formulario, y del documento de diseño muestral de la GEIH, o el enlace donde estén publicados. Pido también indicar si existe una versión de la ficha metodológica DSO-GEIH-FME-001 posterior a la versión 11 de 2023, que es la publicada en el catálogo 2026 de ANDA.
7. **Indicador de antigüedad del segmento.** La forma más directa de saber si la renovación explica el salto es comparar, dentro de 2026, los hogares de segmentos que entraron ese año con los de segmentos que ya venían de antes. Los microdatos públicos no identifican el segmento ni su año de entrada. Por eso pido una de estas tres cosas:
   - a) que el DANE haga esa comparación y entregue el resultado agregado: porcentaje de adultos de 35 a 60 años con hasta bachillerato, por año de entrada del segmento, en las 23 ciudades, 2025 y 2026;
   - b) que se informe cómo acceder a esa variable mediante los procesamientos especializados o las salas de procesamiento que menciona la ficha metodológica;
   - c) en su defecto, que se indique por qué no es posible.

### B. Consulta

8. **¿Considera el DANE comparables las cifras de 2025 y 2026** en las 23 ciudades para indicadores de composición de la población, como nivel educativo, estrato, tenencia de vivienda, régimen de salud y ocupación? Si no lo son o lo son con salvedades, ¿existe o se prevé una **recomendación, nota técnica o metodología de empalme**?
9. **¿Afecta la situación descrita a los indicadores oficiales** publicados por el DANE con la GEIH, como la tasa de desempleo, la informalidad o los ocupados por nivel educativo, en las 23 ciudades?
10. Si el DANE no encuentra un cambio en la muestra, **¿qué explicación tiene para el patrón descrito** en los hechos segundo a quinto? Estoy dispuesto a compartir el código y las tablas para que el equipo técnico los revise.

Aclaro que **no solicito microdatos con información que identifique a personas u hogares** ni datos protegidos por la reserva estadística (artículo 5 de la Ley 79 de 1993). Solicito información agregada, metodológica y operativa sobre la encuesta.

## IV. Fundamentos de derecho

- **Artículo 23 de la Constitución Política:** toda persona tiene derecho a presentar peticiones respetuosas a las autoridades y a obtener pronta resolución.
- **Artículo 74 de la Constitución Política:** toda persona tiene derecho a acceder a los documentos públicos, salvo los casos que establezca la ley.
- **Ley 1755 de 2015**, que regula el derecho fundamental de petición:
  - artículo 13: objeto y modalidades del derecho de petición, incluidas las solicitudes de información, documentos y consultas;
  - artículo 14: las peticiones de documentos y de información deben resolverse dentro de los **diez (10) días** siguientes a su recepción, y las consultas dentro de los **treinta (30) días**. Si no es posible responder a tiempo, la autoridad debe informarlo antes del vencimiento, explicar los motivos y señalar un nuevo plazo, que no puede exceder del doble del inicial;
  - artículo 21: si la dependencia que recibe la petición no es la competente, debe remitirla a la competente dentro de los cinco (5) días siguientes e informarlo al peticionario;
  - artículos 24 y 25: solo tiene carácter reservado la información que la Constitución o la ley señalen expresamente, y el rechazo de una petición por reserva debe ser motivado e indicar las normas que la sustentan.
- **Ley 1712 de 2014**, de transparencia y del derecho de acceso a la información pública:
  - artículos 2 y 3: principios de máxima publicidad, transparencia y calidad de la información;
  - artículo 4: derecho de acceso a la información pública;
  - artículo 28: la carga de la prueba de la reserva corresponde al sujeto obligado.
- **Ley 2335 de 2023**, sobre las estadísticas oficiales del país, y principios de calidad, transparencia y coherencia del Sistema Estadístico Nacional que rigen la producción de estadísticas oficiales por parte del DANE.
- **Ley 79 de 1993, artículo 5:** reserva estadística, que esta petición respeta en su totalidad.

## V. Anexos

1. Nota técnica: "Consulta técnica: cambio de composición en la muestra urbana de la GEIH desde enero de 2026".
2. Anexo técnico con las pruebas T1 a T16: hipótesis, resultados, tablas y código.
3. Paquete de código y tablas intermedias para reproducir las cifras.

## VI. Notificaciones

Recibiré respuesta en el correo electrónico [CORREO], que autorizo para notificaciones, o en la dirección [DIRECCIÓN], [CIUDAD]. Teléfono: [TELÉFONO].

Atentamente,

&nbsp;

______________________________
[NOMBRE COMPLETO]
C.C. [NÚMERO] de [CIUDAD]
