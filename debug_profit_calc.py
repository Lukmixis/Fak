from app.database import SessionLocal
from app.models import MLSale
import json

def debug_orders():
    ids = ["2000014808938412", "2000014808940150"]
    db = SessionLocal()
    
    for oid in ids:
        sale = db.query(MLSale).filter(MLSale.order_id == oid).first()
        if sale:
            print(f"--- Order {oid} ---")
            # print(f"Product: {sale.producto_codigo}")
            print(f"Price Net: {sale.precio_total_neto}")
            print(f"Ingreso Envío Net: {sale.ingreso_envio_comprador_neto}")
            print(f"Bonif Envío Net: {sale.bonificacion_envio_neta}")
            print(f"Costo Envío Net: {sale.costo_envio_neto}")
            print(f"Comision Net: {sale.comision_total_neta}")
            print(f"Costo Producto: {sale.costo_productos_total}")
            print(f"Ganancia Net: {sale.ganancia_neta}")
            print(f"Items: {sale.items_detalle}")
            
            calc_profit = (sale.precio_total_neto + sale.ingreso_envio_comprador_neto + sale.bonificacion_envio_neta) - \
                          (sale.comision_total_neta + sale.costo_fijo_neto + sale.financiacion_neta + sale.costo_envio_neto + sale.costo_productos_total)
            print(f"Calculated Check: {calc_profit}")
        else:
            print(f"Order {oid} not found")
    
    db.close()

if __name__ == "__main__":
    debug_orders()
