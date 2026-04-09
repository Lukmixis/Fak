"""Debug por qué total_a_acreditar = 0 para la orden específica"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests

db = SessionLocal()

# Ver qué tiene guardado en la DB
ORDER_ID = "2000015094877678"
sale = db.query(MLSale).filter(MLSale.order_id == ORDER_ID).first()

if sale:
    print(f"=== VENTA EN DB ===")
    print(f"  order_id: {sale.order_id}")
    print(f"  total_a_acreditar: ${sale.total_a_acreditar:,.2f}")
    print(f"  ganancia_neta: ${sale.ganancia_neta:,.2f}")
    print(f"  shipping_type: {sale.shipping_type}")
    print(f"  costo_envio_neto: ${sale.costo_envio_neto:,.2f}")
    print(f"  costo_productos_total: ${sale.costo_productos_total:,.2f}")
else:
    print(f"Venta {ORDER_ID} no encontrada en DB")

# Ahora probar la API manualmente
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

print(f"\n=== PROBANDO API ===")
r = requests.get(f"https://api.mercadolibre.com/orders/{ORDER_ID}", headers=headers)
order = r.json()

print(f"Order status: {r.status_code}")
print(f"Payments: {len(order.get('payments', []))}")

for p in order.get("payments", []):
    pid = p.get("id")
    status = p.get("status")
    trans_amt = p.get("transaction_amount", 0)
    print(f"\n  Payment {pid}:")
    print(f"    status: {status}")
    print(f"    transaction_amount: ${trans_amt:,.2f}")
    
    # Probar /collections
    r2 = requests.get(f"https://api.mercadolibre.com/collections/{pid}", headers=headers)
    print(f"    /collections status: {r2.status_code}")
    if r2.ok:
        data = r2.json()
        net_recv = data.get("net_received_amount", 0)
        print(f"    net_received_amount: ${net_recv:,.2f}")
    else:
        print(f"    ERROR: {r2.text[:200]}")
    
    # Probar mercadopago
    r3 = requests.get(f"https://api.mercadopago.com/v1/payments/{pid}", headers=headers)
    print(f"    /v1/payments (MP) status: {r3.status_code}")
    if r3.ok:
        data = r3.json()
        td = data.get("transaction_details", {})
        net_recv_mp = td.get("net_received_amount", 0)
        print(f"    net_received_amount (MP): ${net_recv_mp:,.2f}")

db.close()
