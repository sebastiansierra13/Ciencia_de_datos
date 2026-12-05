# Talleres individuales de NoSQL y Machine Learning

**Johan Sebastian Sierra Torres · Código 202624818**  
Ciencia de Datos · Especialización en Inteligencia Artificial · UPTC

Desarrollo de las actividades 1 a 3 de [taller-nosql-ecommerce](https://github.com/jaen121/taller-nosql-ecommerce), del docente `jaen121`. Referencia revisada: commit `15c3fc6b9d0c9c29b1e905d2bc931cb06a810d4c`.

## Entrega individual

1. [40 consultas MongoDB](https://github.com/sebastiansierra13/Ciencia_de_datos/blob/main/Talleres_NoSQL_Ecommerce/individual/taller_consultas.mongodb.js).
2. [Taller supervisado en HTML](https://sebastiansierra13.github.io/Ciencia_de_datos/Talleres_NoSQL_Ecommerce/individual/Taller_nosql.html).
3. [Taller no supervisado en HTML](https://sebastiansierra13.github.io/Ciencia_de_datos/Talleres_NoSQL_Ecommerce/individual/Taller_ML_no_supervisado.html).

El PDF con portada y tres hipervínculos está en `entrega/Entrega_Talleres_Individuales.pdf`.

## Estructura

```text
Talleres_NoSQL_Ecommerce/
├── individual/
│   ├── taller_consultas.mongodb.js      # 40 consultas desarrolladas
│   ├── Taller_nosql.ipynb              # Supervisado, ejecutado
│   ├── Taller_nosql.html               # Exportación con resultados
│   ├── Taller_ML_no_supervisado.ipynb   # No supervisado, ejecutado
│   ├── Taller_ML_no_supervisado.html    # Exportación con resultados
│   ├── app_supervisado.py              # Aplicación del taller 2
│   └── dss_no_supervisado.py            # DSS del taller 3
├── src/                               # Lectura, preparación y consultas probadas
├── scripts/                           # Extracción, ejecución, exportación y controles
├── modelos/                           # Pipelines entrenados y metadatos
├── resultados/                        # Métricas, validaciones y figuras agregadas
├── entrega/                           # PDF final individual
├── grupal/                            # Solo estructura reservada
│   ├── notebooks/.gitkeep
│   └── app/.gitkeep
├── datos_locales/                      # Instantánea privada, ignorada por Git
├── .env                               # Credencial local, ignorada por Git
├── .env.example                       # Configuración sin credenciales reales
├── requirements.txt
├── requirements-lock.txt
└── index.html                         # Acceso a los tres entregables
```

Las aplicaciones dentro de `individual/` corresponden a las secciones de Streamlit de los notebooks del docente. No se implementa la actividad 4 ni los proyectos del PDF grupal.

## Preparar el entorno

Entorno usado: Python 3.13. Desde esta carpeta, en PowerShell:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

Si prefieres instalar las dependencias principales sin fijar todas las versiones, usa `requirements.txt`. Copia `.env.example` como `.env` y configura la URI de solo lectura facilitada por el docente. Nunca publiques `.env` ni pegues la URI en notebooks, capturas o informes. La configuración local de esta entrega ya está preparada.

## Reproducir los tres talleres

```powershell
# Lectura de las 1.500 órdenes a una instantánea local con huella SHA-256.
& .\.venv\Scripts\python.exe scripts/extraer_datos.py
# Verificación real de las 40 consultas y generación de su archivo JavaScript.
& .\.venv\Scripts\python.exe scripts/validar_consultas.py
# Ejecutar los dos notebooks desde kernels limpios y exportar HTML.
& .\.venv\Scripts\python.exe scripts/ejecutar_notebooks.py
# Verificación de inferencia y formularios de las aplicaciones individuales.
& .\.venv\Scripts\python.exe scripts/verificar_entrega.py
```

`crear_notebooks.py` reconstruye los notebooks desde sus fuentes; úsalo solo si quieres descartar las salidas existentes y regenerarlos antes de ejecutarlos. Ambos notebooks comparten la instantánea y registran su fecha UTC y huella. Los resultados públicos no incluyen documentos completos de clientes.

### Taller 1 en MongoDB for VS Code

Conecta la extensión a la URI de tu `.env`, abre `individual/taller_consultas.mongodb.js` y ejecuta como MongoDB Playground. `CONSULTA = 0` ejecuta las cuarenta; cambia el número a 1-40 para obtener una sola. El objeto final `resultados` contiene sus salidas. Las pruebas Python ejecutan exactamente los mismos filtros y pipelines que se exportan a JavaScript. Se requiere MongoDB 5.2 o posterior por las funciones analíticas utilizadas; se verificó en MongoDB Atlas 8.0.

**Convenciones explícitas:**

- Cuando se piden órdenes válidas, se excluyen `Cancelada` y `Devuelta`. Las consultas 16 y 22 excluyen únicamente canceladas, tal como dice su enunciado. Los ingresos brutos de la 23 incluyen todos los estados. La 29 usa órdenes entregadas y calcula entrega media una vez por orden/categoría.
- Fechas en UTC. El primer trimestre es `[2026-01-01, 2026-04-01)`. Los precios con `$` se convierten con tratamiento explícito de errores y nulos. Las consultas descriptivas por pago conservan las categorías originales de la base.
- La consulta 31 rellena meses intermedios sin ventas con cero. Su promedio móvil incluye el mes actual y los dos anteriores; al inicio usa los meses disponibles.
- La 33 aplica una regla RFM académica: Alto exige recency <=90, frecuencia >=3 y gasto al menos igual al promedio por cliente; Medio exige recency <=180 y frecuencia >=2; el resto es Bajo. La referencia es la última compra válida observada, no la fecha del equipo.
- La 35 elimina referencias repetidas dentro de una orden y cuenta cada par una sola vez. La 37 usa cola superior, z >2,5; montos ausentes se etiquetan sin monto válido.
- La 39 informa correlación de Pearson entre descuento y unidades por línea de venta, por producto. Cero varianza o evidencia insuficiente producen `null`. Los descuentos negativos son sobreprecios. Esta asociación no estima elasticidad causal.
- La 40 conserva todos los clientes. Las tasas usan todas sus órdenes; gasto y ticket usan compras válidas. Un cliente sin compras válidas tiene `churn_flag=null`, porque no existe una última compra para medir recency. La bandera no se utiliza como objetivo del taller 2.

### Taller 2 supervisado

Predice `estado` con Random Forest, regresión logística y Gradient Boosting, frente a una línea base. Usa un holdout agrupado por cliente y validación de tres folds, también agrupados. La selección usa F1 macro de validación. Imputación, codificación y escala se aprenden dentro del pipeline. Se normalizan `TC`/`tarjeta_credito` a `Tarjeta` y `pse` a `PSE` con reglas fijas. No se eliminan órdenes diferentes por tener características iguales. Se excluyen entrega realizada y reseña para evitar información futura.

**Resultado observado:** Random Forest fue seleccionado por validación. En las 298 órdenes de prueba obtuvo exactitud 28,52 % y F1 macro 0,284; la línea base tuvo exactitud 33,56 % y F1 macro 0,168. La mejora de F1 macro no implica superar la exactitud de la línea base. La capacidad predictiva es limitada y no se presenta el modelo como listo para uso comercial. Se separaron 237 clientes de entrenamiento y 62 de prueba, sin compartir clientes.

### Taller 3 no supervisado

Compara k=2-8 con inercia, silueta y estabilidad entre semillas. Conserva k=4 por especificación y lo contrasta con el mejor candidato por silueta. Entrena Isolation Forest con contaminación 0,05, grafica PCA y documenta perfiles en unidades originales. Es análisis retrospectivo de órdenes, no segmentación personal ni detección validada de fraude. El mes ordinal y las banderas binarias tienen limitaciones de representación que se explican en el notebook.

**Resultado observado:** el máximo de silueta correspondió a k=2. Para el k=4 requerido, la silueta fue 0,254; Isolation Forest marcó 75 órdenes atípicas y el plano PCA explicó 75,53 % de la varianza escalada. Los números de segmento son arbitrarios y el 5 % marcado resulta del umbral configurado.

## Ejecutar las aplicaciones individuales

```powershell
& .\.venv\Scripts\python.exe -m streamlit run individual/app_supervisado.py
& .\.venv\Scripts\python.exe -m streamlit run individual/dss_no_supervisado.py
```

Ejecuta una a la vez o usa puertos diferentes. Cargan artefactos locales y no reentrenan ni alteran MongoDB. GitHub Pages aloja los HTML, no ejecuta Streamlit.

## Referencias

- [Repositorio y enunciados del docente](https://github.com/jaen121/taller-nosql-ecommerce).
- [MongoDB: funciones de ventana](https://www.mongodb.com/docs/manual/reference/operator/aggregation/setwindowfields/).
- [Scikit-learn: prevención de fuga de información](https://scikit-learn.org/stable/common_pitfalls.html).
- [Scikit-learn: StratifiedGroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html).
