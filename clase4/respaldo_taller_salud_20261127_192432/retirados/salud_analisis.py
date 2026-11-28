"""EDA y figuras agregadas: no imprime filas ni texto clínico individual."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from IPython.display import display, Image

ROOT=Path(__file__).resolve().parent
FIGURAS=ROOT/'DOCUMENTACION/figuras'


def figura_guardar(fig, nombre):
    FIGURAS.mkdir(parents=True,exist_ok=True)
    fig.tight_layout()
    path=FIGURAS/f'{nombre}.png'
    fig.savefig(path,dpi=145,bbox_inches='tight')
    plt.close(fig)
    display(Image(filename=str(path)))


def categoricas(df):
    results={}
    for col in ['especialidad','genero','estado_cita','diagnostico']:
        counts=df[col].astype('string').fillna('(nulo)').value_counts(dropna=False)
        if col=='diagnostico':
            # No publicar diagnósticos textuales ni categorías de pocos individuos.
            counts=counts[counts>=5]
            counts.index=[f'Categoría clínica agregada {i+1}' for i in range(len(counts))]
        results[col]={str(k):int(v) for k,v in counts.items()}
        print(f'Distribución observada de {col}:')
        display(counts.rename('citas').to_frame())
    fig,axes=plt.subplots(1,2,figsize=(12,4))
    for ax,col in zip(axes,['estado_cita','genero']):
        pd.Series(results[col]).plot.bar(ax=ax,color='#147d92')
        ax.set(title=f'Distribución de {col} antes de limpiar',xlabel='Categoría original',ylabel='Número de citas')
        ax.tick_params(axis='x',rotation=45)
    figura_guardar(fig,'01_categorias_originales')
    return results


def numericas(df):
    cols=['imc','tiempo_espera_min','costo_total','duracion_min']
    nums=df[cols].apply(pd.to_numeric,errors='coerce')
    print('Tipos de datos y significado operativo:')
    display(pd.DataFrame({'tipo':df.dtypes.astype(str),'nulos':df.isna().sum()}))
    print('Estadísticas descriptivas (unidad: IMC; minutos; moneda de la base no especificada):')
    display(nums.describe().T)
    births=pd.to_datetime(df['fecha_nacimiento'],errors='coerce')
    dates=pd.to_datetime(df['fecha_hora'],errors='coerce')
    ages=(dates-births).dt.total_seconds()/(365.2425*86400)
    masks={
        'imc_negativo':nums.imc<0, 'imc_mayor_90':nums.imc>90,
        'imc_fuera_12_60':~nums.imc.between(12,60)&nums.imc.notna(),
        'espera_negativa':nums.tiempo_espera_min<0,
        'duracion_no_positiva':nums.duracion_min<=0,
        'costo_no_positivo':nums.costo_total<=0,
        'nacimiento_posterior_2026_01_01':births>pd.Timestamp('2026-01-01'),
        'nacimiento_anterior_1900':births<pd.Timestamp('1900-01-01'),
        'edad_fuera_0_110':~ages.between(0,110)&ages.notna(),
    }
    anomalies={key:int(mask.sum()) for key,mask in masks.items()}
    patient_dates={key:int(df.loc[mask,'id_paciente'].nunique()) for key,mask in masks.items() if 'nacimiento' in key}
    cost=nums.costo_total
    q1,q3=cost.quantile([.25,.75])
    anomalies['costo_fuera_cercas_1_5_IQR']=int(((cost<q1-1.5*(q3-q1))|(cost>q3+1.5*(q3-q1))).sum())
    print('Anomalías por cita (se pueden solapar):',anomalies)
    print('Pacientes únicos con fechas fuera del criterio del profesor:',patient_dates)
    missing={str(k):int(v) for k,v in df.isna().sum().items()}
    fig,axes=plt.subplots(2,2,figsize=(12,8))
    for ax,col in zip(axes.flat,cols):
        values=nums[col].dropna()
        if col=='costo_total':
            values=np.log10(values[values>0])
            label='log10(costo positivo), unidad monetaria no especificada'
        else:label={'imc':'IMC','tiempo_espera_min':'Minutos de espera','duracion_min':'Minutos de duración'}[col]
        ax.hist(values,bins=25,color='#147d92',edgecolor='white')
        ax.set(title=f'Distribución original: {col}',xlabel=label,ylabel='Número de citas')
    figura_guardar(fig,'02_distribuciones_numericas')
    nonzero=pd.Series(missing).loc[lambda x:x>0].sort_values()
    fig,ax=plt.subplots(figsize=(10,5))
    if len(nonzero):nonzero.plot.barh(ax=ax,color='#d79b32')
    ax.set(title='Valores ausentes por columna antes de limpiar',xlabel='Número de citas con NULL',ylabel='Columna')
    figura_guardar(fig,'03_valores_faltantes')
    return {'tipos':df.dtypes.astype(str).to_dict(),'nulos':missing,'anomalias':anomalies,
            'pacientes_fechas':patient_dates,
            'estadisticas':json.loads(nums.describe().T.to_json(orient='index'))}


def figura_modelo(nombre,resultado,y_true,y_pred):
    if nombre!='costo':
        matrix=np.asarray(resultado['matriz_confusion'])
        labels=resultado['clases']
        fig,ax=plt.subplots(figsize=(6,4))
        image=ax.imshow(matrix,cmap='Blues')
        for i in range(len(labels)):
            for j in range(len(labels)):
                ax.text(j,i,str(matrix[i,j]),ha='center',va='center',color='black')
        ax.set(xticks=range(len(labels)),yticks=range(len(labels)),xticklabels=labels,yticklabels=labels,
               xlabel='Clase predicha',ylabel='Clase real',title=f'Matriz de confusión — {nombre} (prueba)')
        fig.colorbar(image,ax=ax,label='Número de citas')
    else:
        fig,ax=plt.subplots(figsize=(8,4))
        ax.hist(np.asarray(y_true)-np.asarray(y_pred),bins=20,color='#147d92',edgecolor='white')
        ax.axvline(0,color='#b34a28',linestyle='--')
        ax.set(title='Distribución de errores de costo en prueba',
               xlabel='Costo real − estimado (unidad monetaria de la base)',ylabel='Número de citas')
    figura_guardar(fig,f'04_modelo_{nombre}')
