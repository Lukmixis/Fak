"""Deep debug ASPENCOM order"""
from app.database import SessionLocal
from app.models import MLConfig, MLSale
import requests, json

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

ORDER_ID = "2000015115646432"

# Check DB
sale = db.query(MLSale).filter(MLSale.order_id == ORDER_ID).first()
if sale:
    print(f"=== DB ===")
    print(f"  total_a_acreditar: ${sale.total_a_acreditar:,.2f}")
    print(f"  costo_envio_neto: ${sale.costo_envio_neto:,.2f}")
    print(f"  costo_productos: ${sale.costo_productos_total:,.2f}")
    print(f"  ganancia: ${sale.ganancia_neta:,.2f}")
    print(f"  buyer: {sale.buyer_nickname}")
    print(f"  items: {sale.items_detalle}")

# Check order API
print(f"\n=== ORDER API ===")
r = requests.get(f"https://api.mercadolibre.com/orders/{ORDER_ID}", headers=headers, timeout=15)
print(f"  HTTP {r.status_code}")
if r.ok:
    order = r.json()
    print(f"  status: {order.get('status')}")
    print(f"  total_amount: {order.get('total_amount')}")
    print(f"  buyer: {order.get('buyer', {}).get('nickname')}")
    
    payments = order.get("payments", [])
    print(f"  payments count: {len(payments)}")
    for p in payments:
        print(f"    Payment {p.get('id')}: status={p.get('status')}, transaction=${p.get('transaction_amount')}, total_paid=${p.get('total_paid_amount')}")
    
    items = order.get("order_items", [])
    for item in items:
        print(f"    Item: {item.get('item', {}).get('id')} x{item.get('quantity')} @ ${item.get('unit_price')}")
        print(f"      sale_fee: {item.get('sale_fee')}")
    
    # Try collections for each payment
    for p in payments:
        pid = p.get("id")
        if pid:
            r2 = requests.get(f"https://api.mercadolibre.com/collections/{pid}", headers=headers, timeout=15)
            print(f"\n  Collections {pid}: HTTP {r2.status_code}")
            if r2.ok:
                c = r2.json()
                print(f"    net_received_amount: {c.get('net_received_amount')}")
                print(f"    transaction_amount: {c.get('transaction_amount')}")
                print(f"    total_paid_amount: {c.get('total_paid_amount')}")
                print(f"    status: {c.get('status')}")
            else:
                print(f"    Error: {r2.text[:200]}")
else:
    print(f"  Error: {r.text[:500]}")
    # Maybe the order_id in DB is wrong? Try the original ML format
    alt_id = ORDER_ID.replace("2000015", "2000011")
    print(f"\n  Trying alt ID: {alt_id}")
    r2 = requests.get(f"https://api.mercadolibre.com/orders/{alt_id}", headers=headers, timeout=15)
    print(f"  HTTP {r2.status_code}")
    if r2.ok:
        print(f"  Found with alt ID!")
        order = r2.json()
        print(f"  total_amount: {order.get('total_amount')}")
        print(f"  buyer: {order.get('buyer', {}).get('nickname')}")

db.close()
