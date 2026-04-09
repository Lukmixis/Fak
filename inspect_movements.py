import sqlite3

def inspect_data():
    conn = sqlite3.connect("crm_ferronik.db")
    cursor = conn.cursor()
    
    print("--- LAST CLIENT MOVEMENTS (movimientos_cc) ---")
    cursor.execute("SELECT id, cliente_id, tipo, monto, descripcion, fecha FROM movimientos_cc ORDER BY id DESC LIMIT 5")
    for row in cursor.fetchall():
        print(row)
        
    print("\n--- LAST SUPPLIER MOVEMENTS (movimientos_proveedor_cc) ---")
    cursor.execute("SELECT id, proveedor_id, tipo, monto, descripcion, fecha FROM movimientos_proveedor_cc ORDER BY id DESC LIMIT 5")
    for row in cursor.fetchall():
        print(row)
        
    conn.close()

if __name__ == "__main__":
    inspect_data()
