from app.database import SessionLocal
from app.routers.mercadolibre import listar_ventas_ml
from fastapi import HTTPException
import sys
import traceback

# Mock depends structure or just look at function signature: def get_ml_sales(db: Session = Depends(get_db)):
# We can call it directly passing db.

def debug_endpoint():
    db = SessionLocal()
    try:
        print("Calling listar_ventas_ml...")
        results = listar_ventas_ml(db=db)
        print(f"Success! {len(results)} items found.")
    except Exception as e:
        print("Error in get_ml_sales:")
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    debug_endpoint()
