"""Las 40 consultas se prueban con PyMongo y se exportan a MongoDB Playground.

Las operaciones son de lectura. No se usa $out, $merge ni modificaciones.
"""
import json
from pathlib import Path

CONSULTAS = []


def add(n, titulo, coleccion, tipo='aggregate', **opciones):
    CONSULTAS.append(dict(numero=n, titulo=titulo, coleccion=coleccion, tipo=tipo, **opciones))


def num(field):
    return {'$convert': {'input': field, 'to': 'double', 'onError': None, 'onNull': None}}


def fecha(field):
    return {'$convert': {'input': field, 'to': 'date', 'onError': None, 'onNull': None}}


def precio(field='$precio_base'):
    return num({'$replaceAll': {'input': {'$toString': field}, 'find': {'$literal': '$'}, 'replacement': ''}})


VALIDAS = {'estado': {'$nin': ['Cancelada', 'Devuelta']}}
CLIENTE = {'$lookup': {'from': 'clientes', 'localField': 'id_cliente', 'foreignField': '_id', 'as': 'cliente'}}
PRODUCTO = {'$lookup': {'from': 'productos', 'localField': 'items.id_producto', 'foreignField': '_id', 'as': 'producto'}}
MONTO = {'$set': {'monto': num('$total_orden')}}
FECHA = {'$set': {'fecha': fecha('$fecha_orden')}}
MENSUAL = [{'$match': VALIDAS}, FECHA, MONTO, {'$match': {'fecha': {'$ne': None}}},
           {'$group': {'_id': {'$dateTrunc': {'date': '$fecha', 'unit': 'month'}},
                       'ingresos': {'$sum': '$monto'}, 'ordenes': {'$sum': 1}}}]

add(1, 'Inspección inicial de las tres colecciones', '*', 'inspeccion')
add(2, 'Productos de la categoría Hogar', 'productos', 'find', filtro={'categoria': 'Hogar'},
    proyeccion={'_id': 0, 'sku': 1, 'nombre': 1, 'marca': 1, 'stock': 1})
add(3, 'Inventario de hasta 15 unidades', 'productos', 'find', filtro={'stock': {'$lte': 15}}, orden=[['stock', 1], ['_id', 1]])
add(4, 'Órdenes canceladas o devueltas', 'ordenes', 'find', filtro={'estado': {'$in': ['Cancelada', 'Devuelta']}},
    proyeccion={'_id': 1, 'id_cliente': 1, 'estado': 1, 'total_orden': 1})
add(5, 'Ciudad nula o ausente: conteo y cinco ejemplos', 'clientes', 'find', filtro={'ciudad': None}, limite=5, contar=True)
add(6, 'Clientes de Colombia o Cuba', 'clientes', 'find', filtro={'direccion.pais': {'$in': ['Colombia', 'Cuba']}},
    proyeccion={'_id': 0, 'nombre': 1, 'email': 1, 'segmento': 1})
add(7, 'Productos negros XL por peso descendente', 'productos', 'find',
    filtro={'atributos.color': 'Negro', 'atributos.talla': 'XL'}, orden=[['atributos.peso_kg', -1], ['_id', 1]])
add(8, 'Órdenes Web con total estrictamente entre 500 y 1500', 'ordenes', 'find',
    filtro={'canal_venta': 'Web', 'total_orden': {'$gt': 500, '$lt': 1500}})
add(9, 'Correos del dominio example.net', 'clientes', 'find', filtro={'email': {'$regex': '@example\\.net$', '$options': 'i'}})
add(10, 'Diez órdenes con mayor tiempo de entrega', 'ordenes', 'find', filtro={},
    proyeccion={'_id': 1, 'canal_venta': 1, 'estado': 1, 'tiempo_entrega_dias': 1},
    orden=[['tiempo_entrega_dias', -1], ['_id', 1]], limite=10)
add(11, 'Órdenes del primer trimestre de 2026', 'ordenes', pipeline=[FECHA,
    {'$match': {'$expr': {'$and': [{'$gte': ['$fecha', {'$dateFromString': {'dateString': '2026-01-01T00:00:00Z'}}]},
                                 {'$lt': ['$fecha', {'$dateFromString': {'dateString': '2026-04-01T00:00:00Z'}}]}]}}},
    {'$count': 'total_ordenes'}])
add(12, 'Tres productos distintos y pago con tarjeta', 'ordenes', 'find', filtro={
    'items': {'$size': 3}, 'metodo_pago': 'Tarjeta',
    '$expr': {'$eq': [{'$size': {'$setUnion': ['$items.id_producto', []]}}, 3]}})
add(13, 'Un ítem con al menos cinco unidades y precio superior a cien', 'ordenes', 'find',
    filtro={'items': {'$elemMatch': {'cantidad': {'$gte': 5}, 'precio_unit': {'$gt': 100}}}})
add(14, 'Ventas por canal y estado', 'ordenes', pipeline=[MONTO,
    {'$group': {'_id': {'canal': '$canal_venta', 'estado': '$estado'}, 'ordenes': {'$sum': 1}, 'ingreso_total': {'$sum': '$monto'}, 'ticket_promedio': {'$avg': '$monto'}}},
    {'$sort': {'ordenes': -1, '_id.canal': 1, '_id.estado': 1}}])
add(15, 'Distribución de clientes por país y segmento', 'clientes', pipeline=[
    {'$group': {'_id': {'pais': '$direccion.pais', 'segmento': '$segmento'}, 'clientes': {'$sum': 1}}},
    {'$sort': {'clientes': -1, '_id.pais': 1, '_id.segmento': 1}}])
add(16, 'Diez referencias más vendidas excluyendo canceladas', 'ordenes', pipeline=[
    {'$match': {'estado': {'$ne': 'Cancelada'}}}, {'$unwind': '$items'},
    {'$group': {'_id': '$items.id_producto', 'unidades': {'$sum': num('$items.cantidad')}}}, {'$sort': {'unidades': -1, '_id': 1}}, {'$limit': 10}])
add(17, 'Entrega por método de pago en órdenes entregadas', 'ordenes', pipeline=[
    {'$match': {'estado': 'Entregada'}}, {'$set': {'dias': num('$tiempo_entrega_dias')}},
    {'$group': {'_id': '$metodo_pago', 'minimo': {'$min': '$dias'}, 'promedio': {'$avg': '$dias'}, 'maximo': {'$max': '$dias'}, 'ordenes': {'$sum': 1}}}, {'$sort': {'_id': 1}}])
add(18, 'Porcentaje de reseñas nulas o ausentes frente a registradas', 'ordenes', pipeline=[
    {'$group': {'_id': None, 'total': {'$sum': 1}, 'sin_resena': {'$sum': {'$cond': [{'$eq': [{'$ifNull': ['$resena', None]}, None]}, 1, 0]}}}},
    {'$project': {'_id': 0, 'total': 1, 'sin_resena': 1, 'con_resena': {'$subtract': ['$total', '$sin_resena']},
                  'sin_resena_pct': {'$multiply': [100, {'$divide': ['$sin_resena', '$total']}]},
                  'con_resena_pct': {'$multiply': [100, {'$divide': [{'$subtract': ['$total', '$sin_resena']}, '$total']}]}}}])
add(19, 'Clientes por año de registro', 'clientes', pipeline=[{'$set': {'fecha': fecha('$fecha_registro')}},
    {'$group': {'_id': {'$year': '$fecha'}, 'clientes': {'$sum': 1}}}, {'$sort': {'_id': 1}}])
add(20, 'Categorías con más de 500 unidades en stock', 'productos', pipeline=[
    {'$group': {'_id': '$categoria', 'stock_total': {'$sum': num('$stock')}, 'skus': {'$addToSet': '$sku'}}},
    {'$match': {'stock_total': {'$gt': 500}}}, {'$project': {'stock_total': 1, 'skus_distintos': {'$size': '$skus'}}}, {'$sort': {'stock_total': -1, '_id': 1}}])
add(21, 'Valor monetario del inventario por categoría', 'productos', pipeline=[
    {'$set': {'precio_numerico': precio()}}, {'$group': {'_id': '$categoria', 'valor_inventario': {'$sum': {'$multiply': ['$precio_numerico', num('$stock')]}},
    'precios_no_convertibles': {'$sum': {'$cond': [{'$eq': ['$precio_numerico', None]}, 1, 0]}}}}, {'$sort': {'valor_inventario': -1, '_id': 1}}])
add(22, 'Gasto y órdenes por segmento, excluyendo canceladas', 'ordenes', pipeline=[
    {'$match': {'estado': {'$ne': 'Cancelada'}}}, CLIENTE, {'$unwind': '$cliente'}, MONTO,
    {'$group': {'_id': '$cliente.segmento', 'gasto_total': {'$sum': '$monto'}, 'ordenes': {'$sum': 1}}}, {'$sort': {'gasto_total': -1, '_id': 1}}])
add(23, 'Ingresos brutos y unidades por categoría y marca', 'ordenes', pipeline=[
    {'$unwind': '$items'}, PRODUCTO, {'$unwind': '$producto'},
    {'$group': {'_id': {'categoria': '$producto.categoria', 'marca': '$producto.marca'},
    'ingresos_brutos': {'$sum': {'$multiply': [num('$items.cantidad'), num('$items.precio_unit')]}}, 'unidades': {'$sum': num('$items.cantidad')}}},
    {'$sort': {'ingresos_brutos': -1, '_id.categoria': 1, '_id.marca': 1}}])
add(24, 'Diez clientes VIP por facturación válida', 'ordenes', pipeline=[{'$match': VALIDAS}, MONTO,
    {'$group': {'_id': '$id_cliente', 'numero_ordenes': {'$sum': 1}, 'ticket_promedio': {'$avg': '$monto'}, 'gasto_total': {'$sum': '$monto'}}},
    {'$sort': {'gasto_total': -1, '_id': 1}}, {'$limit': 10},
    {'$lookup': {'from': 'clientes', 'localField': '_id', 'foreignField': '_id', 'as': 'cliente'}}, {'$unwind': '$cliente'},
    {'$project': {'nombre': '$cliente.nombre', 'email': '$cliente.email', 'pais': '$cliente.direccion.pais', 'numero_ordenes': 1, 'ticket_promedio': 1, 'gasto_total': 1}}])
add(25, 'Discrepancias superiores al veinte por ciento del precio base', 'ordenes', pipeline=[
    {'$unwind': '$items'}, PRODUCTO, {'$unwind': '$producto'}, {'$set': {'base': precio('$producto.precio_base'), 'efectivo': num('$items.precio_unit')}},
    {'$match': {'base': {'$gt': 0}, 'efectivo': {'$ne': None}}},
    {'$set': {'desviacion_relativa': {'$divide': [{'$abs': {'$subtract': ['$efectivo', '$base']}}, '$base']}}},
    {'$match': {'desviacion_relativa': {'$gt': 0.2}}},
    {'$project': {'id_producto': '$items.id_producto', 'sku': '$producto.sku', 'base': 1, 'efectivo': 1, 'desviacion_relativa': 1}}, {'$sort': {'desviacion_relativa': -1, '_id': 1}}])
add(26, 'Productos nunca incluidos en órdenes', 'productos', pipeline=[
    {'$lookup': {'from': 'ordenes', 'localField': '_id', 'foreignField': 'items.id_producto', 'as': 'ordenes_producto'}},
    {'$match': {'ordenes_producto': {'$size': 0}}}, {'$project': {'_id': 1, 'sku': 1, 'nombre': 1, 'categoria': 1, 'stock': 1}}])
add(27, 'Tasa de cancelación por país y canal', 'ordenes', pipeline=[CLIENTE, {'$unwind': '$cliente'},
    {'$group': {'_id': {'pais': '$cliente.direccion.pais', 'canal': '$canal_venta'}, 'total': {'$sum': 1},
     'canceladas': {'$sum': {'$cond': [{'$eq': ['$estado', 'Cancelada']}, 1, 0]}}}},
    {'$set': {'cancelacion_pct': {'$multiply': [100, {'$divide': ['$canceladas', '$total']}]}}}, {'$sort': {'cancelacion_pct': -1, '_id.pais': 1, '_id.canal': 1}}])
add(28, 'Ingresos, órdenes y clientes únicos por mes', 'ordenes', pipeline=[{'$match': VALIDAS}, FECHA, MONTO,
    {'$match': {'fecha': {'$ne': None}}}, {'$group': {'_id': {'$dateToString': {'date': '$fecha', 'format': '%Y-%m'}},
    'ingresos': {'$sum': '$monto'}, 'ordenes': {'$sum': 1}, 'clientes': {'$addToSet': '$id_cliente'}}},
    {'$project': {'ingresos': 1, 'ordenes': 1, 'clientes_unicos': {'$size': '$clientes'}}}, {'$sort': {'_id': 1}}])
add(29, 'Peso enviado y entrega promedio por categoría', 'ordenes', pipeline=[{'$match': {'estado': 'Entregada'}},
    {'$unwind': '$items'}, PRODUCTO, {'$unwind': '$producto'},
    {'$group': {'_id': {'orden': '$_id', 'categoria': '$producto.categoria'},
     'peso': {'$sum': {'$multiply': [num('$items.cantidad'), num('$producto.atributos.peso_kg')]}}, 'dias': {'$first': num('$tiempo_entrega_dias')}}},
    {'$group': {'_id': '$_id.categoria', 'peso_total_kg': {'$sum': '$peso'}, 'entrega_promedio_dias': {'$avg': '$dias'}, 'ordenes': {'$sum': 1}}}, {'$sort': {'peso_total_kg': -1, '_id': 1}}])
add(30, 'Análisis multifacético de órdenes', 'ordenes', pipeline=[MONTO, {'$facet': {
    'top_metodos_pago': [{'$group': {'_id': '$metodo_pago', 'ingreso': {'$sum': '$monto'}}}, {'$sort': {'ingreso': -1, '_id': 1}}, {'$limit': 5}],
    'estados': [{'$group': {'_id': '$estado', 'ordenes': {'$sum': 1}}}, {'$sort': {'ordenes': -1, '_id': 1}}],
    'estadisticas_total': [{'$group': {'_id': None, 'minimo': {'$min': '$monto'}, 'promedio': {'$avg': '$monto'}, 'maximo': {'$max': '$monto'}, 'desviacion': {'$stdDevPop': '$monto'}}}]}}])
add(31, 'Acumulado y promedio móvil de tres meses calendario', 'ordenes', pipeline=MENSUAL + [
    {'$project': {'_id': 0, 'mes': '$_id', 'ingresos': 1}}, {'$densify': {'field': 'mes', 'range': {'step': 1, 'unit': 'month', 'bounds': 'full'}}},
    {'$set': {'ingresos': {'$ifNull': ['$ingresos', 0]}}},
    {'$setWindowFields': {'sortBy': {'mes': 1}, 'output': {
        'ingreso_acumulado': {'$sum': '$ingresos', 'window': {'documents': ['unbounded', 'current']}},
        'promedio_movil_3_meses': {'$avg': '$ingresos', 'window': {'range': [-2, 0], 'unit': 'month'}}}}}, {'$sort': {'mes': 1}}])
add(32, 'Ranking de productos y participación en su categoría', 'ordenes', pipeline=[{'$match': VALIDAS}, {'$unwind': '$items'}, PRODUCTO, {'$unwind': '$producto'},
    {'$group': {'_id': {'producto': '$items.id_producto', 'categoria': '$producto.categoria'}, 'ingreso': {'$sum': {'$multiply': [num('$items.cantidad'), num('$items.precio_unit')]}}}},
    {'$setWindowFields': {'partitionBy': '$_id.categoria', 'sortBy': {'ingreso': -1}, 'output': {
     'ranking': {'$denseRank': {}}, 'ingreso_categoria': {'$sum': '$ingreso', 'window': {'documents': ['unbounded', 'unbounded']}}}}},
    {'$set': {'participacion_pct': {'$cond': [{'$gt': ['$ingreso_categoria', 0]}, {'$multiply': [100, {'$divide': ['$ingreso', '$ingreso_categoria']}]}, None]}}},
    {'$sort': {'_id.categoria': 1, 'ranking': 1, '_id.producto': 1}}])
add(33, 'RFM relativo al último pedido válido observado', 'ordenes', pipeline=[{'$match': VALIDAS}, FECHA, MONTO, {'$match': {'fecha': {'$ne': None}}},
    {'$group': {'_id': '$id_cliente', 'ultima_compra': {'$max': '$fecha'}, 'frequency': {'$sum': 1}, 'monetary': {'$sum': '$monto'}}},
    {'$setWindowFields': {'output': {'referencia': {'$max': '$ultima_compra', 'window': {'documents': ['unbounded', 'unbounded']}},
        'umbral_monetario': {'$avg': '$monetary', 'window': {'documents': ['unbounded', 'unbounded']}}}}},
    {'$set': {'recency_dias': {'$dateDiff': {'startDate': '$ultima_compra', 'endDate': '$referencia', 'unit': 'day'}}}},
    {'$set': {'segmento_rfm': {'$switch': {'branches': [
        {'case': {'$and': [{'$lte': ['$recency_dias', 90]}, {'$gte': ['$frequency', 3]}, {'$gte': ['$monetary', '$umbral_monetario']}]}, 'then': 'Alto'},
        {'case': {'$and': [{'$lte': ['$recency_dias', 180]}, {'$gte': ['$frequency', 2]}]}, 'then': 'Medio'}], 'default': 'Bajo'}}}},
    {'$sort': {'monetary': -1, '_id': 1}}])
add(34, 'Retención por cohorte de registro y año de compra', 'clientes', pipeline=[{'$set': {'registro': fecha('$fecha_registro')}},
    {'$lookup': {'from': 'ordenes', 'localField': '_id', 'foreignField': 'id_cliente', 'as': 'compras'}}, {'$unwind': '$compras'},
    {'$match': {'compras.estado': {'$nin': ['Cancelada', 'Devuelta']}}}, {'$set': {'compra': fecha('$compras.fecha_orden')}},
    {'$match': {'registro': {'$ne': None}, 'compra': {'$ne': None}, '$expr': {'$gte': ['$compra', '$registro']}}},
    {'$group': {'_id': {'cohorte': {'$year': '$registro'}, 'ano_compra': {'$year': '$compra'}}, 'clientes': {'$addToSet': '$_id'}}},
    {'$project': {'clientes_activos': {'$size': '$clientes'}}}, {'$sort': {'_id.cohorte': 1, '_id.ano_compra': 1}}])
add(35, 'Diez pares de productos comprados juntos', 'ordenes', pipeline=[
    {'$project': {'productos': {'$setUnion': [{'$ifNull': ['$items.id_producto', []]}, []]}}},
    {'$match': {'$expr': {'$gte': [{'$size': '$productos'}, 2]}}}, {'$set': {'pares': '$productos'}},
    {'$unwind': '$productos'}, {'$unwind': '$pares'}, {'$match': {'$expr': {'$lt': ['$productos', '$pares']}}},
    {'$group': {'_id': {'producto_a': '$productos', 'producto_b': '$pares'}, 'ordenes_con_par': {'$sum': 1}}},
    {'$sort': {'ordenes_con_par': -1, '_id.producto_a': 1, '_id.producto_b': 1}}, {'$limit': 10}])
add(36, 'Días promedio entre compras sucesivas', 'ordenes', pipeline=[{'$match': VALIDAS}, FECHA, {'$match': {'fecha': {'$ne': None}}},
    {'$setWindowFields': {'partitionBy': '$id_cliente', 'sortBy': {'fecha': 1, '_id': 1}, 'output': {'anterior': {'$shift': {'output': '$fecha', 'by': -1, 'default': None}}}}},
    {'$match': {'anterior': {'$ne': None}}}, {'$set': {'dias': {'$divide': [{'$subtract': ['$fecha', '$anterior']}, 86400000]}}},
    {'$group': {'_id': '$id_cliente', 'intervalos': {'$sum': 1}, 'dias_promedio_entre_compras': {'$avg': '$dias'}}}, {'$sort': {'dias_promedio_entre_compras': -1, '_id': 1}}])
add(37, 'Z-score del monto dentro del segmento del cliente', 'ordenes', pipeline=[CLIENTE, {'$unwind': '$cliente'}, MONTO,
    {'$setWindowFields': {'partitionBy': '$cliente.segmento', 'output': {
     'media_segmento': {'$avg': '$monto', 'window': {'documents': ['unbounded', 'unbounded']}},
     'desviacion_segmento': {'$stdDevPop': '$monto', 'window': {'documents': ['unbounded', 'unbounded']}}}}},
    {'$set': {'z_score': {'$cond': [{'$gt': ['$desviacion_segmento', 0]}, {'$divide': [{'$subtract': ['$monto', '$media_segmento']}, '$desviacion_segmento']}, None]}}},
    {'$project': {'total_orden': 1, 'segmento': '$cliente.segmento', 'media_segmento': 1, 'desviacion_segmento': 1, 'z_score': 1,
     'etiqueta': {'$switch': {'branches': [
        {'case': {'$eq': ['$monto', None]}, 'then': 'Sin monto válido'},
        {'case': {'$gt': ['$z_score', 2.5]}, 'then': 'Anomalía'}], 'default': 'Normal'}}}}, {'$sort': {'z_score': -1, '_id': 1}}])
add(38, 'Auditoría financiera y de referencia de cliente', 'ordenes', pipeline=[CLIENTE, MONTO,
    {'$set': {'total_items': {'$sum': {'$map': {'input': {'$ifNull': ['$items', []]}, 'as': 'i', 'in': {'$multiply': [num('$$i.cantidad'), num('$$i.precio_unit')]}}}},
              'cliente_huerfano': {'$eq': [{'$size': '$cliente'}, 0]}}},
    {'$set': {'diferencia': {'$abs': {'$subtract': ['$monto', '$total_items']}}}},
    {'$facet': {'resumen': [{'$group': {'_id': None, 'ordenes': {'$sum': 1},
      'totales_inconsistentes': {'$sum': {'$cond': [{'$gt': ['$diferencia', 0.01]}, 1, 0]}},
      'totales_no_convertibles': {'$sum': {'$cond': [{'$eq': ['$monto', None]}, 1, 0]}},
      'clientes_huerfanos': {'$sum': {'$cond': ['$cliente_huerfano', 1, 0]}}}}],
     'incidencias': [{'$match': {'$or': [{'diferencia': {'$gt': 0.01}}, {'cliente_huerfano': True}, {'monto': None}]}},
      {'$project': {'total_orden': 1, 'total_items': 1, 'diferencia': 1, 'cliente_huerfano': 1}}]}}])
add(39, 'Descuento implícito y correlación con unidades por producto', 'ordenes', pipeline=[{'$unwind': '$items'}, PRODUCTO, {'$unwind': '$producto'},
    {'$set': {'base': precio('$producto.precio_base'), 'efectivo': num('$items.precio_unit'), 'q': num('$items.cantidad')}},
    {'$match': {'base': {'$gt': 0}, 'efectivo': {'$ne': None}, 'q': {'$ne': None}}},
    {'$set': {'d': {'$divide': [{'$subtract': ['$base', '$efectivo']}, '$base']}}},
    {'$group': {'_id': '$items.id_producto', 'n': {'$sum': 1}, 'descuento_promedio': {'$avg': '$d'}, 'unidades': {'$sum': '$q'},
     'sd': {'$sum': '$d'}, 'sq': {'$sum': '$q'}, 'sdq': {'$sum': {'$multiply': ['$d', '$q']}},
     'sd2': {'$sum': {'$multiply': ['$d', '$d']}}, 'sq2': {'$sum': {'$multiply': ['$q', '$q']}}}},
    {'$set': {'numerador': {'$subtract': [{'$multiply': ['$n', '$sdq']}, {'$multiply': ['$sd', '$sq']}]},
              'var_d': {'$max': [0, {'$subtract': [{'$multiply': ['$n', '$sd2']}, {'$multiply': ['$sd', '$sd']}]}]},
              'var_q': {'$max': [0, {'$subtract': [{'$multiply': ['$n', '$sq2']}, {'$multiply': ['$sq', '$sq']}]}]}}},
    {'$project': {'n': 1, 'descuento_promedio': 1, 'unidades': 1, 'correlacion_pearson': {'$cond': [
       {'$and': [{'$gt': ['$var_d', 1e-12]}, {'$gt': ['$var_q', 1e-12]}, {'$gte': ['$n', 2]}]},
       {'$divide': ['$numerador', {'$sqrt': {'$multiply': ['$var_d', '$var_q']}}]}, None]}}}, {'$sort': {'_id': 1}}])
add(40, 'ABT por cliente con demografía, transacciones y abandono', 'clientes', pipeline=[
    {'$lookup': {'from': 'ordenes', 'pipeline': [FECHA, {'$group': {'_id': None, 'fecha_maxima': {'$max': '$fecha'}}}], 'as': 'referencia'}},
    {'$set': {'fecha_referencia': {'$arrayElemAt': ['$referencia.fecha_maxima', 0]}, 'registro': fecha('$fecha_registro')}},
    {'$lookup': {'from': 'ordenes', 'localField': '_id', 'foreignField': 'id_cliente', 'as': 'ordenes'}},
    {'$set': {'validas': {'$filter': {'input': '$ordenes', 'as': 'o', 'cond': {'$not': [{'$in': ['$$o.estado', ['Cancelada', 'Devuelta']]}]}}},
              'total_ordenes': {'$size': '$ordenes'},
              'canceladas': {'$size': {'$filter': {'input': '$ordenes', 'as': 'o', 'cond': {'$eq': ['$$o.estado', 'Cancelada']}}}}}},
    {'$lookup': {'from': 'ordenes', 'let': {'cliente_id': '$_id'}, 'pipeline': [
       {'$match': {'$expr': {'$eq': ['$id_cliente', '$$cliente_id']}, **VALIDAS}}, {'$unwind': '$items'}, PRODUCTO, {'$unwind': '$producto'},
       {'$group': {'_id': None, 'categorias': {'$addToSet': '$producto.categoria'}}}], 'as': 'diversidad'}},
    {'$lookup': {'from': 'ordenes', 'let': {'cliente_id': '$_id'}, 'pipeline': [
       {'$match': {'$expr': {'$eq': ['$id_cliente', '$$cliente_id']}}}, {'$group': {'_id': '$canal_venta', 'n': {'$sum': 1}}},
       {'$sort': {'n': -1, '_id': 1}}, {'$limit': 1}], 'as': 'canal'}},
    {'$set': {'ultima_compra': {'$max': {'$map': {'input': '$validas', 'as': 'o', 'in': fecha('$$o.fecha_orden')}}},
              'montos_validos': {'$map': {'input': '$validas', 'as': 'o', 'in': num('$$o.total_orden')}},
              'entregas_validas': {'$map': {'input': '$validas', 'as': 'o', 'in': num('$$o.tiempo_entrega_dias')}}}},
    {'$project': {'segmento': 1, 'pais': '$direccion.pais', 'total_ordenes': 1,
       'antiguedad_dias': {'$dateDiff': {'startDate': '$registro', 'endDate': '$fecha_referencia', 'unit': 'day'}},
       'tasa_cancelacion': {'$cond': [{'$gt': ['$total_ordenes', 0]}, {'$divide': ['$canceladas', '$total_ordenes']}, None]},
       'gasto_total': {'$sum': '$montos_validos'}, 'ticket_promedio': {'$avg': '$montos_validos'},
       'tiempo_entrega_promedio': {'$avg': '$entregas_validas'},
       'categorias_distintas_compradas': {'$size': {'$ifNull': [{'$arrayElemAt': ['$diversidad.categorias', 0]}, []]}},
       'canal_preferido': {'$arrayElemAt': ['$canal._id', 0]},
       'recency_dias': {'$dateDiff': {'startDate': '$ultima_compra', 'endDate': '$fecha_referencia', 'unit': 'day'}},
       'churn_flag': {'$cond': [{'$eq': ['$ultima_compra', None]}, None,
           {'$cond': [{'$gt': [{'$dateDiff': {'startDate': '$ultima_compra', 'endDate': '$fecha_referencia', 'unit': 'day'}}, 180]}, 1, 0]}]}}}, {'$sort': {'_id': 1}}])


def ejecutar(db, consulta):
    c = consulta
    if c['tipo'] == 'inspeccion':
        return [{nombre: db[nombre].find_one({}) for nombre in ['clientes', 'ordenes', 'productos']}]
    col = db[c['coleccion']]
    if c['tipo'] == 'aggregate':
        return list(col.aggregate(c['pipeline'], maxTimeMS=120000, allowDiskUse=False))
    cursor = col.find(c.get('filtro', {}), c.get('proyeccion'))
    if 'orden' in c:
        cursor = cursor.sort(c['orden'])
    if 'limite' in c:
        cursor = cursor.limit(c['limite'])
    documents = list(cursor)
    if c.get('contar'):
        return [{'total': col.count_documents(c['filtro']), 'ejemplos': documents}]
    return documents


def exportar_js(destino):
    js = lambda obj: json.dumps(obj, ensure_ascii=False, indent=2)
    bloques = ['''// TALLER 1 · 40 consultas NoSQL · Fase individual
// Johan Sebastian Sierra Torres · Código 202624818
// Fuente de enunciados: github.com/jaen121/taller-nosql-ecommerce
// Conecta MongoDB for VS Code con MONGODB_URI de tu .env (no pegues claves aquí).
// Ejecuta todo con CONSULTA = 0 o elige un número del 1 al 40.
// Las consultas únicamente leen ecommerce_taller. No crean índices ni colecciones.
// "Válidas" significa no Cancelada ni Devuelta cuando así se indica.
use('ecommerce_taller');
const CONSULTA = 0;
const consultas = {};''']
    for c in CONSULTAS:
        if c['tipo'] == 'inspeccion':
            expression = "({clientes: db.clientes.findOne({}), ordenes: db.ordenes.findOne({}), productos: db.productos.findOne({})})"
        elif c['tipo'] == 'aggregate':
            expression = f"db.{c['coleccion']}.aggregate({js(c['pipeline'])}, {{maxTimeMS:120000, allowDiskUse:false}}).toArray()"
        else:
            expression = f"db.{c['coleccion']}.find({js(c.get('filtro', {}))}, {js(c.get('proyeccion', {}))})"
            if 'orden' in c:
                expression += '.sort(' + js(dict(c['orden'])) + ')'
            if 'limite' in c:
                expression += f".limit({c['limite']})"
            expression += '.toArray()'
            if c.get('contar'):
                expression = f"({{total:db.{c['coleccion']}.countDocuments({js(c['filtro'])}), ejemplos:{expression}}})"
        bloques.append(f"\n// Consulta {c['numero']:02d}: {c['titulo']}\nconsultas[{c['numero']}] = () => (\n{expression}\n);")
    bloques.append('''
if (!Number.isInteger(CONSULTA) || CONSULTA < 0 || CONSULTA > 40) {
  throw new Error('CONSULTA debe ser un entero entre 0 y 40.');
}
const numeros = CONSULTA === 0 ? Array.from({length:40}, (_,i)=>i+1) : [CONSULTA];
const resultados = numeros.map(numero => ({consulta:numero, resultado:consultas[numero]()}));
resultados; // MongoDB Playground muestra este resultado final.
''')
    Path(destino).write_text('\n'.join(bloques), encoding='utf-8')
