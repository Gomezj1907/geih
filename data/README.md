# Datos

`data/` está **fuera de git** (`.gitignore`). Pesa unos 8,7 GB: 4,4 GB de ZIP crudos y 4,3 GB de CSV extraídos. Esta página explica cómo obtenerlo y qué parte usa el pipeline.

## Qué necesita el pipeline

| Ruta | Necesario | Contenido | De dónde sale |
|---|---|---|---|
| `data/raw/GEIH/<YYYY>/GEIH_<YYYY-MM>.zip`, 2022-01 a 2026-09 | **Sí** | Microdatos mensuales GEIH (marco 2018). El cargador (`src/comun/`) los lee **directamente desde el ZIP**. | `scripts/descargar_geih.py` (abajo). |
| `data/raw/GEIH/manifest.csv` | Recomendado | Una fila por archivo: periodo, marco, URL, bytes, **SHA-256**, validación contra el registro de pulso, fecha de descarga y lista de módulos. Sirve para verificar que tus ZIP son los mismos que se usaron. | Lo escribe el descargador. |
| `data/external/` | **Sí** (ver tabla siguiente) | Anexos estadísticos publicados por el DANE. | Descarga manual desde dane.gov.co. |
| `data/cache/` | No (se regenera) | Un parquet por mes (`geih_YYYY-MM.parquet`), el IPC (`ipc.parquet`) y los pesos repesados de 2026 (`pesos_2026.parquet`). Pesa unos 85 MB. | La escribe `src/comun/` en la primera corrida (unos 5 min). `python run_all.py --forzar` la reconstruye. |
| `data/interim/GEIH/` | No | CSV extraídos por el descargador. Solo los usaba el pipeline previo (`archive/src_v0/`). | El descargador los extrae por defecto. |
| `data/raw/GEIH/2021_*` | No | 2021 en marco 2005 y la recolección paralela en marco 2018. | El descargador. |

Ubicación: `config.py` busca los datos en la variable de entorno **`GEIH_DATA`** (por defecto, `<repo>/data`) y la caché en `GEIH_CACHE` (por defecto, `<datos>/cache`). En un worktree o en un clon nuevo:

```powershell
$env:GEIH_DATA = "C:\dev\geih\data"
```

### `data/external/`

| Archivo | Lo lee | Para qué |
|---|---|---|
| `anex-IPC-Indices-oct2026.xlsx` | `src/comun/` (cargador) | IPC total nacional mensual: deflactor a pesos de dic. 2025. **Imprescindible.** |
| `anex-GEIH-sep2026.xlsx` | `src/brief/` (validación DANE) | Hoja "Total nacional": PET, ocupados, desocupados y TD publicados, para validar la carga. |
| `anex-RELAB-empleo-ago2026.xlsx` | `src/brief/` (RELAB) | Hoja "RL dep sector": relaciones laborales dependientes (PILA) por sección CIIU. |
| `anex-GEIHFLE-2025.xlsx` | `src/discontinuidad_2026/` | Hoja "Nivel CINE 11": validación de la sintaxis CINE contra el anexo 2024–2025. |
| `anex-GEIHEISS-jul-sep2026.xlsx` | ningún script (referencia) | De aquí sale el código STATA de informalidad que traduce `src/comun/definiciones.py` y la cifra publicada (54,5129 %) con la que se compara V03. |
| `anex-IPC-oct2026.xlsx` | ningún script | Anexo del IPC por divisiones. Se conserva como referencia. |
| `bol-GEIHFLE-2025.pdf` | ningún script | Boletín de formación para el trabajo 2025 (documentación). |

Los cinco anexos `.xlsx` se descargan del sitio del DANE: mercado laboral (GEIH), empleo informal y seguridad social (GEIHEISS), formación para el trabajo (GEIHFLE), IPC y registro de relaciones laborales (RELAB), en la publicación del mes que indica cada nombre de archivo. La documentación de la encuesta (diccionarios, formularios, manuales) está en [`docs/fuentes/`](../docs/fuentes/).

## El descargador de microdatos (`scripts/descargar_geih.py`)

Descarga reproducible de los microdatos mensuales de la GEIH desde 2021-01, sin pasar por el captcha del portal del DANE. Escribe en `data/` bajo la raíz del proyecto, o en la ruta que se le indique con `--raiz`.

### Uso

```powershell
uv run scripts/descargar_geih.py                      # todo desde 2021-01
uv run scripts/descargar_geih.py --solo-nuevos        # corrida mensual: solo lo que falta
uv run scripts/descargar_geih.py --desde 2022-01 --hasta 2026-09   # lo que usa el pipeline
uv run scripts/descargar_geih.py --solo-nuevos --verificar   # + TD nacional del último mes
```

Otras opciones:
- `--sin-descubrir`: no consulta al DANE por meses nuevos;
- `--sin-2021-marco2018`;
- `--actualizar-pulso`: hace `git pull` del registro;
- `--verificar YYYY-MM ...`;
- `--formatos`: qué extraer; por defecto `csv,txt`;
- `--raiz`.

Las dependencias van en la cabecera PEP 723 del script (`requests`, `beautifulsoup4`, `pandas`), por eso se corre con `uv run`.

### Cómo funciona

1. **Registro de enlaces.** Lee `_vendor/pulso/data/sources.json` del paquete [pulso](https://github.com/Stebandido77/pulso). Si no está, lo clona con `--depth 1`. Para cada mes, el registro trae el enlace directo `catalog/<id>/download/<file_id>`, el tamaño y, a veces, el SHA-256.
2. **Meses nuevos.**
   - Recorre la colección MERCLAB-Microdatos, ubica el catálogo anual de la GEIH (2026 = catálogo 900) y lee `/get-microdata`.
   - El captcha es solo un modal de JavaScript: los enlaces están en el HTML, en los `onclick="mostrarModal(...)"`.
   - Agrega los meses que el registro todavía no tenga, tomando el tamaño esperado del `Content-Length`.
3. **Descarga.**
   - `requests.Session` en streaming, con User-Agent de navegador, 2 s entre archivos y 3 reintentos con backoff.
   - Escribe a `.part` y renombra al terminar.
   - Si el archivo ya existe con el tamaño esperado, no lo vuelve a bajar.
4. **Validación.**
   - Si la respuesta es HTML, se detiene (código de salida 2) y guarda la respuesta en `*.respuesta.html`.
   - Revisa `zipfile.is_zipfile`, el tamaño, el SHA-256 cuando existe y el CRC de cada miembro.
   - El tamaño exacto es el `Content-Length` del servidor. Muchos `size_bytes` de pulso vienen **redondeados** desde el texto "X.XX MB" del portal (p. ej. 6291456 = 6,00 MiB). Por eso se acepta una diferencia de hasta 0,5 %, que queda anotada en la columna `nota` del manifest. Si pulso trae SHA-256, manda el hash.
5. **Extracción** a `data/interim/GEIH/<YYYY-MM>/`.
   - Respeta la estructura interna y corrige los nombres con tildes que vienen codificados en cp437.
   - **Solo extrae CSV** por defecto. Cada ZIP trae además DTA y SAV, que sin comprimir pesan ~1,9 GB por mes cada uno (todo junto, unos 225 GB). Si necesitas esos formatos, usa `--formatos csv,dta,sav`.
   - Antes de escribir cada archivo verifica que queden al menos 10 GB libres en el disco.
6. **Manifest** en `data/raw/GEIH/manifest.csv`, con el SHA-256 de cada ZIP.

### Estructura

```
data/raw/GEIH/<YYYY>/GEIH_<YYYY-MM>.zip           2022 en adelante (marco 2018)
data/raw/GEIH/2021_marco2005/GEIH_2021-MM.zip      2021, serie oficial de ese año
data/raw/GEIH/2021_marco2018/GEIH_2021-S1.zip      2021, recolección paralela marco 2018 (semestres)
data/interim/GEIH/<YYYY-MM>/CSV|DTA|SAV/...        marco 2018: un archivo nacional por módulo
data/interim/GEIH/2021_marco2005/2021-MM/...       marco 2005: Cabecera / Resto / Área
data/interim/GEIH/2021_marco2018/2021-S1|S2/...
data/external/                                     anexos DANE (manual)
data/cache/                                        parquet del cargador (se regenera)
```

### 2021 y el quiebre metodológico

- La serie mensual de 2021 en el registro de pulso (catálogo 701) es **marco 2005**: factor `fex_c_2011`, módulos separados en Cabecera/Resto y PET de 12+ urbano y 10+ rural.
- Desde 2022-01 la GEIH es la **rediseñada**: marco del CNPV 2018, recomendaciones de la 19ª CIET, `FEX_C18`, PET de 15+ y un archivo nacional por módulo. Las dos series **no son comparables directamente**. Por eso el pipeline empieza en 2022-01.
- MERCLAB no tiene un catálogo "GEIH 2021" aparte en marco 2018. Dentro del catálogo 701 hay dos archivos de la recolección paralela en marco 2018: `GEIH - Marco-2018(I.Semestre).zip` (id 22829) y `GEIH_Marco_2018(II. semestre).zip` (id 22661).
  - Se descargan aparte en `2021_marco2018/`.
  - Vienen por **semestre**, cada uno con un ZIP por mes adentro: al descomprimir quedan los 12 meses de 2021 en marco 2018 (`2021-S1/.../Enero 2021/CSV ENE21/`, …), con nombres de carpeta irregulares tal como los entrega el DANE.
- El catálogo 701 trae dos archivos de septiembre de 2021: 20676 (CSV, el que usa pulso) y 20772, que es el mismo mes en formato Stata (.dta), no otra versión.
- Los empalmes oficiales 2010–2020 (catálogos 755–765) no se descargan aquí.

### Notas

- Algunos archivos de los ZIP del DANE ya traen el nombre dañado de origen (p. ej. `�rea - ...` en marco 2005). No se puede reparar.
- `data/` y `_vendor/` están fuera de git.
