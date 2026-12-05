"""Ejecuta desde kernel limpio y exporta dos HTML autocontenidos."""
import os
os.environ['OMP_NUM_THREADS']='1'
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
from pathlib import Path
import json
import nbformat
from nbclient import NotebookClient
from nbconvert import HTMLExporter

ROOT=Path(__file__).resolve().parents[1]


def main():
    evidencia=[]
    for nombre in ['Taller_nosql','Taller_ML_no_supervisado']:
        path=ROOT/'individual'/f'{nombre}.ipynb'
        notebook=nbformat.read(path,as_version=4)
        print('Ejecutando:',nombre,flush=True)
        client=NotebookClient(notebook,timeout=600,kernel_name='python3',
                              resources={'metadata':{'path':str(ROOT/'individual')}})
        client.execute()
        errores=[o for c in notebook.cells for o in c.get('outputs',[]) if o.output_type=='error']
        assert not errores
        assert all(c.execution_count for c in notebook.cells if c.cell_type=='code')
        nbformat.write(notebook,path)
        exporter=HTMLExporter(template_name='lab')
        exporter.exclude_input_prompt=True
        exporter.exclude_output_prompt=True
        body,_=exporter.from_notebook_node(notebook)
        body=body.replace('<body', '<body',1)
        # Barra de navegación sin dependencias externas.
        marker=body.find('>',body.find('<body'))+1
        barra='<nav style="padding:18px 5%;border-bottom:1px solid #ddd;font:14px Arial"><a href="../index.html">← Talleres individuales</a> · <a download href="'+nombre+'.ipynb">Descargar notebook</a></nav>'
        body=body[:marker]+barra+body[marker:]
        (ROOT/'individual'/f'{nombre}.html').write_text(body,encoding='utf-8')
        figuras=sum('image/png' in o.get('data',{}) for c in notebook.cells for o in c.get('outputs',[]))
        evidencia.append({'notebook':nombre,'celdas':len(notebook.cells),
            'celdas_codigo':sum(c.cell_type=='code' for c in notebook.cells),'errores':len(errores),'figuras':figuras})
        print('Exportado:',nombre,'figuras:',figuras,flush=True)
    (ROOT/'resultados/ejecucion_notebooks.json').write_text(json.dumps(evidencia,indent=2),encoding='utf-8')


if __name__=='__main__':main()
