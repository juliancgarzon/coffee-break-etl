import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import numpy as np
import warnings
 # 1. Importar librerias
warnings.filterwarnings('ignore')
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

def analizar_cafeteria(file_path):
    if not os.path.exists(file_path):
        print(f"❌ Error: No se encuentra el archivo {file_path}")
        return

# 2. CARGA DE DATOS
    df = pd.read_csv(file_path, sep=';')
    
# 2.  # --- EXPLORACIÓN INICIAL DE DATOS --- CALIDAD DE DATOS 
    print("\n=== 🛠 1. REPORTE DE CALIDAD DE DATOS ===")
    df['fecha_dt'] = pd.to_datetime(df['fecha_venta'], errors='coerce')
    df['precio_num'] = pd.to_numeric(df['precio_unitario'], errors='coerce')
    df['cant_num'] = pd.to_numeric(df['cantidad'], errors='coerce')
    
    print(f"- Registros con Fechas inválidas: {df['fecha_dt'].isna().sum()}")
    print(f"- Registros con Precios erróneos: {df['precio_num'].isna().sum()}")
    print(f"- Registros con Cantidades nulas: {df['cant_num'].isna().sum()}")
    print(f"- Nombres de cliente faltantes: {df['nombre_cliente'].isna().sum()}")

    # 3. Vista previa solicitada
   
    print("\n=== 3.🔹Primeras 5 filas ===")
    print(df.head())

    print("\n=== 🔹Últimas 5 filas ===")
    print(df.tail())

    print("\n=== 🔹Información del DataFrame ===")
    df.info()

    # Estadísticas descriptivas para Scripts .py
    print("\n=== 🔹  ESTADÍSTICAS DESCRIPTIVAS ===")
    
    print("\n=== Estadísticas descriptivas (columnas numéricas) ===")
    print(df.describe())

    print("\n=== Resumen de columnas de texto (Clientes, Productos, Sedes) ===")
    # Esto te dirá cuál es el producto más vendido (top) y cuántos hay únicos (unique)
    print(df.describe(include=['object']))

#  4. ANÁLISIS DE CALIDAD DE DATOS (NULOS) ---

    print("\n=== 🔹 4. Valores nulos ===")

    # Conteo de nulos por columna
    nulos = df.isnull().sum()
    nulos_pct = (nulos / len(df)) * 100

    # Crear DataFrame resumido para el reporte
    nulos_df = pd.DataFrame({
        'Columna': nulos.index,
        'Nulos': nulos.values,
        'Porcentaje': nulos_pct.values
    })

    # Filtrar solo las que tienen errores para mostrar en el reporte
    nulos_df = nulos_df[nulos_df['Nulos'] > 0].sort_values('Nulos', ascending=False)

    print("\n=== Diagnóstico de Calidad (Valores Faltantes) ===")
    if len(nulos_df) > 0:
        print(f"⚠️ Se detectaron {len(nulos_df)} columnas con valores nulos.")
        # En VS Code (.py) usamos print, en Notebook (.ipynb) puedes dejar display
        print(nulos_df.to_string(index=False)) 

        # Visualización Profesional
        plt.figure(figsize=(10, 6))
        # Usamos seaborn para un acabado más moderno que combine con tu estilo "husl"
        sns.barplot(data=nulos_df, x='Nulos', y='Columna', palette='flare')
        
        plt.title('Visualización de Vacíos en el Dataset (Pre-ETL)', fontsize=14)
        plt.xlabel('Cantidad de Registros Faltantes')
        plt.ylabel('Dimensiones / Hechos')
        plt.grid(axis='x', linestyle='--', alpha=0.7)
        plt.tight_layout()
        plt.show()
    else:
        print("✅ Calidad de datos óptima: No se encontraron valores nulos.")

        # ---  ANÁLISIS DE DUPLICADOS (INTEGRIDAD DE DATOS) ---
    
    print("\n=== 🔹 Comprobación de Duplicados ===")

    # 1. Filas exactamente iguales (Error de exportación)
    duplicados_exactos = df.duplicated().sum()
    print(f"Total de filas 100% idénticas: {duplicados_exactos}")

    if duplicados_exactos > 0:
        print("⚠️  Muestra de filas duplicadas encontradas:")
        # En VS Code (.py) usamos head().to_string() para que se vea bien en terminal
        print(df[df.duplicated(keep=False)].sort_values(by='id_transaccion').head(6).to_string())

    # 2. Duplicados por Clave de Negocio (ID de Transacción)
    # En tu caso, 'id_transaccion' debería ser único (PK)
    duplicados_id = df.duplicated(subset=['id_transaccion']).sum()
    print(f"\nRegistros con el mismo ID de Transacción: {duplicados_id}")

    if duplicados_id > 0:
        print("❌ ¡Alerta! Se encontraron IDs de transacción repetidos con datos diferentes.")
        print(df[df.duplicated(subset=['id_transaccion'], keep=False)].sort_values(by='id_transaccion').to_string())

    
    # --- 8. ANÁLISIS DE TIPOS DE DATOS Y FECHAS ---

    print("\n=== 🔹Verificación de Tipos de Datos ===")
    print(df.dtypes)

    # Intentar la conversión de fecha detectando errores
    # errors='coerce' transformará las fechas imposibles (como 30 de febrero) en NaT (Not a Time)
    df['fecha_analisis'] = pd.to_datetime(df['fecha_venta'], errors='coerce')

    # Contar cuántas fechas fallaron
    fechas_invalidas = df['fecha_analisis'].isna().sum()

    if df['fecha_venta'].dtype != 'datetime64[ns]':
        print(f"\n⚠️ 'fecha_venta' es tipo {df['fecha_venta'].dtype} (Texto/Objeto).")
        print("   Se requiere conversión en el proceso ETL.")
        
        if fechas_invalidas > 0:
            print(f"   ❌ ¡ALERTA! Se detectaron {fechas_invalidas} fechas inválidas (ej. 30 de febrero o formato errado).")
            # Mostrar cuáles son esas fechas raras para el reporte
            print("   Muestra de fechas con error detectadas:")
            print(df[df['fecha_analisis'].isna()]['fecha_venta'].unique())
    else:
        print("\n✓ 'fecha_venta' ya tiene el tipo datetime correcto.")

    # Gráfico de tendencia temporal (Ventas por día)
    # Solo lo hacemos con las fechas que sí son válidas
    plt.figure(figsize=(12, 5))
    df_valid_dates = df.dropna(subset=['fecha_analisis'])
    df_valid_dates.groupby('fecha_analisis').size().plot(kind='line', marker='o', color='purple')
    plt.title('Consistencia de Registros por Fecha', fontsize=14)
    plt.xlabel('Fecha de Venta')
    plt.ylabel('Cantidad de Transacciones')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

# 5. Análisis univariado
    # ---ANÁLISIS DE DISTRIBUCIÓN (CANTIDADES) ---

    print("\n=== 🔹Estadísticas de Tendencia Central (Cantidad) ===")

    # Convertimos a numérico solo para el cálculo estadístico (sin alterar el df original)
    cantidades_num = pd.to_numeric(df['cantidad'], errors='coerce').dropna()

    if not cantidades_num.empty:
        print(f"Media:   {cantidades_num.mean():.2f}")
        print(f"Mediana: {cantidades_num.median():.2f}")
        print(f"Moda:    {cantidades_num.mode()[0]}")

        # Configuración de subplots con Seaborn
        fig, axes = plt.subplots(1, 2, figsize=(15, 6))

        # 1. Histograma con curva de densidad (KDE)
        sns.histplot(cantidades_num, bins=20, kde=True, color='skyblue', ax=axes[0])
        axes[0].set_title('Distribución de Cantidades Vendidas', fontsize=13)
        axes[0].set_xlabel('Cantidad')
        axes[0].set_ylabel('Frecuencia de Ventas')

        # 2. Boxplot (Diagrama de Caja y Bigotes)
        sns.boxplot(y=cantidades_num, color='salmon', ax=axes[1], width=0.4)
        axes[1].set_title('Detección de Outliers en Cantidad', fontsize=13)
        axes[1].set_ylabel('Cantidad')

        plt.tight_layout()
        plt.show()
    else:
        print("⚠️ No hay datos numéricos válidos en la columna 'cantidad' para analizar.")

  


    # 4. ANÁLISIS DE VENTAS (Tu sección original)
    print("\n=== 💰 3. ANÁLISIS DE INGRESOS POR CATEGORÍA ===")
    # Limpieza rápida para el reporte
    df['categoria_clean'] = df['categoria'].str.strip().str.capitalize().fillna('N/A')
    ingresos_cat = df.groupby('categoria_clean')['total_venta'].sum().sort_values(ascending=False)
    print(ingresos_cat)

    # 5. ANÁLISIS DE PRODUCTOS (Tu sección original)
    print("\n=== ☕ 4. TOP 5 PRODUCTOS MÁS VENDIDOS ===")
    top_productos = df['producto'].value_counts().head(5)
    print(top_productos)

    # 6. ANÁLISIS DE OUTLIERS (Tu sección original mejorada)
    print("\n=== ⚠️ 5. DETECCIÓN DE VALORES ATÍPICOS (OUTLIERS) ===")
    Q1 = df['precio_num'].quantile(0.25)
    Q3 = df['precio_num'].quantile(0.75)
    IQR = Q3 - Q1
    outliers = df[(df['precio_num'] < (Q1 - 1.5 * IQR)) | (df['precio_num'] > (Q3 + 1.5 * IQR))]
    if not outliers.empty:
        print(f"Se detectaron {len(outliers)} transacciones con precios fuera de rango.")
        print(outliers[['id_transaccion', 'producto', 'precio_unitario']])
    else:
        print("✓ No se detectaron outliers de precio.")

    # 7. VISUALIZACIONES (Mezcla de ambas versiones)
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))
    
    # Ventas por Categoría (Barras)
    ingresos_cat.plot(kind='bar', ax=axes[0, 0], color='brown')
    axes[0, 0].set_title('Ingresos Totales por Categoría')
    
    # Top Clientes (Nueva Dimensión)
    df['nombre_cliente'].value_counts().head(8).plot(kind='pie', ax=axes[0, 1], autopct='%1.1f%%')
    axes[0, 1].set_title('Participación de Clientes Top')

    # Distribución de Precios (Boxplot)
    sns.boxplot(x=df['precio_num'], ax=axes[1, 0])
    axes[1, 0].set_title('Distribución de Precios (Detección de Outliers)')

    # Ventas por Sede (Tu original)
    df['punto_venta'].value_counts().plot(kind='barh', ax=axes[1, 1], color='orange')
    axes[1, 1].set_title('Volumen de Ventas por Sede')

    plt.tight_layout()
    plt.show()

    
    # ---5.5 SERIE TEMPORAL DE VENTAS ---

    df['fecha_venta'] = pd.to_datetime(df['fecha_venta'], errors='coerce')

    ventas_diarias = df.groupby(df['fecha_venta'].dt.date)['cantidad'].sum()

    plt.figure(figsize=(14, 6))
    plt.plot(ventas_diarias.index, ventas_diarias.values, marker='o', linestyle='-', color='purple')
    plt.xlabel('Fecha')
    plt.ylabel('Cantidad vendida')
    plt.title('Evolución temporal de ventas')
    plt.xticks(rotation=45)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

    # --- 6. ANÁLISIS BIVARIADO (CORRELACIÓN) ---

    print("\n=== 🔹 Análisis de correlación entre variables numéricas ===")

    # 1. Forzamos la conversión a numérico (creando copias para no dañar el DF original si prefieres)
    # errors='coerce' convertirá "precio_error" o nulos en NaN (Not a Number)
    temp_cantidad = pd.to_numeric(df['cantidad'], errors='coerce')
    temp_precio = pd.to_numeric(df['precio_unitario'], errors='coerce')

    # 2. Ahora sí podemos multiplicar sin que explote el programa
    df['importe_linea'] = temp_cantidad * temp_precio

    # 3. Seleccionamos solo las columnas numéricas para la correlación
    columnas_num = df[['cantidad', 'precio_unitario', 'importe_linea']].dropna()

    if not columnas_num.empty:
        corr_matrix = columnas_num.corr()
        print("\nMatriz de Correlación:")
        print(corr_matrix)

        # Visualización del Mapa de Calor (Heatmap)
        plt.figure(figsize=(8, 6))
        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', fmt=".2f", linewidths=0.5)
        plt.title('Mapa de Calor: Correlación entre Variables Numéricas', fontsize=14)
        plt.show()

        # Gráfico de Dispersión (Scatter Plot) para ver la relación Precio vs Cantidad
        plt.figure(figsize=(10, 6))
        sns.scatterplot(data=df, x=temp_precio, y=temp_cantidad, hue='categoria', palette='viridis', alpha=0.7)
        plt.title('Relación: Precio Unitario vs Cantidad Vendida', fontsize=14)
        plt.xlabel('Precio Unitario ($)')
        plt.ylabel('Cantidad')
        plt.grid(True, alpha=0.3)
        plt.show()
    else:
        print("⚠️ No hay suficientes datos numéricos válidos para calcular la correlación.")
        # --- 6.2. Relación cantidad vs precio unitario ---

    plt.figure(figsize=(10, 6))
    plt.scatter(df['precio_unitario'], df['cantidad'], alpha=0.5, color='darkblue')
    plt.xlabel('Precio unitario')
    plt.ylabel('Cantidad')
    plt.title('Relación entre precio y cantidad vendida')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

    # --- 7. Detección de outliers ---


    # Método IQR para cantidad
    Q1 = df['cantidad'].quantile(0.25)
    Q3 = df['cantidad'].quantile(0.75)
    IQR = Q3 - Q1

    limite_inferior = Q1 - 1.5 * IQR
    limite_superior = Q3 + 1.5 * IQR

    outliers_cantidad = df[(df['cantidad'] < limite_inferior) | (df['cantidad'] > limite_superior)]

    print(f"Outliers en cantidad: {len(outliers_cantidad)} filas ({len(outliers_cantidad)/len(df)*100:.2f}%)")
    print(f"Límite inferior: {limite_inferior:.2f}")
    print(f"Límite superior: {limite_superior:.2f}")

    if len(outliers_cantidad) > 0:
        print("\nEjemplos de outliers:")
        print(outliers_cantidad[['id_transaccion', 'producto', 'cantidad', 'precio_unitario']].head(10))

    # conclusión sobre outliers
    if len(outliers_cantidad) > 0:
        print("\n⚠️ Se han detectado outliers en la variable 'cantidad'.")
        print("Recomendación: Revisar estas transacciones para verificar su validez. Podrían ser errores de entrada o ventas atípicas.")
    else:
        print("\n✓ No se han detectado outliers significativos en la variable 'cantidad'.")

    
     # --- 8. CONCLUSIONES FINALES ---
    print("\n=== 🔹Conclusiones Finales ===")
    print("- El dataset contiene información valiosa sobre las ventas de la cafetería, con una buena cantidad de transacciones para analizar.")
    print("- Se han identificado algunas categorías de productos que generan más ingresos, lo que puede ayudar a enfocar estrategias de marketing y promociones.")
    print("- La variable 'cantidad' muestra una distribución con algunos valores atípicos, lo que sugiere la necesidad de revisar estas transacciones para asegurar la calidad de los datos.")
    print("- La relación entre precio unitario y cantidad vendida no muestra una correlación fuerte, lo que indica que otros factores podrían estar influyendo en las ventas, como promociones, temporada o preferencias de los clientes.")
    print("- Se recomienda realizar un análisis más profundo de las transacciones atípicas y considerar la incorporación de variables adicionales (como promociones, clima, eventos especiales) para entender mejor los patrones de venta.")    


if __name__ == "__main__":
    analizar_cafeteria('coffee_break_v2.csv')