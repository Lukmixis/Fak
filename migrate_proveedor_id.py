import sqlite3

def migrate():
    print("Agregando columna 'proveedor_id' a la tabla ventas...")
    try:
        conn = sqlite3.connect("crm_ferronik.db")
        cursor = conn.cursor()
        
        # Check if column exists
        cursor.execute("PRAGMA table_info(ventas)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if "proveedor_id" in columns:
            print("La columna 'proveedor_id' ya existe.")
        else:
            print("Agregando columna...")
            cursor.execute("ALTER TABLE ventas ADD COLUMN proveedor_id INTEGER")
            conn.commit()
            print("[OK] Columna agregada exitosamente.")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    migrate()
