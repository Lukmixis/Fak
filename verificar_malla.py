import sqlite3

conn = sqlite3.connect("crm_ferronik.db")
cursor = conn.cursor()

# Buscar el producto de malla
cursor.execute("""
    SELECT codigo, nombre, unidad_preferente, unidad_alternativa, 
           factor_conversion, costo_neto 
    FROM productos 
    WHERE nombre LIKE '%Malla Electrosoldada%' OR codigo LIKE '%231%'
    LIMIT 5
""")

productos = cursor.fetchall()
print("Productos encontrados:")
print("-" * 80)
for p in productos:
    print(f"Código: {p[0]}")
    print(f"Nombre: {p[1]}")
    print(f"Unidad Preferente: {p[2]}")
    print(f"Unidad Alternativa: {p[3]}")
    print(f"Factor Conversión: {p[4]}")
    print(f"Costo Neto: {p[5]}")
    print("-" * 80)

conn.close()
