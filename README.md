# ☕ Coffee Break 03 - Data Warehouse & ETL Process

Este proyecto implementa un proceso **ETL (Extract, Transform, Load)** automatizado para una cadena de cafeterías. El objetivo es centralizar los datos operativos de archivos CSV en un **Data Warehouse** diseñado bajo un modelo en estrella (Star Schema) para facilitar el análisis de negocio (BI).

## 🚀 Características Principales

- **Carga Incremental:** El script verifica registros existentes para evitar duplicados en las dimensiones.
- **Limpieza de Datos:** Manejo automático de valores nulos, normalización de textos y corrección de outliers en precios.
- **Integridad Referencial:** Validación automática de llaves foráneas (FK) para asegurar que no existan registros huérfanos.
- **Análisis OLAP:** Incluye consultas integradas para reportar ventas por categoría y año directamente en consola.

## 🛠️ Arquitectura del DW

El diseño se basa en un modelo de datos robusto:
- **Tabla de Hechos:** `fact_ventas` (contiene métricas de cantidad y totales).
- **Dimensiones:** - `dim_producto`: Catálogo de productos y categorías.
  - `dim_cliente`: Información de clientes y tipos de fidelización.
  - `dim_punto_venta`: Ubicaciones y sedes físicas.
  - `dim_tiempo`: Desglose cronológico (día, mes, año, día de la semana).



## 📋 Requisitos

Para ejecutar este proyecto, necesitas:
- Python 3.10+
- PostgreSQL
- Librerías necesarias:
  ```bash
  pip install pandas sqlalchemy psycopg2-binary python-dotenv
