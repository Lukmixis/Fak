import sqlite3

def inspect_enum():
    conn = sqlite3.connect("crm_ferronik.db")
    cursor = conn.cursor()
    
    print("--- DISTINCT Tipos in movimientos_cc ---")
    cursor.execute("SELECT DISTINCT tipo FROM movimientos_cc")
    for row in cursor.fetchall():
        print(row)
        
    print("\n--- Rows with lowercase 'haber' ---")
    cursor.execute("SELECT id, tipo FROM movimientos_cc WHERE tipo = 'haber'")
    for row in cursor.fetchall():
        print(row)

    print("\n--- Rows with uppercase 'HABER' ---")
    cursor.execute("SELECT id, tipo FROM movimientos_cc WHERE tipo = 'HABER'")
    for row in cursor.fetchall():
        print(row)

    conn.close()

if __name__ == "__main__":
    inspect_enum()
