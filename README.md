# ¿Empobreció o destruyó empleo el aumento del salario mínimo de 2026 en Colombia?

Este repo audita con los microdatos de la Gran Encuesta Integrada de Hogares (GEIH, DANE) el aumento del salario mínimo de 2026: +23 % nominal, de $1.423.500 a $1.750.905 (Decreto 1469/2025, sostenido por el Decreto 159/2026). La pregunta es si empobreció a la gente o destruyó empleo, como sugería la cifra de que "cada vez más gente gana menos de un mínimo".

## Hallazgos (ene.–sep. 2026 frente a 2025)

1. **Ingresos.** Con una vara fija ajustada por inflación, los ocupados que ganan menos que el mínimo de 2025 pasaron de 44,9 % <!-- I01 --> a 38,7 % <!-- I02 --> (−6,2 pp <!-- I03 -->; −5,4 pp <!-- I06 --> corrigiendo el cambio de muestra de 2026). La mediana del ingreso laboral real subió unos $220k <!-- I07 -->.
2. **La "cifra escandalosa"** (+3,7 pp <!-- I09 --> bajo el mínimo vigente) es sobre todo la línea moviéndose: subirla sumó unos 15 pp <!-- S01 --> y el alza del ingreso real restó unos 11 pp <!-- S02 -->.
3. **Salarios.** Donde el mínimo muerde más, el salario real por hora subió entre 5 <!-- P01 --> y 8 % <!-- P02 --> más que donde muerde menos (de p25 a p75 de exposición).
4. **Empleo.** No detectamos destrucción de empleo en nueve meses. En el empleo formal cerca del mínimo, el balance neto está entre −725k <!-- BA2.15M --> y −137k <!-- B2.50M --> personas según la ventana y el repesado, y en las ventanas anchas es pequeño.
5. **Datos.** La muestra urbana de la GEIH cambió en enero de 2026 (hogares de mayor nivel socioeconómico). Lo corregimos repesando 2026 a la estructura de 2025 y consultamos al DANE.

Cada número tiene su fila, su script y su veredicto en [`resultados/cifras.csv`](resultados/cifras.csv) (ids I01–I03, I06, I07, I09, S01–S03, P01–P02, BA2.15M, B2.50M, F05, C_occ_pet). Lo que estas cifras **no** permiten afirmar está en [`LIMITACIONES.md`](LIMITACIONES.md).

## Cómo reproducir

1. **Datos** (8,7 GB, fuera de git). Descarga los microdatos con el descargador y pon los anexos del DANE en `data/external/`. Los detalles, el `manifest.csv` con SHA-256 y la lista de anexos están en [`data/README.md`](data/README.md).
   ```powershell
   uv run scripts/descargar_geih.py --desde 2022-01 --hasta 2026-09
   ```
2. **Ubicación de los datos**, solo si no están en `<repo>/data`, por ejemplo en un worktree o en un clon nuevo:
   ```powershell
   $env:GEIH_DATA = "<ruta-a-datos>"
   ```
3. **Entorno:** Python 3.12 con pandas, numpy, scipy, statsmodels, pyarrow, openpyxl y matplotlib (`uv sync` si el repo trae `pyproject.toml`).
4. **Correr todo:**
   ```powershell
   python run_all.py
   ```
   - Va de los ZIP crudos a `resultados/cifras.csv` y verifica la coherencia de los documentos.
   - La primera vez construye la caché en `data/cache/` (unos 5 min); después tarda unos 3,5 min.
   - `--forzar` vuelve a leer los ZIP. `--solo brief` o `--solo dane` corren un solo bloque.

Todos los parámetros (SMMLV, vara, deflactor, ventanas, topes, bandas de edad, 23 ciudades) están en [`config.py`](config.py).

## Mapa del repo

```
geih/
├── README.md               ← esta página
├── LIMITACIONES.md         ← qué no se puede afirmar
├── config.py               ← parámetros y rutas (única fuente)
├── run_all.py              ← punto de entrada: crudos → cifras
├── scripts/
│   ├── descargar_geih.py   ← descarga y verifica los microdatos del DANE
│   ├── empaquetar_dane.py  ← arma el ZIP del paquete técnico para el DANE
│   └── verificar_docs.py   ← verifica cifras, enlaces y prohibiciones en los docs
├── src/
│   ├── comun/              ← cargador desde los ZIP, deflactor, estadística, definiciones
│   ├── brief/              ← un script por cifra del brief y el script que escribe cifras.csv
│   └── discontinuidad_2026/← pruebas sobre el cambio de muestra de 2026 (paquete DANE)
├── resultados/
│   ├── cifras.csv          ← FUENTE ÚNICA de todas las cifras
│   ├── brief/              ← tablas y figuras del brief
│   └── discontinuidad_2026/← tablas del paquete DANE
├── docs/
│   ├── METODOLOGIA.md      ← definiciones, especificaciones y lecciones
│   ├── AUDITORIA_INTERNA.md← réplica clean room: veredicto por cifra, errores, descartes
│   ├── dane_2026/          ← nota y anexo técnico para el DANE
│   └── fuentes/            ← documentos citados: BanRep, diccionarios, formularios y manuales GEIH
├── data/                   ← fuera de git; ver data/README.md
└── archive/                ← material histórico: no se ejecuta ni se cita
```

## Dónde está cada cosa

| Busco… | Está en |
|---|---|
| Una cifra, su valor, su script y si puede publicarse | [`resultados/cifras.csv`](resultados/cifras.csv). Columnas `aprobada_brief` (`si` / `condicional` / `no`) y `nota`, que da la redacción obligatoria de las condicionales. |
| Cómo se definió cada cosa | [`docs/METODOLOGIA.md`](docs/METODOLOGIA.md) |
| Qué se verificó, qué estaba mal y qué se descartó | [`docs/AUDITORIA_INTERNA.md`](docs/AUDITORIA_INTERNA.md) |
| Límites de la inferencia | [`LIMITACIONES.md`](LIMITACIONES.md) |
| El cambio de muestra de la GEIH en 2026 y la consulta al DANE | [`docs/dane_2026/`](docs/dane_2026/) (nota y anexo), con su código en [`src/discontinuidad_2026/`](src/discontinuidad_2026/) |
| Documentos fuente (Recuadro 1 del BanRep, diccionarios, formularios, manuales) | [`docs/fuentes/`](docs/fuentes/) |
| Cómo conseguir los datos | [`data/README.md`](data/README.md) |
| El pipeline anterior, el brief v1 y los documentos originales de la auditoría | [`archive/`](archive/). Su README explica qué estaba mal en cada pieza y dónde quedó corregido. |

## Historia en una línea

Un primer pipeline (hoy en `archive/src_v0/`, etiqueta git `v0-previo`) produjo un borrador con varios errores. Una auditoría clean room lo replicó desde los ZIP crudos sin leer su código: confirmó la mayoría de las cifras, corrigió la descomposición de Shapley y descartó varios hallazgos de composición. Ese código de réplica es hoy el pipeline vigente.
