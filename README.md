# BASE-DATOS-AVANZ.-Y-BIG-DATA — DataSalud Perú (`CIIN1021P`)

**Grupo:** Los Unidos  
**Curso:** Base de Datos Avanzadas y Big Data (`CIIN.1021P`) — Universidad Privada del Norte (UPN)  
**Contexto:** Sistema integrado de base de datos segura, automatizada e inteligente para la gestión del ciclo de vida de los datos abiertos del MINSA (Dengue e IRA) con enfoque en la **DIRESA La Libertad**.  

## Integrantes

- **Rodrigo Alexander Peña Hernández** (`N00485563@UPN.PE`)
- **Ariel Mauricio De La Cruz Cisneros** (`N00483014@UPN.PE`)
- **Joel Anthony Colque Perez** (`N00478336@UPN.PE`)
- **Piether Anyelo Aquije Rosas** (`N00469303@UPN.PE`)

## Estructura del Repositorio

- `Scripts/sql/` — Scripts SQL de automatización, seguridad, respaldos, índices, modelo dimensional y pruebas (`DW_DataSalud_LaLibertad.sql`, `Procedures BD.sql`, `Scripts de prueba.sql`).
- `Scripts/` — Scripts en Python para limpieza, carga, ETL y procesamiento (`cargar_a_sql.py`, `limpiar_datos.py`, `nuevo.py`), además de scripts de operaciones NoSQL (`vigilancia_salud.casos_epidemiologicos`).
- `BigData/` — Notebook `Analisis_BigData_MINSA.ipynb` con procesamiento en PySpark (DataFrames y SparkSQL).
- `dashboard/` — Archivo `Dashboard_DIRESA.pbix` de Power BI Desktop con los KPIs, gobernanza y operaciones OLAP (*drill-down* y *slice & dice*).
- `docs/` — Documentación del proyecto e informe final (`INFORME BASE DE DATOS.docx`).
- `Datasets/` — Referencia a los conjuntos de datos abiertos descargados del MINSA (evitar versionar archivos comprimidos pesados, archivos `.csv` o respaldos `.rar`/`.bak` en Git).

## Fuentes de Datos (MINSA — Datos Abiertos)

- **Vigilancia Epidemiológica de Dengue (2000–2025):** https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue
- **Vigilancia Epidemiológica de Infecciones Respiratorias Agudas - IRA (2000–2025):** https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-infecciones-respiratorias-agudas-ira

## Descompresión de los Datasets (`Datasets.rar`)

Los archivos originales del MINSA vienen comprimidos en `Datasets.rar`. Para extraerlos en tu entorno local antes de ejecutar los scripts de limpieza, ETL o PySpark:

### 1. En Windows (Explorador / WinRAR / 7-Zip)
- Ubica `Datasets.rar` dentro de tu carpeta local del proyecto.
- Haz clic derecho sobre `Datasets.rar` y selecciona **Extraer aquí** o **Extraer en `Datasets\`** (usando WinRAR, 7-Zip o la herramienta de compresión disponible).

> **Nota:** Se recomienda mantener los archivos `.csv` descomprimidos y el archivo `Datasets.rar` fuera del control de versiones de Git (o excluidos mediante `.gitignore`) para evitar subir archivos pesados al repositorio.

## Herramientas Requeridas (Gratuitas / Código Abierto)

- Microsoft SQL Server / SQL Server Management Studio (SSMS)
- Python 3.x con `pandas`
- MongoDB Community / Atlas y `mongosh`
- Apache Spark / PySpark (Google Colab o entorno local)
- Power BI Desktop

> **Justificación de herramientas:** Todas las herramientas empleadas en el proyecto son gratuitas o de código abierto. Si el equipo incorpora alguna herramienta o utilidad adicional no listada arriba durante la ejecución o sustentación, se dejará constancia aquí indicando su carácter gratuito/open source y el motivo de su elección.

## Orden de Ejecución

1. Descomprimir `Datasets.rar` en el directorio de trabajo local y verificar las rutas de los archivos `.csv` del MINSA.
2. Ejecutar los scripts SQL en `Scripts/sql/` para crear objetos de automatización, auditoría, roles de seguridad, políticas de respaldo/restauración, índices y modelo dimensional, validando con el script de pruebas.
3. Ejecutar los scripts en Python de `Scripts/` (`limpiar_datos.py`, `cargar_a_sql.py`, `nuevo.py`) ajustando las rutas de los archivos CSV descargados del MINSA.
4. Ejecutar las operaciones CRUD en MongoDB (`vigilancia_salud.casos_epidemiologicos`) desde `mongosh`.
5. Abrir y ejecutar `BigData/Analisis_BigData_MINSA.ipynb` en Google Colab o entorno con PySpark.
6. Abrir `dashboard/Dashboard_DIRESA.pbix` en Power BI Desktop conectado al Data Warehouse y verificar los KPIs y operaciones OLAP.

## Matriz de Trazabilidad del Proyecto (`[1.9]`)

| Logro del curso / Bloque | Tema del sílabo | Paso de práctica de campo | Sección del entregable | Criterio de rúbrica / Componente de evaluación |
| :--- | :--- | :--- | :--- | :--- |
| Relevamiento, supuestos y articulación curricular | Tema 1: Fundamentos avanzados de bases de datos relacionales | Paso 1 y Paso 8 | `[1.1]` y `[1.9]` | EP (Definición del reto, planificación, riesgos y articulación curricular — 20 pts) / EF (`[1.1]` y `[1.9]`) |
| Automatización y control transaccional | Tema 2: Automatización y control transaccional en bases de datos | Paso 2 | `[1.2]` | EF: Automatización con objetos de base de datos y justificación de diseño (2 pts) |
| Seguridad, rendimiento y cumplimiento normativo | Tema 3: Administración, seguridad y rendimiento de bases de datos | Paso 3 | `[1.3]` | EF: Seguridad, cumplimiento normativo y análisis de consecuencias sobre los afectados (2 pts) |
| Integración SQL–NoSQL y decisión arquitectónica | Tema 4: Nuevos paradigmas en el manejo de datos | Paso 4 | `[1.4]` | EF: Dominio individual y defensa de decisiones técnicas con manejo de alternativas descartadas (6 pts) |
| Data Warehouse (Kimball) y procesos ETL | Tema 5: Inteligencia de negocios y modelado de datos | Paso 5 | `[1.5]` | EF: Data Warehouse, ETL y justificación metodológica (Kimball vs. Inmon) (2 pts) |
| Dashboard BI, KPIs y análisis OLAP | Tema 6: Análisis y visualización de datos empresariales | Paso 6 | `[1.6]` | EF: Claridad, estructura de la exposición y comunicación de resultados con soporte en datos (6 pts) |
| Análisis Big Data con Spark y escalabilidad | Tema 7: Ecosistema Big Data y análisis con Spark | Paso 7 | `[1.7]` | EF: Dominio individual y comunicación de resultados con soporte en datos (6 pts) |
| Ética profesional, repositorio y trazabilidad | Tema 1 / Integración general (Código de Ética CIP) | Paso 8 | `[1.8]` y `[1.9]` | EF: Argumentación ética sobre consecuencias e impacto sobre los afectados (2 pts) + `[1.9]` |