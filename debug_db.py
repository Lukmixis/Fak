
import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "crm_ferronik.db")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()



print("--- Data in 'ventas' table (limit 5) ---")
try:
    cursor.execute("SELECT id, tipo_venta FROM ventas LIMIT 5")
    rows = cursor.fetchall()
    for row in rows:
        print(row)
except Exception as e:
    print(e)
    
print("\n--- Distinct 'tipo_venta' values ---")
try:
    cursor.execute("SELECT DISTINCT tipo_venta FROM ventas")
    rows = cursor.fetchall()
    for row in rows:
        print(row)
except Exception as e:
    print(row)



conn.close()
