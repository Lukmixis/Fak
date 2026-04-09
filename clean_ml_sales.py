"""Script para eliminar ventas ML de enero 2026 y sus movimientos de stock"""
from app.database import SessionLocal
from app.models import MLSale, MovimientoStock
from datetime import datetime

db = SessionLocal()

try:
    # 1. Eliminar Movimientos de Stock de ML en Enero
    # Buscamos por motivo que empieza con "Venta ML" y filtra por fecha
    start = datetime(2026, 1, 1)
    end = datetime(2026, 1, 31, 23, 59, 59)
    
    # Opción A: Borrar por fecha y motivo (más seguro si no tenemos ID de venta vinculado)
    movs = db.query(MovimientoStock).filter(
        MovimientoStock.fecha >= start,
        MovimientoStock.fecha <= end,
        MovimientoStock.motivo.like("Venta ML%")
    ).all()
    
    count_movs = len(movs)
    for mov in movs:
        db.delete(mov)
        
    # 2. Eliminar Ventas ML (si quedó alguna)
    sales = db.query(MLSale).filter(
        MLSale.fecha_venta >= start,
        MLSale.fecha_venta <= end
    ).all()
    
    count_sales = len(sales)
    for sale in sales:
        db.delete(sale)
    
    db.commit()
    print(f"Limpieza completa: Eliminas {count_sales} ventas y {count_movs} movimientos de stock de ML de Enero.")
    
except Exception as e:
    print(f"Error: {e}")
    db.rollback()
finally:
    db.close()
