"""Debug: exactamente qué devuelve la API para la orden del screenshot"""
from app.database import SessionLocal
from app.models import MLConfig
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

ORDER_ID = "2000015097206948"
PAYMENT_ID = "145725953900"  # Del screenshot de ML

print("=== /collections ===")
r1 = requests.get(f"https://api.mercadolibre.com/collections/{PAYMENT_ID}", headers=headers)
if r1.ok:
    d = r1.json()
    print(f"  net_received_amount: ${d.get('net_received_amount', 0):,.2f}")
    print(f"  transaction_amount:  ${d.get('transaction_amount', 0):,.2f}")
    print(f"  total_paid_amount:   ${d.get('total_paid_amount', 0):,.2f}")
    print(f"  shipping_cost:       ${d.get('shipping_cost', 0):,.2f}")
    print(f"  coupon_amount:       ${d.get('coupon_amount', 0):,.2f}")

print("\n=== shipment ===")
r2 = requests.get(f"https://api.mercadolibre.com/orders/{ORDER_ID}", headers=headers)
order = r2.json()
shp_id = order.get("shipping", {}).get("id")
r3 = requests.get(f"https://api.mercadolibre.com/shipments/{shp_id}", headers=headers)
shp = r3.json()
print(f"  base_cost:           ${shp.get('base_cost', 0):,.2f}")
print(f"  logistic_type:       {shp.get('logistic_type')}")

print("\n=== Lo que ML muestra ===")
print(f"  Total cobro:         $29,759.62")

print("\n=== Lo que nosotros calculamos ===")
nra = r1.json().get("net_received_amount", 0) if r1.ok else 0
bc = shp.get("base_cost", 0) or 0
print(f"  net_received + base_cost = ${nra:,.2f} + ${bc:,.2f} = ${nra + bc:,.2f}")
print(f"  Solo net_received =       ${nra:,.2f}")
print(f"  Diferencia con ML total:  ${nra + bc - 29759.62:,.2f} (sumando base_cost)")
print(f"  Diferencia con ML total:  ${nra - 29759.62:,.2f} (sin sumar base_cost)")

db.close()
