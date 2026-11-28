"""Interfaz académica: carga pipelines previamente entrenados; no consulta datos personales."""
from pathlib import Path
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import joblib
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from salud_modelos import predecir
from salud_datos import resumen_citas_en_vivo

ROOT=Path(__file__).resolve().parent
load_dotenv(ROOT/'.env')
MONEDA=os.getenv('MONEDA_COSTOS','unidad monetaria de la base (no especificada)')
st.set_page_config(page_title='Salud · Analítica predictiva',page_icon='🏥',layout='wide')
st.title('Analítica predictiva en salud')
st.caption('Taller académico · Tres modelos entrenados · Demostraciones con datos sintéticos')

@st.cache_resource
def cargar_modelo(nombre,modificado):
    return joblib.load(ROOT/'modelos'/f'modelo_{nombre}.joblib')

def modelo(nombre):
    path=ROOT/'modelos'/f'modelo_{nombre}.joblib'
    if not path.exists():
        st.error('Falta el modelo. Ejecuta taller_salud.ipynb completo antes de iniciar la aplicación.')
        st.stop()
    try:
        return cargar_modelo(nombre,path.stat().st_mtime_ns)
    except Exception:
        st.error('No se pudo cargar el pipeline. Regénéralo con el entorno del proyecto.')
        st.stop()

def ejecutar(nombre,values):
    try:
        result=predecir(nombre,modelo(nombre),values)
    except ValueError as error:
        st.error(str(error))
        return
    except Exception:
        st.error('No se pudo calcular la predicción. Revisa las entradas y el modelo local.')
        return
    if nombre=='citas':
        st.success(f"Clasificación estimada: {result['clase']}")
        st.metric('Probabilidad estimada de cancelación',f"{result['probabilidad_cancelacion']:.1%}")
        st.write('La clase usa el umbral del modelo. La probabilidad no está calibrada: orienta esta demostración y no garantiza lo que ocurrirá con una cita.')
    elif nombre=='riesgo':
        st.success(f"Riesgo estimado: {result['clase']}")
        st.dataframe(pd.DataFrame({'Nivel':list(result['probabilidades']),
                                  'Probabilidad':list(result['probabilidades'].values())}),hide_index=True)
        st.warning('Modelo académico. Esta clasificación no es un diagnóstico médico.')
    elif result.get('fuera_de_dominio'):
        st.warning(result['mensaje'])
    else:
        st.success(f"Costo estimado: {result['costo']:,.2f}")
        st.caption(f'Unidad: {MONEDA}. No es una factura ni una tarifa garantizada.')

opcion=st.sidebar.radio('Selecciona un módulo',[
    '1. Monitor de Citas en Vivo','2. Cancelación de citas',
    '3. Riesgo clínico','4. Estimación de costos'])
st.sidebar.caption('El monitor consulta resúmenes en Neon. Las predicciones usan modelos entrenados; no se presentan registros de pacientes.')
metrics_path=ROOT/'modelos/metricas.json'
if metrics_path.exists():
    with st.sidebar.expander('Evaluación de los modelos'):
        metrics=json.loads(metrics_path.read_text(encoding='utf-8'))
        for key,label in [('citas','Cancelación'),('riesgo','Riesgo'),('costo','Costo')]:
            st.write(f"{label}: {metrics[key]['entrenamiento']} filas de entrenamiento; {metrics[key]['prueba']} de prueba.")
        st.caption('Pacientes separados entre entrenamiento y prueba. Consulta las métricas completas en modelos/metricas.json.')

if opcion.startswith('1.'):
    st.header('📊 Monitor de Citas en Vivo')
    st.write('Consulta actual de las citas registradas en Neon, con resúmenes por estado y fecha.')
    st.button('Actualizar monitor',type='primary')
    try:
        with st.spinner('Consultando PostgreSQL en modo de solo lectura…'):
            resumen,estados,fechas=resumen_citas_en_vivo()
    except Exception:
        st.error('No se pudo consultar Neon. Revisa la conexión y DATABASE_URL_ESTUDIANTE en tu configuración local.')
    else:
        a,b,c=st.columns(3)
        a.metric('Citas registradas',resumen['total'])
        b.metric('Citas por telemedicina',resumen['telemedicina'])
        c.metric('Citas sin estado',resumen['sin_estado'])
        st.caption('Última consulta: '+datetime.now(ZoneInfo('America/Bogota')).strftime('%d/%m/%Y %H:%M:%S')+' · Colombia')
        st.caption('Pulsa Actualizar monitor para volver a consultar. Los estados se muestran tal como están registrados en la base.')
        st.subheader('Citas por estado')
        st.dataframe(estados,hide_index=True)
        st.subheader('Citas por fecha')
        st.dataframe(fechas,hide_index=True)
elif opcion.startswith('2.'):
    st.header('Predicción de cancelación')
    st.write('Se usan únicamente características disponibles antes de la cita.')
    with st.form('form_citas'):
        a,b=st.columns(2)
        values={
            'dias_anticipacion':a.number_input('Días de anticipación',min_value=0,max_value=3650,value=15,key='citas_dias'),
            'hora_cita':a.number_input('Hora programada (0–23)',min_value=0,max_value=23,value=10,key='citas_hora'),
            'edad':b.number_input('Edad en la fecha de la cita',min_value=0.0,max_value=110.0,value=35.0,key='citas_edad'),
            'estrato':b.selectbox('Estrato socioeconómico',[1,2,3,4,5,6],key='citas_estrato'),
            'es_telemedicina':int(a.checkbox('Consulta por telemedicina',key='citas_tele')),
        }
        submit=st.form_submit_button('Predecir cancelación',type='primary')
    if submit:ejecutar('citas',values)
elif opcion.startswith('3.'):
    st.header('Estratificación de riesgo clínico')
    st.write('Clasifica el registro con los signos disponibles al momento de la valoración. No anticipa una enfermedad futura.')
    with st.form('form_riesgo'):
        a,b=st.columns(2)
        values={
            'edad':a.number_input('Edad',min_value=0.0,max_value=110.0,value=45.0,key='riesgo_edad'),
            'imc':a.number_input('Índice de masa corporal (IMC)',min_value=12.0,max_value=60.0,value=25.0,key='riesgo_imc'),
            'presion_sistolica':b.number_input('Presión sistólica (mmHg)',min_value=1.0,max_value=350.0,value=120.0,key='riesgo_presion'),
            'nivel_glucosa':b.number_input('Glucosa (mg/dL)',min_value=1.0,max_value=1000.0,value=95.0,key='riesgo_glucosa'),
            'hipertension':int(a.checkbox('Antecedente de hipertensión',key='riesgo_hipertension')),
            'diabetes':int(b.checkbox('Antecedente de diabetes',key='riesgo_diabetes')),
        }
        submit=st.form_submit_button('Clasificar riesgo',type='primary')
    if submit:ejecutar('riesgo',values)
else:
    st.header('Estimación de costos de atención')
    st.write('Estima el costo al cierre de la atención, antes de liquidar la cuenta. Usa la duración realizada; no es una predicción previa a la cita.')
    st.caption(f'Valores monetarios en {MONEDA}. La base no declara un código de divisa.')
    with st.form('form_costo'):
        a,b=st.columns(2)
        values={
            'tarifa_base':a.number_input('Tarifa base de la especialidad',min_value=1.0,value=80000.0,key='costo_tarifa'),
            'duracion_min':b.number_input('Duración realizada (minutos)',min_value=1.0,max_value=1440.0,value=30.0,key='costo_duracion'),
            'anios_experiencia':a.number_input('Años de experiencia del profesional',min_value=0.0,max_value=80.0,value=10.0,key='costo_experiencia'),
            'estrato':b.selectbox('Estrato socioeconómico',[1,2,3,4,5,6],key='costo_estrato'),
            'es_telemedicina':int(a.checkbox('Atención por telemedicina',key='costo_tele')),
        }
        submit=st.form_submit_button('Estimar costo',type='primary')
    if submit:ejecutar('costo',values)
