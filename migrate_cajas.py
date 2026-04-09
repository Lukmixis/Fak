from sqlalchemy import create_engine, text
from app.database import DATABASE_URL

def migrate_cajas():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        try:
            print("Migrating CAJAS columns...")
            
            # --- VENTAS ---
            print("Checking VENTAS...")
            result = conn.execute(text("PRAGMA table_info(ventas)"))
            columns_ventas = [row[1] for row in result.fetchall()]
            
            if 'destino_caja' not in columns_ventas:
                print("Adding 'destino_caja' to ventas...")
                conn.execute(text("ALTER TABLE ventas ADD COLUMN destino_caja VARCHAR(50)"))

            # --- GASTOS ---
            print("Checking GASTOS...")
            result = conn.execute(text("PRAGMA table_info(gastos)"))
            columns_gastos = [row[1] for row in result.fetchall()]
            
            if 'destino_caja' not in columns_gastos:
                print("Adding 'destino_caja' to gastos...")
                conn.execute(text("ALTER TABLE gastos ADD COLUMN destino_caja VARCHAR(50)"))

            # --- COMPRAS ---
            print("Checking COMPRAS...")
            result = conn.execute(text("PRAGMA table_info(compras)"))
            columns_compras = [row[1] for row in result.fetchall()]
            
            if 'metodo_pago' not in columns_compras:
                print("Adding 'metodo_pago' to compras...")
                conn.execute(text("ALTER TABLE compras ADD COLUMN metodo_pago VARCHAR(50)"))

            if 'destino_caja' not in columns_compras:
                print("Adding 'destino_caja' to compras...")
                conn.execute(text("ALTER TABLE compras ADD COLUMN destino_caja VARCHAR(50)"))

            # --- MOVIMIENTOS CC (CLIENTES) ---
            print("Checking MOVIMIENTOS_CC...")
            result = conn.execute(text("PRAGMA table_info(movimientos_cc)"))
            columns_mov_cc = [row[1] for row in result.fetchall()]
            
            if 'metodo_pago' not in columns_mov_cc:
                print("Adding 'metodo_pago' to movimientos_cc...")
                conn.execute(text("ALTER TABLE movimientos_cc ADD COLUMN metodo_pago VARCHAR(50)"))
            
            if 'destino_caja' not in columns_mov_cc:
                print("Adding 'destino_caja' to movimientos_cc...")
                conn.execute(text("ALTER TABLE movimientos_cc ADD COLUMN destino_caja VARCHAR(50)"))

            # --- MOVIMIENTOS PROVEEDOR CC ---
            print("Checking MOVIMIENTOS_PROVEEDOR_CC...")
            result = conn.execute(text("PRAGMA table_info(movimientos_proveedor_cc)"))
            columns_mov_prov = [row[1] for row in result.fetchall()]
            
            if 'metodo_pago' not in columns_mov_prov:
                print("Adding 'metodo_pago' to movimientos_proveedor_cc...")
                conn.execute(text("ALTER TABLE movimientos_proveedor_cc ADD COLUMN metodo_pago VARCHAR(50)"))
            
            if 'destino_caja' not in columns_mov_prov:
                print("Adding 'destino_caja' to movimientos_proveedor_cc...")
                conn.execute(text("ALTER TABLE movimientos_proveedor_cc ADD COLUMN destino_caja VARCHAR(50)"))
                
            print("Migration CAJAS completed successfully.")
            
        except Exception as e:
            print(f"Error during migration: {e}")

if __name__ == "__main__":
    migrate_cajas()
