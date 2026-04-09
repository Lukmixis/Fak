import sqlite3

conn = sqlite3.connect("crm_ferronik.db")
cursor = conn.cursor()

print("Analizando movimientos_proveedor_cc...")
try:
    cursor.execute("SELECT id, proveedor_id, tipo, monto FROM movimientos_proveedor_cc")
    movs = cursor.fetchall()
    
    print(f"Total movimientos: {len(movs)}")
    print("-" * 50)
    for m in movs:
        print(f"ID: {m[0]}, Prov: {m[1]}, Tipo: '{m[2]}' (Tipo Python: {type(m[2])}), Monto: {m[3]}")

except Exception as e:
    print(f"Error al consultar: {e}")
    # Verificar si la tabla existe
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='movimientos_proveedor_cc'")
    if not cursor.fetchone():
        print("LA TABLA 'movimientos_proveedor_cc' NO EXISTE!")

conn.close()
