**Para:** DANE, equipo de la Gran Encuesta Integrada de Hogares (GEIH), DIMPE
**Asunto:** Consulta: cambio brusco en enero de 2026 en la educación de los adultos encuestados en las 23 ciudades

Buenos días:

Les escribo por algo que encontré trabajando con los microdatos públicos de la GEIH (ANDA, enero de 2022 a septiembre de 2026). Lo cuento en lenguaje sencillo y adjunto una nota técnica, un anexo con todas las pruebas y el código, por si quieren revisar el detalle.

## Qué vi

Tomé a los adultos de **35 a 60 años**. A esa edad casi nadie sigue estudiando, así que el nivel educativo de ese grupo cambia muy despacio, unas décimas por año.

Sin embargo, en **enero de 2026** el porcentaje de esos adultos que llegó **como máximo a bachillerato** cae de golpe:

- En las **23 ciudades y áreas metropolitanas**, pasa de 60,57 % en diciembre de 2025 a 57,52 % en enero de 2026: **3 puntos porcentuales menos en un solo mes**.
- En el total nacional, de 70,69 % a 67,88 % (−2,82 puntos).
- Y no es un mes raro: la serie se queda en el nuevo nivel de enero a septiembre. En el total nacional, ninguno de los nueve meses de 2026 cae dentro del rango que tuvo la serie entre 2022 y 2025.

Para dar una idea en personas: en las 23 ciudades hay unos 8,8 millones de adultos de 35 a 60 años, según los factores de expansión de la propia encuesta. Tres puntos de ese grupo son **unas 270.000 personas**. Es como si, de un mes a otro, 270.000 adultos con bachillerato o menos hubieran pasado a tener estudios superiores: más o menos uno de cada veinte de los que tenían bachillerato o menos. En el total nacional, los 2,82 puntos equivalen a unas 480.000 personas. En una población adulta, eso no pasa en un mes.

Aclaro que no son personas que de verdad cambiaron de nivel educativo. Es lo que la encuesta pasaría a estimar como si así fuera.

## Las cuatro explicaciones posibles

Antes de escribirles quise descartar todo lo que pude. Había cuatro explicaciones candidatas:

1. **Un error mío** al leer o unir los archivos.
2. **Un cambio real** en la población: la gente de verdad se volvió más educada.
3. **Un cambio en cómo se pregunta o se anota** la educación (formulario, encuestadores, quién responde).
4. **Un cambio en los hogares que se encuestan** en las 23 ciudades.

Para cada una me pregunté: *si esta fuera la explicación, ¿qué debería ver en los datos?* Y luego revisé si eso se cumple.

### 1. ¿Es un error mío? No parece.

- Leí los archivos tal como el DANE los publica, los 57 meses, sin pasos intermedios. No hay registros repetidos ni personas que queden sin pareja al unir los módulos, y las cuentas básicas de la encuesta cuadran (ocupados + desocupados + inactivos = población en edad de trabajar).
- Con su misma clasificación educativa (CINE 11, usando la sintaxis publicada por el DANE), mis cifras de ocupados por nivel educativo de 2024 y 2025 coinciden con las suyas. La diferencia máxima es de 0,0004 miles de personas, es decir, menos de una persona.

### 2. ¿Es un cambio real de la población? Muy difícil.

- **Las mismas personas no se gradúan en masa de un mes a otro.** Seguí a la gente nacida entre 1966 y 1986. Por su año de nacimiento, el grupo es el mismo en todos los años. En las 23 ciudades, el porcentaje de ese grupo con título universitario o de posgrado venía bajando un poco (−0,38 puntos por año), y en 2026 sube de pronto **+2,36 puntos**. En el resto de cabeceras, ese mismo grupo no cambia nada (+0,00).
- **No es algo de todos los eneros.** En los eneros anteriores la serie ponderada se movió poco y casi siempre hacia arriba (en las 23 ciudades: +0,94, +1,17 y +0,44 puntos). La de 2026 es la única caída grande. Una salvedad: sin usar los factores de expansión, enero de 2024 también tuvo una caída, aunque más pequeña (−1,57 puntos).
- **El mes del quiebre no lo escogí yo, lo señalaron los datos.** Usé una prueba que revisa todos los meses posibles e indica dónde está el corte más fuerte. En las 12 versiones que probé (distintas zonas, con y sin ponderar y con dos periodos), el mes señalado siempre fue enero de 2026.

### 3. ¿Cambió la forma de preguntar o de anotar la educación? Tampoco parece.

- **Las preguntas de educación no cambiaron.** Revisé el control de cambios del formulario 2022–2026, los diccionarios de datos de 2025 y 2026, los formularios y los manuales de recolección de 2025 y 2026. Las preguntas de educación (P3042, P3043), las de vivienda, la de salud y la de quién responde no cambiaron de texto, de opciones ni de instrucciones. Los cambios de 2026 están en otras partes del formulario.
- **Quien responde es el mismo tipo de persona.** El porcentaje de adultos que contesta por sí mismo se mantuvo (98,33 % en 2025 y 98,36 % en 2026), y ese factor no explica ni una décima del cambio.
- **Lo más revelador: también cambian cosas que no tienen nada que ver con la educación.** En las 23 ciudades, y justo en enero de 2026, sube la proporción de hogares en estrato 4 a 6 (+3,3 puntos), en apartamento (+2,5), con vivienda propia (+2,3), con crédito de vivienda (+2,2), con tarjeta de crédito (+2,1), en régimen contributivo o especial de salud (+1,4) y de ocupados en ocupaciones directivas, profesionales y técnicas (+3,3). Son preguntas de módulos distintos. Si solo se anotara distinto la educación, no tendrían por qué moverse todas a la vez y en la misma dirección.
- Además, el título y el nivel educativo suben juntos, y otros detalles, como los semestres aprobados, siguen igual. Eso es lo esperable si llegan personas con más estudios, no si se anota distinto la misma información.

### 4. ¿Cambiaron los hogares encuestados? Es lo único que encaja con todo.

- El cambio se concentra en las **23 ciudades**: 19 de las 23 bajan y 12 muestran un salto claro. En el resto de cabeceras casi no hay cambio. En lo rural hay uno más pequeño (−1,28 puntos con la serie larga), que no descarto.
- Revisé si podía ser solo un ajuste de los **factores de expansión**. No lo parece: el total que suman esos factores por edad, sexo y zona no salta en enero de 2026, y el salto en educación es incluso **más grande en los datos sin ponderar** (−4,58 frente a −3,91 puntos). Es decir, cambiaron las personas que aparecen en la muestra, no solo el peso que se le da a cada una.

## Lo que no sé

Con los datos públicos no puedo saber la causa. Sí sé, por la ficha metodológica de la GEIH (DSO-GEIH-FME-001, sección "Mantenimiento de la muestra"), que la muestra **se renueva cada año**. Cada año se encuesta un segmento vecino de unas 10 viviendas que no haya sido encuestado en al menos los dos años anteriores, y el marco de segmentos se actualiza con los recuentos de campo. Es decir, que entren hogares nuevos es normal.

Pero esas renovaciones no produjeron saltos parecidos en los años anteriores: en las 23 ciudades, los eneros de 2023 a 2025 se movieron menos de 1,2 puntos y en la dirección contraria. Por eso mi pregunta no es si hubo renovación, sino **si la de 2026 fue distinta**.

La ficha que aparece en el catálogo 2026 de ANDA es la versión 11, de junio de 2023, así que no podría describir un cambio de 2026. Tampoco encontré documentación sobre la rotación de 2026 ni sobre la codificación de ocupaciones, y no tengo el documento metodológico DSO-GEIH-MET-001. También dejé por fuera un análisis de ingresos que no fue concluyente, porque el aumento del salario mínimo en esa misma fecha lo enreda.

## La pregunta

**¿La renovación de la muestra que entró en enero de 2026 en las 23 ciudades y áreas metropolitanas fue distinta de las de años anteriores?** Por ejemplo, una proporción mayor de segmentos nuevos, segmentos tomados de un marco actualizado con recuentos recientes, un cambio en la distribución de la muestra por ciudad o un ajuste de los factores de expansión.

Si es así, ¿existe documentación técnica y una recomendación del DANE para comparar 2025 con 2026? Si no lo fue, una prueba directa sería comparar en 2026 los segmentos que entraron ese año con los que ya venían de antes. Con los microdatos públicos no puedo hacerla, porque no identifican el segmento, pero el DANE sí podría.

Lo pregunto porque, si es así, quien compare indicadores de 2025 y 2026 en las ciudades, como educación, estrato, informalidad o tipo de ocupación, podría confundir un cambio de muestra con un cambio real del país.

Quedo atento a cualquier orientación y con gusto comparto el código y las tablas intermedias.

Cordialmente,

[Nombre]
[Cargo / afiliación]
[Correo] · [Teléfono]

**Adjuntos:** Nota técnica (NOTA_DANE_2026), anexo técnico con las pruebas T1–T16 y paquete de código y tablas.
