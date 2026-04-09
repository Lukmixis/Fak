from app.database import SessionLocal
from app.models import Producto
import sys

db = SessionLocal()
# Buscar por nombre similar ya que codigo 02 podría ser string
p = db.query(Producto).filter(Producto.nombre.like("%Hierro Normalizado 8 mm%")).first()

if p:
    print(f"Producto: {p.nombre}")
    print(f"Codigo: {p.codigo}")
    print(f"Unidad Base (unidad_preferente): '{p.unidad_preferente}'")
    print(f"Unidad Alt (unidad_alternativa): '{p.unidad_alternativa}'")
    print(f"Factor Conversion: {p.factor_conversion}")
else:
    print("Producto no encontrado")
