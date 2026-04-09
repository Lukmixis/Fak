import sys
import os
from sqlalchemy import create_engine, text, func
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager

# Add app to path
sys.path.append(os.getcwd())

from app.database import Base, engine, SessionLocal
from app.models import MLSale

def deduplicate():
    print("Iniciando deduplicación de ventas...")
    
    session = SessionLocal()
    try:
        # Encontrar order_ids duplicados
        duplicates = session.query(MLSale.order_id, func.count(MLSale.order_id))\
            .group_by(MLSale.order_id)\
            .having(func.count(MLSale.order_id) > 1)\
            .all()
            
        print(f"Encontrados {len(duplicates)} ID de órdenes duplicadas.")
        
        total_deleted = 0
        
        for order_id, count in duplicates:
            print(f"Procesando duplicado: {order_id} (Aparece {count} veces)")
            
            # Obtener todas las instancias para este order_id
            sales = session.query(MLSale).filter(MLSale.order_id == order_id).order_by(MLSale.id.asc()).all()
            
            # Mantenemos el primero (id más bajo) y borramos el resto
            # O mejor, mantenemos el último (id más alto) por si es una corrección?
            # Si son idénticos, da igual. Borremos los IDs más altos (los agregados después).
            
            original = sales[0]
            redundants = sales[1:]
            
            for r in redundants:
                session.delete(r)
                total_deleted += 1
                
        session.commit()
        print(f"Total de registros duplicados eliminados: {total_deleted}")
        
    except Exception as e:
        session.rollback()
        print(f"Error: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    deduplicate()
