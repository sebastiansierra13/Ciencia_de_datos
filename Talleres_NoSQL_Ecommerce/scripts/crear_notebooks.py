"""Construye los dos notebooks individuales con código, explicaciones y conclusiones."""
from pathlib import Path
from textwrap import dedent
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]


def md(text):
    return nbf.v4.new_markdown_cell(dedent(text).strip())


def code(text):
    return nbf.v4.new_code_cell(dedent(text).strip())


BOOT = '''
from pathlib import Path
import sys, json, warnings
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p / 'src/datos.py').exists())
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
from IPython.display import display, Markdown
from src.datos import cargar, caracteristicas, guardar_json, guardar_figura
SEED = 42
sns.set_theme(style='whitegrid', palette='deep')
plt.rcParams.update({'figure.dpi': 110, 'axes.titlesize': 12, 'axes.labelsize': 10})
raw, metadata = cargar()
print('Fuente:', metadata['fuente'])
print('Extracción UTC:', metadata['fecha_extraccion_utc'])
print('Colecciones:', metadata['conteos'])
print('SHA-256 de la instantánea:', metadata['sha256_instantanea'])
print('Dimensiones de órdenes:', raw.shape)
assert len(raw) == metadata['conteos']['ordenes']
assert raw['_id'].is_unique, 'La instantánea debe contener una fila por orden.'
features = caracteristicas(raw)
'''


def supervisado():
    return [
        md('''
        # Taller 2. Modelos supervisados con MongoDB
        **Johan Sebastian Sierra Torres · Código 202624818**  
        **Fase 1: trabajo individual · Ciencia de Datos · UPTC**

        **Pregunta:** ¿se puede predecir el estado final de una orden (Entregada,
        Cancelada o Devuelta) con información disponible al crear el pedido?

        Se desarrollan las actividades de conexión, cuatro consultas, EDA,
        preparación, comparación de Random Forest y regresión logística, un tercer
        modelo Gradient Boosting, persistencia e interfaz individual de Streamlit.
        La fuente es [el material del docente](https://github.com/jaen121/taller-nosql-ecommerce),
        commit `15c3fc6b9d0c9c29b1e905d2bc931cb06a810d4c`.

        **Mejoras metodológicas respecto a la plantilla:** la imputación y el escalado
        se aprenden dentro de los folds; la prueba separa clientes; la selección de
        modelo usa validación y no la prueba. Se excluyen del pronóstico la duración
        de entrega y la reseña, conocidas después del resultado. No se muestran nombres,
        correos, identificadores de clientes ni documentos completos.
        '''),
        md('''
        ## 1. Conexión, extracción y trazabilidad
        `src/datos.py` utiliza `MongoClient`, lee `MONGODB_URI` del `.env` y ejecuta
        `find` sobre `ecommerce_taller.ordenes`; cierra la conexión al terminar.
        La primera ejecución crea una instantánea local ignorada por Git.
        Las siguientes usan esa misma instantánea para que ambos talleres estudien
        el mismo conjunto. Para renovarla ejecuta `scripts/extraer_datos.py`.
        No se presupone el número de filas: se registra y verifica el conteo real.
        '''), code(BOOT),
        md('''
        ## 2. Cuatro consultas de lectura
        Se ejecutan contra MongoDB, con proyecciones acotadas. La consulta d convierte
        la consulta b en DataFrame; su filtro no limita el conjunto usado después
        para entrenar. Los resultados publicados son resúmenes y campos operativos.
        '''), code('''
        from src.datos import cliente
        import os
        with cliente() as client:
            db = client[os.environ.get('MONGODB_DATABASE', 'ecommerce_taller')]
            # a) Filtro, proyección y límite: cinco entregadas.
            a = list(db.ordenes.find({'estado': 'Entregada'},
                {'_id': 0, 'estado': 1, 'total_orden': 1, 'tiempo_entrega_dias': 1}).limit(5))
            # b) Operadores de comparación y pertenencia.
            filtro_b = {'tiempo_entrega_dias': {'$gt': 7}, 'estado': {'$in': ['Entregada', 'Cancelada']}}
            b = list(db.ordenes.find(filtro_b,
                {'_id': 0, 'estado': 1, 'tiempo_entrega_dias': 1, 'total_orden': 1}))
            # c) Agregación por estado, con tiempo de entrega positivo.
            c = list(db.ordenes.aggregate([
                {'$match': {'tiempo_entrega_dias': {'$gt': 0}}},
                {'$group': {'_id': '$estado', 'ordenes': {'$sum': 1}, 'total_promedio': {'$avg': '$total_orden'}}},
                {'$sort': {'ordenes': -1}}
            ]))
        print('a) Primeras cinco órdenes entregadas (campos operativos):')
        display(pd.DataFrame(a))
        print('b) Coincidencias:', len(b))
        print('c) Resumen por estado:')
        display(pd.DataFrame(c).rename(columns={'_id': 'estado'}))
        # d) DataFrame y EDA del subconjunto b.
        df_consulta = pd.DataFrame(b)
        print('d) Dimensiones:', df_consulta.shape)
        display(df_consulta.groupby('estado').agg(ordenes=('estado', 'size'),
            entrega_promedio=('tiempo_entrega_dias', 'mean'), monto_promedio=('total_orden', 'mean')).round(2))
        '''),
        md('''
        ## 3. Calidad de datos y análisis exploratorio
        La unidad es la **orden**, no el cliente. Dos órdenes distintas con variables
        idénticas no se eliminan como duplicados: podrían ser compras legítimas.
        Se valida la unicidad de `_id`. Los faltantes numéricos permanecen como NaN
        hasta el ajuste del pipeline. Montos o días negativos/no finitos se marcan
        ausentes mediante reglas fijas; no se aprenden umbrales de la prueba.
        `cantidad_items` es el número de líneas del arreglo, no la suma de unidades.
        La divisa del dataset no se presume.
        Se unifican `TC` y `tarjeta_credito` como `Tarjeta`, y `pse` como `PSE`,
        usando reglas semánticas fijas que no dependen de las etiquetas.
        '''), code('''
        calidad = pd.DataFrame({'tipo': raw.dtypes.astype(str), 'nulos': raw.isna().sum()})
        calidad['porcentaje_nulos'] = calidad['nulos'] / len(raw) * 100
        display(calidad)
        print('IDs duplicados:', int(raw['_id'].duplicated().sum()))
        print('Duplicados de características (no eliminados):', int(features.duplicated().sum()))
        print('Valores inválidos/nulos después de reglas fijas:')
        display(features.isna().sum().to_frame('ausentes'))
        print('Método de pago: categorías originales y normalizadas')
        display(pd.concat([raw.metodo_pago.value_counts().rename('original'),
                           features.metodo_pago.value_counts().rename('normalizada')],axis=1).fillna(0).astype(int))
        display(features.select_dtypes('number').describe().round(2))
        fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
        sns.histplot(features['total_orden'], bins=30, ax=axes[0], color='#416788')
        axes[0].set(title='Distribución del monto', xlabel='Total (unidad de la base)', ylabel='Órdenes')
        sns.histplot(features['tiempo_entrega_dias'], bins=20, ax=axes[1], color='#769c5b')
        axes[1].set(title='Tiempo de entrega', xlabel='Días', ylabel='Órdenes')
        raw['estado'].value_counts().plot.bar(ax=axes[2], color=['#416788','#769c5b','#d09666'])
        axes[2].set(title='Balance de la variable objetivo', xlabel='Estado', ylabel='Órdenes')
        axes[2].tick_params(axis='x', rotation=25)
        plt.tight_layout(); guardar_figura('supervisado_distribuciones.png', fig); plt.show()
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.heatmap(features.select_dtypes('number').corr(), annot=True, fmt='.2f', center=0,
                    cmap='vlag', vmin=-1, vmax=1, ax=ax)
        ax.set_title('Correlaciones numéricas (descriptivas, no causales)')
        plt.tight_layout(); guardar_figura('supervisado_correlaciones.png', fig); plt.show()
        '''),
        md('''
        ### Lectura del EDA y alcance predictivo
        El histograma permite reconocer asimetría y valores extremos; estos no prueban
        errores. La correlación de variables operativas no demuestra causalidad.
        La distribución de clases guía la elección de F1 macro y la comparación con
        una línea base. La reseña y el tiempo de entrega se describen, pero se excluyen
        de X porque serían información futura al crear la orden. También se excluyen
        `_id`, `id_cliente` y los textos de reseñas.
        '''),
        md('''
        ## 4. Preparación y partición sin compartir clientes
        Se reserva aproximadamente 20 % de órdenes con `StratifiedGroupKFold` (5 folds).
        Todas las órdenes de un cliente quedan en un solo lado. Dentro de entrenamiento,
        tres folds con grupos comparan los modelos. La prueba solo se consulta después
        de elegir por F1 macro medio de validación. El mes se usa como categoría para
        no imponer una distancia lineal entre enero y diciembre.
        '''), code('''
        from sklearn.model_selection import StratifiedGroupKFold, cross_validate
        from sklearn.compose import ColumnTransformer
        from sklearn.pipeline import Pipeline
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import OneHotEncoder, StandardScaler
        from sklearn.dummy import DummyClassifier
        from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix, log_loss

        objetivo = raw['estado'].astype('string').str.strip()
        validas = objetivo.isin(['Entregada', 'Cancelada', 'Devuelta'])
        columnas_num = ['total_orden', 'cantidad_items']
        columnas_cat = ['mes_orden', 'canal_venta', 'metodo_pago']
        columnas = columnas_num + columnas_cat
        X = features.loc[validas, columnas].copy()
        y = objetivo.loc[validas].astype(str)
        grupos = raw.loc[validas, 'id_cliente'].astype(str)
        particion = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
        train_idx, test_idx = next(particion.split(X, y, grupos))
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        grupos_train, grupos_test = grupos.iloc[train_idx], grupos.iloc[test_idx]
        compartidos = set(grupos_train) & set(grupos_test)
        assert not compartidos
        assert set(y_train) == set(y_test)
        preprocesamiento = ColumnTransformer([
            ('numericas', Pipeline([('imputar', SimpleImputer(strategy='median', keep_empty_features=True)),
                                    ('escalar', StandardScaler())]), columnas_num),
            ('categoricas', Pipeline([('imputar', SimpleImputer(strategy='most_frequent', keep_empty_features=True)),
                                     ('codificar', OneHotEncoder(handle_unknown='ignore', sparse_output=False))]), columnas_cat)
        ])
        print('Registros excluidos por objetivo no válido:', int((~validas).sum()))
        print('Entrenamiento / prueba:', len(train_idx), '/', len(test_idx))
        print('Clientes de entrenamiento / prueba:', grupos_train.nunique(), '/', grupos_test.nunique())
        print('Clientes compartidos:', len(compartidos))
        display(pd.crosstab(pd.Series(['train']*len(y_train)+['test']*len(y_test)),
                            pd.concat([y_train,y_test], ignore_index=True), normalize='index').round(3))
        '''),
        md('''
        ## 5. Comparación de modelos y selección por validación
        Se comparan los dos modelos solicitados y **Gradient Boosting** como ejercicio
        adicional. La línea base predice la clase más frecuente. No se buscan
        hiperparámetros en la prueba ni se promete una exactitud alta.
        '''), code('''
        from sklearn.base import clone
        modelos = {
            'LineaBase': DummyClassifier(strategy='most_frequent'),
            'RandomForest': RandomForestClassifier(n_estimators=200, min_samples_leaf=5, random_state=SEED, n_jobs=1),
            'LogisticRegression': LogisticRegression(max_iter=2000, random_state=SEED),
            'GradientBoosting': GradientBoostingClassifier(n_estimators=100, max_depth=2, random_state=SEED)
        }
        cv = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED).split(X_train,y_train,grupos_train))
        for tr, va in cv:
            assert not set(grupos_train.iloc[tr]) & set(grupos_train.iloc[va])
        evaluacion = []
        pipelines = {}
        for nombre, estimador in modelos.items():
            pipeline = Pipeline([('preparar', clone(preprocesamiento)), ('modelo', estimador)])
            scores = cross_validate(pipeline, X_train, y_train, cv=cv,
                scoring=['accuracy', 'f1_macro', 'f1_weighted'], n_jobs=1, error_score='raise')
            evaluacion.append({'modelo': nombre, 'accuracy_cv': scores['test_accuracy'].mean(),
                'f1_macro_cv': scores['test_f1_macro'].mean(), 'f1_macro_sd': scores['test_f1_macro'].std(ddof=1),
                'f1_ponderado_cv': scores['test_f1_weighted'].mean()})
            pipelines[nombre] = pipeline
        tabla_cv = pd.DataFrame(evaluacion).set_index('modelo').sort_values('f1_macro_cv', ascending=False)
        display(tabla_cv.round(4))
        # Elegir entre los modelos entrenables; conservar línea base como comparación.
        elegido = tabla_cv.drop(index='LineaBase')['f1_macro_cv'].idxmax()
        print('Modelo seleccionado antes de consultar prueba:', elegido)
        tabla_cv.to_csv(ROOT/'resultados/comparacion_supervisada_cv.csv', encoding='utf-8')
        '''),
        md('''
        ## 6. Evaluación final reservada
        Exactitud mide aciertos globales; F1 macro da el mismo peso a cada clase y
        F1 ponderado considera su frecuencia. La matriz tiene clases reales en filas
        y predichas en columnas. Las probabilidades no se presentan como certezas
        ni como probabilidades calibradas.
        '''), code('''
        final = pipelines[elegido].fit(X_train, y_train)
        baseline = pipelines['LineaBase'].fit(X_train, y_train)
        clases = list(final.classes_)
        pred = final.predict(X_test)
        pred_base = baseline.predict(X_test)
        def medir(real, pronostico):
            return {'accuracy': accuracy_score(real, pronostico),
                'f1_macro': f1_score(real, pronostico, average='macro'),
                'f1_ponderado': f1_score(real, pronostico, average='weighted')}
        metricas = {'modelo_elegido': elegido, 'criterio': 'F1 macro de validación agrupada de 3 folds',
            'prueba': medir(y_test, pred), 'linea_base': medir(y_test, pred_base),
            'entrenamiento': len(X_train), 'prueba_n': len(X_test),
            'clientes_entrenamiento': int(grupos_train.nunique()), 'clientes_prueba': int(grupos_test.nunique()),
            'clientes_compartidos': len(compartidos), 'variables': columnas,
            'clases': clases, 'semilla': SEED,
            'matriz_confusion': confusion_matrix(y_test, pred, labels=clases).tolist(),
            'reporte': classification_report(y_test, pred, labels=clases, output_dict=True, zero_division=0),
            'sha256_fuente': metadata['sha256_instantanea']}
        display(pd.DataFrame({'Modelo elegido':metricas['prueba'], 'Línea base':metricas['linea_base']}).round(4))
        display(pd.DataFrame(metricas['reporte']).T.round(3))
        fig, ax = plt.subplots(figsize=(6.5,4.8))
        sns.heatmap(metricas['matriz_confusion'], annot=True, fmt='d', cmap='Blues',
                    xticklabels=clases, yticklabels=clases, ax=ax)
        ax.set(title=f'Matriz de confusión - {elegido}', xlabel='Predicción', ylabel='Estado real')
        plt.tight_layout(); guardar_figura('supervisado_matriz_confusion.png', fig); plt.show()
        guardar_json('metricas_supervisado.json', metricas)
        mejora = metricas['prueba']['f1_macro']-metricas['linea_base']['f1_macro']
        display(Markdown(f'**Resultado observado:** {elegido}; exactitud de prueba '
            f"{metricas['prueba']['accuracy']:.1%}, F1 macro {metricas['prueba']['f1_macro']:.3f} "
            f'y diferencia de F1 macro frente a línea base {mejora:+.3f}. '
            'La conclusión se limita a esta partición y a este conjunto académico.'))
        if metricas['prueba']['accuracy'] <= metricas['linea_base']['accuracy']:
            display(Markdown('**Capacidad predictiva limitada:** la exactitud no supera la línea base. '
                'Una mejora de F1 macro no implica más aciertos globales ni justifica uso comercial.'))
        '''),
        md('''
        ## 7. Persistencia del pipeline e inferencia de ejemplo
        Se guarda **todo** el pipeline, incluidas medianas, categorías y escalado,
        junto con la lista exacta de variables y la versión de scikit-learn.
        Los ejemplos siguientes son sintéticos, no clientes de la base. La interfaz
        `app_supervisado.py` usa `predict_proba` y campos comprensibles, sin exigir
        entradas de categorías ya codificadas.
        '''), code('''
        import sklearn
        (ROOT/'modelos').mkdir(exist_ok=True)
        artifact = {'pipeline': final, 'columnas': columnas, 'clases': clases,
                    'sklearn_version': sklearn.__version__, 'metadata': metadata,
                    'momento_prediccion': 'creación de la orden; sin entrega realizada ni reseña'}
        destino = ROOT/'modelos/modelo_taller.joblib'
        joblib.dump(artifact, destino)
        recargado = joblib.load(destino)
        ejemplos = pd.DataFrame([
            {'total_orden': 150., 'cantidad_items': 2., 'mes_orden': 6., 'canal_venta':'Web', 'metodo_pago':'Tarjeta'},
            {'total_orden': 800., 'cantidad_items': 4., 'mes_orden': 11., 'canal_venta':'Mobile', 'metodo_pago':'Tarjeta'},
            {'total_orden': 400., 'cantidad_items': 1., 'mes_orden': 1., 'canal_venta':'Store', 'metodo_pago':'Tarjeta'}
        ])[columnas]
        probs = recargado['pipeline'].predict_proba(ejemplos)
        assert np.allclose(probs.sum(axis=1), 1)
        assert np.array_equal(final.predict(ejemplos), recargado['pipeline'].predict(ejemplos))
        salida = ejemplos.copy()
        salida['estado_estimado'] = recargado['pipeline'].predict(ejemplos)
        display(pd.concat([salida,pd.DataFrame(probs,columns=['P('+c+')' for c in clases])],axis=1).round(3))
        print('Pipeline guardado, recargado y probado con tres ejemplos sintéticos.')
        '''),
        md('''
        ## 8. Aplicación individual y conclusiones
        Desde la carpeta del proyecto:
        ```powershell
        python -m streamlit run individual/app_supervisado.py
        ```
        El archivo forma parte de este taller individual; no se desarrolla la
        aplicación grupal. Presenta el estado estimado y las probabilidades por clase.

        **Conclusiones:** se completaron las cuatro consultas y la preparación con
        datos reales. La evaluación compara modelos bajo la misma partición y conserva
        clientes separados. Si el resultado es modesto, las variables disponibles no
        bastan para anticipar confiablemente el desenlace: añadir información futura
        para elevar la métrica produciría un pronóstico engañoso. La selección por CV
        evita elegir usando prueba; una sola partición no garantiza generalización.
        Las clases del dataset son académicas; no deben atribuirse mecanismos causales.
        Una validación temporal y variables disponibles al crear el pedido serían pasos
        posteriores, fuera del alcance de esta entrega.

        **Referencias:** [guía del docente](https://github.com/jaen121/taller-nosql-ecommerce),
        [prevención de fuga de información](https://scikit-learn.org/stable/common_pitfalls.html),
        [StratifiedGroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html).
        ''')
    ]


def no_supervisado():
    return [
        md('''
        # Taller 3. Segmentación y detección de anomalías en e-commerce
        **Johan Sebastian Sierra Torres · Código 202624818**  
        **Fase 1: trabajo individual · Ciencia de Datos · UPTC**

        **Pregunta:** ¿qué perfiles de órdenes aparecen al combinar monto, entrega,
        número de líneas, mes y presencia de reseña? ¿Qué órdenes se alejan del patrón?
        Se desarrollan K-Means, selección de k, Isolation Forest, PCA, interpretación,
        persistencia y DSS individual a partir del notebook del docente. No se aborda
        el proyecto grupal del documento de seis proyectos.

        Este análisis es **retrospectivo y descriptivo**: usa entrega y reseña ya
        observadas. Los segmentos pertenecen a órdenes, no a personas; una orden atípica
        no equivale a fraude. Los identificadores y `estado` no alimentan los modelos.
        '''), md('''
        ## 1. Conexión y extracción
        Se reutiliza la instantánea de `ecommerce_taller.ordenes`, obtenida con
        `MongoClient.find` y conexión cerrada después de leer. URI y datos originales
        permanecen en archivos locales ignorados. La huella permite reconocer el
        conjunto exacto con el que se ajustaron los modelos.
        '''), code(BOOT),
        md('''
        ## 2. Ingeniería de características y control de calidad
        Se conservan las cinco variables de la guía: `total_orden`,
        `tiempo_entrega_dias`, `cantidad_items`, `mes_orden` y `tiene_resena`.
        `cantidad_items` cuenta líneas de productos; `tiene_resena` exige texto no vacío.
        Los valores no convertibles, no finitos o negativos quedan ausentes. La
        imputación por mediana y `RobustScaler` se guardan en un pipeline reutilizable.
        A diferencia del pronóstico supervisado, aquí es legítimo usar la entrega
        realizada porque se describen órdenes ya observadas.
        '''), code('''
        from sklearn.pipeline import Pipeline
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import RobustScaler
        from sklearn.cluster import KMeans
        from sklearn.ensemble import IsolationForest
        from sklearn.decomposition import PCA
        from sklearn.metrics import silhouette_score, adjusted_rand_score
        columnas_modelo = ['total_orden','tiempo_entrega_dias','cantidad_items','mes_orden','tiene_resena']
        X_raw = features[columnas_modelo].copy()
        display(pd.DataFrame({'nulos':X_raw.isna().sum(), 'tipo':X_raw.dtypes.astype(str)}))
        preparar = Pipeline([('imputar',SimpleImputer(strategy='median',keep_empty_features=True)),
                             ('escalar',RobustScaler())])
        X_scaled = preparar.fit_transform(X_raw)
        X_limpio = pd.DataFrame(preparar.named_steps['imputar'].transform(X_raw), columns=columnas_modelo, index=X_raw.index)
        assert np.isfinite(X_scaled).all()
        display(X_limpio.describe().round(2))
        print('Identificadores y estado excluidos:', not any(c in columnas_modelo for c in ['_id','id_cliente','estado']))
        print('Órdenes utilizadas:',len(X_raw))
        '''),
        md('''
        ## 3. Selección de k: codo, silueta y estabilidad
        Se evalúa k=2 a k=8 como pide la guía. La inercia disminuye al añadir grupos,
        por lo que no basta para escoger k. Silueta resume compactación y separación,
        pero no prueba utilidad comercial. Se calcula además la estabilidad entre
        tres semillas mediante ARI, sin confundir estabilidad con verdad de referencia.
        El modelo de entrega mantiene **k=4**, especificado en la plantilla, y se
        contrasta explícitamente con el máximo de silueta.
        '''), code('''
        from itertools import combinations
        criterios=[]
        for k in range(2,9):
            km=KMeans(n_clusters=k,random_state=SEED,n_init=20)
            labels=km.fit_predict(X_scaled)
            replicas=[KMeans(n_clusters=k,random_state=seed,n_init=10).fit_predict(X_scaled) for seed in [7,21,42]]
            ari=np.mean([adjusted_rand_score(a,b) for a,b in combinations(replicas,2)])
            criterios.append({'k':k,'inercia':km.inertia_, 'silueta':silhouette_score(X_scaled,labels), 'ARI_semillas':ari})
        tabla_k=pd.DataFrame(criterios)
        display(tabla_k.round(4))
        fig,axes=plt.subplots(1,3,figsize=(13,3.6))
        for ax,col,title in zip(axes,['inercia','silueta','ARI_semillas'],['Método del codo','Puntaje de silueta','Estabilidad entre semillas']):
            ax.plot(tabla_k.k,tabla_k[col],marker='o',color='#416788')
            ax.axvline(4,color='#b16d46',ls='--',label='k=4 de la guía')
            ax.set(title=title,xlabel='k',ylabel=col);ax.legend(fontsize=8)
        plt.tight_layout();guardar_figura('no_supervisado_seleccion_k.png',fig);plt.show()
        k_mejor=int(tabla_k.loc[tabla_k.silueta.idxmax(),'k'])
        print('Máxima silueta entre candidatos:',k_mejor)
        print('Se conserva k=4 para cumplir la especificación; no se afirma que sea óptimo si los criterios discrepan.')
        tabla_k.to_csv(ROOT/'resultados/seleccion_k.csv',index=False,encoding='utf-8')
        '''),
        md('''
        ## 4. K-Means (4 segmentos) e Isolation Forest (5 %)
        K-Means optimiza distancias euclidianas en variables escaladas. RobustScaler
        usa mediana e IQR; limita la influencia de valores extremos en la escala, pero
        no hace robusta por sí sola la función de K-Means. Isolation Forest usa
        `contamination=0.05`, un umbral fijado por la guía: la proporción de anomalías
        no estima por sí misma la prevalencia real de fraude o errores.
        '''), code('''
        kmeans=KMeans(n_clusters=4,random_state=SEED,n_init=20)
        clusters=kmeans.fit_predict(X_scaled)
        isolation=IsolationForest(n_estimators=300,contamination=0.05,random_state=SEED,n_jobs=1)
        anomalias=isolation.fit_predict(X_scaled)
        analisis=X_limpio.copy()
        analisis['Cluster']=clusters
        analisis['Anomalia']=np.where(anomalias==-1,'Atípica','Normal')
        perfil=analisis.groupby('Cluster').agg(
            ordenes=('Cluster','size'),monto_promedio=('total_orden','mean'),
            entrega_dias=('tiempo_entrega_dias','mean'),lineas=('cantidad_items','mean'),
            mes_promedio=('mes_orden','mean'),tasa_resena=('tiene_resena','mean'),
            tasa_anomalia=('Anomalia',lambda s:(s=='Atípica').mean()))
        print('Distribución de segmentos y perfiles en unidades originales:')
        display(perfil.round(3))
        display(analisis['Anomalia'].value_counts().to_frame('ordenes'))
        assert perfil.ordenes.sum()==len(X_raw)
        perfil.to_csv(ROOT/'resultados/perfiles_clusters.csv',encoding='utf-8')
        '''),
        md('''
        ## 5. Centroides desescalados y proyección PCA
        Los centroides son medias de los valores imputados dentro de cada grupo.
        Se invierte el escalado para leerlos en unidades originales y se verifica
        que coincidan con esas medias. PCA permite visualizar cinco dimensiones en
        dos; la varianza explicada indica cuánta información queda en el plano.
        Un solapamiento en 2D no demuestra ausencia de estructura en las cinco variables.
        '''), code('''
        centroides=pd.DataFrame(preparar.named_steps['escalar'].inverse_transform(kmeans.cluster_centers_),columns=columnas_modelo)
        centroides.index.name='Cluster'
        medias=analisis.groupby('Cluster')[columnas_modelo].mean()
        assert np.allclose(centroides,medias,atol=1e-7)
        print('Centroides desescalados:')
        display(centroides.round(3))
        pca=PCA(n_components=2,random_state=SEED)
        coordenadas=pca.fit_transform(X_scaled)
        fig,ax=plt.subplots(figsize=(9,5.6))
        sns.scatterplot(x=coordenadas[:,0],y=coordenadas[:,1],hue=analisis.Cluster.astype(str),
                        style=analisis.Anomalia,markers={'Normal':'o','Atípica':'X'},alpha=.7,s=38,ax=ax)
        ax.set(title='Órdenes: segmentos y anomalías en el plano PCA',
               xlabel=f'PC1 ({pca.explained_variance_ratio_[0]:.1%})',
               ylabel=f'PC2 ({pca.explained_variance_ratio_[1]:.1%})')
        ax.legend(title='Segmento / estado',bbox_to_anchor=(1.01,1),loc='upper left')
        plt.tight_layout();guardar_figura('no_supervisado_pca.png',fig);plt.show()
        print('Varianza explicada total de PCA 2D:',round(float(pca.explained_variance_ratio_.sum()),4))
        fig,ax=plt.subplots(figsize=(7,4.5))
        sns.scatterplot(data=analisis,x='tiempo_entrega_dias',y='total_orden',hue='Anomalia',
                        palette={'Normal':'#7f9aaa','Atípica':'#bb594a'},alpha=.65,s=30,ax=ax)
        ax.set(title='Órdenes atípicas: monto y entrega',xlabel='Entrega (días)',ylabel='Monto (unidad de la base)')
        plt.tight_layout();guardar_figura('no_supervisado_anomalias.png',fig);plt.show()
        '''),
        md('''
        ## 6. Interpretación verificable de los perfiles
        Los números 0–3 son etiquetas arbitrarias, no jerarquías. Se describen con
        sus medias respecto al conjunto y se sugieren hipótesis de revisión, no
        decisiones automáticas contra clientes. Una demora relativamente alta
        justifica examinar logística; un monto relativamente alto describe valor
        monetario de la orden, no estatus permanente de la persona.
        '''), code('''
        referencia=analisis[columnas_modelo].mean()
        descripciones={}
        for cluster,fila in perfil.iterrows():
            valor='monto superior al promedio' if fila.monto_promedio>=referencia.total_orden else 'monto inferior al promedio'
            entrega='entrega más lenta que el promedio' if fila.entrega_dias>referencia.tiempo_entrega_dias else 'entrega más rápida que el promedio'
            descripciones[int(cluster)]=f'{valor}; {entrega}'
            display(Markdown(f'**Segmento {cluster} — {int(fila.ordenes)} órdenes:** {descripciones[int(cluster)]}. '
                f'Monto medio {fila.monto_promedio:.2f}; entrega {fila.entrega_dias:.2f} días; '
                f'anomalías {fila.tasa_anomalia:.1%}. '
                + ('Revisar cuellos de botella logísticos antes de proponer intervenciones.' if fila.entrega_dias>referencia.tiempo_entrega_dias else
                   'Examinar si las condiciones operativas favorables se mantienen en periodos posteriores.')))
        metricas={'k_final':4,'k_maxima_silueta':k_mejor,'silueta_k4':float(silhouette_score(X_scaled,clusters)),
            'contamination_configurada':0.05,'anomalias':int((anomalias==-1).sum()),'ordenes':len(X_raw),
            'pca_varianza':pca.explained_variance_ratio_.tolist(),'semilla':SEED,
            'variables':columnas_modelo,'perfiles':perfil.reset_index().to_dict(orient='records'),
            'descripciones':descripciones,'sha256_fuente':metadata['sha256_instantanea']}
        guardar_json('metricas_no_supervisado.json',metricas)
        '''),
        md('''
        ## 7. Persistencia y coherencia de inferencia
        Se empaquetan imputador, escalador, K-Means, Isolation Forest, PCA y columnas
        en `modelo_no_supervisado.joblib`. No se vuelve a ajustar ningún componente
        para una orden nueva. Se prueba la recarga con tres órdenes sintéticas.
        '''), code('''
        import sklearn
        artefactos={'preparar':preparar,'kmeans':kmeans,'isolation_forest':isolation,'pca':pca,
                    'columnas_modelo':columnas_modelo,'descripciones':descripciones,
                    'perfiles':perfil,'metadata':metadata,'sklearn_version':sklearn.__version__}
        destino=ROOT/'modelos/modelo_no_supervisado.joblib'
        joblib.dump(artefactos,destino)
        recargado=joblib.load(destino)
        nuevos=pd.DataFrame([
            [150.,4.,2.,6.,1.], [2000.,20.,5.,12.,0.], [400.,2.,1.,1.,1.]
        ],columns=columnas_modelo)
        z=recargado['preparar'].transform(nuevos)
        assert np.array_equal(recargado['kmeans'].predict(z),kmeans.predict(preparar.transform(nuevos)))
        salida=nuevos.copy()
        salida['segmento']=recargado['kmeans'].predict(z)
        salida['atipica']=recargado['isolation_forest'].predict(z)==-1
        display(salida)
        print('Artefactos guardados y recargados; tres ejemplos sintéticos verificados.')
        '''),
        md('''
        ## 8. DSS individual, limitaciones y cierre
        Desde la raíz del proyecto:
        ```powershell
        python -m streamlit run individual/dss_no_supervisado.py
        ```
        El DSS permite introducir una orden, asignar segmento y consultar su puntuación
        de anomalía y ubicación PCA. También presenta perfiles agregados y el mapa
        guardado. No consulta información personal ni realiza acciones sobre pedidos.

        **Limitaciones:** el clustering se ajusta y describe sobre el mismo conjunto;
        la silueta no es exactitud predictiva. El mes 1–12 sigue la representación de
        la guía y no expresa su circularidad; las banderas binarias tampoco tienen una
        geometría natural continua. Debe contrastarse con codificación cíclica/categórica
        y validación temporal antes de usos operativos. El 5 % de contaminación es una
        configuración del ejercicio; las anomalías requieren revisión contextual.
        No se evalúa detección de fraude porque no existen etiquetas de fraude.

        **Conclusión:** se completan las etapas de lectura, limpieza, selección de k,
        segmentación, anomalías, PCA e inferencia coherente. Las conclusiones de cada
        perfil se calculan a partir de sus resultados reales y se mantienen dentro
        del alcance de un análisis académico de órdenes.

        **Referencias:** [material docente](https://github.com/jaen121/taller-nosql-ecommerce),
        [KMeans](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html),
        [IsolationForest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html),
        [PCA](https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.PCA.html).
        ''')
    ]


def main():
    for filename, cells in [('Taller_nosql.ipynb',supervisado()),('Taller_ML_no_supervisado.ipynb',no_supervisado())]:
        n=nbf.v4.new_notebook(cells=cells)
        n.metadata={'kernelspec':{'display_name':'Python (e-commerce individual)','language':'python','name':'python3'},
                    'language_info':{'name':'python','version':'3.13'}}
        nbf.write(n,ROOT/'individual'/filename)
        print('Creado',filename,len(cells),'celdas')


if __name__=='__main__':main()
