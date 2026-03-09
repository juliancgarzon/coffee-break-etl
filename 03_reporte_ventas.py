import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Cargar configuración
load_dotenv()
engine = create_engine(f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASS')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}")

def generar_reporte():
    print("📊 Extrayendo datos para el reporte...")
    
    # Consulta SQL para unir hechos con dimensiones
    query = """
    SELECT 
        p.nombre_producto, p.categoria, 
        s.nombre_sede, 
        t.fecha,
        v.cantidad, v.total_venta
    FROM fact_ventas v
    JOIN dim_producto p ON v.fk_producto = p.sk_producto
    JOIN dim_punto_venta s ON v.fk_punto_venta = s.sk_punto_venta
    JOIN dim_tiempo t ON v.fk_tiempo = t.sk_tiempo
    """
    
    df = pd.read_sql(query, engine)
    
    # Configuración de estilo
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    fig.suptitle('Análisis de Ventas - Coffee Break', fontsize=20)

    # 1. Ventas por Categoría
    cat_data = df.groupby('categoria')['total_venta'].sum().sort_values(ascending=False)
    sns.barplot(ax=axes[0], x=cat_data.index, y=cat_data.values, palette="viridis")
    axes[0].set_title('Ventas Totales por Categoría')
    axes[0].set_ylabel('Total ($)')

    # 2. Top 5 Productos más vendidos
    prod_data = df.groupby('nombre_producto')['cantidad'].sum().sort_values(ascending=False).head(5)
    sns.barplot(ax=axes[1], x=prod_data.values, y=prod_data.index, palette="magma")
    axes[1].set_title('Top 5 Productos (Cantidad)')

    # 3. Ventas por Sede
    sede_data = df.groupby('nombre_sede')['total_venta'].sum()
    axes[2].pie(sede_data, labels=sede_data.index, autopct='%1.1f%%', startangle=140, colors=sns.color_palette("pastel"))
    axes[2].set_title('Distribución de Ventas por Sede')

    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    
    # Guardar y mostrar
    plt.savefig('reporte_ventas.png')
    print("✅ Reporte generado: 'reporte_ventas.png'")
    plt.show()

if __name__ == "__main__":
    generar_reporte()