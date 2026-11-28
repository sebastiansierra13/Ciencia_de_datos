# Ciencia de Datos · UPTC

Portal interactivo de proyectos, notebooks, datos y resultados de Ciencia de Datos.

**[Abrir el portal](https://sebastiansierra13.github.io/Ciencia_de_datos/)**

## Proyectos

| Ruta | Contenido | Entrada |
| --- | --- | --- |
| Fundamentos | Limpieza en R y exploración con Python | [R Markdown](PROYECTO1.Rmd) · [Notebook de clase 2](clase2/Archivo_clase.ipynb) |
| Brecha digital | ECV 2025: uso de internet por edad, sexo y departamento | [Informe HTML](Tarea1/ECV2025_Brecha_Digital/PROYECTO_ECV2025.html) · [Documentación](Tarea1/ECV2025_Brecha_Digital/README.md) |
| Energía | Preparación de datos de consumo de la sede Duitama | [Notebook](clase3/notebooks/taller_preparacion_datos.ipynb) · [Documentación](clase3/README.md) |
| Salud | Cancelación de citas, riesgo y costos de atención | [Notebook](clase4/taller_salud/taller_salud.ipynb) · [Aplicación y documentación](clase4/taller_salud/README.md) |

La carpeta `clase4/respaldo_taller_salud_20261127_192432` conserva material histórico. El proyecto de salud vigente es `clase4/taller_salud`.

## Qué permite la web

- Buscar recursos por nombre, ruta, tema o extensión y filtrar por proyecto y formato.
- Abrir informes, leer notebooks con código desplegable y figuras guardadas, descargar originales y acceder a GitHub o Colab.
- Consultar vistas previas de CSV, documentos, código, métricas e imágenes.
- Comparar el uso de internet por grupo de edad, departamento y sexo; cambiar entre uso diario y cualquier uso.
- Explorar el consumo energético medio por hora y dependencia, calculado desde el CSV preparado.
- Comparar las métricas de los tres modelos de salud con sus líneas base.

El portal usa HTML, CSS y JavaScript sin compilación. Los gráficos parten de los resultados locales; no conectan con bases de datos. GitHub Pages sirve archivos estáticos: para ejecutar Python, R o Streamlit, sigue el README del proyecto correspondiente. Las vistas de notebooks muestran explicaciones, código y figuras; consulta las salidas de texto y tablas en los originales.

## Ver el sitio localmente

Desde la raíz del repositorio:

```sh
python -m http.server 8000
```

Abre http://localhost:8000. No se necesita instalar dependencias para consultar la web ya generada.

## Actualizar el catálogo y los resultados

Después de añadir o modificar archivos de los proyectos:

```sh
python -m pip install Markdown
python scripts/build_portal.py
node --check assets/app.js
git add .
git commit -m "Actualizar contenidos y portal"
git push
```

El generador respeta los `.gitignore`, actualiza `assets/data.js`, calcula los promedios del dataset energético y genera las vistas de lectura en `notebooks/`. No ejecuta los notebooks ni reentrena modelos. Los datos de ECV provienen de `RESULTADOS/tablas/` y las métricas de salud de `modelos/metricas.json`.

## GitHub Pages

Fuente de publicación: rama `main`, carpeta `/ (root)`, **Deploy from a branch**. `.nojekyll` permite servir directamente los archivos. Cada push a `main` actualiza la publicación. No hace falta un servicio de pago ni un servidor Python para el portal.

## Datos y configuración local

Se excluyen credenciales `.env`, entornos virtuales, cachés, sesiones, temporales y microdatos ECV. Se publican tablas agregadas y gráficos. Las credenciales que aparecían en un notebook histórico se reemplazaron por marcadores; configura tus propias variables de entorno según `.env.example`.

Las cifras de brecha digital son estimaciones ponderadas de la población cubierta por la encuesta, sin intervalos de confianza. Los modelos de salud son ejercicios académicos y sus limitaciones se presentan junto a las métricas.
