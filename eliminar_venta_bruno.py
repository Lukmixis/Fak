from app.database import SessionLocal
from app.models import Venta, MovimientoStock, MovimientoCuentaCorriente, MovimientoComision, Producto, TipoMovimientoStock, VentaItem
import sys

db = SessionLocal()

VENTA_ID = 1

venta = db.query(Venta).filter(Venta.id == VENTA_ID).first()

if not venta:
    print(f"Error: No existe venta {VENTA_ID}")
    sys.exit(1)

print(f"Eliminando venta {VENTA_ID} de {venta.cliente.nombre} - Total: ${venta.total}")

# 1. Revertir Stock
print("Reviertiendo stock...")
for item in venta.items:
    # Obtener factor real usado. Si item.factor es > 0 usarlo, sino 1
    factor = item.factor if item.factor and item.factor > 0 else 1.0
    
    cantidad_reponer = item.cantidad * factor
    
    print(f" - {item.producto_codigo}: Reponiendo {cantidad_reponer} (Cant {item.cantidad} * Factor {factor})")
    
    mov = MovimientoStock(
        producto_codigo=item.producto_codigo,
        tipo=TipoMovimientoStock.ENTRADA,
        cantidad=cantidad_reponer,
        motivo=f"Eliminacion Manual Venta #{VENTA_ID}"
    )
    db.add(mov)

# 2. Borrar Movimientos CC
print("Borrando movimientos Cuenta Corriente...")
deleted_cc = db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.venta_id == VENTA_ID).delete()
print(f" - {deleted_cc} movimientos borrados.")

# 3. Borrar Movimientos Comision (Nuevo modulo)
print("Borrando movimientos Comision...")
# Verificar si tabla existe en mapping (si la importacion falla, saltar)
try:
    deleted_com = db.query(MovimientoComision).filter(MovimientoComision.venta_id == VENTA_ID).delete()
    print(f" - {deleted_com} comisiones borradas.")
except Exception as e:
    print(f" (Saltado comisiones: {e})")

# 4. Borrar Venta (Cascade borra items)
db.delete(venta)

db.commit()
print("Venta eliminada correctamente.")
