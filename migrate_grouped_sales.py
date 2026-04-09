"""
Migración: Transformar ml_sales de items individuales a ordenes agrupadas
"""
import sys
import os
sys.path.append(os.getcwd())

from app.database import SessionLocal, engine
from sqlalchemy import text

def migrate_ml_sales_to_grouped():
    print("=" * 70)
    print("MIGRACION: ml_sales -> Estructura agrupada por orden")
    print("=" * 70)
    
    db = SessionLocal()
    
    try:
        # 1. Eliminar tabla actual
        print("\n[1/3] Eliminando tabla antigua ml_sales...")
        db.execute(text("DROP TABLE IF EXISTS ml_sales"))
        db.commit()
        print("   OK - Tabla eliminada")
        
        # 2. Crear nueva estructura
        print("\n[2/3] Creando nueva estructura de ml_sales...")
        db.execute(text("""
            CREATE TABLE ml_sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id VARCHAR(50) UNIQUE NOT NULL,
                fecha_venta DATETIME NOT NULL,
                buyer_nickname VARCHAR(100),
                shipping_type VARCHAR(50) NOT NULL,
                
                items_detalle TEXT,
                
                precio_total_neto REAL DEFAULT 0.0,
                ingreso_envio_comprador_neto REAL DEFAULT 0.0,
                bonificacion_envio_neta REAL DEFAULT 0.0,
                
                comision_total_neta REAL DEFAULT 0.0,
                costo_fijo_neto REAL DEFAULT 0.0,
                financiacion_neta REAL DEFAULT 0.0,
                costo_envio_neto REAL DEFAULT 0.0,
                costo_productos_total REAL DEFAULT 0.0,
                
                ganancia_neta REAL DEFAULT 0.0,
                margen_neto REAL DEFAULT 0.0,
                
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """))
        
        db.execute(text("CREATE INDEX idx_ml_sales_order_id ON ml_sales(order_id)"))
        db.execute(text("CREATE INDEX idx_ml_sales_fecha ON ml_sales(fecha_venta)"))
        
        db.commit()
        print("   OK - Nueva tabla creada")
        
        # 3. Eliminar movimientos de stock antiguos
        print("\n[3/3] Limpiando movimientos de stock antiguos...")
        db.execute(text("DELETE FROM movimientos_stock WHERE motivo LIKE 'Venta ML - Orden%'"))
        db.commit()
        print("   OK - Movimientos eliminados")
        
        print("\n" + "=" * 70)
        print("MIGRACION COMPLETADA")
        print("=" * 70)
        print("\nLa tabla ml_sales ahora agrupa ventas por ORDEN completa.")
        print("Ejecuta la reimportacion para cargar datos con la nueva estructura.")
        print("=" * 70)
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    migrate_ml_sales_to_grouped()
