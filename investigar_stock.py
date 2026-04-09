import sqlite3

conn = sqlite3.connect("crm_ferronik.db")
cursor = conn.cursor()

PRODUCTO_CODIGO = "231"

print(f"Buscando movimientos de stock para {PRODUCTO_CODIGO}...")
cursor.execute("""
    SELECT id, fecha, tipo, cantidad, motivo
    FROM movimientos_stock
    WHERE producto_codigo = ?
    ORDER BY fecha DESC
    LIMIT 5
""", (PRODUCTO_CODIGO,))

movs = cursor.fetchall()
for m in movs:
    print(f"ID: {m[0]}, Fecha: {m[1]}, Tipo: {m[2]}, Cant: {m[3]}, Motivo: {m[4]}")
    
conn.close()
