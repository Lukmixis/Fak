"""Debug MARIANAPZ08 - why is commission not deducted?"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

# Order from CRM screenshot
ORDER_ID = "2000015105156946"
PAYMENT_ID = "145112482431"  # from ML screenshot

sale = db.query(MLSale).filter(MLSale.order_id == ORDER_ID).first()
if sale:
    print(f"=== DB ===")
    print(f"  total_a_acreditar: ${sale.total_a_acreditar:,.2f}")
    print(f"  shipping_type: {sale.shipping_type}")
else:
    print(f"Order {ORDER_ID} NOT in DB")

# Get order
print(f"\n=== ORDER ===")
r = requests.get(f"https://api.mercadolibre.com/orders/{ORDER_ID}", headers=headers)
if r.ok:
    order = r.json()
    for p in order.get("payments", []):
        pid = p.get("id")
        trans = p.get("transaction_amount", 0)
        sfee = p.get("total_paid_amount", 0)
        print(f"  Payment {pid}: trans=${trans:,.2f}, total_paid=${sfee:,.2f}")

# Collections con retry
print(f"\n=== COLLECTIONS ===")
for pid_to_try in [PAYMENT_ID]:
    r2 = requests.get(f"https://api.mercadolibre.com/collections/{pid_to_try}", headers=headers, timeout=10)
    if r2.ok:
        c = r2.json()
        nra = c.get("net_received_amount", 0) or 0
        print(f"  net_received_amount: ${nra:,.2f}")
        print(f"  transaction_amount:  ${c.get('transaction_amount', 0):,.2f}")
        print(f"  total_paid_amount:   ${c.get('total_paid_amount', 0):,.2f}")
        print(f"  shipping_cost:       ${c.get('shipping_cost', 0):,.2f}")
    else:
        print(f"  ERROR: {r2.status_code} - {r2.text[:200]}")

# What should it be?
print(f"\n=== ML muestra ===")
print(f"  Producto:     $80,099.10")
print(f"  Cargo:       -$11,213.87")
print(f"  Descuentos:   $1,024.60")
print(f"  Impuestos:    -$827.16")
print(f"  Total:        $69,082.67")

# What our fallback would give
items = order.get("order_items", []) if r.ok else []
sale_fee_total = sum((i.get("sale_fee", 0) or 0) * (i.get("quantity", 1)) for i in items)
print(f"\n=== FALLBACK CHECK ===")
print(f"  sale_fee from items: ${sale_fee_total:,.2f}")
print(f"  transaction - sale_fee = ${80099.10 - sale_fee_total:,.2f}")
print(f"  vs CRM's $78,310.21")

db.close()
