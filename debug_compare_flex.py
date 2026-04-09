"""Comparar las dos órdenes Flex para entender cuándo shipping está en net_received"""
from app.database import SessionLocal
from app.models import MLConfig
import requests

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

orders = [
    ("2000015071164806", "145488961346", "Terzoli - Flex lejano"),
    ("2000015097206948", "145725953900", "ANACTORRENT - Flex lejano"),
    ("2000011341014995", "143798479917", "Claudia Patricia - ME2 (4 rollos)"),
]

for order_id, payment_id, label in orders:
    print(f"=== {label} ===")
    print(f"  Order: {order_id} | Payment: {payment_id}")
    
    # Collections
    r1 = requests.get(f"https://api.mercadolibre.com/collections/{payment_id}", headers=headers)
    if r1.ok:
        d = r1.json()
        print(f"  net_received_amount: ${d.get('net_received_amount', 0):,.2f}")
        print(f"  transaction_amount:  ${d.get('transaction_amount', 0):,.2f}")
        print(f"  total_paid_amount:   ${d.get('total_paid_amount', 0):,.2f}")
        print(f"  shipping_cost:       ${d.get('shipping_cost', 0):,.2f}")
        print(f"  coupon_amount:       ${d.get('coupon_amount', 0):,.2f}")
        shipping_in_payment = d.get('shipping_cost', 0) or 0
    else:
        print(f"  ERROR: {r1.status_code}")
        shipping_in_payment = 0
    
    # Shipment
    r2 = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers)
    order = r2.json()
    shp_id = order.get("shipping", {}).get("id")
    
    r3 = requests.get(f"https://api.mercadolibre.com/shipments/{shp_id}", headers=headers)
    shp = r3.json()
    base_cost = shp.get("base_cost", 0) or 0
    print(f"  shipment.base_cost:  ${base_cost:,.2f}")
    print(f"  logistic_type:       {shp.get('logistic_type')}")
    
    nra = r1.json().get("net_received_amount", 0) if r1.ok else 0
    
    # Conclusión
    if shipping_in_payment > 0:
        print(f"  >> Envio INCLUIDO en payment (shipping_cost={shipping_in_payment})")
        print(f"  >> net_received YA incluye envio -> total = ${nra:,.2f}")
    else:
        print(f"  >> Envio NO incluido en payment")
        print(f"  >> net_received + base_cost = ${nra + base_cost:,.2f}")
    print()

db.close()
