"""Aplicación del taller individual supervisado; no consulta MongoDB."""
from pathlib import Path
import json
import joblib
import pandas as pd
import numpy as np
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title='Estado de la orden · Taller individual',page_icon='🛒')
st.title('Estado de la orden: explorar una estimación')
st.caption('Johan Sebastian Sierra Torres · Taller 2 individual')


@st.cache_resource
def cargar():
    return joblib.load(ROOT/'modelos/modelo_taller.joblib')


if not (ROOT/'modelos/modelo_taller.joblib').exists():
    st.error('Ejecuta primero Taller_nosql.ipynb para generar el pipeline.');st.stop()
artifact=cargar()
metricas=json.loads((ROOT/'resultados/metricas_supervisado.json').read_text(encoding='utf-8'))
st.warning(f"Capacidad predictiva limitada. Exactitud de prueba: {metricas['prueba']['accuracy']:.1%}; línea base: {metricas['linea_base']['accuracy']:.1%}.")
st.write('Introduce información disponible al crear el pedido. La entrega realizada y la reseña no se usan para anticipar su estado.')
with st.form('orden'):
    monto=st.number_input('Total de la orden (unidad de la base)',min_value=0.,value=150.,step=10.)
    cantidad=st.number_input('Líneas de productos',min_value=1,max_value=1000,value=2)
    mes=st.slider('Mes de la orden',1,12,6)
    canal=st.selectbox('Canal de venta',['Web','Mobile','Store'])
    pago=st.selectbox('Método de pago',['Tarjeta','Efectivo','PSE'])
    evaluar=st.form_submit_button('Estimar estado')
if evaluar:
    datos=pd.DataFrame([{'total_orden':monto,'cantidad_items':float(cantidad),'mes_orden':float(mes),
                         'canal_venta':canal,'metodo_pago':pago}])[artifact['columnas']]
    if not np.isfinite(monto):st.error('El monto debe ser finito.');st.stop()
    modelo=artifact['pipeline']
    st.success('Estado estimado: '+str(modelo.predict(datos)[0]))
    probs=pd.DataFrame({'Estado':modelo.classes_,'Probabilidad del modelo':modelo.predict_proba(datos)[0]})
    st.dataframe(probs,hide_index=True)
st.info('Ejercicio académico. Las probabilidades no están calibradas y el modelo no decide sobre pedidos reales. Consulta las métricas frente a la línea base en el notebook.')
