# Informe de cierre — Auditoría y preparación del repositorio (`reorg`)

Fecha: 2026-11-29  
Rama: `reorg` (punto de control `pre-antigravity` intacto; `main` sin tocar; sin `push`).

---

## 1. Qué se cambió

### 1.1 Coherencia documental (sin modificar `resultados/cifras.csv`)
- **`README.md`**:
  - Se añadieron etiquetas HTML invisibles (`<!-- I01 -->`, `<!-- I02 -->`, `<!-- I03 -->`, `<!-- I06 -->`, `<!-- I07 -->`, `<!-- I09 -->`, `<!-- S01 -->`, `<!-- S02 -->`, `<!-- P01 -->`, `<!-- P02 -->`, `<!-- BA2.15M -->`, `<!-- B2.50M -->`) junto a las cifras de la sección *Hallazgos* para que queden verificadas automáticamente contra `resultados/cifras.csv`.
  - Se reemplazó la ruta local de ejemplo `C:\dev\geih\data` por `<ruta-a-datos>` y se incorporaron `scripts/empaquetar_dane.py` y `scripts/verificar_docs.py` al mapa del repositorio.
- **`LIMITACIONES.md`**:
  - Se corrigió la línea 67 de autorreporte (`P6016`): `97,70 → 97,52 %` y `98,32 → 98,36 %` se ajustaron a `97,76 → 97,52 %` (nacional, `t13_autorreporte.csv`) y `98,33 %` (`D70`) `→ 98,36 %` (`D71`, 23 ciudades).
  - Se precisaron las citas de `BP2.50M` (`−0,544 pp`) junto a `BPp2.50M` (línea 10) y `D73` (`−1,17 %`) en la sección de Kitagawa (línea 65).
- **`docs/METODOLOGIA.md`**:
  - Se retiró la nota transitoria de que los nombres de los scripts "se están ordenando", se añadió la referencia a `src/discontinuidad_2026/` y se vinculó la validación CINE 11 con `D02`.
- **`docs/AUDITORIA_INTERNA.md`**:
  - Se actualizó el conteo global de `resultados/cifras.csv` de "80 filas" (estado anterior a la fusión con el paquete DANE) a **154 filas** (71 del brief y 83 del paquete DANE), con su desglose exacto por `coincide` (`si`: 94, `misma_conclusion`: 14, `no`: 6, `sin_previo`: 40), `veredicto` (105 confirmadas, 2 confirmadas con p distinto, 3 corregidas, 36 nuevas, 2 nuevas de sensibilidad, 4 eliminadas, 1 no replicada exacta inmaterial y 1 fuente externa) y `aprobada_brief` (127 `si`, 8 `condicional`, 19 `no`).
  - Se vincularon con sus ids vigentes las cifras de CINE 11 (`D02`, `0,0004 miles`), escalón rural (`D17`–`D20`) y salto dic. 2023 → ene. 2024 sin ponderar (`D33`, `−1,57 pp`), y se actualizó la redacción de §6 indicando que el paquete DANE ya está disponible en `docs/dane_2026/`.
- **`docs/dane_2026/NOTA_DANE_2026.md` y `docs/dane_2026/ANEXO_TECNICO.md`**:
  - Verificados íntegramente sin discrepancias frente a `resultados/cifras.csv`: todas las citas `<!-- Dnn -->` cuadran, `NOTA_DANE_2026.md` no incluye cifras con `aprobada_brief = no` y **T12** figura explícitamente como **no concluyente** (fuera de la nota y marcada como no concluyente en la matriz, el resumen, la ficha T12 y la tabla de diferencias del anexo).
- **Lista prohibida**: confirmada su ausencia en los documentos de difusión (`README.md`, `LIMITACIONES.md`, `NOTA_DANE_2026.md`, `ANEXO_TECNICO.md`) y restringida únicamente al registro documental explícito de errores/descartes históricos en `AUDITORIA_INTERNA.md` y `METODOLOGIA.md`.

### 1.2 Verificación automática de documentos
- **`scripts/verificar_docs.py`** (nuevo):
  - Verifica los 6 documentos vigentes contra `resultados/cifras.csv`: comentarios HTML `<!-- ID -->`, citas entre paréntesis `(I03)` / `(−5,39, I06, a −5,15, I12)` y tablas de auditoría con columna `id`.
  - Comprueba que `NOTA_DANE_2026.md` no cite filas con `aprobada_brief = no` ni `veredicto = difiere`, que T12 figure como no concluyente en `ANEXO_TECNICO.md`, que no aparezcan frases/cifras prohibidas y que todos los enlaces internos Markdown existan.
  - Resultado actual: **6 documentos, 304 citas y 34 enlaces internos sin discrepancias**.
  - Validado además con prueba sintética negativa (detecta valor alterado en `(I03)`, valor alterado en `<!-- D70 -->`, frase prohibida y enlace roto, saliendo con código 1).
- **`run_all.py`**:
  - Se agregó `scripts/verificar_docs.py` como último elemento de `FINAL`; si hay discrepancias, `run_all.py` falla.

### 1.3 Archivo del handoff e higiene del paquete
- **`git mv docs/HANDOFF_2_brief.md archive/handoffs/`** y actualización de la tabla en **`archive/README.md`**.
- **`config.py`**: saneada la ruta absoluta de ejemplo en el docstring (`C:\\dev\\geih\\data` → `<ruta-a-datos>`) para evitar que se copie al ZIP del paquete DANE.
- **`.gitignore`**: añadida la carpeta `resultados/discontinuidad_2026/paquete/` para que el ZIP generado nunca se versione ni ensucie `git status`.
- **`resultados/cifras.csv`**: **0 cambios** (valores, veredictos y `aprobada_brief` intactos; `Chequeo OK` con mayor cambio = `0.0 %` de la tolerancia).

---

## 2. Tiempos de la prueba en el clon limpio

Ejecutada en una carpeta temporal fuera del repositorio (`%TEMP%\geih_clon_limpio`), clonando `C:\dev\geih` (`--branch reorg`, commit `cc5c153`) con `$env:GEIH_DATA = "C:\dev\geih\data"`:

| Fase | Comando | Tiempo | Resultado |
|---|---|---:|---|
| Clon limpio | `git clone C:\dev\geih <tmp> --branch reorg` | **1,05 s** | OK |
| Entorno | `uv sync` (CPython 3.12.13, 23 paquetes desde `uv.lock`) | **16,91 s** | OK |
| Carga cruda (57 ZIP) | `src/comun/cargar_microdatos.py --forzar` | **126 s** (2 min 06 s) | OK |
| Bloque brief (11 scripts) | `src/brief/*.py` (sin `cifras.py`) | **218 s** (3 min 38 s) | OK |
| Bloque DANE (17 scripts) | `src/discontinuidad_2026/*.py` (T1–T16 + `cifras_dane.py`) | **146 s** (2 min 26 s) | OK |
| Cierre | `src/brief/cifras.py` (`2 s`) + `scripts/verificar_docs.py` (`2 s`) | **4 s** | OK |
| **Total `python run_all.py --forzar`** | **Pipeline completo desde los 57 ZIP crudos** | **495,28 s (8 min 15 s)** | **Chequeo OK** |

Desglose por script en el clon limpio:
- Carga: `cargar_microdatos.py` (126 s).
- Brief: `validacion_dane.py` (5 s), `minimo_real.py` (2 s), `vara_fija_mediana.py` (26 s), `repesado.py` (47 s), `bunching.py` (38 s), `relab.py` (3 s), `celdas_sin_educacion.py` (45 s), `celdas_con_educacion.py` (23 s), `exposicion_bite.py` (18 s), `shapley.py` (8 s), `descarte_escalera_educativa.py` (3 s).
- DANE: `t01` (8 s), `t02` (8 s), `t03` (9 s), `t04` (6 s), `t05` (7 s), `t06` (6 s), `t07` (11 s), `t08` (8 s), `t09` (14 s), `t10` (8 s), `t11` (12 s), `t12` (10 s), `t13` (8 s), `t14` (10 s), `t15` (9 s), `t16` (6 s), `cifras_dane.py` (6 s).
- Final: `src/brief/cifras.py` (2 s), `scripts/verificar_docs.py` (2 s).

Verificaciones al final del clon limpio:
- `Chequeo OK vs. git HEAD:resultados/cifras.csv: las 127 cifras aprobadas están dentro de la tolerancia (mayor cambio = 0.0 % de su tolerancia).`
- `Verificación documental OK: 6 documentos, 304 citas contra resultados/cifras.csv y 34 enlaces internos sin discrepancias.`
- `git status` en el clon limpio: `nothing to commit, working tree clean`.

---

## 3. Contenido del ZIP (`resultados/discontinuidad_2026/paquete/paquete_dane_2026.zip`)

Generado con `scripts/empaquetar_dane.py` (ignorado en `.gitignore`; no versionado):
- **Tamaño:** 1,0 MB comprimido (1,38 MB sin comprimir), **71 archivos**.
- **Sin datos pesados:** no incluye ZIP crudos, caché parquet, anexos `.xlsx` ni PDFs de `docs/fuentes/`.
- **Sin rutas absolutas locales:** el escaneo de todos los archivos de texto del ZIP arrojó **0 coincidencias** de `C:\dev`, `C:\Users`, `C:/dev` o `C:/Users`.

Estructura interna (`paquete_dane_2026/`):
- `nota/` (**1 archivo**): `NOTA_DANE_2026.md` (10,6 KB).
- `anexo/` (**1 archivo**): `ANEXO_TECNICO.md` (40,4 KB, con la matriz T16 incrustada).
- `tablas/` (**35 archivos**): `a00_diagnostico_carga.csv`, `cifras_dane.csv`, todas las tablas `t01_`…`t16_*.csv` (32 archivos) y `t16_matriz_veredicto.md`.
- `figuras/` (**7 archivos PNG**): `t03_serie_hasta_bachillerato.png`, `t05_perfil_F.png`, `t07_pseudocohortes.png`, `t08_ciudades.png`, `t09_indicadores_23c.png`, `t11_nivel_titulo_23c.png`, `t12_razon_ingreso_23c.png`.
- `codigo/` (**27 archivos**): `config.py`, `LEEME.md` (instrucciones para descargar los microdatos de ANDA, ubicar los anexos y ejecutar T1–T16), `src/__init__.py`, `src/comun/` (5 archivos: `__init__.py`, `cargar_microdatos.py`, `definiciones.py`, `deflactor.py`, `estadistica.py`) y `src/discontinuidad_2026/` (19 archivos: `__init__.py`, `base.py`, `cifras_dane.py`, `t01`…`t16`).

---

## 4. Qué no se pudo verificar

1. **Salida HTML y PDF dentro del ZIP para el DANE:** `pandoc` no está instalado en el `PATH` de esta máquina (aunque `xelatex` sí lo está), por lo que `scripts/empaquetar_dane.py` generó únicamente las versiones Markdown (`.md`) en `nota/` y `anexo/`. Para entregar HTML y PDF basta instalar `pandoc` en `PATH` y volver a correr `python scripts/empaquetar_dane.py`.
2. **Descarga en vivo desde ANDA (`scripts/descargar_geih.py`):** no se probó contra el servidor del DANE; la prueba en clon limpio leyó los 57 ZIP crudos y los anexos locales en `C:\dev\geih\data`.
3. **Ejecución aislada desde el contenido descomprimido de `paquete_dane_2026/codigo/`:** se verificó la reproducibilidad completa desde el clon limpio del repo y la integridad estructural del ZIP, pero no se corrió una tercera ejecución aparte sobre la subcarpeta `codigo/` extraída del ZIP.
4. **Límites externos y de fuente del estudio (documentados en `LIMITACIONES.md` y `docs/dane_2026/ANEXO_TECNICO.md` §4):** ausencia de UPM y estratos de diseño en los microdatos públicos de la GEIH, proceso de codificación en oficina a CIUO-08, documento metodológico `DSO-GEIH-MET-001.pdf` y confirmación oficial del DANE sobre eventuales rotaciones o actualizaciones de muestra maestra en enero de 2026.
