import sys; sys.path.insert(0, '.')
from app.database import SessionLocal
from app.models import MLSale
from sqlalchemy import or_
db = SessionLocal()

# Buscar ventas con total=0 o negativo
problematicas = db.query(MLSale).filter(
    or_(MLSale.total_a_acreditar == None, MLSale.total_a_acreditar <= 0)
).all()

print(f"=== Ventas con total_a_acreditar <= 0: {len(problematicas)} ===")
for v in problematicas:
    print(f"  {v.order_id} | {v.fecha_venta} | total={v.total_a_acreditar} | ganancia={v.ganancia_neta}")

# Mostrar las ultimas 5 para ver estado general
print()
print("=== Ultimas 5 ventas ===")
ventas = db.query(MLSale).order_by(MLSale.fecha_venta.desc()).limit(5).all()
for v in ventas:
    print(f"  {v.order_id} | {v.fecha_venta} | total={v.total_a_acreditar:.2f} | ganancia={v.ganancia_neta:.2f} | margen={v.margen_neto:.1f}%")

db.close()
