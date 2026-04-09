import sqlite3

conn = sqlite3.connect("crm_ferronik.db")
cursor = conn.cursor()

cursor.execute("SELECT id, nombre, empresa FROM proveedores")
provs = cursor.fetchall()

print("Proveedores disponibles:")
for p in provs:
    print(f"ID: {p[0]} - {p[1]} ({p[2]})")

conn.close()
