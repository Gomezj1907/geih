# Informe de trazabilidad — Brief v2 (`brief_v2/`)

Fecha: 2026-11-29  
Rama: `reorg` (punto de control `pre-antigravity` intacto; `main` sin modificar; sin `push`).  
Entregables: [`brief_v2/brief_v2.html`](brief_v2/brief_v2.html) y [`brief_v2/brief_v2.pdf`](brief_v2/brief_v2.pdf), generados reproducibles desde [`src/brief/brief_v2_plantilla.html`](src/brief/brief_v2_plantilla.html) mediante [`src/brief/graficos_brief.py`](src/brief/graficos_brief.py) y [`src/brief/generar_brief_v2.py`](src/brief/generar_brief_v2.py).

---

## 1. Trazabilidad: cada afirmación del Brief v2 → id en `resultados/cifras.csv` o fuente

Todas las cifras del Brief v2 llevan su identificador en un comentario HTML (`<!-- ID -->`) dentro de `brief_v2/brief_v2.html` y son verificadas automáticamente por [`scripts/verificar_docs.py`](scripts/verificar_docs.py) contra [`resultados/cifras.csv`](resultados/cifras.csv). Ninguna cifra existente ni ningún veredicto previo fue alterado.

| Sección | Afirmación en el Brief v2 | ID(s) en `cifras.csv` | Fuente / tabla de respaldo |
|---|---|---|---|
| Encabezado | SMMLV 2026 subió 23 % nominal ($1.423.500 → $1.750.905) | — (dato normativo) | Decreto 1469/2025, Decreto 159/2026 (`config.SMMLV`) |
| Encabezado / §2 | Aumento real del SMMLV: 17,0 % ex ante (IPC dic. 2025 = 5,10 %) y 15,7 % a oct. 2026 (IPC anual = 6,30 %) | `M01`, `M02`, `M04`, `M05` | `resultados/brief/tablas/minimo_real.csv` |
| Encabezado | Cuadre de réplica con DANE: máx. \|dif\| ocupados mensuales 0,0005 miles; TD jul.–sep. 2026 = 8,50 %; informalidad oficial jul.–sep. 2026 = 54,51 % | `V01`, `V02`, `V03` | `resultados/brief/tablas/validacion_mensual.csv`, `validacion_informalidad.csv` |
| KPI / §1 / §2 | Proporción bajo el SMMLV vigente ("cifra escandalosa"): 47,9 % → 51,6 % (+3,7 pp original; +4,8 pp repesado raking) | `Q10`, `Q11`, `I09`, `I10` | `resultados/brief/tablas/vara_fija_mediana_repesado.csv`, `redondeo_casilla.csv` |
| KPI / §2 / §6 | Vara fija ($1.423.500 en pesos dic. 2025, ocupados `INGLABO > 0`, ene.–sep.): 44,9 % → 38,7 % (−6,20 pp; −1,16 M personas) | `I01`, `I02`, `I03`, `I04` | `resultados/brief/tablas/vara_fija_mediana.csv` |
| KPI / §2 / §6 | Vara fija repesada (cifra principal): −5,39 pp raking edu.+estrato; −5,42 pp DFL-edu; −5,15 pp raking ampliado (conserva 83 % del cambio original) | `I06`, `I05`, `I12` | `resultados/brief/tablas/vara_fija_mediana_repesado.csv` |
| KPI / §2 | Mediana del ingreso laboral real mensual (subió el ingreso real típico de quienes conservaron su puesto): +$213 mil repesada (+$220 mil original) | `I08`, `I07` | `resultados/brief/tablas/vara_fija_mediana_repesado.csv` |
| §2 | Descomposición de Shapley del % bajo el SMMLV vigente (convención A, mes a mes): línea +15,1 pp, ingresos −11,4 pp, neto +3,7 pp; repesado raking +15,2 / −10,5 pp | `S01`, `S02`, `S03`, `S04`, `S05` | `resultados/brief/tablas/shapley.csv` |
| §2 | Redondeo en la casilla (ene.–sep. 2026, `INGLABO > 0`): exactamente $1.750.000 = 1,37 M (5,85 %); exactamente $1.750.905 = 1,02 M; en 2025: $1.423.500 = 2,12 M y $1.423.000 = 335,5 mil | `Q01`, `Q02`, `Q03`, `Q12`, `Q13` | `resultados/brief/tablas/redondeo_casilla.csv` |
| §2 / §5 | Respuestas de exactamente $2.000.000 (SMMLV + auxilio de transporte $249.095): 2,16 M (9,24 % en 2026 vs. 4,14 % en 2025) | `Q05`, `Q06`, `Q07` | `resultados/brief/tablas/redondeo_casilla.csv` |
| §2 | Respuestas de exactamente $1.610.833 (neto teórico 92 %): prácticamente inexistente (0,08 mil; `n = 1` observación en 9 meses) | `Q04` | `resultados/brief/tablas/redondeo_casilla.csv` |
| §2 | Efecto del redondeo al millar inferior (`< $1.750.000` vs. `< $1.423.000`): el cambio pasa a −0,93 pp original y +0,04 pp repesado raking | `Q08`, `Q09` | `resultados/brief/tablas/redondeo_casilla.csv` |
| KPI / §3 / §8 | Bunching formal (`P6920 = 1`, mar.–jun. 2026 vs. 2025), siempre como rango `[−725k ; −137k]` según tope ($2,15 M a $2,80 M) y repesado | `BA2.15M`, `B2.15M`, `BR2.15M`, `B2.30M`, `B2.50M`, `BR2.50M`, `BA2.50M`, `B2.80M`, `BR2.80M`, `BA2.80M`, `BAp2.80M`, `BPp2.15M`, `BPp2.30M` | `resultados/brief/tablas/bunching.csv` |
| §3 / §8 | Bunching formal a $2,50 M en pp de la PET (−0,54 pp; p = 0,037 en réplica; rango 0,009–0,126 según definición y EE; condicional, no presentada como significativa sin matiz) | `BP2.50M`, `BPp2.50M` (condicionales) | `resultados/brief/tablas/bunching.csv`; `LIMITACIONES.md` §6 |
| §3 / §8 | Placebo de bunching formal en [$3,0 M ; $4,5 M): +0,34 pp de la PET | `BPL` | `resultados/brief/tablas/bunching.csv` |
| §3 / §8 | RELAB/PILA jul.–ago. 2026 YoY por exposición: alta −1,74 % vs. baja −2,72 % (p = 0,38, N = 14); "el frenazo no se concentra en las ramas expuestas" | `R01`, `R02` | `resultados/brief/tablas/relab_grupos.csv`, `relab_secciones.csv` |
| §3 / §8 | Empleo en celdas (TWFE 2024T1–2026T3): 93 celdas con educación ocupados/PET β = +3,42 (p = 0,099, n.s.); 200 celdas sin educación ocupados/PET +4,25 (p = 0,166) y asalariados/PET +3,18 (p = 0,226), con pre-tendencias fallidas (p = 0,026 y 0,004) → "no detectamos" | `F05`, `C_occ_pet`, `Cp_occ_pet`, `C_asal_pet`, `Cp_asal_pet`, `Cpre_occ_pet`, `Cpre_asal_pet` | `resultados/brief/tablas/celdas_con_edu_twfe.csv`, `celdas_sin_edu_twfe.csv` |
| KPI / §4 / §8 | Primera etapa salarial (93 celdas con educación): contraste p75 vs. p25 de `Bite` (13,3 % vs. 36,5 %) = +5,4 % ocupados (β = 0,227) y +8,4 % asalariados privados (β = 0,348), p < 0,001, pre-tendencias OK (p = 0,48), resiste raking (β = 0,247); n.s. en celdas sin educación | `P01`, `P02`, `F01`, `F02`, `F03`, `F04` | `resultados/brief/tablas/celdas_con_edu_twfe.csv`, `magnitudes_p75_p25.csv`, `bite_resumen.csv` |
| §4 | Evolución paralela del IPC (sin afirmar causalidad): servicios 6,42 % dic. 2025 (6,85 % ene. 2026) → 7,66 % oct. 2026 (+1,24 pp); no durables 5,65 %; durables −1,77 % | `K01`, `K02`, `K03`, `K04`, `K05`, `K06` | `resultados/brief/tablas/ipc_servicios.csv` (`data/external/anex-IPC-oct2026.xlsx`) |
| §4 | Contribución estimada por modelo del mínimo a la inflación 2026: ~200 pb (no es proyección) | `Z01` (condicional, fuente externa) | BanRep, IPM enero 2026, Recuadro 1, p. 45 (`docs/fuentes/`) |
| §5 | Recuadro "La trampa de las horas": identidad `Nómina = W × H × L`; SMMLV 2026 nominal ($1.750.905) = $1,65 M reales a oct. 2026 (sigue debajo de $1,8 M); solo salen del corral quienes reportan $2,0 M con auxilio o ganaban más del mínimo; control Ley 2101; rama no es característica fija | `M03`, `Q05` | `resultados/brief/tablas/minimo_real.csv`, `redondeo_casilla.csv`; `docs/METODOLOGIA.md` §9 |
| §6 | Calidad de datos GEIH 2026 (adultos 35–60): salto dic. 2025 → ene. 2026 nacional pond. −2,82 pp (70,69 % → 67,88 %; 0 meses en rango 2022–25); 23 ciudades pond. −3,05 pp (sin pond. −4,92 pp) | `D03`, `D04`, `D05`, `D09`, `D10`, `D11` | `resultados/discontinuidad_2026/t03_resumen_series.csv` |
| §6 | Escalón 2026-01 en dos ventanas: 2024–26 (23 ciudades −3,91 pp, rural −1,13 pp p = 0,052, resto urbano −0,27 pp p = 0,815) y 2022–26 (23 ciudades −2,85 pp, rural −1,28 pp p = 0,001) | `D13`, `D14`, `D17`, `D18`, `D19`, `D20`, `D21`, `D22` | `resultados/discontinuidad_2026/t04_escalon_ventanas.csv` |
| §6 | Verificaciones que descartan error propio / registro: 0 llaves duplicadas, cuadre CINE 11 máx. 0,0004 miles; saltos dic.→ene. previos ponderados positivos (+0,94 / +1,17 / +0,44 pp en 23 ciudades; nacional sin pond. 2023→24 fue −1,57 pp); pseudo-cohortes 1966–86 +2,36 pp (p < 0,001); otros módulos (CIUO 1–3 +3,33, estrato 4–6 +3,30, apartamento +2,53, vivienda propia +2,26, crédito +2,20, tarjeta +2,07, salud contrib./esp. +1,35 pp); autorreporte estable (98,33 % → 98,36 %) | `D01`, `D02`, `D30`–`D35`, `D43`, `D46`, `D49`–`D52`, `D54`, `D70`, `D71` | `resultados/discontinuidad_2026/t01`–`t13` (`cifras_dane.csv`) |
| §7 | Cierre normativo ("Un mínimo de papel"): ya en 2025 el 44,9 % de los ocupados ganaba menos de un mínimo; el alza subió el ingreso real típico de quienes conservaron su puesto, pero alejó la puerta de entrada al empleo formal | `I01` | `resultados/brief/tablas/vara_fija_mediana.csv`; redacción de `archive/handoffs/HANDOFF_2_brief.md` §6 |
| §8 | Diseño TWFE continuo, 5 trampas metodológicas y limitaciones (EE sin UPM, sin corrección por pruebas múltiples, ignorabilidad del repesado, 3 dominios, Callaway et al. 2024, horizonte corto, universo `INGLABO > 0` excluye ~3,8 % en 2025 y ~3,2 % en 2026) | `Cpre_occ_pet`, `Cpre_asal_pet`, `C_occ_pet` | `docs/METODOLOGIA.md`, `LIMITACIONES.md`, `resultados/brief/tablas/cobertura_inglabo.csv` |

---

## 2. Cifras nuevas calculadas y registradas en `resultados/brief/cifras_brief.csv`

Se añadieron **22 cifras nuevas** (todas con `veredicto = nueva`, `aprobada_brief = si`) mediante `src/brief/cifras.py`, sin modificar ninguna de las 154 cifras existentes ni sus veredictos (`resultados/cifras.csv` pasó de 154 a **176 cifras**; 149 aprobadas):

| ID | Cifra | Valor | Unidad | Script | Tabla |
|---|---|---:|---|---|---|
| `M03` | SMMLV 2026 a oct. 2026 en pesos de dic. 2025 (miles $) | 1.652,68 | `nivel` | `src/brief/minimo_real.py` | `resultados/brief/tablas/minimo_real.csv` |
| `M04` | IPC anual dic. 2025 (%) | 5,10 | `pp` | `src/brief/minimo_real.py` | `resultados/brief/tablas/minimo_real.csv` |
| `M05` | IPC anual oct. 2026 (%) | 6,30 | `pp` | `src/brief/minimo_real.py` | `resultados/brief/tablas/minimo_real.csv` |
| `Q01` | Ocupados (`INGLABO > 0`) que reportan exactamente $1.750.000, ene.–sep. 2026 (miles) | 1.368,59 | `nivel` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q02` | % ocupados (`INGLABO > 0`) que reportan exactamente $1.750.000, ene.–sep. 2026 | 5,85 | `%` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q03` | Ocupados (`INGLABO > 0`) que reportan exactamente $1.750.905, ene.–sep. 2026 (miles) | 1.022,40 | `nivel` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q04` | Ocupados (`INGLABO > 0`) que reportan exactamente $1.610.833, ene.–sep. 2026 (miles) | 0,08 | `nivel` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q05` | Ocupados (`INGLABO > 0`) que reportan exactamente $2.000.000, ene.–sep. 2026 (miles) | 2.159,82 | `nivel` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q06` | % ocupados (`INGLABO > 0`) que reportan exactamente $2.000.000, ene.–sep. 2026 | 9,24 | `%` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q07` | % ocupados (`INGLABO > 0`) que reportan exactamente $2.000.000, ene.–sep. 2025 | 4,14 | `%` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q08` | % bajo SMMLV vigente tolerando redondeo al millar (`<$1.750k` vs. `<$1.423k`), cambio (pp) | −0,93 | `pp` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q09` | Ídem, cambio repesado raking educación + estrato (pp) | +0,04 | `pp` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q10` | % ocupados (`INGLABO > 0`) bajo SMMLV vigente estricto, ene.–sep. 2025 | 47,86 | `%` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q11` | % ocupados (`INGLABO > 0`) bajo SMMLV vigente estricto, ene.–sep. 2026 | 51,57 | `%` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q12` | Ocupados (`INGLABO > 0`) que reportan exactamente $1.423.000, ene.–sep. 2025 (miles) | 335,51 | `nivel` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `Q13` | Ocupados (`INGLABO > 0`) que reportan exactamente $1.423.500, ene.–sep. 2025 (miles) | 2.123,35 | `nivel` | `src/brief/redondeo_casilla.py` | `resultados/brief/tablas/redondeo_casilla.csv` |
| `K01` | IPC servicios variación anual dic. 2025 (%) | 6,42 | `%` | `src/brief/ipc_servicios.py` | `resultados/brief/tablas/ipc_servicios.csv` |
| `K02` | IPC servicios variación anual ene. 2026 (%) | 6,85 | `%` | `src/brief/ipc_servicios.py` | `resultados/brief/tablas/ipc_servicios.csv` |
| `K03` | IPC servicios variación anual oct. 2026 (%) | 7,66 | `%` | `src/brief/ipc_servicios.py` | `resultados/brief/tablas/ipc_servicios.csv` |
| `K04` | IPC servicios cambio anual dic. 2025 → oct. 2026 (pp) | +1,24 | `pp` | `src/brief/ipc_servicios.py` | `resultados/brief/tablas/ipc_servicios.csv` |
| `K05` | IPC bienes durables variación anual oct. 2026 (%) | −1,77 | `%` | `src/brief/ipc_servicios.py` | `resultados/brief/tablas/ipc_servicios.csv` |
| `K06` | IPC bienes no durables variación anual oct. 2026 (%) | 5,65 | `%` | `src/brief/ipc_servicios.py` | `resultados/brief/tablas/ipc_servicios.csv` |

**Scripts nuevos añadidos en `src/brief/` e integrados en `run_all.py`:**
- [`src/brief/redondeo_casilla.py`](src/brief/redondeo_casilla.py): verifica respuestas exactas de `INGLABO` y el efecto del redondeo al millar inferior.
- [`src/brief/ipc_servicios.py`](src/brief/ipc_servicios.py): lee `data/external/anex-IPC-oct2026.xlsx` (hojas 1 y 13–16) y `ipc.parquet` de forma descriptiva (sin atribución causal).
- [`src/brief/graficos_brief.py`](src/brief/graficos_brief.py): genera las 5 figuras editoriales en `resultados/brief/figuras/` (`fig01`–`fig05`) con `config.PALETA_BRIEF` (azules sobre crema), leyendo solo tablas de `resultados/`.
- [`src/brief/generar_brief_v2.py`](src/brief/generar_brief_v2.py): ensambla `brief_v2/brief_v2.html` (autocontenido) desde `src/brief/brief_v2_plantilla.html` y renderiza `brief_v2/brief_v2.pdf`.

---

## 3. Lo que se eliminó por no poder verificarlo (o por haber sido refutado / descartado)

1. **«Salud (+34,4k independientes)» — ELIMINADA del Brief v2.**  
   - **Verificación:** en los microdatos crudos (ene.–sep. 2026 vs. 2025, `RAMA2D_R4 = 86`, `P6430 ∈ {4,5}`, `P6920 = 1`), el aumento con `FEX_C18` es `+34,4k`, pero cae un 40 % al repesar por el cambio de muestra de 2026 (`+20,7k` con `FEX_RAKE_EE`; `+21,4k` con `FEX_RAKE_AMP`), y el total de independientes cotizantes cae a la mitad (`+171,7k` → `+83,7k`). Además, pertenece al bloque de independientes cotizantes / mecanismo IBC ya descartado por la auditoría (`C_indcot_pet = +0,90 pp`, `p = 0,394`, `aprobada_brief = no`), y la rama salud (`CIIU 86`) no equivale a contratación estatal. Por todo ello se eliminó del texto.
2. **«Cientos de miles reportan el salario neto tras descuentos de ley ($1.610.833)» — ELIMINADA como explicación (y refutada empíricamente).**  
   - **Verificación:** en `src/brief/redondeo_casilla.py`, exactamente `$1.610.833` aparece en **una sola observación** en nueve meses de 2026 (`0,08k`, `Q04`), e incluso el rango amplio `$1.605.000–$1.615.000` suma apenas `2,45k` (`n = 25`). Se eliminó la afirmación del v1 y se dejó registrado el dato verificado (`Q04`) aclarando que el redondeo real ocurre en `$1.750.000` (`1,37 M`, `Q01`) y `$2.000.000` (`2,16 M`, `Q05`).
3. **Afirmación causal «inflación de servicios consistente con el traslado de costos» — REFORMULADA sin causalidad.**  
   - Se calcularon las series oficiales desde `data/external/anex-IPC-oct2026.xlsx` (`K01`–`K06`), presentándolas explícitamente como evolución descriptiva paralela, sin atribuir causalmente la inflación de servicios al salario mínimo (y separando la cita externa del modelo del BanRep `Z01`).
4. **Todas las afirmaciones descartadas/prohibidas del brief v1 (confirmadas ausentes por `scripts/verificar_docs.py`):**
   - Descomposición de Shapley previa `+12,34 / −14,55 pp` y vara descartada `$1.449.169` / «casi 3,0 millones fuera del antiguo mínimo».
   - Escalera educativa `8,80 / 2,34 / 1,25 / −7,46 %` y «el empleo nuevo fue para técnicos y universitarios; la baja escolaridad perdió 75,4k».
   - Recorte de horas / auge del medio tiempo como hallazgo causal y DiD de horas por 23 ciudades (reemplazados por el Recuadro §5 sobre la trampa del corral).
   - Contracción relativa del empleo asalariado (`log_emp −0,129`) y mecanismo IBC de independientes cotizantes.
   - `−700k` como cifra única de bunching (reemplazado por el rango `[−725k ; −137k]`), «no significativo desde `$2,50 M`», «estadísticamente indistinguible de cero» sin matiz, «las ramas expuestas cayeron menos», «robusta en todas las especificaciones», «no hubo» y «no bajó el ingreso de nadie».
   - Ejemplo inverosímil `$1,5 M → $2,3 M` (+53 %), reemplazado por la compresión salarial `$1,8–2,0 M → $2,2–2,5 M`.

---

## 4. Verificación final (`python run_all.py`)

- `resultados/cifras.csv: 176 cifras (149 aprobadas)`
- `Chequeo OK vs. git HEAD:resultados/cifras.csv: las 127 cifras aprobadas están dentro de la tolerancia (mayor cambio = 0.0 % de su tolerancia).`
- `5 figuras generadas en resultados/brief/figuras` (`fig01_espejismo_shapley.png` … `fig05_calidad_muestra_2026.png`, con `config.PALETA_BRIEF`).
- `brief_v2/brief_v2.html` (1,49 MB, autocontenido) y `brief_v2/brief_v2.pdf` (1,26 MB, 14 páginas).
- `Verificación documental OK: 7 documentos, 544 citas contra resultados/cifras.csv y 34 enlaces internos sin discrepancias.`
