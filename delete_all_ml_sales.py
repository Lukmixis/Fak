"""Eliminar TODAS las ventas de ML de la DB"""
from app.database import SessionLocal
from app.models import MLSale

db = SessionLocal()

count = db.query(MLSale).count()
print(f"Ventas antes de eliminar: {count}")

db.query(MLSale).delete()
db.commit()

count_after = db.query(MLSale).count()
print(f"Ventas después de eliminar: {count_after}")

db.close()
print("LISTO - ahora podés correr reset_reimport_ml.py")
