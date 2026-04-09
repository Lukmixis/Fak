"""Fix: update total_a_acreditar for orders that have 0"""
from app.database import SessionLocal
from app.models import MLSale, MLConfig
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

# Find all sales with total_a_acreditar = 0
zero_sales = db.query(MLSale).filter(MLSale.total_a_acreditar == 0).all()
print(f"Ventas con total_a_acreditar = 0: {len(zero_sales)}")

fixed = 0
for sale in zero_sales:
    # Get order from ML
    r = requests.get(f"https://api.mercadolibre.com/orders/{sale.order_id}", headers=headers)
    if not r.ok:
        print(f"  [SKIP] {sale.order_id}: order API error {r.status_code}")
        continue
    
    order = r.json()
    
    # Get net_received from collections
    net_received = 0
    coll_shipping = 0
    for p in order.get("payments", []):
        if p.get("status") == "approved":
            pid = p.get("id")
            r2 = requests.get(f"https://api.mercadolibre.com/collections/{pid}", headers=headers)
            if r2.ok:
                coll = r2.json()
                net_received += (coll.get("net_received_amount", 0) or 0)
                coll_shipping += (coll.get("shipping_cost", 0) or 0)
    
    # Get base_cost from shipment
    shp_id = order.get("shipping", {}).get("id")
    base_cost = 0
    if shp_id:
        r3 = requests.get(f"https://api.mercadolibre.com/shipments/{shp_id}", headers=headers)
        if r3.ok:
            base_cost = r3.json().get("base_cost", 0) or 0
    
    # Calculate total
    total = net_received
    if coll_shipping == 0 and base_cost > 0 and sale.shipping_type != "mercado_envios":
        total += base_cost
    
    # Recalculate ganancia
    ingreso_neto = total / 1.21
    ganancia = ingreso_neto - sale.costo_envio_neto - sale.costo_productos_total
    margen = (ganancia / sale.costo_productos_total * 100) if sale.costo_productos_total > 0 else 0
    
    sale.total_a_acreditar = round(total, 2)
    sale.ganancia_neta = round(ganancia, 2)
    sale.margen_neto = round(margen, 2)
    fixed += 1
    
    print(f"  [FIX] {sale.order_id} ({sale.shipping_type}): total = ${total:,.2f}, ganancia = ${ganancia:,.2f}")

db.commit()
print(f"\nCorregidas: {fixed}")
db.close()
