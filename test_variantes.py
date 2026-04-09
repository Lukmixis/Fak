"""
Test de detección de variantes en órdenes de ML
"""
import requests
from app.database import SessionLocal
from app.models import MLConfig, MLShippingConfig
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa

db = SessionLocal()
config = db.query(MLConfig).first()

if not config or not config.access_token:
    print("ERROR: No hay token ML")
    exit(1)

headers = {"Authorization": f"Bearer {config.access_token}"}
shipping_config = db.query(MLShippingConfig).first()

# Buscar órdenes recientes
url = f"https://api.mercadolibre.com/orders/search?seller={config.user_id}&limit=50"
r = requests.get(url, headers=headers)

if not r.ok:
    print(f"ERROR: {r.status_code}")
    exit(1)

orders = r.json().get("results", [])

print(f"Analizando {len(orders)} ordenes...\n")
print("=" * 70)

# Buscar órdenes con variantes
variantes_encontradas = 0

for order in orders:
    order_id = order.get("id")
    
    for order_item in order.get("order_items", []):
        item = order_item.get("item", {})
        variation_id = item.get("variation_id")
        variation_attrs = item.get("variation_attributes", [])
        
        if variation_id or variation_attrs:
            print(f"\nORDEN CON VARIANTE: {order_id}")
            print(f"Item: {item.get('id')} - {item.get('title')}")
            print(f"Variation ID: {variation_id}")
            
            if variation_attrs:
                print(f"Atributos:")
                for attr in variation_attrs:
                    print(f"  - {attr.get('name')}: {attr.get('value_name')} (ID: {attr.get('id')})")
            
            # Obtener shipment
            shipping_id = order.get("shipping", {}).get("id")
            shipment_data = {}
            if shipping_id:
                r_ship = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers)
                if r_ship.ok:
                    shipment_data = r_ship.json()
            
            # Probar la función de liquidación
            print("\nPROBANDO DETECCION DE VARIANTE:")
            liquidacion = calcular_liquidacion_orden_completa(
                order=order,
                shipment_data=shipment_data,
                shipping_config=shipping_config,
                db_session=db
            )
            
            if liquidacion:
                print(f"  Liquidacion calculada OK")
                print(f"  Ganancia: ${liquidacion['ganancia_neta']:.2f}")
            else:
                print(f"  No se pudo calcular (items excluidos)")
            
            print("=" * 70)
            variantes_encontradas += 1
            
            # Solo mostrar las primeras 5
            if variantes_encontradas >= 5:
                break
    
    if variantes_encontradas >= 5:
        break

if variantes_encontradas == 0:
    print("\nNo se encontraron órdenes con variantes en las últimas 50.")
    print("Probando con una orden específica conocida...")
else:
    print(f"\nTotal variantes encontradas y probadas: {variantes_encontradas}")

db.close()
