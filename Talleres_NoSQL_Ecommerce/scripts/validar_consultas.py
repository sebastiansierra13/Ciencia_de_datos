"""Ejecuta las 40 consultas de lectura y conserva evidencia agregada."""
import os
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.consultas import CONSULTAS, ejecutar, exportar_js
from src.datos import ROOT, cliente, guardar_json


def main():
    exportar_js(ROOT / 'individual/taller_consultas.mongodb.js')
    evidencia = []
    with cliente() as client:
        db = client[os.environ.get('MONGODB_DATABASE', 'ecommerce_taller')]
        for c in CONSULTAS:
            inicio = time.perf_counter()
            try:
                filas = ejecutar(db, c)
                evidencia.append({'consulta': c['numero'], 'titulo': c['titulo'], 'estado': 'correcta',
                    'filas_resultado': len(filas), 'segundos': round(time.perf_counter()-inicio, 3)})
                print(f"Consulta {c['numero']:02}: correcta, {len(filas)} filas", flush=True)
                if c['numero'] == 18:
                    assert abs(filas[0]['con_resena_pct'] + filas[0]['sin_resena_pct'] - 100) < 1e-8
                if c['numero'] == 31:
                    assert all(r['ingreso_acumulado'] >= 0 for r in filas)
                if c['numero'] == 35:
                    assert all(r['_id']['producto_a'] < r['_id']['producto_b'] for r in filas)
                if c['numero'] == 39:
                    assert all(r['correlacion_pearson'] is None or abs(r['correlacion_pearson']) <= 1+1e-7 for r in filas)
                if c['numero'] == 40:
                    assert len(filas) == db.clientes.count_documents({})
                    assert len({r['_id'] for r in filas}) == len(filas)
            except Exception as error:
                evidencia.append({'consulta': c['numero'], 'estado': 'error', 'tipo_error': type(error).__name__})
                guardar_json('validacion_consultas.json', evidencia)
                print('ERROR_CONSULTA', c['numero'], str(error), flush=True)
                raise
    guardar_json('validacion_consultas.json', evidencia)
    assert len(evidencia) == 40 and all(r['estado'] == 'correcta' for r in evidencia)
    print('40/40 consultas verificadas. No se guardaron filas de clientes en la evidencia.')


if __name__ == '__main__':
    main()
