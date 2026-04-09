"""Verificar la venta específica del screenshot del usuario"""
from app.database import SessionLocal
from app.models import MLSale

db = SessionLocal()

ORDER_ID = "2000015094877678"
sale = db.query(MLSale).filter(MLSale.order_id == ORDER_ID).first()

if sale:
    print(f"=== VENTA {ORDER_ID} (del screenshot) ===")
    print(f"  Fecha: {sale.fecha_venta}")
    print(f"  Comprador: {sale.buyer_nickname}")
    print(f"  Tipo envío: {sale.shipping_type}")
    print(f"")
    print(f"  Total a Acreditar: ${sale.total_a_acreditar:,.2f}")
    print(f"  Ingreso Neto (÷1.21): ${sale.total_a_acreditar / 1.21:,.2f}")
    print(f"")
    print(f"  Costo Envío: ${sale.costo_envio_neto:,.2f}")
    print(f"  Costo Productos: ${sale.costo_productos_total:,.2f}")
    print(f"")
    print(f"  GANANCIA NETA: ${sale.ganancia_neta:,.2f}")
    print(f"  Margen: {sale.margen_neto:.1f}%")
    print(f"")
    
    # Calcular manualmente para verificar
    ingreso = sale.total_a_acreditar / 1.21
    ganancia_calc = ingreso - sale.costo_envio_neto - sale.costo_productos_total
    print(f"  Verificación manual:")
    print(f"    {sale.total_a_acreditar:,.2f} / 1.21 - {sale.costo_envio_neto:,.2f} - {sale.costo_productos_total:,.2f}")
    print(f"    = {ganancia_calc:,.2f}")
    
    if abs(ganancia_calc - sale.ganancia_neta) < 0.1:
        print(f"  ✓ Cálculo correcto!")
    else:
        print(f"  ✗ ERROR: No coincide")
else:
    print(f"Venta {ORDER_ID} no encontrada")

db.close()
