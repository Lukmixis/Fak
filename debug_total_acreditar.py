"""Find the direct 'total acreditado' from ML API"""
from app.database import SessionLocal
from app.models import MLConfig
import requests, json

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

ORDER_ID = "2000015071164806"
PAYMENT_ID = "145488961346"

# 1. Payment detail (individual payment endpoint, not from order)
print("=== PAYMENT DETAIL (direct) ===")
r1 = requests.get(f"https://api.mercadolibre.com/collections/{PAYMENT_ID}", headers=headers)
print(f"  /collections/{PAYMENT_ID}: {r1.status_code}")
if r1.ok:
    data = r1.json()
    # Look for net_received_amount or similar
    for key in sorted(data.keys()):
        val = data[key]
        if isinstance(val, (int, float)) and val != 0:
            print(f"    {key}: {val}")
    print(f"\n  Full keys: {sorted(data.keys())}")

# 2. MercadoPago payment
print("\n=== MP PAYMENT ===")
r2 = requests.get(f"https://api.mercadolibre.com/v1/payments/{PAYMENT_ID}", headers=headers)
print(f"  /v1/payments/{PAYMENT_ID}: {r2.status_code}")
if r2.ok:
    data = r2.json()
    for key in sorted(data.keys()):
        val = data[key]
        if isinstance(val, (int, float)) and val != 0:
            print(f"    {key}: {val}")
    # Check fee_details and charges_details
    for k in ["fee_details", "charges_details", "net_amount", "net_received_amount", "transaction_details"]:
        if data.get(k):
            print(f"\n  {k}: {json.dumps(data.get(k), indent=2)[:500]}")

# 3. Try MP search
print("\n=== MP SEARCH ===")
r3 = requests.get(f"https://api.mercadopago.com/v1/payments/{PAYMENT_ID}", headers=headers)
print(f"  mercadopago /v1/payments: {r3.status_code}")
if r3.ok:
    data = r3.json()
    for key in ["net_received_amount", "transaction_details", "fee_details", "charges_details"]:
        if data.get(key):
            print(f"  {key}: {json.dumps(data.get(key), indent=2)[:500]}")

# 4. Order with extended fields
print("\n=== ORDER EXTENDED ===")
r4 = requests.get(f"https://api.mercadolibre.com/orders/{ORDER_ID}?include_attributes=net_amount", headers=headers)
if r4.ok:
    data = r4.json()
    for key in ["net_amount", "net_received", "paid_amount", "total_amount"]:
        if data.get(key) is not None:
            print(f"  {key}: {data.get(key)}")

db.close()
