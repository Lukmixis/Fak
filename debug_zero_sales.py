"""Debug ASPENCOM and find ALL sales with total_a_acreditar = 0"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

# Find all sales with total_a_acreditar = 0
zero_sales = db.query(MLSale).filter(MLSale.total_a_acreditar == 0).all()
print(f"=== Ventas con total_a_acreditar = 0: {len(zero_sales)} ===\n")

for s in zero_sales[:5]:
    print(f"Order {s.order_id} | {s.buyer_nickname} | {s.shipping_type} | Fecha: {s.fecha_venta}")
    
    # Try API
    r = requests.get(f"https://api.mercadolibre.com/orders/{s.order_id}", headers=headers, timeout=10)
    if r.ok:
        order = r.json()
        for p in order.get("payments", []):
            if p.get("status") != "approved":
                continue
            pid = p.get("id")
            trans = p.get("transaction_amount", 0) or 0
            print(f"  Payment {pid}: transaction=${trans:,.2f}")
            
            r2 = requests.get(f"https://api.mercadolibre.com/collections/{pid}", headers=headers, timeout=15)
            if r2.ok:
                c = r2.json()
                nra = c.get("net_received_amount", 0) or 0
                print(f"    net_received: ${nra:,.2f}")
                print(f"    total_paid:   ${c.get('total_paid_amount', 0):,.2f}")
                if nra > 0:
                    print(f"    >>> API FUNCIONA - el valor debería ser ${nra:,.2f}")
                else:
                    print(f"    >>> API devuelve 0 - datos no disponibles")
            else:
                print(f"    >>> API ERROR: {r2.status_code}")
    else:
        print(f"  Order ERROR: {r.status_code}")
    print()

# Count by date range
from datetime import datetime
print(f"\n=== Distribución por fecha ===")
for s in zero_sales:
    fecha = s.fecha_venta.strftime("%Y-%m-%d") if s.fecha_venta else "?"
    print(f"  {fecha} | {s.order_id} | {s.buyer_nickname} | {s.shipping_type}")

db.close()
