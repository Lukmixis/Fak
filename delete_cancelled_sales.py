"""Delete cancelled/refunded ML sales from DB"""
from app.database import SessionLocal
from app.models import MLSale
import requests

db = SessionLocal()

# Get ML config for API
from app.models import MLConfig
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

# Find all sales and check which are cancelled
all_sales = db.query(MLSale).all()
cancelled_ids = []

print(f"Checking {len(all_sales)} sales...\n")

for sale in all_sales:
    r = requests.get(f"https://api.mercadolibre.com/orders/{sale.order_id}", headers=headers, timeout=15)
    if r.ok:
        order = r.json()
        if order.get("status") == "cancelled":
            cancelled_ids.append(sale.order_id)
            print(f"  CANCELLED: {sale.order_id} | {sale.buyer_nickname} | {sale.fecha_venta.strftime('%Y-%m-%d')}")

print(f"\nTotal canceladas: {len(cancelled_ids)}")
print(f"Eliminando...")

deleted = db.query(MLSale).filter(MLSale.order_id.in_(cancelled_ids)).delete(synchronize_session=False)
db.commit()
print(f"Eliminadas: {deleted}")

remaining = db.query(MLSale).count()
print(f"Ventas restantes: {remaining}")

# Verify no more zero-total sales
zeros = db.query(MLSale).filter(MLSale.total_a_acreditar == 0).count()
print(f"Ventas con total=0 restantes: {zeros}")

db.close()
