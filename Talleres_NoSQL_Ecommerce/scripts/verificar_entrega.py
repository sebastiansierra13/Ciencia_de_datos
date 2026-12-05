"""Controles reales de las entregas, inferencia, recarga y formularios individuales."""
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import nbformat
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]


def main():
    resultados={}
    for nombre in ['Taller_nosql','Taller_ML_no_supervisado']:
        nb=nbformat.read(ROOT/'individual'/f'{nombre}.ipynb',as_version=4)
        assert all(c.execution_count for c in nb.cells if c.cell_type=='code')
        assert not [o for c in nb.cells for o in c.get('outputs',[]) if o.output_type=='error']
        html=ROOT/'individual'/f'{nombre}.html'
        assert html.is_file() and html.stat().st_size>10000
        resultados[nombre]='ejecutado sin errores; HTML presente'
    a=joblib.load(ROOT/'modelos/modelo_taller.joblib')
    x=pd.DataFrame([{'total_orden':np.nan,'cantidad_items':2.,'mes_orden':6.,'canal_venta':'Web','metodo_pago':'Tarjeta'},
                    {'total_orden':200.,'cantidad_items':1.,'mes_orden':2.,'canal_venta':'Web','metodo_pago':'Categoria_nueva'}])[a['columnas']]
    p=a['pipeline'].predict_proba(x)
    assert np.isfinite(p).all() and np.allclose(p.sum(axis=1),1)
    resultados['imputacion_y_categoria_nueva']='inferencia válida con probabilidades finitas'
    b=joblib.load(ROOT/'modelos/modelo_no_supervisado.joblib')
    x=pd.DataFrame([[np.nan,4.,2.,6.,1.]],columns=b['columnas_modelo'])
    z=b['preparar'].transform(x)
    assert np.isfinite(z).all() and b['kmeans'].predict(z).shape==(1,)
    resultados['pipeline_no_supervisado']='inferencia válida con monto ausente'
    for nombre in ['app_supervisado.py','dss_no_supervisado.py']:
        app=AppTest.from_file(str(ROOT/'individual'/nombre),default_timeout=60).run()
        assert not app.exception,[x.message for x in app.exception]
        for monto,lineas in [(150.,2),(800.,4),(400.,1)]:
            app.number_input[0].set_value(monto)
            idx=1 if nombre=='app_supervisado.py' else 2
            app.number_input[idx].set_value(lineas)
            app.button[0].click().run()
            assert not app.exception,[x.message for x in app.exception]
            assert len(app.success)>=1
        resultados[nombre]='tres formularios sintéticos ejecutados con resultado y sin excepciones'
    (ROOT/'resultados/verificacion_entrega.json').write_text(json.dumps(resultados,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(resultados,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
