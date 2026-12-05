// TALLER 1 · 40 consultas NoSQL · Fase individual
// Johan Sebastian Sierra Torres · Código 202624818
// Fuente de enunciados: github.com/jaen121/taller-nosql-ecommerce
// Conecta MongoDB for VS Code con MONGODB_URI de tu .env (no pegues claves aquí).
// Ejecuta todo con CONSULTA = 0 o elige un número del 1 al 40.
// Las consultas únicamente leen ecommerce_taller. No crean índices ni colecciones.
// "Válidas" significa no Cancelada ni Devuelta cuando así se indica.
use('ecommerce_taller');
const CONSULTA = 0;
const consultas = {};

// Consulta 01: Inspección inicial de las tres colecciones
consultas[1] = () => (
({clientes: db.clientes.findOne({}), ordenes: db.ordenes.findOne({}), productos: db.productos.findOne({})})
);

// Consulta 02: Productos de la categoría Hogar
consultas[2] = () => (
db.productos.find({
  "categoria": "Hogar"
}, {
  "_id": 0,
  "sku": 1,
  "nombre": 1,
  "marca": 1,
  "stock": 1
}).toArray()
);

// Consulta 03: Inventario de hasta 15 unidades
consultas[3] = () => (
db.productos.find({
  "stock": {
    "$lte": 15
  }
}, {}).sort({
  "stock": 1,
  "_id": 1
}).toArray()
);

// Consulta 04: Órdenes canceladas o devueltas
consultas[4] = () => (
db.ordenes.find({
  "estado": {
    "$in": [
      "Cancelada",
      "Devuelta"
    ]
  }
}, {
  "_id": 1,
  "id_cliente": 1,
  "estado": 1,
  "total_orden": 1
}).toArray()
);

// Consulta 05: Ciudad nula o ausente: conteo y cinco ejemplos
consultas[5] = () => (
({total:db.clientes.countDocuments({
  "ciudad": null
}), ejemplos:db.clientes.find({
  "ciudad": null
}, {}).limit(5).toArray()})
);

// Consulta 06: Clientes de Colombia o Cuba
consultas[6] = () => (
db.clientes.find({
  "direccion.pais": {
    "$in": [
      "Colombia",
      "Cuba"
    ]
  }
}, {
  "_id": 0,
  "nombre": 1,
  "email": 1,
  "segmento": 1
}).toArray()
);

// Consulta 07: Productos negros XL por peso descendente
consultas[7] = () => (
db.productos.find({
  "atributos.color": "Negro",
  "atributos.talla": "XL"
}, {}).sort({
  "atributos.peso_kg": -1,
  "_id": 1
}).toArray()
);

// Consulta 08: Órdenes Web con total estrictamente entre 500 y 1500
consultas[8] = () => (
db.ordenes.find({
  "canal_venta": "Web",
  "total_orden": {
    "$gt": 500,
    "$lt": 1500
  }
}, {}).toArray()
);

// Consulta 09: Correos del dominio example.net
consultas[9] = () => (
db.clientes.find({
  "email": {
    "$regex": "@example\\.net$",
    "$options": "i"
  }
}, {}).toArray()
);

// Consulta 10: Diez órdenes con mayor tiempo de entrega
consultas[10] = () => (
db.ordenes.find({}, {
  "_id": 1,
  "canal_venta": 1,
  "estado": 1,
  "tiempo_entrega_dias": 1
}).sort({
  "tiempo_entrega_dias": -1,
  "_id": 1
}).limit(10).toArray()
);

// Consulta 11: Órdenes del primer trimestre de 2026
consultas[11] = () => (
db.ordenes.aggregate([
  {
    "$set": {
      "fecha": {
        "$convert": {
          "input": "$fecha_orden",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "$expr": {
        "$and": [
          {
            "$gte": [
              "$fecha",
              {
                "$dateFromString": {
                  "dateString": "2026-01-01T00:00:00Z"
                }
              }
            ]
          },
          {
            "$lt": [
              "$fecha",
              {
                "$dateFromString": {
                  "dateString": "2026-04-01T00:00:00Z"
                }
              }
            ]
          }
        ]
      }
    }
  },
  {
    "$count": "total_ordenes"
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 12: Tres productos distintos y pago con tarjeta
consultas[12] = () => (
db.ordenes.find({
  "items": {
    "$size": 3
  },
  "metodo_pago": "Tarjeta",
  "$expr": {
    "$eq": [
      {
        "$size": {
          "$setUnion": [
            "$items.id_producto",
            []
          ]
        }
      },
      3
    ]
  }
}, {}).toArray()
);

// Consulta 13: Un ítem con al menos cinco unidades y precio superior a cien
consultas[13] = () => (
db.ordenes.find({
  "items": {
    "$elemMatch": {
      "cantidad": {
        "$gte": 5
      },
      "precio_unit": {
        "$gt": 100
      }
    }
  }
}, {}).toArray()
);

// Consulta 14: Ventas por canal y estado
consultas[14] = () => (
db.ordenes.aggregate([
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$group": {
      "_id": {
        "canal": "$canal_venta",
        "estado": "$estado"
      },
      "ordenes": {
        "$sum": 1
      },
      "ingreso_total": {
        "$sum": "$monto"
      },
      "ticket_promedio": {
        "$avg": "$monto"
      }
    }
  },
  {
    "$sort": {
      "ordenes": -1,
      "_id.canal": 1,
      "_id.estado": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 15: Distribución de clientes por país y segmento
consultas[15] = () => (
db.clientes.aggregate([
  {
    "$group": {
      "_id": {
        "pais": "$direccion.pais",
        "segmento": "$segmento"
      },
      "clientes": {
        "$sum": 1
      }
    }
  },
  {
    "$sort": {
      "clientes": -1,
      "_id.pais": 1,
      "_id.segmento": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 16: Diez referencias más vendidas excluyendo canceladas
consultas[16] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$ne": "Cancelada"
      }
    }
  },
  {
    "$unwind": "$items"
  },
  {
    "$group": {
      "_id": "$items.id_producto",
      "unidades": {
        "$sum": {
          "$convert": {
            "input": "$items.cantidad",
            "to": "double",
            "onError": null,
            "onNull": null
          }
        }
      }
    }
  },
  {
    "$sort": {
      "unidades": -1,
      "_id": 1
    }
  },
  {
    "$limit": 10
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 17: Entrega por método de pago en órdenes entregadas
consultas[17] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": "Entregada"
    }
  },
  {
    "$set": {
      "dias": {
        "$convert": {
          "input": "$tiempo_entrega_dias",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$group": {
      "_id": "$metodo_pago",
      "minimo": {
        "$min": "$dias"
      },
      "promedio": {
        "$avg": "$dias"
      },
      "maximo": {
        "$max": "$dias"
      },
      "ordenes": {
        "$sum": 1
      }
    }
  },
  {
    "$sort": {
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 18: Porcentaje de reseñas nulas o ausentes frente a registradas
consultas[18] = () => (
db.ordenes.aggregate([
  {
    "$group": {
      "_id": null,
      "total": {
        "$sum": 1
      },
      "sin_resena": {
        "$sum": {
          "$cond": [
            {
              "$eq": [
                {
                  "$ifNull": [
                    "$resena",
                    null
                  ]
                },
                null
              ]
            },
            1,
            0
          ]
        }
      }
    }
  },
  {
    "$project": {
      "_id": 0,
      "total": 1,
      "sin_resena": 1,
      "con_resena": {
        "$subtract": [
          "$total",
          "$sin_resena"
        ]
      },
      "sin_resena_pct": {
        "$multiply": [
          100,
          {
            "$divide": [
              "$sin_resena",
              "$total"
            ]
          }
        ]
      },
      "con_resena_pct": {
        "$multiply": [
          100,
          {
            "$divide": [
              {
                "$subtract": [
                  "$total",
                  "$sin_resena"
                ]
              },
              "$total"
            ]
          }
        ]
      }
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 19: Clientes por año de registro
consultas[19] = () => (
db.clientes.aggregate([
  {
    "$set": {
      "fecha": {
        "$convert": {
          "input": "$fecha_registro",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$group": {
      "_id": {
        "$year": "$fecha"
      },
      "clientes": {
        "$sum": 1
      }
    }
  },
  {
    "$sort": {
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 20: Categorías con más de 500 unidades en stock
consultas[20] = () => (
db.productos.aggregate([
  {
    "$group": {
      "_id": "$categoria",
      "stock_total": {
        "$sum": {
          "$convert": {
            "input": "$stock",
            "to": "double",
            "onError": null,
            "onNull": null
          }
        }
      },
      "skus": {
        "$addToSet": "$sku"
      }
    }
  },
  {
    "$match": {
      "stock_total": {
        "$gt": 500
      }
    }
  },
  {
    "$project": {
      "stock_total": 1,
      "skus_distintos": {
        "$size": "$skus"
      }
    }
  },
  {
    "$sort": {
      "stock_total": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 21: Valor monetario del inventario por categoría
consultas[21] = () => (
db.productos.aggregate([
  {
    "$set": {
      "precio_numerico": {
        "$convert": {
          "input": {
            "$replaceAll": {
              "input": {
                "$toString": "$precio_base"
              },
              "find": {
                "$literal": "$"
              },
              "replacement": ""
            }
          },
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$group": {
      "_id": "$categoria",
      "valor_inventario": {
        "$sum": {
          "$multiply": [
            "$precio_numerico",
            {
              "$convert": {
                "input": "$stock",
                "to": "double",
                "onError": null,
                "onNull": null
              }
            }
          ]
        }
      },
      "precios_no_convertibles": {
        "$sum": {
          "$cond": [
            {
              "$eq": [
                "$precio_numerico",
                null
              ]
            },
            1,
            0
          ]
        }
      }
    }
  },
  {
    "$sort": {
      "valor_inventario": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 22: Gasto y órdenes por segmento, excluyendo canceladas
consultas[22] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$ne": "Cancelada"
      }
    }
  },
  {
    "$lookup": {
      "from": "clientes",
      "localField": "id_cliente",
      "foreignField": "_id",
      "as": "cliente"
    }
  },
  {
    "$unwind": "$cliente"
  },
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$group": {
      "_id": "$cliente.segmento",
      "gasto_total": {
        "$sum": "$monto"
      },
      "ordenes": {
        "$sum": 1
      }
    }
  },
  {
    "$sort": {
      "gasto_total": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 23: Ingresos brutos y unidades por categoría y marca
consultas[23] = () => (
db.ordenes.aggregate([
  {
    "$unwind": "$items"
  },
  {
    "$lookup": {
      "from": "productos",
      "localField": "items.id_producto",
      "foreignField": "_id",
      "as": "producto"
    }
  },
  {
    "$unwind": "$producto"
  },
  {
    "$group": {
      "_id": {
        "categoria": "$producto.categoria",
        "marca": "$producto.marca"
      },
      "ingresos_brutos": {
        "$sum": {
          "$multiply": [
            {
              "$convert": {
                "input": "$items.cantidad",
                "to": "double",
                "onError": null,
                "onNull": null
              }
            },
            {
              "$convert": {
                "input": "$items.precio_unit",
                "to": "double",
                "onError": null,
                "onNull": null
              }
            }
          ]
        }
      },
      "unidades": {
        "$sum": {
          "$convert": {
            "input": "$items.cantidad",
            "to": "double",
            "onError": null,
            "onNull": null
          }
        }
      }
    }
  },
  {
    "$sort": {
      "ingresos_brutos": -1,
      "_id.categoria": 1,
      "_id.marca": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 24: Diez clientes VIP por facturación válida
consultas[24] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$nin": [
          "Cancelada",
          "Devuelta"
        ]
      }
    }
  },
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$group": {
      "_id": "$id_cliente",
      "numero_ordenes": {
        "$sum": 1
      },
      "ticket_promedio": {
        "$avg": "$monto"
      },
      "gasto_total": {
        "$sum": "$monto"
      }
    }
  },
  {
    "$sort": {
      "gasto_total": -1,
      "_id": 1
    }
  },
  {
    "$limit": 10
  },
  {
    "$lookup": {
      "from": "clientes",
      "localField": "_id",
      "foreignField": "_id",
      "as": "cliente"
    }
  },
  {
    "$unwind": "$cliente"
  },
  {
    "$project": {
      "nombre": "$cliente.nombre",
      "email": "$cliente.email",
      "pais": "$cliente.direccion.pais",
      "numero_ordenes": 1,
      "ticket_promedio": 1,
      "gasto_total": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 25: Discrepancias superiores al veinte por ciento del precio base
consultas[25] = () => (
db.ordenes.aggregate([
  {
    "$unwind": "$items"
  },
  {
    "$lookup": {
      "from": "productos",
      "localField": "items.id_producto",
      "foreignField": "_id",
      "as": "producto"
    }
  },
  {
    "$unwind": "$producto"
  },
  {
    "$set": {
      "base": {
        "$convert": {
          "input": {
            "$replaceAll": {
              "input": {
                "$toString": "$producto.precio_base"
              },
              "find": {
                "$literal": "$"
              },
              "replacement": ""
            }
          },
          "to": "double",
          "onError": null,
          "onNull": null
        }
      },
      "efectivo": {
        "$convert": {
          "input": "$items.precio_unit",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "base": {
        "$gt": 0
      },
      "efectivo": {
        "$ne": null
      }
    }
  },
  {
    "$set": {
      "desviacion_relativa": {
        "$divide": [
          {
            "$abs": {
              "$subtract": [
                "$efectivo",
                "$base"
              ]
            }
          },
          "$base"
        ]
      }
    }
  },
  {
    "$match": {
      "desviacion_relativa": {
        "$gt": 0.2
      }
    }
  },
  {
    "$project": {
      "id_producto": "$items.id_producto",
      "sku": "$producto.sku",
      "base": 1,
      "efectivo": 1,
      "desviacion_relativa": 1
    }
  },
  {
    "$sort": {
      "desviacion_relativa": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 26: Productos nunca incluidos en órdenes
consultas[26] = () => (
db.productos.aggregate([
  {
    "$lookup": {
      "from": "ordenes",
      "localField": "_id",
      "foreignField": "items.id_producto",
      "as": "ordenes_producto"
    }
  },
  {
    "$match": {
      "ordenes_producto": {
        "$size": 0
      }
    }
  },
  {
    "$project": {
      "_id": 1,
      "sku": 1,
      "nombre": 1,
      "categoria": 1,
      "stock": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 27: Tasa de cancelación por país y canal
consultas[27] = () => (
db.ordenes.aggregate([
  {
    "$lookup": {
      "from": "clientes",
      "localField": "id_cliente",
      "foreignField": "_id",
      "as": "cliente"
    }
  },
  {
    "$unwind": "$cliente"
  },
  {
    "$group": {
      "_id": {
        "pais": "$cliente.direccion.pais",
        "canal": "$canal_venta"
      },
      "total": {
        "$sum": 1
      },
      "canceladas": {
        "$sum": {
          "$cond": [
            {
              "$eq": [
                "$estado",
                "Cancelada"
              ]
            },
            1,
            0
          ]
        }
      }
    }
  },
  {
    "$set": {
      "cancelacion_pct": {
        "$multiply": [
          100,
          {
            "$divide": [
              "$canceladas",
              "$total"
            ]
          }
        ]
      }
    }
  },
  {
    "$sort": {
      "cancelacion_pct": -1,
      "_id.pais": 1,
      "_id.canal": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 28: Ingresos, órdenes y clientes únicos por mes
consultas[28] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$nin": [
          "Cancelada",
          "Devuelta"
        ]
      }
    }
  },
  {
    "$set": {
      "fecha": {
        "$convert": {
          "input": "$fecha_orden",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "fecha": {
        "$ne": null
      }
    }
  },
  {
    "$group": {
      "_id": {
        "$dateToString": {
          "date": "$fecha",
          "format": "%Y-%m"
        }
      },
      "ingresos": {
        "$sum": "$monto"
      },
      "ordenes": {
        "$sum": 1
      },
      "clientes": {
        "$addToSet": "$id_cliente"
      }
    }
  },
  {
    "$project": {
      "ingresos": 1,
      "ordenes": 1,
      "clientes_unicos": {
        "$size": "$clientes"
      }
    }
  },
  {
    "$sort": {
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 29: Peso enviado y entrega promedio por categoría
consultas[29] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": "Entregada"
    }
  },
  {
    "$unwind": "$items"
  },
  {
    "$lookup": {
      "from": "productos",
      "localField": "items.id_producto",
      "foreignField": "_id",
      "as": "producto"
    }
  },
  {
    "$unwind": "$producto"
  },
  {
    "$group": {
      "_id": {
        "orden": "$_id",
        "categoria": "$producto.categoria"
      },
      "peso": {
        "$sum": {
          "$multiply": [
            {
              "$convert": {
                "input": "$items.cantidad",
                "to": "double",
                "onError": null,
                "onNull": null
              }
            },
            {
              "$convert": {
                "input": "$producto.atributos.peso_kg",
                "to": "double",
                "onError": null,
                "onNull": null
              }
            }
          ]
        }
      },
      "dias": {
        "$first": {
          "$convert": {
            "input": "$tiempo_entrega_dias",
            "to": "double",
            "onError": null,
            "onNull": null
          }
        }
      }
    }
  },
  {
    "$group": {
      "_id": "$_id.categoria",
      "peso_total_kg": {
        "$sum": "$peso"
      },
      "entrega_promedio_dias": {
        "$avg": "$dias"
      },
      "ordenes": {
        "$sum": 1
      }
    }
  },
  {
    "$sort": {
      "peso_total_kg": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 30: Análisis multifacético de órdenes
consultas[30] = () => (
db.ordenes.aggregate([
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$facet": {
      "top_metodos_pago": [
        {
          "$group": {
            "_id": "$metodo_pago",
            "ingreso": {
              "$sum": "$monto"
            }
          }
        },
        {
          "$sort": {
            "ingreso": -1,
            "_id": 1
          }
        },
        {
          "$limit": 5
        }
      ],
      "estados": [
        {
          "$group": {
            "_id": "$estado",
            "ordenes": {
              "$sum": 1
            }
          }
        },
        {
          "$sort": {
            "ordenes": -1,
            "_id": 1
          }
        }
      ],
      "estadisticas_total": [
        {
          "$group": {
            "_id": null,
            "minimo": {
              "$min": "$monto"
            },
            "promedio": {
              "$avg": "$monto"
            },
            "maximo": {
              "$max": "$monto"
            },
            "desviacion": {
              "$stdDevPop": "$monto"
            }
          }
        }
      ]
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 31: Acumulado y promedio móvil de tres meses calendario
consultas[31] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$nin": [
          "Cancelada",
          "Devuelta"
        ]
      }
    }
  },
  {
    "$set": {
      "fecha": {
        "$convert": {
          "input": "$fecha_orden",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "fecha": {
        "$ne": null
      }
    }
  },
  {
    "$group": {
      "_id": {
        "$dateTrunc": {
          "date": "$fecha",
          "unit": "month"
        }
      },
      "ingresos": {
        "$sum": "$monto"
      },
      "ordenes": {
        "$sum": 1
      }
    }
  },
  {
    "$project": {
      "_id": 0,
      "mes": "$_id",
      "ingresos": 1
    }
  },
  {
    "$densify": {
      "field": "mes",
      "range": {
        "step": 1,
        "unit": "month",
        "bounds": "full"
      }
    }
  },
  {
    "$set": {
      "ingresos": {
        "$ifNull": [
          "$ingresos",
          0
        ]
      }
    }
  },
  {
    "$setWindowFields": {
      "sortBy": {
        "mes": 1
      },
      "output": {
        "ingreso_acumulado": {
          "$sum": "$ingresos",
          "window": {
            "documents": [
              "unbounded",
              "current"
            ]
          }
        },
        "promedio_movil_3_meses": {
          "$avg": "$ingresos",
          "window": {
            "range": [
              -2,
              0
            ],
            "unit": "month"
          }
        }
      }
    }
  },
  {
    "$sort": {
      "mes": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 32: Ranking de productos y participación en su categoría
consultas[32] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$nin": [
          "Cancelada",
          "Devuelta"
        ]
      }
    }
  },
  {
    "$unwind": "$items"
  },
  {
    "$lookup": {
      "from": "productos",
      "localField": "items.id_producto",
      "foreignField": "_id",
      "as": "producto"
    }
  },
  {
    "$unwind": "$producto"
  },
  {
    "$group": {
      "_id": {
        "producto": "$items.id_producto",
        "categoria": "$producto.categoria"
      },
      "ingreso": {
        "$sum": {
          "$multiply": [
            {
              "$convert": {
                "input": "$items.cantidad",
                "to": "double",
                "onError": null,
                "onNull": null
              }
            },
            {
              "$convert": {
                "input": "$items.precio_unit",
                "to": "double",
                "onError": null,
                "onNull": null
              }
            }
          ]
        }
      }
    }
  },
  {
    "$setWindowFields": {
      "partitionBy": "$_id.categoria",
      "sortBy": {
        "ingreso": -1
      },
      "output": {
        "ranking": {
          "$denseRank": {}
        },
        "ingreso_categoria": {
          "$sum": "$ingreso",
          "window": {
            "documents": [
              "unbounded",
              "unbounded"
            ]
          }
        }
      }
    }
  },
  {
    "$set": {
      "participacion_pct": {
        "$cond": [
          {
            "$gt": [
              "$ingreso_categoria",
              0
            ]
          },
          {
            "$multiply": [
              100,
              {
                "$divide": [
                  "$ingreso",
                  "$ingreso_categoria"
                ]
              }
            ]
          },
          null
        ]
      }
    }
  },
  {
    "$sort": {
      "_id.categoria": 1,
      "ranking": 1,
      "_id.producto": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 33: RFM relativo al último pedido válido observado
consultas[33] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$nin": [
          "Cancelada",
          "Devuelta"
        ]
      }
    }
  },
  {
    "$set": {
      "fecha": {
        "$convert": {
          "input": "$fecha_orden",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "fecha": {
        "$ne": null
      }
    }
  },
  {
    "$group": {
      "_id": "$id_cliente",
      "ultima_compra": {
        "$max": "$fecha"
      },
      "frequency": {
        "$sum": 1
      },
      "monetary": {
        "$sum": "$monto"
      }
    }
  },
  {
    "$setWindowFields": {
      "output": {
        "referencia": {
          "$max": "$ultima_compra",
          "window": {
            "documents": [
              "unbounded",
              "unbounded"
            ]
          }
        },
        "umbral_monetario": {
          "$avg": "$monetary",
          "window": {
            "documents": [
              "unbounded",
              "unbounded"
            ]
          }
        }
      }
    }
  },
  {
    "$set": {
      "recency_dias": {
        "$dateDiff": {
          "startDate": "$ultima_compra",
          "endDate": "$referencia",
          "unit": "day"
        }
      }
    }
  },
  {
    "$set": {
      "segmento_rfm": {
        "$switch": {
          "branches": [
            {
              "case": {
                "$and": [
                  {
                    "$lte": [
                      "$recency_dias",
                      90
                    ]
                  },
                  {
                    "$gte": [
                      "$frequency",
                      3
                    ]
                  },
                  {
                    "$gte": [
                      "$monetary",
                      "$umbral_monetario"
                    ]
                  }
                ]
              },
              "then": "Alto"
            },
            {
              "case": {
                "$and": [
                  {
                    "$lte": [
                      "$recency_dias",
                      180
                    ]
                  },
                  {
                    "$gte": [
                      "$frequency",
                      2
                    ]
                  }
                ]
              },
              "then": "Medio"
            }
          ],
          "default": "Bajo"
        }
      }
    }
  },
  {
    "$sort": {
      "monetary": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 34: Retención por cohorte de registro y año de compra
consultas[34] = () => (
db.clientes.aggregate([
  {
    "$set": {
      "registro": {
        "$convert": {
          "input": "$fecha_registro",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$lookup": {
      "from": "ordenes",
      "localField": "_id",
      "foreignField": "id_cliente",
      "as": "compras"
    }
  },
  {
    "$unwind": "$compras"
  },
  {
    "$match": {
      "compras.estado": {
        "$nin": [
          "Cancelada",
          "Devuelta"
        ]
      }
    }
  },
  {
    "$set": {
      "compra": {
        "$convert": {
          "input": "$compras.fecha_orden",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "registro": {
        "$ne": null
      },
      "compra": {
        "$ne": null
      },
      "$expr": {
        "$gte": [
          "$compra",
          "$registro"
        ]
      }
    }
  },
  {
    "$group": {
      "_id": {
        "cohorte": {
          "$year": "$registro"
        },
        "ano_compra": {
          "$year": "$compra"
        }
      },
      "clientes": {
        "$addToSet": "$_id"
      }
    }
  },
  {
    "$project": {
      "clientes_activos": {
        "$size": "$clientes"
      }
    }
  },
  {
    "$sort": {
      "_id.cohorte": 1,
      "_id.ano_compra": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 35: Diez pares de productos comprados juntos
consultas[35] = () => (
db.ordenes.aggregate([
  {
    "$project": {
      "productos": {
        "$setUnion": [
          {
            "$ifNull": [
              "$items.id_producto",
              []
            ]
          },
          []
        ]
      }
    }
  },
  {
    "$match": {
      "$expr": {
        "$gte": [
          {
            "$size": "$productos"
          },
          2
        ]
      }
    }
  },
  {
    "$set": {
      "pares": "$productos"
    }
  },
  {
    "$unwind": "$productos"
  },
  {
    "$unwind": "$pares"
  },
  {
    "$match": {
      "$expr": {
        "$lt": [
          "$productos",
          "$pares"
        ]
      }
    }
  },
  {
    "$group": {
      "_id": {
        "producto_a": "$productos",
        "producto_b": "$pares"
      },
      "ordenes_con_par": {
        "$sum": 1
      }
    }
  },
  {
    "$sort": {
      "ordenes_con_par": -1,
      "_id.producto_a": 1,
      "_id.producto_b": 1
    }
  },
  {
    "$limit": 10
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 36: Días promedio entre compras sucesivas
consultas[36] = () => (
db.ordenes.aggregate([
  {
    "$match": {
      "estado": {
        "$nin": [
          "Cancelada",
          "Devuelta"
        ]
      }
    }
  },
  {
    "$set": {
      "fecha": {
        "$convert": {
          "input": "$fecha_orden",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "fecha": {
        "$ne": null
      }
    }
  },
  {
    "$setWindowFields": {
      "partitionBy": "$id_cliente",
      "sortBy": {
        "fecha": 1,
        "_id": 1
      },
      "output": {
        "anterior": {
          "$shift": {
            "output": "$fecha",
            "by": -1,
            "default": null
          }
        }
      }
    }
  },
  {
    "$match": {
      "anterior": {
        "$ne": null
      }
    }
  },
  {
    "$set": {
      "dias": {
        "$divide": [
          {
            "$subtract": [
              "$fecha",
              "$anterior"
            ]
          },
          86400000
        ]
      }
    }
  },
  {
    "$group": {
      "_id": "$id_cliente",
      "intervalos": {
        "$sum": 1
      },
      "dias_promedio_entre_compras": {
        "$avg": "$dias"
      }
    }
  },
  {
    "$sort": {
      "dias_promedio_entre_compras": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 37: Z-score del monto dentro del segmento del cliente
consultas[37] = () => (
db.ordenes.aggregate([
  {
    "$lookup": {
      "from": "clientes",
      "localField": "id_cliente",
      "foreignField": "_id",
      "as": "cliente"
    }
  },
  {
    "$unwind": "$cliente"
  },
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$setWindowFields": {
      "partitionBy": "$cliente.segmento",
      "output": {
        "media_segmento": {
          "$avg": "$monto",
          "window": {
            "documents": [
              "unbounded",
              "unbounded"
            ]
          }
        },
        "desviacion_segmento": {
          "$stdDevPop": "$monto",
          "window": {
            "documents": [
              "unbounded",
              "unbounded"
            ]
          }
        }
      }
    }
  },
  {
    "$set": {
      "z_score": {
        "$cond": [
          {
            "$gt": [
              "$desviacion_segmento",
              0
            ]
          },
          {
            "$divide": [
              {
                "$subtract": [
                  "$monto",
                  "$media_segmento"
                ]
              },
              "$desviacion_segmento"
            ]
          },
          null
        ]
      }
    }
  },
  {
    "$project": {
      "total_orden": 1,
      "segmento": "$cliente.segmento",
      "media_segmento": 1,
      "desviacion_segmento": 1,
      "z_score": 1,
      "etiqueta": {
        "$switch": {
          "branches": [
            {
              "case": {
                "$eq": [
                  "$monto",
                  null
                ]
              },
              "then": "Sin monto válido"
            },
            {
              "case": {
                "$gt": [
                  "$z_score",
                  2.5
                ]
              },
              "then": "Anomalía"
            }
          ],
          "default": "Normal"
        }
      }
    }
  },
  {
    "$sort": {
      "z_score": -1,
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 38: Auditoría financiera y de referencia de cliente
consultas[38] = () => (
db.ordenes.aggregate([
  {
    "$lookup": {
      "from": "clientes",
      "localField": "id_cliente",
      "foreignField": "_id",
      "as": "cliente"
    }
  },
  {
    "$set": {
      "monto": {
        "$convert": {
          "input": "$total_orden",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$set": {
      "total_items": {
        "$sum": {
          "$map": {
            "input": {
              "$ifNull": [
                "$items",
                []
              ]
            },
            "as": "i",
            "in": {
              "$multiply": [
                {
                  "$convert": {
                    "input": "$$i.cantidad",
                    "to": "double",
                    "onError": null,
                    "onNull": null
                  }
                },
                {
                  "$convert": {
                    "input": "$$i.precio_unit",
                    "to": "double",
                    "onError": null,
                    "onNull": null
                  }
                }
              ]
            }
          }
        }
      },
      "cliente_huerfano": {
        "$eq": [
          {
            "$size": "$cliente"
          },
          0
        ]
      }
    }
  },
  {
    "$set": {
      "diferencia": {
        "$abs": {
          "$subtract": [
            "$monto",
            "$total_items"
          ]
        }
      }
    }
  },
  {
    "$facet": {
      "resumen": [
        {
          "$group": {
            "_id": null,
            "ordenes": {
              "$sum": 1
            },
            "totales_inconsistentes": {
              "$sum": {
                "$cond": [
                  {
                    "$gt": [
                      "$diferencia",
                      0.01
                    ]
                  },
                  1,
                  0
                ]
              }
            },
            "totales_no_convertibles": {
              "$sum": {
                "$cond": [
                  {
                    "$eq": [
                      "$monto",
                      null
                    ]
                  },
                  1,
                  0
                ]
              }
            },
            "clientes_huerfanos": {
              "$sum": {
                "$cond": [
                  "$cliente_huerfano",
                  1,
                  0
                ]
              }
            }
          }
        }
      ],
      "incidencias": [
        {
          "$match": {
            "$or": [
              {
                "diferencia": {
                  "$gt": 0.01
                }
              },
              {
                "cliente_huerfano": true
              },
              {
                "monto": null
              }
            ]
          }
        },
        {
          "$project": {
            "total_orden": 1,
            "total_items": 1,
            "diferencia": 1,
            "cliente_huerfano": 1
          }
        }
      ]
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 39: Descuento implícito y correlación con unidades por producto
consultas[39] = () => (
db.ordenes.aggregate([
  {
    "$unwind": "$items"
  },
  {
    "$lookup": {
      "from": "productos",
      "localField": "items.id_producto",
      "foreignField": "_id",
      "as": "producto"
    }
  },
  {
    "$unwind": "$producto"
  },
  {
    "$set": {
      "base": {
        "$convert": {
          "input": {
            "$replaceAll": {
              "input": {
                "$toString": "$producto.precio_base"
              },
              "find": {
                "$literal": "$"
              },
              "replacement": ""
            }
          },
          "to": "double",
          "onError": null,
          "onNull": null
        }
      },
      "efectivo": {
        "$convert": {
          "input": "$items.precio_unit",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      },
      "q": {
        "$convert": {
          "input": "$items.cantidad",
          "to": "double",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$match": {
      "base": {
        "$gt": 0
      },
      "efectivo": {
        "$ne": null
      },
      "q": {
        "$ne": null
      }
    }
  },
  {
    "$set": {
      "d": {
        "$divide": [
          {
            "$subtract": [
              "$base",
              "$efectivo"
            ]
          },
          "$base"
        ]
      }
    }
  },
  {
    "$group": {
      "_id": "$items.id_producto",
      "n": {
        "$sum": 1
      },
      "descuento_promedio": {
        "$avg": "$d"
      },
      "unidades": {
        "$sum": "$q"
      },
      "sd": {
        "$sum": "$d"
      },
      "sq": {
        "$sum": "$q"
      },
      "sdq": {
        "$sum": {
          "$multiply": [
            "$d",
            "$q"
          ]
        }
      },
      "sd2": {
        "$sum": {
          "$multiply": [
            "$d",
            "$d"
          ]
        }
      },
      "sq2": {
        "$sum": {
          "$multiply": [
            "$q",
            "$q"
          ]
        }
      }
    }
  },
  {
    "$set": {
      "numerador": {
        "$subtract": [
          {
            "$multiply": [
              "$n",
              "$sdq"
            ]
          },
          {
            "$multiply": [
              "$sd",
              "$sq"
            ]
          }
        ]
      },
      "var_d": {
        "$max": [
          0,
          {
            "$subtract": [
              {
                "$multiply": [
                  "$n",
                  "$sd2"
                ]
              },
              {
                "$multiply": [
                  "$sd",
                  "$sd"
                ]
              }
            ]
          }
        ]
      },
      "var_q": {
        "$max": [
          0,
          {
            "$subtract": [
              {
                "$multiply": [
                  "$n",
                  "$sq2"
                ]
              },
              {
                "$multiply": [
                  "$sq",
                  "$sq"
                ]
              }
            ]
          }
        ]
      }
    }
  },
  {
    "$project": {
      "n": 1,
      "descuento_promedio": 1,
      "unidades": 1,
      "correlacion_pearson": {
        "$cond": [
          {
            "$and": [
              {
                "$gt": [
                  "$var_d",
                  1e-12
                ]
              },
              {
                "$gt": [
                  "$var_q",
                  1e-12
                ]
              },
              {
                "$gte": [
                  "$n",
                  2
                ]
              }
            ]
          },
          {
            "$divide": [
              "$numerador",
              {
                "$sqrt": {
                  "$multiply": [
                    "$var_d",
                    "$var_q"
                  ]
                }
              }
            ]
          },
          null
        ]
      }
    }
  },
  {
    "$sort": {
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

// Consulta 40: ABT por cliente con demografía, transacciones y abandono
consultas[40] = () => (
db.clientes.aggregate([
  {
    "$lookup": {
      "from": "ordenes",
      "pipeline": [
        {
          "$set": {
            "fecha": {
              "$convert": {
                "input": "$fecha_orden",
                "to": "date",
                "onError": null,
                "onNull": null
              }
            }
          }
        },
        {
          "$group": {
            "_id": null,
            "fecha_maxima": {
              "$max": "$fecha"
            }
          }
        }
      ],
      "as": "referencia"
    }
  },
  {
    "$set": {
      "fecha_referencia": {
        "$arrayElemAt": [
          "$referencia.fecha_maxima",
          0
        ]
      },
      "registro": {
        "$convert": {
          "input": "$fecha_registro",
          "to": "date",
          "onError": null,
          "onNull": null
        }
      }
    }
  },
  {
    "$lookup": {
      "from": "ordenes",
      "localField": "_id",
      "foreignField": "id_cliente",
      "as": "ordenes"
    }
  },
  {
    "$set": {
      "validas": {
        "$filter": {
          "input": "$ordenes",
          "as": "o",
          "cond": {
            "$not": [
              {
                "$in": [
                  "$$o.estado",
                  [
                    "Cancelada",
                    "Devuelta"
                  ]
                ]
              }
            ]
          }
        }
      },
      "total_ordenes": {
        "$size": "$ordenes"
      },
      "canceladas": {
        "$size": {
          "$filter": {
            "input": "$ordenes",
            "as": "o",
            "cond": {
              "$eq": [
                "$$o.estado",
                "Cancelada"
              ]
            }
          }
        }
      }
    }
  },
  {
    "$lookup": {
      "from": "ordenes",
      "let": {
        "cliente_id": "$_id"
      },
      "pipeline": [
        {
          "$match": {
            "$expr": {
              "$eq": [
                "$id_cliente",
                "$$cliente_id"
              ]
            },
            "estado": {
              "$nin": [
                "Cancelada",
                "Devuelta"
              ]
            }
          }
        },
        {
          "$unwind": "$items"
        },
        {
          "$lookup": {
            "from": "productos",
            "localField": "items.id_producto",
            "foreignField": "_id",
            "as": "producto"
          }
        },
        {
          "$unwind": "$producto"
        },
        {
          "$group": {
            "_id": null,
            "categorias": {
              "$addToSet": "$producto.categoria"
            }
          }
        }
      ],
      "as": "diversidad"
    }
  },
  {
    "$lookup": {
      "from": "ordenes",
      "let": {
        "cliente_id": "$_id"
      },
      "pipeline": [
        {
          "$match": {
            "$expr": {
              "$eq": [
                "$id_cliente",
                "$$cliente_id"
              ]
            }
          }
        },
        {
          "$group": {
            "_id": "$canal_venta",
            "n": {
              "$sum": 1
            }
          }
        },
        {
          "$sort": {
            "n": -1,
            "_id": 1
          }
        },
        {
          "$limit": 1
        }
      ],
      "as": "canal"
    }
  },
  {
    "$set": {
      "ultima_compra": {
        "$max": {
          "$map": {
            "input": "$validas",
            "as": "o",
            "in": {
              "$convert": {
                "input": "$$o.fecha_orden",
                "to": "date",
                "onError": null,
                "onNull": null
              }
            }
          }
        }
      },
      "montos_validos": {
        "$map": {
          "input": "$validas",
          "as": "o",
          "in": {
            "$convert": {
              "input": "$$o.total_orden",
              "to": "double",
              "onError": null,
              "onNull": null
            }
          }
        }
      },
      "entregas_validas": {
        "$map": {
          "input": "$validas",
          "as": "o",
          "in": {
            "$convert": {
              "input": "$$o.tiempo_entrega_dias",
              "to": "double",
              "onError": null,
              "onNull": null
            }
          }
        }
      }
    }
  },
  {
    "$project": {
      "segmento": 1,
      "pais": "$direccion.pais",
      "total_ordenes": 1,
      "antiguedad_dias": {
        "$dateDiff": {
          "startDate": "$registro",
          "endDate": "$fecha_referencia",
          "unit": "day"
        }
      },
      "tasa_cancelacion": {
        "$cond": [
          {
            "$gt": [
              "$total_ordenes",
              0
            ]
          },
          {
            "$divide": [
              "$canceladas",
              "$total_ordenes"
            ]
          },
          null
        ]
      },
      "gasto_total": {
        "$sum": "$montos_validos"
      },
      "ticket_promedio": {
        "$avg": "$montos_validos"
      },
      "tiempo_entrega_promedio": {
        "$avg": "$entregas_validas"
      },
      "categorias_distintas_compradas": {
        "$size": {
          "$ifNull": [
            {
              "$arrayElemAt": [
                "$diversidad.categorias",
                0
              ]
            },
            []
          ]
        }
      },
      "canal_preferido": {
        "$arrayElemAt": [
          "$canal._id",
          0
        ]
      },
      "recency_dias": {
        "$dateDiff": {
          "startDate": "$ultima_compra",
          "endDate": "$fecha_referencia",
          "unit": "day"
        }
      },
      "churn_flag": {
        "$cond": [
          {
            "$eq": [
              "$ultima_compra",
              null
            ]
          },
          null,
          {
            "$cond": [
              {
                "$gt": [
                  {
                    "$dateDiff": {
                      "startDate": "$ultima_compra",
                      "endDate": "$fecha_referencia",
                      "unit": "day"
                    }
                  },
                  180
                ]
              },
              1,
              0
            ]
          }
        ]
      }
    }
  },
  {
    "$sort": {
      "_id": 1
    }
  }
], {maxTimeMS:120000, allowDiskUse:false}).toArray()
);

if (!Number.isInteger(CONSULTA) || CONSULTA < 0 || CONSULTA > 40) {
  throw new Error('CONSULTA debe ser un entero entre 0 y 40.');
}
const numeros = CONSULTA === 0 ? Array.from({length:40}, (_,i)=>i+1) : [CONSULTA];
const resultados = numeros.map(numero => ({consulta:numero, resultado:consultas[numero]()}));
resultados; // MongoDB Playground muestra este resultado final.
