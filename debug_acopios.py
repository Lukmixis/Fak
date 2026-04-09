import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "crm_ferronik.db")

def debug_acopios():
    print(f"Connecting to {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        # 1. Check table schema
        print("\n[Schema Info]")
        cursor.execute("PRAGMA table_info(venta_items)")
        columns = [row['name'] for row in cursor.fetchall()]
        print(f"venta_items columns: {columns}")
        
        if 'cantidad_entregada' not in columns:
            print("ERROR: 'cantidad_entregada' column missing in 'venta_items'!")
            return

        # 2. Check for nulls
        print("\n[Data Validation]")
        cursor.execute("SELECT count(*) as count FROM venta_items WHERE cantidad_entregada IS NULL")
        nulls = cursor.fetchone()['count']
        print(f"Items with quantità_entregada NULL: {nulls}")
        
        # 3. Simulate Query
        print("\n[Simulating Query]")
        # Query from routers/clientes.py
        # db.query(VentaItem).join(Venta).filter(Venta.cliente_id == cliente_id).filter(VentaItem.cantidad_entregada < VentaItem.cantidad)
        
        query = """
        SELECT vi.id, vi.producto_codigo, vi.cantidad, vi.cantidad_entregada, v.cliente_id
        FROM venta_items vi
        JOIN ventas v ON vi.venta_id = v.id
        WHERE vi.cantidad_entregada < vi.cantidad
        LIMIT 5
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        print(f"Found {len(rows)} pending items.")
        for row in rows:
            print(dict(row))
            
    except Exception as e:
        print(f"EXCEPTION: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    debug_acopios()
