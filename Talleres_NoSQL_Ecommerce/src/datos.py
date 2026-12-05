"""Lectura de MongoDB y preparación común. No contiene operaciones de escritura."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient
from bson import json_util

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')


def cliente():
    uri = os.environ.get('MONGODB_URI')
    if not uri:
        raise RuntimeError('Configura MONGODB_URI en el archivo .env local.')
    return MongoClient(uri, serverSelectionTimeoutMS=15000, connectTimeoutMS=15000,
                       appname='TalleresIndividualesEcommerce', retryWrites=False)


def extraer():
    """Conserva una instantánea local ignorada por Git para repetir el análisis."""
    with cliente() as client:
        db = client[os.environ.get('MONGODB_DATABASE', 'ecommerce_taller')]
        client.admin.command('ping')
        registros = list(db.ordenes.find({}).sort('_id', 1))
        conteos = {c: db[c].count_documents({}) for c in ['clientes', 'ordenes', 'productos']}
        version = client.server_info()['version']
    if not registros:
        raise RuntimeError('La colección ordenes no contiene registros.')
    serializado = json_util.dumps(registros, sort_keys=True)
    cache = ROOT / 'datos_locales'
    cache.mkdir(exist_ok=True)
    (cache / 'ordenes.json').write_text(serializado, encoding='utf-8')
    metadata = {'fecha_extraccion_utc': datetime.now(timezone.utc).isoformat(),
                'fuente': 'MongoDB Atlas / ecommerce_taller.ordenes',
                'conteos': conteos, 'mongodb_version': version,
                'sha256_instantanea': hashlib.sha256(serializado.encode()).hexdigest()}
    (cache / 'metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    return pd.DataFrame(registros), metadata


def cargar():
    cache = ROOT / 'datos_locales'
    if not (cache / 'ordenes.json').exists():
        return extraer()
    registros = json_util.loads((cache / 'ordenes.json').read_text(encoding='utf-8'))
    metadata = json.loads((cache / 'metadata.json').read_text(encoding='utf-8'))
    return pd.DataFrame(registros), metadata


def caracteristicas(raw):
    """Reglas fijas; la imputación se aprende después dentro de cada pipeline."""
    frame = pd.DataFrame(index=raw.index)
    get = lambda c: raw[c] if c in raw else pd.Series(np.nan, index=raw.index)
    fecha = pd.to_datetime(get('fecha_orden'), errors='coerce', utc=True, format='mixed')
    frame['mes_orden'] = fecha.dt.month.astype(float)
    frame['cantidad_items'] = get('items').map(lambda x: len(x) if isinstance(x, list) else np.nan)
    frame['tiene_resena'] = get('resena').map(lambda x: int(isinstance(x, str) and bool(x.strip())))
    for col in ['total_orden', 'tiempo_entrega_dias']:
        valores = pd.to_numeric(get(col), errors='coerce').astype(float)
        frame[col] = valores.where(np.isfinite(valores) & (valores >= 0))
    for col in ['canal_venta', 'metodo_pago']:
        frame[col] = get(col).map(lambda x: str(x).strip() if pd.notna(x) and str(x).strip() else np.nan)
    # Equivalencias semánticas fijadas antes de entrenar; no usan el objetivo.
    canales = {'web': 'Web', 'mobile': 'Mobile', 'store': 'Store'}
    pagos = {'tarjeta': 'Tarjeta', 'tc': 'Tarjeta', 'tarjeta_credito': 'Tarjeta',
             'pse': 'PSE', 'efectivo': 'Efectivo'}
    for col, equivalencias in [('canal_venta', canales), ('metodo_pago', pagos)]:
        frame[col] = frame[col].map(lambda x: equivalencias.get(x.casefold(), x) if isinstance(x,str) else x)
    return frame


def guardar_json(nombre, value):
    dest = ROOT / 'resultados' / nombre
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def guardar_figura(nombre, fig):
    dest = ROOT / 'resultados' / 'figuras'
    dest.mkdir(exist_ok=True)
    fig.savefig(dest / nombre, dpi=160, bbox_inches='tight')
