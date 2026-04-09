"""
debug_shipment.py
Muestra todos los campos de un shipment para entender la estructura.
"""
import sys, requests, json
sys.path.insert(0, '.')
from app.database import SessionLocal
from app.models import MLConfig

db = SessionLocal()
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
db.close()

headers = {"Authorization": f"Bearer {config.access_token}"}

# Orden con total conocido: $41.833,77
# net_received=30358.54 + comprador_envio=11475.23 = 41833.77
order_id = "2000015863924304"

r_order = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers, timeout=15)
order = r_order.json()
payments = order.get("payments", [])
print(f"=== ORDER {order_id} ===")
print(f"total_amount: {order.get('total_amount')}")
print(f"paid_amount:  {order.get('paid_amount')}")
print()
for p in payments:
    print(f"Payment {p.get('id')}: status={p.get('status')} transaction={p.get('transaction_amount')} total_paid={p.get('total_paid_amount')} shipping={p.get('shipping_cost')}")

shipping_id = str(order.get("shipping", {}).get("id", ""))
print(f"\nShipping ID: {shipping_id}")

r_shp = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers, timeout=15)
shp = r_shp.json()

# Campos clave del shipment
for key in ["base_cost", "cost", "sender_cost", "buyer_cost", "total_cost", "shipping_cost", "declared_value"]:
    print(f"  shipment.{key}: {shp.get(key)}")

# Costos detallados
costs = shp.get("shipping_option", {})
print(f"\n  shipping_option: {json.dumps(costs, indent=2)}")

# Verificar /collections
for p in payments:
    if p.get("status") == "approved":
        pid = p.get("id")
        r_coll = requests.get(f"https://api.mercadolibre.com/collections/{pid}", headers=headers, timeout=15)
        coll = r_coll.json()
        print(f"\n  /collections/{pid}:")
        print(f"    net_received_amount: {coll.get('net_received_amount')}")
        print(f"    total_paid_amount:   {coll.get('total_paid_amount')}")
        print(f"    transaction_amount:  {coll.get('transaction_amount')}")
        print(f"    shipping_cost:       {coll.get('shipping_cost')}")
        
print("\n--- Buscando campo base_cost en shipment ---")
# Orden con base_cost incorrecto:
order_id2 = "2000015873968178"
r2 = requests.get(f"https://api.mercadolibre.com/orders/{order_id2}", headers=headers, timeout=15)
order2 = r2.json()
shp_id2 = str(order2.get("shipping", {}).get("id", ""))
r_shp2 = requests.get(f"https://api.mercadolibre.com/shipments/{shp_id2}", headers=headers, timeout=15)
shp2 = r_shp2.json()
print(f"\nShipment {shp_id2} (orden problematica):")
for key in ["base_cost", "cost", "sender_cost", "buyer_cost", "total_cost"]:
    print(f"  {key}: {shp2.get(key)}")
for p2 in order2.get("payments", []):
    if p2.get("status") == "approved":
        pid2 = p2.get("id")
        r_coll2 = requests.get(f"https://api.mercadolibre.com/collections/{pid2}", headers=headers, timeout=15)
        coll2 = r_coll2.json()
        print(f"  /collections/{pid2}: net={coll2.get('net_received_amount')} total_paid={coll2.get('total_paid_amount')} transaction={coll2.get('transaction_amount')}")
        diff = (coll2.get('total_paid_amount') or 0) - (coll2.get('transaction_amount') or 0)
        print(f"  total_paid - transaction = {diff:.2f}  <- deberia ser el pago de envio del comprador")
