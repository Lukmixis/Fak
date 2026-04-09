"""Check status of ALL zero-total sales"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

zero_sales = db.query(MLSale).filter(MLSale.total_a_acreditar == 0).all()
print(f"Checking {len(zero_sales)} sales with total=0...\n")

cancelled = []
active_no_data = []
active_with_data = []

for sale in zero_sales:
    r = requests.get(f"https://api.mercadolibre.com/orders/{sale.order_id}", headers=headers, timeout=15)
    if not r.ok:
        print(f"  {sale.order_id}: API ERROR {r.status_code}")
        active_no_data.append(sale)
        continue
    
    order = r.json()
    status = order.get("status", "?")
    
    # Check payment status
    payment_status = "?"
    has_data = False
    for p in order.get("payments", []):
        payment_status = p.get("status", "?")
        if p.get("transaction_amount", 0) and p.get("status") == "approved":
            has_data = True
    
    if status == "cancelled" or payment_status == "refunded":
        cancelled.append((sale, status, payment_status))
    elif has_data:
        active_with_data.append((sale, status, payment_status))
    else:
        active_no_data.append(sale)

print(f"\n=== RESUMEN ===")
print(f"Canceladas/Reembolsadas: {len(cancelled)}")
for s, st, ps in cancelled:
    print(f"  {s.order_id} | {s.buyer_nickname} | {s.fecha_venta.strftime('%Y-%m-%d')} | order:{st} pay:{ps}")

print(f"\nActivas con datos de pago disponibles: {len(active_with_data)}")
for s, st, ps in active_with_data:
    print(f"  {s.order_id} | {s.buyer_nickname} | {s.fecha_venta.strftime('%Y-%m-%d')} | order:{st} pay:{ps}")

print(f"\nSin datos de pago (API no devuelve): {len(active_no_data)}")

db.close()
