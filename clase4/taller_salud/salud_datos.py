"""Acceso SELECT a Neon. No contiene credenciales ni exporta registros individuales."""
from pathlib import Path
import os
import re

from dotenv import load_dotenv
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent
TABLAS = ['especialidades', 'consultorios', 'medicos', 'pacientes', 'citas', 'historiales_clinicos']
SQL_MASTER = """
SELECT c.id_cita, c.fecha_hora, c.dias_anticipacion, c.es_telemedicina,
       c.estado AS estado_cita, c.tiempo_espera_min, c.duracion_min, c.costo_total,
       p.id_paciente, p.documento, p.nombres AS nombres_paciente,
       p.apellidos AS apellidos_paciente, p.fecha_nacimiento, p.genero,
       p.estrato, p.imc, p.hipertension, p.diabetes,
       p.telefono AS telefono_paciente, p.email AS email_paciente,
       m.id_medico, m.anios_experiencia, e.id_especialidad,
       e.nombre AS especialidad, e.tarifa_base,
       h.id_historial, h.presion_sistolica, h.presion_diastolica,
       h.nivel_glucosa, h.nivel_riesgo, h.diagnostico
FROM public.citas c
JOIN public.pacientes p ON p.id_paciente=c.id_paciente
JOIN public.medicos m ON m.id_medico=c.id_medico
JOIN public.especialidades e ON e.id_especialidad=m.id_especialidad
LEFT JOIN public.historiales_clinicos h ON h.id_cita=c.id_cita
ORDER BY c.id_cita
"""


def crear_engine_lectura():
    """Pool nuevo; modo read-only aplicado en CADA checkout, no solo al conectar."""
    load_dotenv(ROOT / '.env', override=False)
    raw = os.getenv('DATABASE_URL_ESTUDIANTE')
    if not raw:
        raise RuntimeError('Falta DATABASE_URL_ESTUDIANTE. Configura el archivo local .env.')
    try:
        url = make_url(raw).set(drivername='postgresql+psycopg2')
        engine = create_engine(
            url, connect_args={'connect_timeout': 15, 'sslmode': 'require'},
            pool_pre_ping=True, hide_parameters=True, echo=False,
            isolation_level='REPEATABLE READ',
            execution_options={'postgresql_readonly': True},
        )
    except Exception:
        raise RuntimeError('No se pudo configurar la conexión; revisa la variable local.') from None

    @event.listens_for(engine, 'checkout')
    def preparar_transaccion(dbapi, registro, proxy):
        # rollback termina transacciones residuales; set_session no altera el servidor.
        dbapi.rollback()
        dbapi.set_session(readonly=True)

    @event.listens_for(engine, 'before_cursor_execute')
    def solo_select(conn, cursor, statement, params, context, executemany):
        sql = statement.strip().rstrip(';')
        if not re.match(r'^SELECT\b', sql, re.I) or ';' in sql:
            raise RuntimeError('Este proyecto solo permite una consulta SELECT por ejecución.')

    return engine


def abrir_snapshot(engine):
    """Conexión con instantánea consistente durante toda la extracción y sus auditorías."""
    try:
        conn = engine.connect()
        assert conn.execute(text("SELECT current_setting('transaction_read_only')")).scalar_one() == 'on'
        assert conn.execute(text('SELECT 1')).scalar_one() == 1
        return conn
    except Exception:
        # Nunca propagar la excepción DBAPI: puede incluir endpoint o credenciales.
        if 'conn' in locals():
            conn.close()
        raise RuntimeError('No se pudo validar la conexión de solo lectura. No se muestran detalles sensibles.') from None


def resumen_citas_en_vivo():
    """Lee agregados actuales en una misma instantánea; no recupera filas individuales."""
    import pandas as pd

    engine = crear_engine_lectura()
    try:
        with abrir_snapshot(engine) as conn:
            resumen = dict(conn.execute(text("""
                SELECT COUNT(*) AS total,
                       COUNT(*) FILTER (WHERE es_telemedicina IS TRUE) AS telemedicina,
                       COUNT(*) FILTER (WHERE estado IS NULL) AS sin_estado
                FROM public.citas
            """)).mappings().one())
            estados = pd.read_sql(text("""
                SELECT COALESCE(estado, 'Sin estado') AS estado, COUNT(*) AS citas
                FROM public.citas
                GROUP BY estado
                ORDER BY citas DESC, estado
            """), conn)
            fechas = pd.read_sql(text("""
                SELECT CAST(fecha_hora AS date) AS fecha, COUNT(*) AS citas
                FROM public.citas
                GROUP BY CAST(fecha_hora AS date)
                ORDER BY fecha DESC NULLS LAST
            """), conn)
        return resumen, estados, fechas
    finally:
        engine.dispose()
