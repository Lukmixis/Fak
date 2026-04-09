import sqlite3
import os

def migrate_db():
    print("Iniciando migracion manual de base de datos...")
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DB_PATH = os.path.join(BASE_DIR, "crm_ferronik.db")
    print(f"Abriendo DB: {DB_PATH}")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Agregar columna 'descripcion' a 'clientes'
    try:
        cursor.execute("ALTER TABLE clientes ADD COLUMN descripcion VARCHAR(50) DEFAULT 'CF'")
        print("Columna 'descripcion' agregada a 'clientes'.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Columna 'descripcion' ya existe en 'clientes'.")
        else:
            print(f"Error en clientes: {e}")

    # 2. Agregar columna 'estado_pago' a 'ventas'
    try:
        cursor.execute("ALTER TABLE ventas ADD COLUMN estado_pago VARCHAR(20) DEFAULT 'pagado'")
        print("Columna 'estado_pago' agregada a 'ventas'.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Columna 'estado_pago' ya existe en 'ventas'.")
        else:
            print(f"Error en ventas: {e}")

    # 3. Agregar columna 'cantidad_entregada' a 'venta_items'
    try:
        cursor.execute("ALTER TABLE venta_items ADD COLUMN cantidad_entregada FLOAT DEFAULT 0")
        # Update cantidad_entregada to match cantidad for existing items (assuming all past sales were delivered)
        cursor.execute("UPDATE venta_items SET cantidad_entregada = cantidad WHERE cantidad_entregada IS 0 OR cantidad_entregada IS NULL")
        print("Columna 'cantidad_entregada' agregada a 'venta_items'.")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("Columna 'cantidad_entregada' ya existe en 'venta_items'.")
        else:
            print(f"Error en venta_items: {e}")

    conn.commit()
    conn.close()
    print("Migracion finalizada.")

if __name__ == "__main__":
    migrate_db()
