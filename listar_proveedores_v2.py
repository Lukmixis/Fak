import sqlite3

conn = sqlite3.connect("crm_ferronik.db")
cursor = conn.cursor()

# Ver columnas
cursor.execute("PRAGMA table_info(proveedores)")
cols = cursor.fetchall()
print("Columnas de proveedores:")
nombres_cols = []
for c in cols:
    print(c)
    nombres_cols.append(c[1])

# Seleccionar datos usando todas las columnas disponibles
print("-" * 50)
cursor.execute(f"SELECT * FROM proveedores")
provs = cursor.fetchall()

print("Proveedores disponibles:")
for p in provs:
    print(p)

conn.close()
