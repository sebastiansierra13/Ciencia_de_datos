# Taller de Analítica Predictiva en Salud

Desarrollo académico de cinco fases: extracción SELECT desde Neon, EDA, limpieza,
entrenamiento de tres modelos y aplicación Streamlit. Las explicaciones, gráficos,
decisiones y resultados están en **taller_salud.ipynb**, único notebook de entrega.

## Preparar el entorno

Entorno validado con Python 3.13.2. Las versiones usadas están fijadas en requirements.txt.
Desde la raíz del proyecto:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configura `DATABASE_URL_ESTUDIANTE` en el entorno o en `.env`, usando `.env.example`
como referencia. El `.env` local ya está configurado y está excluido de Git. No copies
su contenido a informes. La conexión exige SSL y transacciones de solo lectura; no
modifica tablas ni permisos. La credencial original del profesor debería rotarse con
su responsable por haber estado incrustada en el repositorio de origen.

## Ejecutar el taller y entrenar

```powershell
& .\.venv\Scripts\python.exe -m notebook taller_salud.ipynb
```

Selecciona **Taller Salud (.venv)**, reinicia el kernel y ejecuta las celdas en orden.
Se generan `modelos/modelo_citas.joblib`, `modelo_riesgo.joblib`, `modelo_costo.joblib`
y `modelos/metricas.json`. Las figuras quedan dentro del notebook. Los microdatos
permanecen en memoria: no muestres ni exportes filas de pacientes.

Para activar el entorno opcionalmente: `.\.venv\Scripts\Activate.ps1`. Si PowerShell
lo bloquea, usa directamente el intérprete como en los comandos anteriores.

## Ejecutar y demostrar Streamlit

```powershell
& .\.venv\Scripts\python.exe -m streamlit run app.py
```

Abre http://localhost:8501. El Monitor de Citas en Vivo consulta resúmenes actuales de Neon
por estado y fecha; pulsa **Actualizar monitor** para volver a consultar. Para predecir,
selecciona cancelación, riesgo o costos; completa el formulario
y pulsa su botón. Hay tres ejemplos sintéticos por modelo al final del notebook.
La aplicación carga los pipelines sin entrenarlos y no muestra registros de pacientes.
Detén el servidor con Ctrl+C en la terminal donde lo iniciaste.

## Archivos necesarios y limitaciones

- `taller_salud.ipynb`: instrucciones originales, soluciones y resultados ejecutados.
- `salud_datos.py`: conexión SELECT y consulta consolidada.
- `salud_modelos.py`: limpieza, pipelines, transformador serializable y validación de entradas.
- `app.py`, `modelos/`: interfaz e inferencia con los tres pipelines.
- `erd_modelo_referencia.png`, `requirements.txt`: diagrama y dependencias.

La cancelación tiene capacidad predictiva limitada (AUC 0,571). El riesgo es una
clasificación académica, no un diagnóstico. Los costos se estiman al cierre de atención,
usando duración realizada; la divisa no está declarada en la base. Los valores negativos
estimados se informan fuera de dominio. Consulta las métricas completas y sus líneas base
en el notebook y `modelos/metricas.json`. No se publicaron datos ni credenciales en GitHub.
