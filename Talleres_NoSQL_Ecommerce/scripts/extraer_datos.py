"""Renueva la instantánea local sin exportar documentos a la salida pública."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.datos import extraer

if __name__=='__main__':
    datos, metadata=extraer()
    print('Extracción finalizada:',len(datos),'órdenes; huella',metadata['sha256_instantanea'])
