
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "crm_ferronik.db")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

print("--- Normalizing DB ---")

try:
    # Fix MOSTRADOR_IVA -> mostrador_iva
    cursor.execute("UPDATE ventas SET tipo_venta = 'mostrador_iva' WHERE tipo_venta = 'MOSTRADOR_IVA'")
    print(f"Updated {cursor.rowcount} rows for MOSTRADOR_IVA")
    
    # Fix MOSTRADOR_SIN_IVA -> mostrador_sin_iva
    cursor.execute("UPDATE ventas SET tipo_venta = 'mostrador_sin_iva' WHERE tipo_venta = 'MOSTRADOR_SIN_IVA'")
    print(f"Updated {cursor.rowcount} rows for MOSTRADOR_SIN_IVA")
    
    # Fix MERCADOLIBRE -> mercadolibre
    cursor.execute("UPDATE ventas SET tipo_venta = 'mercadolibre' WHERE tipo_venta = 'MERCADOLIBRE'")
    print(f"Updated {cursor.rowcount} rows for MERCADOLIBRE")
    
    conn.commit()
    print("Commit successful")
    
except Exception as e:
    print(f"Error: {e}")
    conn.rollback()

print("--- Distinct 'tipo_venta' values after update ---")
try:
    cursor.execute("SELECT DISTINCT tipo_venta FROM ventas")
    rows = cursor.fetchall()
    for row in rows:
        print(row)
except Exception as e:
    print(e)
    
conn.close()
