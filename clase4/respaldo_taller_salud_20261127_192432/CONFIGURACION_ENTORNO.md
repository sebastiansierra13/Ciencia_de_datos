# Configuración del entorno del taller de salud

Fecha de preparación: 27 de noviembre de 2026 (America/Bogota).

**Actualización posterior — Fase 1 completada:** `taller_salud.ipynb` contiene ahora 41 celdas: las 32 originales (con los dos ejercicios de Fase 1 completados) y nueve celdas de explicación y validación. La conexión y Fase 1 quedaron ejecutadas, con una extracción en memoria de 1.000 filas y 31 columnas; las fases 2–5 se conservaron intactas. Los resultados y las explicaciones están en el notebook. El resto de este documento registra el estado histórico de la preparación inicial, anterior a esa ejecución. Para continuar en un kernel nuevo hay que ejecutar la conexión y Fase 1 para reconstruir `df_raw`; las salidas guardadas no conservan ese DataFrame en memoria.

## Proyecto

- Ruta: `C:\Users\sebas\OneDrive\Escritorio\Ciencia de Datos\clase4\taller_salud`.
- Origen: https://github.com/jaen121/taller-analitica-salud
- Commit inicial: `b1f68d6`.
- Clonado directamente en la carpeta de trabajo, inicialmente vacía.
- Git: 2.48.1.windows.1. Python: 3.13.2 de 64 bits; cumple el requisito Python >= 3.10.
- Entorno: `.venv`, sin instalaciones de paquetes globales ni cambios de política de PowerShell.

## Archivos y alcance

```text
taller_salud/
  README.md                       Instrucciones originales
  requirements.txt                Ocho dependencias del profesor
  taller_salud.ipynb               Cuaderno original: 32 celdas, cinco fases
  erd_modelo_referencia.png        Modelo de las seis entidades
  .gitignore                      Reglas originales y exclusiones locales
  .vscode/settings.json           Intérprete predeterminado del proyecto
  .venv/                          Entorno local, ignorado por Git
  .tmp/                           Comprobaciones locales, ignoradas por Git
  CONFIGURACION_ENTORNO.md         Este documento
```

El notebook tiene 17 marcadores TODO. No se completaron actividades ni se ejecutaron sus celdas. El README, los requisitos y el notebook se conservaron intactos. No se entrenaron modelos, generaron datasets ni hicieron publicaciones o push.

`app.py` todavía no existe: la celda de la actividad 5.2 lo genera. Su plantilla tiene pendientes de widgets, carga de modelos y predicciones. La actividad 5.1 prevé guardar en la raíz `modelo_citas.joblib`, `modelo_riesgo.joblib` y `modelo_costo.joblib`. Estos archivos aún no existen y requieren completar el taller.

## Activar y comprobar el entorno

Desde PowerShell:

```powershell
Set-Location -LiteralPath 'C:\Users\sebas\OneDrive\Escritorio\Ciencia de Datos\clase4\taller_salud'
.\.venv\Scripts\Activate.ps1
python -c "import sys; print(sys.executable)"
```

El resultado debe apuntar a `.venv\Scripts\python.exe`. Si PowerShell bloquea la activación, usa directamente el intérprete, sin cambiar la política:

```powershell
& .\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

Alternativa desde CMD, ubicado en la raíz: `.venv\Scripts\activate.bat`.

## Dependencias

Se ejecutó la instalación dentro del entorno:

```powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt notebook
```

Los requisitos del profesor son `psycopg2-binary`, `sqlalchemy`, `python-dotenv`, `pandas`, `numpy`, `scikit-learn`, `streamlit` e `ipykernel`. `joblib`, utilizado en la fase 5, se instala como dependencia de scikit-learn. Se añadió `notebook` para ofrecer una interfaz Jupyter local; incorpora `nbformat` para validar el cuaderno. No se añadieron matplotlib ni seaborn: no se importan en el notebook actual ni en la plantilla de la aplicación.

Versiones instaladas y verificadas mediante importación:

| Biblioteca | Versión |
| --- | --- |
| psycopg2-binary | 2.9.13 |
| SQLAlchemy | 2.1.9 |
| python-dotenv | 1.2.4 |
| pandas | 3.1.1 |
| numpy | 2.5.5 |
| scikit-learn | 1.9.1 |
| streamlit | 1.67.0 |
| ipykernel | 7.4.0 |
| joblib | 1.6.0 |
| notebook | 7.6.5 |
| nbformat | 5.11.1 |

Para consultar todas las dependencias transitivas: `& .\.venv\Scripts\python.exe -m pip list`. Los requisitos del profesor no fijan versiones; una instalación futura puede resolver versiones distintas.

## Abrir el notebook e iniciar la fase 1

```powershell
Set-Location -LiteralPath 'C:\Users\sebas\OneDrive\Escritorio\Ciencia de Datos\clase4\taller_salud'
& .\.venv\Scripts\python.exe -m notebook taller_salud.ipynb
```

Selecciona el kernel **Taller Salud (.venv)**. En un editor compatible, abre `taller_salud.ipynb`, pulsa Seleccionar kernel y elige ese kernel o el intérprete `.venv\Scripts\python.exe`. `.vscode/settings.json` fija ese intérprete como predeterminado para editores compatibles.

Se registraron dos especificaciones que apuntan al mismo intérprete: `taller-salud` en el catálogo del usuario y `python3` dentro de `.venv`. Esta última coincide con el nombre que ya trae el notebook y permite abrirlo sin editar sus metadatos. Para volver a registrar el kernel si se mueve la carpeta:

```powershell
& .\.venv\Scripts\python.exe -m ipykernel install --user --name taller-salud --display-name 'Taller Salud (.venv)'
& .\.venv\Scripts\python.exe -m ipykernel install --sys-prefix --name python3 --display-name 'Taller Salud (.venv)'
```

Lee la introducción y el diagrama; revisa y ejecuta únicamente la celda de la sección **0. Configuración del Entorno y Conexión Segura**. Después empieza **FASE 1**, actividad **1.1: Conteo general de registros por tabla**. La actividad 1.2 contiene un JOIN pendiente. No uses Ejecutar todo: las fases siguientes requieren completar y revisar sus TODO y la fase 5 escribe `app.py`.

Las cinco fases son: consultas SQL y extracción; exploración (EDA); limpieza y transformación (ETL); entrenamiento de los tres modelos; despliegue con Streamlit.

## Conexión Neon y protección de credenciales

La celda de configuración llama a `load_dotenv()` y consulta `DATABASE_URL_ESTUDIANTE`. Si no está definida, usa el valor de respaldo que ya incluye el notebook del profesor. No había variable definida ni archivo `.env` local al preparar el proyecto. La URL se adapta al controlador `postgresql+psycopg2` para SQLAlchemy. La plantilla futura de `app.py` también utiliza esta configuración.

No se copiaron credenciales a archivos nuevos ni se imprimieron URLs o contraseñas. La comprobación local extrae la configuración en memoria, sin ejecutar la celda. Exige SSL, limita a 15 segundos el establecimiento de conexión y establece transacciones de solo lectura mediante `psycopg2.set_session(readonly=True)`. Utiliza `SELECT 1`, lecturas de catálogos de permisos y `SHOW transaction_read_only`; no consulta registros clínicos ni intenta escrituras para probar restricciones. Esta configuración de prueba no modifica la celda original ni la configuración persistente de PostgreSQL.

Resultado: conexión exitosa como `estudiante`; `SELECT 1` devolvió 1 y `transaction_read_only` devolvió `on`. Las seis tablas de `public` existen y permiten SELECT, sin permisos de INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES o TRIGGER, ni permisos de escritura por columna. El usuario no es superusuario, no puede crear bases, roles o esquemas, no tiene bypass RLS ni roles elevados efectivos detectados.

Alcance: se confirma acceso de lectura sobre las tablas del taller. El rol conserva permiso TEMP de base de datos para tablas temporales; no se afirma que carezca de toda capacidad de escritura temporal o de cualquier capacidad indirecta mediante funciones. No se crearon objetos ni se intentaron operaciones de escritura.

Tablas esperadas: `especialidades`, `consultorios`, `medicos`, `pacientes`, `citas`, `historiales_clinicos`. Diagrama: `erd_modelo_referencia.png`.

`.gitignore` conserva las reglas originales y excluye `.venv/`, `.env`, variantes `.env.*`, claves privadas, `.streamlit/secrets.toml`, checkpoints de Jupyter, cachés, logs y archivos temporales. La credencial de respaldo ya forma parte del notebook original del profesor; las exclusiones no eliminan secretos que ya estén versionados. No se publicará este contenido.

## Streamlit (cuando se complete la fase 5)

Una vez generados `app.py` y los tres modelos:

```powershell
& .\.venv\Scripts\python.exe -m streamlit run app.py
```

Abre la dirección local que muestre Streamlit; detén el servidor con Ctrl+C. Este comando no puede iniciar todavía la aplicación del taller porque `app.py` es un resultado pendiente de la fase 5.

## Resultados de validación

| Comprobación ejecutada | Resultado |
| --- | --- |
| Git y remoto | Git funciona; origen y commit verificados |
| Python y pip | Python 3.13.2, pip funcional; intérprete dentro de `.venv` |
| Instalación | Finalizó correctamente dentro de `.venv` |
| Conflictos de dependencias | `pip check`: No broken requirements found |
| Importaciones | Las once bibliotecas de la tabla anterior importan correctamente |
| Notebook | `nbformat.validate` y análisis de sintaxis de las celdas correctos; 32 celdas |
| Integridad del material | `git diff --exit-code` sin cambios en notebook, README y requirements |
| Integridad del notebook | `git hash-object` coincide con el blob HEAD: `291622eec932b5d3d34460710199b8884f084a90` |
| Kernel | Ambas especificaciones apuntan al Python de `.venv`; ejecución de prueba con importaciones correcta |
| Apertura Jupyter | Servidor temporal local: interfaz del cuaderno HTTP 200 y API del notebook HTTP 200 con 32 celdas válidas |
| PostgreSQL | Conexión y consulta de lectura correctas; permisos descritos arriba |
| Exclusiones Git | `git check-ignore` confirmó entorno, `.env`, secretos Streamlit, checkpoints y `.tmp` |

La prueba del kernel ejecutó solamente importaciones y una comprobación del intérprete en un kernel nuevo; no ejecutó celdas del notebook. El servidor y el kernel de prueba se cerraron al finalizar. La prueba HTTP verifica que Jupyter sirve y carga el notebook; no constituye una inspección visual en navegador.

## Incidencias y soluciones

- La primera conexión de comprobación envió `statement_timeout` entre las opciones de inicio. El pool de Neon rechazó ese parámetro. Se retiraron las opciones de inicio y se estableció el modo de solo lectura mediante el controlador; la nueva prueba fue exitosa. No hubo cambios en el notebook ni en el servidor de base de datos.
- Git para Windows convirtió LF a CRLF durante el clonado. Una comparación binaria directa difiere por esos finales de línea. La comparación normalizada y el hash de Git confirman que el notebook conserva su contenido original.
- No se encontraron conflictos de paquetes ni errores de sintaxis. `app.py` y los modelos ausentes son resultados previstos para la fase 5, no errores de instalación.
- No fue necesario modificar la política de ejecución de PowerShell. Todos los comandos de instalación y prueba usaron directamente `.venv\Scripts\python.exe`.
