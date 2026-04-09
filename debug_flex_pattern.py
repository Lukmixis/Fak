"""Analizar TODAS las ordenes flex para entender el patron"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

# Get all flex sales
flex_sales = db.query(MLSale).filter(
    MLSale.shipping_type.in_(["flex_cercano", "flex_lejano", "flex_limitrofe"])
).limit(15).all()

print(f"Analizando {len(flex_sales)} ventas Flex...\n")

for sale in flex_sales:
    r = requests.get(f"https://api.mercadolibre.com/orders/{sale.order_id}", headers=headers)
    if not r.ok:
        continue
    order = r.json()
    
    for p in order.get("payments", []):
        if p.get("status") != "approved":
            continue
        pid = p.get("id")
        trans = p.get("transaction_amount", 0) or 0
        
        r2 = requests.get(f"https://api.mercadolibre.com/collections/{pid}", headers=headers)
        if not r2.ok:
            continue
        c = r2.json()
        nra = c.get("net_received_amount", 0) or 0
        coll_ship = c.get("shipping_cost", 0) or 0
        total_paid = c.get("total_paid_amount", 0) or 0
    
    shp_id = order.get("shipping", {}).get("id")
    base_cost = 0
    if shp_id:
        r3 = requests.get(f"https://api.mercadolibre.com/shipments/{shp_id}", headers=headers)
        if r3.ok:
            base_cost = r3.json().get("base_cost", 0) or 0
    
    diff_total_paid_vs_trans = total_paid - trans
    
    print(f"Order {sale.order_id}:")
    print(f"  transaction:  ${trans:,.2f}")
    print(f"  total_paid:   ${total_paid:,.2f}  (diff vs trans: ${diff_total_paid_vs_trans:,.2f})")
    print(f"  net_received: ${nra:,.2f}")
    print(f"  coll_ship:    ${coll_ship:,.2f}")
    print(f"  base_cost:    ${base_cost:,.2f}")
    
    # Heuristic: if total_paid includes shipping, net_received includes it too
    if total_paid > trans + 1000:
        print(f"  >> total_paid INCLUYE envio (buyer paid {diff_total_paid_vs_trans:,.2f} de envio)")
        print(f"  >> net_received YA incluye envio -> usar directo")
    else:
        print(f"  >> total_paid NO incluye envio -> sumar base_cost")
        print(f"  >> total = ${nra + base_cost:,.2f}")
    print()

db.close()
