# GEIH — microdatos mensuales (DANE)

Descarga reproducible de los microdatos mensuales de la Gran Encuesta Integrada de Hogares
desde 2021-01, sin pasar por el captcha del portal del DANE.

## Uso

```powershell
uv run scripts/descargar_geih.py                      # todo desde 2021-01
uv run scripts/descargar_geih.py --solo-nuevos        # corrida mensual: solo lo que falta
uv run scripts/descargar_geih.py --desde 2024-01 --hasta 2024-12
uv run scripts/descargar_geih.py --solo-nuevos --verificar   # + TD nacional del último mes
```

Otras opciones: `--sin-descubrir` (no consulta al DANE por meses nuevos), `--sin-2021-marco2018`,
`--actualizar-pulso` (hace `git pull` del registro), `--verificar YYYY-MM ...`.

## Cómo funciona

1. **Registro de enlaces.** Lee `_vendor/pulso/data/sources.json` del paquete
   [pulso](https://github.com/Stebandido77/pulso) (lo clona con `--depth 1` si no está), que tiene,
   para cada mes, el enlace directo `catalog/<id>/download/<file_id>`, el tamaño y, a veces, el SHA-256.
2. **Meses nuevos.** Recorre la colección MERCLAB-Microdatos, ubica el catálogo anual de la GEIH
   (2026 = catálogo 900) y lee `/get-microdata`. El captcha es solo un modal de JavaScript: los
   enlaces están en el HTML, en los `onclick="mostrarModal(...)"`. Agrega los meses que el
   registro todavía no tenga, tomando el tamaño esperado del `Content-Length`.
3. **Descarga.** `requests.Session` en streaming, User-Agent de navegador, 2 s entre archivos,
   3 reintentos con backoff, escribe a `.part` y renombra al terminar. Si el archivo ya existe con el tamaño
   esperado, no lo vuelve a bajar.
4. **Validación.** Si la respuesta es HTML, se detiene (código de salida 2) y guarda la respuesta
   en `*.respuesta.html`. Además revisa `zipfile.is_zipfile`, el tamaño, el SHA-256 cuando existe y el CRC de cada miembro.
   El tamaño exacto es el `Content-Length` del servidor. Muchos `size_bytes` de pulso vienen
   **redondeados** desde el texto "X.XX MB" del portal (p. ej. 6291456 = 6,00 MiB), así que una diferencia de
   hasta 0,5 % se acepta y queda anotada en la columna `nota` del manifest. Si pulso trae SHA-256, manda el hash.
5. **Extracción** a `data/interim/GEIH/<YYYY-MM>/`, respetando la estructura interna y corrigiendo
   los nombres con tildes que vienen codificados en cp437. **Solo extrae CSV** por defecto: cada ZIP
   trae además DTA y SAV, que sin comprimir pesan ~1,9 GB por mes cada uno (todo junto, unos 225 GB).
   Si necesitas esos formatos, usa `--formatos csv,dta,sav`. Antes de escribir cada archivo verifica
   que queden al menos 10 GB libres en el disco.
6. **Manifest** en `data/raw/GEIH/manifest.csv`.

## Estructura

```
data/raw/GEIH/<YYYY>/GEIH_<YYYY-MM>.zip           2022 en adelante (marco 2018)
data/raw/GEIH/2021_marco2005/GEIH_2021-MM.zip      2021, serie oficial de ese año
data/raw/GEIH/2021_marco2018/GEIH_2021-S1.zip      2021, recolección paralela marco 2018 (semestres)
data/interim/GEIH/<YYYY-MM>/CSV|DTA|SAV/...        marco 2018: un archivo nacional por módulo
data/interim/GEIH/2021_marco2005/2021-MM/...       marco 2005: Cabecera / Resto / Área
data/interim/GEIH/2021_marco2018/2021-S1|S2/...
```

## 2021 y el quiebre metodológico

- La serie mensual de 2021 en el registro de pulso (catálogo 701) es **marco 2005**: factor
  `fex_c_2011`, módulos separados en Cabecera/Resto, PET de 12+ urbano y 10+ rural.
- Desde 2022-01 la GEIH es la **rediseñada**: marco del CNPV 2018, recomendaciones de la 19ª
  CIET, `FEX_C18`, PET de 15+, un archivo nacional por módulo. Las dos series **no son
  comparables directamente**.
- MERCLAB no tiene un catálogo "GEIH 2021" aparte en marco 2018. Lo que sí hay, dentro del
  catálogo 701, son dos archivos de la recolección paralela en marco 2018:
  `GEIH - Marco-2018(I.Semestre).zip` (id 22829) y `GEIH_Marco_2018(II. semestre).zip`
  (id 22661). Se descargan aparte en `2021_marco2018/`. Vienen por **semestre**, cada uno con un
  ZIP por mes adentro: al descomprimir quedan los 12 meses de 2021 en marco 2018
  (`2021-S1/.../Enero 2021/CSV ENE21/`, …), con nombres de carpeta irregulares tal como los entrega el DANE.
- El catálogo 701 trae dos archivos de septiembre de 2021: 20676 (CSV, el que usa pulso) y 20772,
  que es el mismo mes en formato Stata (.dta), no otra versión.
- Los empalmes oficiales 2010–2020 (catálogos 755–765) no se descargan aquí.

## Notas

- Algunos archivos de los ZIP del DANE ya traen el nombre dañado de origen (p. ej. `�rea - ...` en
  marco 2005). No se puede reparar.
- `data/` y `_vendor/` están fuera de git.
