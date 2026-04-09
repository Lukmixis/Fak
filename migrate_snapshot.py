
import sqlite3

def migrate():
    print("Iniciando migración de DB para agregar 'cliente_snapshot'...")
    try:
        conn = sqlite3.connect("crm_ferronik.db")
        cursor = conn.cursor()
        
        # Check if column exists
        cursor.execute("PRAGMA table_info(ventas)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if "cliente_snapshot" in columns:
            print("La columna 'cliente_snapshot' ya existe. No es necesario migrar.")
        else:
            print("Agregando columna...")
            cursor.execute("ALTER TABLE ventas ADD COLUMN cliente_snapshot VARCHAR(100)")
            conn.commit()
            print("Columna agregada exitosamente.")
            
    except Exception as e:
        print(f"Error durante la migración: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    migrate()
