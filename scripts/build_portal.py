"""Actualiza el catálogo, los resúmenes y las vistas estáticas del portal.

Ejecutar desde la raíz: python scripts/build_portal.py
Dependencia para vistas de notebooks: pip install markdown
"""
from pathlib import Path
import csv
import html
import json
import subprocess
from urllib.parse import quote, urlsplit, unquote
import re
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
ASSETS.mkdir(exist_ok=True)


def rows(path, delimiter=','):
    with (ROOT / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def number(value):
    try:
        return float(value.replace(',', '.'))
    except (ValueError, AttributeError):
        return value


def ecv_table(name):
    return [{k: number(v) for k, v in r.items()} for r in rows(
        f'Tarea1/ECV2025_Brecha_Digital/RESULTADOS/tablas/{name}.csv', ';')]


def group(path):
    if path.startswith('Tarea1/'):
        return 'ecv'
    if path.startswith('clase3/'):
        return 'energia'
    if path.startswith('clase4/respaldo_'):
        return 'archivo'
    if path.startswith('clase4/'):
        return 'salud'
    return 'fundamentos'


def kind(path):
    ext = Path(path).suffix.lower()
    return {'.ipynb': 'Notebook', '.csv': 'Datos', '.rmd': 'Código', '.r': 'Código',
            '.py': 'Código', '.ps1': 'Código', '.md': 'Documento', '.pdf': 'Documento',
            '.html': 'Informe', '.png': 'Gráfico', '.joblib': 'Modelo',
            '.json': 'Datos'}.get(ext, 'Configuración')


def notebook_view(path):
    import markdown
    notebook = json.loads((ROOT / path).read_text(encoding='utf-8-sig'))
    title = Path(path).stem.replace('_', ' ')
    blocks = []
    for cell in notebook.get('cells', []):
        source = ''.join(cell.get('source', []))
        if cell['cell_type'] == 'markdown':
            rendered = markdown.markdown(source, extensions=['tables', 'fenced_code'])
            def resolve_link(match):
                attribute, link = match.groups()
                if not link or link.startswith(('#', '/', 'data:')) or urlsplit(link).scheme:
                    return match.group(0)
                target_path = (Path(path).parent / unquote(link)).as_posix()
                # Las copias históricas referencian el mismo ERD, conservado en el proyecto vigente.
                if not (ROOT / target_path).exists() and Path(unquote(link)).name == 'erd_modelo_referencia.png':
                    target_path = 'clase4/taller_salud/erd_modelo_referencia.png'
                return attribute + '="../' + quote(target_path, safe='/#?=') + '"'
            rendered = re.sub(r'(src|href)="([^"]*)"', resolve_link, rendered)
            blocks.append(rendered)
        elif cell['cell_type'] == 'code':
            blocks.append('<details><summary>Ver código de la celda</summary><pre><code>'
                          + html.escape(source) + '</code></pre></details>')
            for output in cell.get('outputs', []):
                png = output.get('data', {}).get('image/png')
                if png:
                    blocks.append('<img alt="Figura del notebook" loading="lazy" src="data:image/png;base64,'
                                  + ''.join(png).strip() + '">')
    target = 'notebooks/' + path.replace('/', '__').replace('.ipynb', '.html')
    (ROOT / target).parent.mkdir(exist_ok=True)
    (ROOT / target).write_text('''<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>''' + html.escape(title) + ''' · Ciencia de Datos</title>
<link rel="stylesheet" href="../assets/style.css"><body class="notebook-page">
<main class="notebook"><a class="back-link" href="../index.html#recursos">← Volver al explorador</a>
<p class="eyebrow">CUADERNO DE TRABAJO</p><h1>''' + html.escape(title) + '''</h1>
<p>Vista de lectura del código, las explicaciones y las figuras guardadas. Para ejecutar las celdas, descarga el notebook original o ábrelo en Colab. Las salidas tabulares y de texto se consultan en el original.</p>
<div class="preview-actions"><a class="button dark" download href="../''' + quote(path) + '''">Descargar notebook ↓</a>
<a class="button outline" target="_blank" rel="noopener" href="https://github.com/sebastiansierra13/Ciencia_de_datos/blob/main/''' + quote(path) + '''">Ver en GitHub ↗</a>
<a class="button outline" target="_blank" rel="noopener" href="https://colab.research.google.com/github/sebastiansierra13/Ciencia_de_datos/blob/main/''' + quote(path) + '''">Abrir en Colab ↗</a></div>
<p>Para ejecutar en Colab, carga también los datos y módulos indicados en la documentación del proyecto.</p>
''' + '\n'.join(blocks) + '</main></body></html>', encoding='utf-8')
    return target


def main():
    # Git respeta las exclusiones globales y las de cada proyecto.
    listed = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT)
    paths = sorted(set(p for p in listed.decode('utf-8').split('\0') if p))
    resources = []
    for path in paths:
        if path.startswith(('.git', 'assets/', 'notebooks/', 'scripts/')) or path in (
                'index.html', 'README.md', '.nojekyll') or Path(path).name.startswith('.'):
            continue
        f = ROOT / path
        if not f.is_file():
            continue
        item = dict(path=path, name=f.name, project=group(path), type=kind(path), size=f.stat().st_size)
        if f.suffix == '.ipynb':
            item['view'] = notebook_view(path)
        resources.append(item)

    energy = rows('clase3/data/consumos_duitama_preparado.csv')
    sectors = ['comedor', 'salones', 'laboratorios', 'auditorios', 'oficinas']
    by_hour = defaultdict(list)
    for row in energy:
        by_hour[int(row['hora'])].append(float(row['energia_total_kwh']))
    energy_summary = {
        'rows': len(energy), 'columns': len(energy[0]),
        'mean': sum(float(r['energia_total_kwh']) for r in energy) / len(energy),
        'hourly': [{'hour': h, 'value': sum(v) / len(v), 'n': len(v)} for h, v in sorted(by_hour.items())],
        'sectors': [{'label': s.capitalize(), 'value': sum(float(r[f'energia_{s}_kwh']) for r in energy) / len(energy)} for s in sectors]
    }
    data = dict(resources=resources, ecv={
        'national': ecv_table('nacional')[0], 'departments': ecv_table('departamentos'),
        'ages': ecv_table('grupos_edad'), 'sex': ecv_table('sexo')},
        energy=energy_summary,
        health=json.loads((ROOT / 'clase4/taller_salud/modelos/metricas.json').read_text(encoding='utf-8')))
    (ASSETS / 'data.js').write_text('window.PORTAL_DATA = ' + json.dumps(data, ensure_ascii=False) + ';\n', encoding='utf-8')
    print(f'Catálogo: {len(resources)} recursos; energía: {len(energy):,} registros; vistas de notebooks generadas.')


if __name__ == '__main__':
    main()
