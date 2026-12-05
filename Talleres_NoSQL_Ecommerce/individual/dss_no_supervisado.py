"""DSS del taller 3 individual. Solo usa artefactos y resultados agregados locales."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
st.set_page_config(page_title='Segmentos de órdenes · Taller individual',page_icon='📊',layout='wide')
st.title('Perfiles de órdenes y revisión de anomalías')
st.caption('Johan Sebastian Sierra Torres · Taller 3 individual · Análisis retrospectivo')


@st.cache_resource
def cargar():
    return joblib.load(ROOT/'modelos/modelo_no_supervisado.joblib')


if not (ROOT/'modelos/modelo_no_supervisado.joblib').exists():
    st.error('Ejecuta primero Taller_ML_no_supervisado.ipynb.');st.stop()
a=cargar()
tab_perfiles,tab_simulador=st.tabs(['Perfiles y mapa','Explorar una orden'])
with tab_perfiles:
    st.subheader('Promedios agregados por segmento')
    st.dataframe(a['perfiles'])
    for c,desc in a['descripciones'].items():st.write(f'Segmento {c}: {desc}.')
    img=ROOT/'resultados/figuras/no_supervisado_pca.png'
    if img.exists():st.image(str(img),caption='PCA calculado en el notebook individual')
with tab_simulador:
    with st.form('orden_no_supervisada'):
        monto=st.number_input('Monto (unidad de la base)',min_value=0.,value=150.,step=10.)
        dias=st.number_input('Entrega realizada (días)',min_value=0.,value=4.,step=1.)
        lineas=st.number_input('Líneas de productos',min_value=1,max_value=1000,value=2)
        mes=st.slider('Mes de la orden',1,12,6)
        resena=st.selectbox('¿Tiene reseña?',['Sí','No'])
        evaluar=st.form_submit_button('Analizar orden')
    if evaluar:
        if not np.isfinite([monto,dias]).all():st.error('Monto y días deben ser finitos.');st.stop()
        x=pd.DataFrame([[monto,dias,float(lineas),float(mes),float(resena=='Sí')]],columns=a['columnas_modelo'])
        z=a['preparar'].transform(x)
        c=int(a['kmeans'].predict(z)[0]);atipica=int(a['isolation_forest'].predict(z)[0])==-1
        st.success(f'Segmento {c}: '+a['descripciones'][c])
        st.write('Puntuación de anomalía (negativa indica atipicidad):',float(a['isolation_forest'].decision_function(z)[0]))
        if atipica:st.warning('Orden atípica bajo el umbral configurado. Revisar el contexto; no implica fraude.')
        else:st.info('Orden dentro del patrón del modelo con el umbral actual.')
        coords=a['pca'].transform(z)[0]
        st.write({'PCA_1':float(coords[0]),'PCA_2':float(coords[1])})
st.info('El umbral del 5 % procede de la guía. No es una tasa de fraude observada. La aplicación no cambia órdenes ni consulta datos personales.')
