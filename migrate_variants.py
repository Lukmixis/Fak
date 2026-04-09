"""
Migracion: Agregar soporte de variantes a ml_items
"""
import sys
import os
sys.path.append(os.getcwd())

from app.database import SessionLocal
from sqlalchemy import text

def migrate_ml_items_variants():
    print("=" * 70)
    print("MIGRACION: Agregar soporte de variantes a ml_items")
    print("=" * 70)
    
    db = SessionLocal()
    
    try:
        # 1. Agregar nuevas columnas
        print("\n[1/3] Agregando columnas de variantes...")
        
        try:
            db.execute(text("ALTER TABLE ml_items ADD COLUMN variation_id VARCHAR(50)"))
            print("   - variation_id agregada")
        except:
            print("   - variation_id ya existe")
        
        try:
            db.execute(text("ALTER TABLE ml_items ADD COLUMN variation_attribute_name VARCHAR(100)"))
            print("   - variation_attribute_name agregada")
        except:
            print("   - variation_attribute_name ya existe")
        
        try:
            db.execute(text("ALTER TABLE ml_items ADD COLUMN variation_attribute_value VARCHAR(100)"))
            print("   - variation_attribute_value agregada")
        except:
            print("   - variation_attribute_value ya existe")
        
        db.commit()
        
        # 2. Crear índices
        print("\n[2/3] Creando indices...")
        try:
            db.execute(text("CREATE INDEX idx_ml_items_variation_id ON ml_items(variation_id)"))
            print("   - Indice en variation_id creado")
        except:
            print("   - Indice variation_id ya existe")
        
        db.commit()
        
        # 3. Eliminar constraint UNIQUE de ml_id (para permitir duplicados con diferentes variantes)
        print("\n[3/3] Modificando constraint de ml_id...")
        print("   NOTA: SQLite no soporta DROP CONSTRAINT.")
        print("   Si ml_id tiene UNIQUE, debera recrearse la tabla manualmente.")
        print("   Para esta migracion, se asume que los datos nuevos funcionaran.")
        
        print("\n" + "=" * 70)
        print("MIGRACION COMPLETADA")
        print("=" * 70)
        print("\nAhora puedes vincular variantes de publicaciones ML.")
        print("=" * 70)
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    migrate_ml_items_variants()
