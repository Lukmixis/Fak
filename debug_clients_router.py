import sys
import os

# Add local directory to path
sys.path.append(os.getcwd())

from app.database import SessionLocal
from app.routers import clientes
# from fastapi.testclient import TestClient
# from app.main import app

def test_load():
    print("Attempting to import app...")
    try:
        from app.routers import clientes
        print("Import successful.")
    except Exception as e:
        print(f"Import failed: {e}")
        return

    print("Attempting DB query...")
    try:
        db = SessionLocal()
        res = clientes.listar_clientes(skip=0, limit=1000, db=db)
        print(f"Query successful. Found {len(res)} clients.")
        
        # Trigger serialization/property access
        from app.schemas import ClienteResponse
        for c in res:
            try:
                # Force property access
                print(f"Client {c.id}: Saldo {c.saldo_cuenta_corriente}")
                # Validate against schema
                pydantic_model = ClienteResponse.model_validate(c)
                print("Validation OK")
            except Exception as e:
                print(f"Validation failed for {c.id}: {e}")
                
        db.close()
    except Exception as e:
        print(f"Query failed: {e}")

if __name__ == "__main__":
    test_load()
