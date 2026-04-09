import sqlite3
import os

DB_PATH = "crm_ferronik.db"

if not os.path.exists(DB_PATH):
    print(f"ERROR: No encuentro la base de datos en {DB_PATH}")
    exit(1)

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

def add_column(table, column_def):
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column_def}")
        print(f"OK: Columna {column_def} agregada a tabla {table}")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print(f"WARN: La columna ya existe en {table} (Ignorado)")
        else:
            print(f"ERROR: Error agregando columna a {table}: {e}")

print("--- INICIANDO MIGRACION MANUAL DE DB ---")

# Agregar columnas a VENTAS
add_column("ventas", "vendedor_id INTEGER REFERENCES vendedores(id)")
add_column("ventas", "comision_porcentaje FLOAT DEFAULT 0")
add_column("ventas", "comision_monto FLOAT DEFAULT 0")

conn.commit()
conn.close()
print("--- MIGRACION FINALIZADA ---")
