# Fuentes documentales

Son copias locales de documentos públicos que el proyecto cita o usa para definir variables. Se copiaron el 29-nov-2026 desde la carpeta de descargas de Jorge (no se volvieron a descargar), para que el repo sea autocontenido. Para la prueba documental T15, `src/discontinuidad_2026/t15_documental.py` lee los tres archivos Excel de esta carpeta (control de cambios y diccionarios 2025/2026) y verifica la presencia de los PDF citados. Los anexos estadísticos que lee el resto del código están en `data/external/` (ver [`data/README.md`](../../data/README.md)).

| Archivo | Emisor | Qué es | Para qué se usa |
|---|---|---|---|
| `Recuadro_1.pdf` | Banco de la República | *Informe de Política Monetaria*, enero de 2026, Recuadro 1: "Posibles efectos macroeconómicos del aumento del salario mínimo" (Ávila-Montealegre, Grajales-Olarte, Ramos-Velosa y Ospina-Tejeiro), p. 45. | Cita externa Z01: el aumento contribuye con unos 200 pb a la inflación de 2026 en un modelo de equilibrio general. Es una contribución estimada por modelo, no una proyección. El "17,2 pp" del recuadro es el exceso del aumento sobre inflación + productividad, no el aumento real del mínimo. |
| `Diccionario de datos - GEIH 2025.xlsx` | DANE | Diccionario de variables de los microdatos GEIH 2025. | Definiciones de variables; comparación 2025 → 2026 (P3042, P3043, etc.). |
| `Diccionario de datos - GEIH 2026.xlsx` | DANE | Diccionario de variables de los microdatos GEIH 2026. | Ídem. |
| `FORMULARIO_GEIH.pdf` | DANE | Formulario GEIH, código DSO-GEIH-IDR-001, operativo de las etapas 2401–2412 (**2024**). | Comparación del cuestionario entre años (prueba documental T15). |
| `DSO-GEIH-IDR-001_v9_2026.pdf` | DANE | Formulario GEIH, versión 09, etapas 2601–2612 (**2026**). | Ídem: el formulario vigente en el periodo con discontinuidad. |
| `ManualRecoleccion-GEIH-2025.pdf` | DANE | Manual de recolección y conceptos básicos, CNT-GEIH-MOT-001 versión 55, etapas 2501–2512 (**2025**). | Conceptos y protocolo de recolección (capítulo de educación); comparación 2025 → 2026. |
| `CNT-GEIH_MOT-001_v56_2026.pdf` | DANE | Manual de recolección y conceptos básicos, versión 56, etapas 2601–2612 (**2026**). | Ídem. |
| `DSO-GEIH-FME-001-V11.pdf` | DANE | Ficha metodológica GEIH, versión 11 (14-jun-2023). Es la que publica el catálogo ANDA "GEIH 2026" (Materiales relacionados → Documentación técnica). | Diseño muestral (dos etapas, marco CNPV 2018), tamaño (~25.470 hogares/mes; ~315.000/año) y "Mantenimiento de la muestra": rotación anual de medidas de tamaño vecinas no encuestadas en ≥ 2 años y actualización del marco por recuento. Citada en el derecho de petición; T15 aún no la incorpora. |
| `CONTROL DE CAMBIOS FORMULARIO GEIH 2022-2026.xlsx` | DANE | Control de cambios del formulario GEIH 2022–2026 (hojas "Instructivo" y "Cambios Formulario"). | Verificar qué preguntas cambiaron entre 2025 y 2026 (T15). |

Notas:
- En Descargas había también `CONTROL DE CAMBIOS FORMULARIO GEIH.zip`, que trae una versión anterior del mismo control de cambios (septiembre de 2024). No se copió porque la versión 2022–2026 la contiene.
- La lectura detallada de estos documentos para la nota al DANE (páginas citadas, preguntas P3042/P3043) la hace el paquete DANE en `docs/dane_2026/`.
