import os
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from dotenv import load_dotenv
import warnings

warnings.filterwarnings('ignore')

# Cargar variables desde el archivo .env
load_dotenv()

# CONFIGURACIÓN DE CONEXIÓN
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')
DB_HOST = os.getenv('DB_HOST')
DB_PORT = os.getenv('DB_PORT')
DB_NAME = os.getenv('DB_NAME')

engine = create_engine(f'postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}')

def ejecutar_etl():
    print(f"✅ Conectado a: {DB_NAME}")
    print("🚀 Iniciando proceso ETL...")

    # --- FASE 1: EXTRACCIÓN ---
    df = pd.read_csv('coffee_break_v2.csv', sep=';')
    print(f"✓ Datos extraídos: {len(df)} registros.")

    # --- FASE 2: TRANSFORMACIÓN (Con Limpieza Detallada) ---
    filas_antes = len(df)
    df = df.drop_duplicates()
    
    print(f"✓ Limpieza de duplicados: {filas_antes - len(df)} filas eliminadas.")
    print("🧹 Limpiando nulos y normalizando textos...")
    
    nulos_iniciales = df.isnull().sum().sum()
    
    # Normalización de textos
    df['producto'] = df['producto'].astype(str).str.strip().str.capitalize()
    df['categoria'] = df['categoria'].fillna('Bebidas').astype(str).str.strip().str.capitalize()
    df['punto_venta'] = df['punto_venta'].astype(str).str.strip().str.title()
    df['nombre_cliente'] = df['nombre_cliente'].fillna('Cliente anónimo').astype(str).str.strip().str.title()
    
    # Manejo de números y reparación de Outliers
    df['cantidad'] = pd.to_numeric(df['cantidad'], errors='coerce').fillna(1)
    df['precio_unitario'] = pd.to_numeric(df['precio_unitario'], errors='coerce')
    
    # Si hay precios absurdos, usamos la mediana
    mediana_precio = df[df['precio_unitario'] < 50000]['precio_unitario'].median()
    df['precio_unitario'] = df['precio_unitario'].fillna(mediana_precio)
    df.loc[df['precio_unitario'] > 50000, 'precio_unitario'] = mediana_precio
    
    df['total_venta'] = df['cantidad'] * df['precio_unitario']

    # Manejo de fechas
    df['fecha_venta'] = pd.to_datetime(df['fecha_venta'], errors='coerce')
    df['fecha_venta'] = df['fecha_venta'].fillna(df['fecha_venta'].mode()[0])

    print(f"📊 Nulos procesados: {nulos_iniciales} corregidos. Filas listas: {len(df)}")
    print("✓ Transformación completada.")

    # --- FASE 3: CARGA (Dimensiones con Lógica Incremental) ---
    
    # 1. Dimensión Producto
    dim_prod = df[['producto', 'categoria']].drop_duplicates(subset=['producto'])
    dim_prod.columns = ['nombre_producto', 'categoria']
    existentes_prod = pd.read_sql('SELECT nombre_producto FROM dim_producto', engine)
    dim_prod = dim_prod[~dim_prod['nombre_producto'].isin(existentes_prod['nombre_producto'])]
    if not dim_prod.empty:
        dim_prod.to_sql('dim_producto', engine, if_exists='append', index=False)

    # 2. Dimensión Cliente
    dim_cli = df[['id_cliente', 'nombre_cliente']].drop_duplicates(subset=['id_cliente'])
    dim_cli.columns = ['id_cliente_bk', 'nombre_cliente']
    dim_cli['tipo_cliente'] = 'Frecuente' 
    existentes_cli = pd.read_sql('SELECT id_cliente_bk FROM dim_cliente', engine)
    dim_cli = dim_cli[~dim_cli['id_cliente_bk'].isin(existentes_cli['id_cliente_bk'])]
    if not dim_cli.empty:
        dim_cli.to_sql('dim_cliente', engine, if_exists='append', index=False)

    # 3. Dimensión Punto de Venta
    dim_sede = df[['punto_venta']].drop_duplicates()
    dim_sede.columns = ['nombre_sede']
    existentes_sede = pd.read_sql('SELECT nombre_sede FROM dim_punto_venta', engine)
    dim_sede = dim_sede[~dim_sede['nombre_sede'].isin(existentes_sede['nombre_sede'])]
    if not dim_sede.empty:
        dim_sede.to_sql('dim_punto_venta', engine, if_exists='append', index=False)

    # 4. Dimensión Tiempo
    dim_tiempo = pd.DataFrame()
    dim_tiempo['fecha'] = df['fecha_venta'].dt.date.unique()
    dim_tiempo['dia'] = pd.to_datetime(dim_tiempo['fecha']).dt.day
    dim_tiempo['mes'] = pd.to_datetime(dim_tiempo['fecha']).dt.month
    dim_tiempo['anio'] = pd.to_datetime(dim_tiempo['fecha']).dt.year
    dim_tiempo['dia_semana'] = pd.to_datetime(dim_tiempo['fecha']).dt.day_name()
    existentes_time = pd.read_sql('SELECT fecha FROM dim_tiempo', engine)
    dim_tiempo = dim_tiempo[~dim_tiempo['fecha'].isin(existentes_time['fecha'])]
    if not dim_tiempo.empty:
        dim_tiempo.to_sql('dim_tiempo', engine, if_exists='append', index=False)

    print("✓ Dimensiones cargadas/actualizadas.")

    # --- FASE 4: MAPEO Y CARGA DE HECHOS ---
    db_prod = pd.read_sql('SELECT sk_producto, nombre_producto FROM dim_producto', engine)
    db_cli = pd.read_sql('SELECT sk_cliente, id_cliente_bk FROM dim_cliente', engine)
    db_sede = pd.read_sql('SELECT sk_punto_venta, nombre_sede FROM dim_punto_venta', engine)
    db_time = pd.read_sql('SELECT sk_tiempo, fecha FROM dim_tiempo', engine)
    db_time['fecha'] = pd.to_datetime(db_time['fecha']).dt.date

    fact = df.copy()
    fact['fecha_only'] = fact['fecha_venta'].dt.date
    
    fact = fact.merge(db_prod, left_on='producto', right_on='nombre_producto') \
               .merge(db_cli, left_on='id_cliente', right_on='id_cliente_bk') \
               .merge(db_sede, left_on='punto_venta', right_on='nombre_sede') \
               .merge(db_time, left_on='fecha_only', right_on='fecha')

    # Selección final (Ajustamos los nombres para evitar UndefinedColumn)
    final_fact = fact[[
        'id_transaccion', 'sk_cliente', 'sk_producto', 
        'sk_punto_venta', 'sk_tiempo', 'cantidad', 'precio_unitario', 'total_venta'
    ]]
    
    # Aquí es donde mapeamos exactamente a como en DBeaver
    
    final_fact.columns = [
        'id_transaccion', 'fk_cliente', 'fk_producto', 
        'fk_punto_venta', 'fk_tiempo', 'cantidad', 'precio_unitario', 'total_venta'
    ]

    # --- REPORTE FINAL ---
    print("\n" + "="*40)
    print("🚀 RESUMEN DE CARGA FINAL")
    print("="*40)
    print(f"Registros en Tabla de Hechos: {len(final_fact)}")

    # 7.1 Consultar conteos en el DW por tabla
    tablas = ['dim_producto', 'dim_cliente', 'dim_punto_venta', 'dim_tiempo', 'fact_ventas']

    print("=== Conteos en el Data Warehouse ===")
    for tabla in tablas:
        query = f"SELECT COUNT(*) as total FROM {tabla};"
        result = pd.read_sql(query, engine)
        print(f"{tabla}: {result['total'][0]} registros")
        
        
    try:
        final_fact.to_sql('fact_ventas', engine, if_exists='append', index=False)
        print("\n✅ Proceso ETL finalizado con éxito.")
    except Exception as e:
        print(f"\n❌ Error al cargar Hechos: {e}")
    print("="*40)

    # --- FASE 7.3: VERIFICACIÓN DE INTEGRIDAD (FKs Huérfanas) ---
    print("\n" + "="*40)
    print("🛡️  VERIFICACIÓN DE INTEGRIDAD REFERENCIAL")
    print("="*40)

    query_huerfanas = """
    SELECT 'Hechos -> Producto' as relacion, COUNT(*) as huerfanas
    FROM fact_ventas f LEFT JOIN dim_producto p ON f.fk_producto = p.sk_producto
    WHERE p.sk_producto IS NULL
    UNION ALL
    SELECT 'Hechos -> Cliente', COUNT(*)
    FROM fact_ventas f LEFT JOIN dim_cliente c ON f.fk_cliente = c.sk_cliente
    WHERE c.sk_cliente IS NULL
    UNION ALL
    SELECT 'Hechos -> Punto Venta', COUNT(*)
    FROM fact_ventas f LEFT JOIN dim_punto_venta e ON f.fk_punto_venta = e.sk_punto_venta
    WHERE e.sk_punto_venta IS NULL
    UNION ALL
    SELECT 'Hechos -> Tiempo', COUNT(*)
    FROM fact_ventas f LEFT JOIN dim_tiempo t ON f.fk_tiempo = t.sk_tiempo
    WHERE t.sk_tiempo IS NULL;
    """

    try:
        integridad = pd.read_sql(query_huerfanas, engine)
        print(integridad.to_string(index=False)) # Imprime la tabla limpia en consola

        if integridad['huerfanas'].sum() == 0:
            print("\n✅ Integridad verificada: 0 registros huérfanos.")
        else:
            print(f"\n⚠️  ¡ALERTA! Se encontraron {integridad['huerfanas'].sum()} registros huérfanos.")
    except Exception as e:
        print(f"⚠️  No se pudo realizar la prueba de integridad: {e}")
    
    print("="*40)

    # --- FASE 7.2: QUERY OLAP (Ventas por Categoría y Año) ---
    print("\n" + "="*40)
    print("📊 ANÁLISIS OLAP: VENTAS POR CATEGORÍA")
    print("="*40)

    query_olap = """
    SELECT 
        p.categoria,
        t.anio,
        SUM(f.cantidad) as cantidad_total,
        SUM(f.total_venta) as importe_total,
        COUNT(*) as num_transacciones
    FROM fact_ventas f
    JOIN dim_producto p ON f.fk_producto = p.sk_producto
    JOIN dim_tiempo t   ON f.fk_tiempo = t.sk_tiempo
    GROUP BY p.categoria, t.anio
    ORDER BY t.anio, importe_total DESC;
    """

    try:
        # Usamos engine (la conexión) y mostramos el resultado
        resultado = pd.read_sql(query_olap, engine)
        
        if not resultado.empty:
            print(resultado.to_string(index=False))
        else:
            print("No hay datos suficientes para generar el análisis OLAP.")
            
    except Exception as e:
        print(f"⚠️  Error al ejecutar la consulta OLAP: {e}")
    
    print("="*40)

    # 8. Resumen del ETL
    from datetime import datetime

    print("\n" + "=" * 60)
    print("ETL COMPLETADO EXITOSAMENTE")
    print("=" * 60)
    print(f"\nFecha de ejecución: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"\nRegistros procesados:")
    print(f"  - Filas extraídas:       {len(df)}") 
    print(f"  - Productos únicos:      {len(dim_prod)}")
    print(f"  - Clientes únicos:       {len(dim_cli)}")
    print(f"  - Sedes únicas:          {len(dim_sede)}")
    print(f"  - Fechas únicas:         {len(dim_tiempo)}")
    print(f"  - Hechos de venta:       {len(final_fact)}")
    

    print(f"\nImporte total de ventas: ${final_fact['total_venta'].sum():,.2f}")
    print("\n✓ Data Warehouse listo para análisis")
    print("=" * 60)

if __name__ == "__main__":
    ejecutar_etl()

    