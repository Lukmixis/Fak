"""Debug BOBCOL order to see why commission isn't deducted"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

# Check what's in our DB
ORDER_ID = "2000015052581828"
sale = db.query(MLSale).filter(MLSale.order_id == ORDER_ID).first()
if sale:
    print(f"=== DB ===")
    print(f"  total_a_acreditar: ${sale.total_a_acreditar:,.2f}")
    print(f"  shipping_type: {sale.shipping_type}")

# Get order
r = requests.get(f"https://api.mercadolibre.com/orders/{ORDER_ID}", headers=headers)
order = r.json()
print(f"\n=== ORDER ===")
print(f"  total_amount: {order.get('total_amount')}")
for p in order.get("payments", []):
    pid = p.get("id")
    status = p.get("status")
    trans = p.get("transaction_amount", 0)
    print(f"  Payment {pid}: status={status}, transaction=${trans:,.2f}")
    
    # Collections
    r2 = requests.get(f"https://api.mercadolibre.com/collections/{pid}", headers=headers)
    if r2.ok:
        c = r2.json()
        print(f"    net_received_amount: ${c.get('net_received_amount', 0):,.2f}")
        print(f"    shipping_cost:       ${c.get('shipping_cost', 0):,.2f}")
        print(f"    total_paid_amount:   ${c.get('total_paid_amount', 0):,.2f}")
        print(f"    coupon_amount:       ${c.get('coupon_amount', 0):,.2f}")
    else:
        print(f"    collections ERROR: {r2.status_code}")

# Also try the ML-shown payment ID
print(f"\n=== ML Payment 144624718175 ===")
r3 = requests.get(f"https://api.mercadolibre.com/collections/144624718175", headers=headers)
if r3.ok:
    c = r3.json()
    print(f"  net_received_amount: ${c.get('net_received_amount', 0):,.2f}")
    print(f"  shipping_cost:       ${c.get('shipping_cost', 0):,.2f}")
    print(f"  transaction_amount:  ${c.get('transaction_amount', 0):,.2f}")

# Shipment
shp_id = order.get("shipping", {}).get("id")
if shp_id:
    r4 = requests.get(f"https://api.mercadolibre.com/shipments/{shp_id}", headers=headers)
    if r4.ok:
        shp = r4.json()
        print(f"\n=== SHIPMENT ===")
        print(f"  base_cost: ${shp.get('base_cost', 0):,.2f}")
        print(f"  logistic_type: {shp.get('logistic_type')}")

print(f"\n=== ML muestra ===")
print(f"  Producto:     $74,249.01")
print(f"  Cargo:       -$10,394.86")
print(f"  Descuentos:   $1,024.60")
print(f"  Impuestos:   -$767.20")
print(f"  Total:        $64,111.55")

db.close()
