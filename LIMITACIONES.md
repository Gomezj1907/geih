# Limitaciones

Lo que las cifras de [`resultados/cifras.csv`](resultados/cifras.csv) **no** permiten afirmar, y por qué. Los ids remiten a ese archivo; "doc." remite a los documentos de la auditoría ([`docs/AUDITORIA_INTERNA.md`](docs/AUDITORIA_INTERNA.md) y [`archive/auditoria_sesion1/`](archive/auditoria_sesion1/)).

## 1. Los errores estándar no incorporan el diseño muestral

La GEIH pública no trae las unidades primarias de muestreo (UPM, el segmento) ni los estratos de diseño. Los EE a nivel persona agrupan por vivienda (`DIRECTORIO`), así que omiten el efecto de diseño de la muestra por conglomerados.

- **Todos los p-valores a nivel persona son aproximados y probablemente optimistas.** Esto vale para la réplica vigente y valía para el pipeline previo (error E10).
- El método de EE importa en los casos de frontera. El bunching en pp de la PET a $2,50 M (−0,544 pp, BP2.50M) da p = 0,016 con una regresión sobre la PET y p = 0,037 con totales y la PET fija (BPp2.50M).
- Agrupar por dominio con 3 a 5 conglomerados no es confiable. La brecha de RELAB se prueba con N = 14 ramas.
- Las celdas usan 200 o 93 conglomerados, que es un número adecuado. Aun así, cada celda es un agregado de una encuesta con el mismo problema de diseño.

## 2. Sin corrección por pruebas múltiples

Ni el pipeline previo ni la réplica aplican Bonferroni, Holm o FDR (error E11). Con Bonferroni sobre los ≈ 75 contrastes de las celdas con educación (umbral ≈ 0,0007, doc.):
- la primera etapa salarial sobrevive en 9 de 10 especificaciones;
- no sobreviven el bunching en pp de la PET a $2,50 M ni la brecha de RELAB sin sector público (p = 0,036).

Por eso se privilegian pocos resultados preespecificados, los rangos y el signo, y no se destacan p sueltos entre 0,01 y 0,05.

## 3. Supuesto de ignorabilidad del repesado

El repesado (DFL y raking a la estructura de 2025) corrige el cambio de muestra de 2026 solo en lo **observable**: edad, sexo, dominio, educación, estrato, apartamento, vivienda propia y tarjeta de crédito.

- Si el cambio de muestra también movió características no observadas dentro de esas celdas (por ejemplo, ingresos a igual educación y estrato), queda un sesgo residual.
- Hay un indicio de que ese residuo es acotado: pasar del raking de educación + estrato al ampliado movió la vara fija 0,24 pp (de −5,39, I06, a −5,15, I12), y conserva el 83 % del efecto original (−6,20, I03).
- No es una prueba. La respuesta del DANE sobre la causa del cambio de muestra sigue pendiente.
- En el bunching, el repesado sí cambia la significancia de las ventanas anchas: con el raking ampliado, el tope de $2,80 M da −235k con p = 0,033 (BA2.80M, BAp2.80M).

## 4. Pre-tendencias fallidas en las celdas sin educación

En las 200 celdas edad × sexo × dominio, la prueba conjunta de pre-tendencias **falla** para ocupados/PET (p = 0,026, Cpre_occ_pet) y asalariados privados/PET (p = 0,004, Cpre_asal_pet).

- Los β de empleo de esas celdas (C_occ_pet, C_asal_pet; n.s.) no identifican un efecto causal.
- La conclusión sobre empleo se redacta como "**no detectamos** destrucción de empleo", nunca como "no hubo".
- La primera etapa salarial se apoya en las celdas con educación, cuyas pre-tendencias sí pasan (p = 0,48, F03).
- La variante "media de logs" del salario en celdas sin educación es significativa, pero también falla las pre-tendencias (p = 0,0002, Cxp_log_hw).
- Con 3 dominios en la grilla con educación, el p por dominio no es confiable.
- El tratamiento es continuo y puede tener efectos heterogéneos por dosis (Callaway, Goodman-Bacon y Sant'Anna, 2024). β es un promedio ponderado de esos efectos.

## 5. Diferencia no explicada en ocupados/PET

En las celdas sin educación, el β de ocupados/PET es **+4,57** en el pipeline previo y **+4,25** en la réplica (C_occ_pet).

- La diferencia no viene del denominador de Bite (con el del pipeline previo da +4,01) ni de las bandas de edad (doc.).
- No es significativa en ninguna versión (p = 0,128 y 0,166, Cp_occ_pet), así que no cambia la conclusión. Queda sin explicar.

## 6. Fragilidad del bunching en pp de la PET

La versión en pp de la PET del bunching formal a $2,50 M (−0,544 pp, BP2.50M) tiene un p-valor que depende de decisiones razonables:

| Variante | p |
|---|---|
| Formal = cotiza a pensión, EE de la réplica | 0,037 |
| Ídem, EE del pipeline previo | 0,016 |
| Formal = `P6920 ∈ {1, 3}` | 0,057 |
| Formal = informalidad oficial DANE | 0,126 |
| Raking ampliado | 0,009 |

Por eso es **condicional**: no se llama "significativa" sin matiz y se puede omitir. El neto en personas se presenta siempre como el rango [−725k ; −137k] según la ventana y el repesado. En las ventanas anchas el déficit es pequeño y su significancia depende del repesado.

## 7. Kitagawa

La ficha previa para el DANE incluía una descomposición de Kitagawa del cambio en el informante (−1,17 %, D73). La auditoría inicial no la replicó; el paquete DANE sí, con código reproducible (`src/discontinuidad_2026/t13_informante_kitagawa.py`; ids D72–D74 en `resultados/cifras.csv`), y da el mismo valor.
- Su alcance es limitado: solo separa dos grupos (autorreporte y proxy), así que no descarta otros cambios en la forma de responder.
- El argumento no depende de ella: el autorreporte (`P6016`) es estable (nacional 97,76 → 97,52 %; 23 ciudades 98,33 %, D70, → 98,36 %, D71).

## Otras cautelas

- **Horizonte corto:** nueve meses de 2026 (ene.–sep.) y cuatro (mar.–jun.) para el bunching. Los efectos de empleo pueden tardar más en aparecer.
- **Universo de ingresos:** las cifras de ingreso excluyen a los ocupados con `INGLABO = 0` o faltante (cerca del 3,8 % en 2025). Incluyéndolos, la vara cambia −6,15 pp en vez de −6,20 (doc.).
- **Cita externa:** los 200 pb de contribución a la inflación (Z01) vienen de un modelo del Banco de la República, no de la GEIH. Son una contribución estimada, no una proyección.
