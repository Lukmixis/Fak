import sys
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Setup DB path
sys.path.append(os.getcwd())
from config import DATABASE_URL

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db = SessionLocal()

print("Checking for NULLs in VentaItem.cantidad_entregada...")
try:
    result = db.execute(text("SELECT count(*) FROM venta_items WHERE cantidad_entregada IS NULL")).scalar()
    print(f"NULL count: {result}")
    
    if result > 0:
        print("Found items with NULL cantidad_entregada!")
        
    # Also check validation logic
    # If we have NULLs, Pydantic might fail if field is float (not Optional[float] but float?)
    # In schema: cantidad_entregada: Optional[float] = 0.0
    # So it should handle None.
    
except Exception as e:
    print(e)

db.close()
