"""
Script para investigar cómo ML maneja variantes en las órdenes
"""
import requests
from app.database import SessionLocal
from app.models import MLConfig
import json

db = SessionLocal()
config = db.query(MLConfig).first()

if not config or not config.access_token:
    print("ERROR: No hay token ML")
    exit(1)

headers = {"Authorization": f"Bearer {config.access_token}"}

# Buscar una orden reciente
url = f"https://api.mercadolibre.com/orders/search?seller={config.user_id}&limit=50"
r = requests.get(url, headers=headers)

if not r.ok:
    print(f"ERROR: {r.status_code}")
    exit(1)

orders = r.json().get("results", [])

print(f"Analizando {len(orders)} ordenes...\n")

# Buscar órdenes con variantes
for order in orders:
    order_id = order.get("id")
    
    for order_item in order.get("order_items", []):
        item = order_item.get("item", {})
        variation_id = order_item.get("item", {}).get("variation_id")
        variation_attrs = order_item.get("item", {}).get("variation_attributes", [])
        
        if variation_id or variation_attrs:
            print(f"=" * 70)
            print(f"Orden: {order_id}")
            print(f"Item ID: {item.get('id')}")
            print(f"Title: {item.get('title')}")
            print(f"\nVARIANTE DETECTADA:")
            print(f"  - Variation ID: {variation_id}")
            print(f"  - Variation Attributes:")
            for attr in variation_attrs:
                print(f"      {attr.get('name')}: {attr.get('value_name')} (ID: {attr.get('id')})")
            print(f"\nORDER_ITEM completo:")
            print(json.dumps(order_item, indent=2))
            print(f"=" * 70)
            print("\n")
            
            # Solo mostrar las primeras 3
            if orders.index(order) >= 2:
                break
    
    if orders.index(order) >= 2:
        break

db.close()
