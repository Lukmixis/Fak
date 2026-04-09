import requests
from app.database import SessionLocal
from app.models import MLConfig
import json

def debug_order(order_id):
    db = SessionLocal()
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    access_token = config.access_token if config else None
    db.close()

    if not access_token:
        print("Error: No hay token")
        return

    headers = {"Authorization": f"Bearer {access_token}"}
    
    # 1. Consultar Orden
    url = f"https://api.mercadolibre.com/orders/{order_id}"
    print(f"Consultando orden {order_id}...")
    res = requests.get(url, headers=headers)
    if res.status_code != 200:
        print(f"Error {res.status_code}: {res.text}")
        return
    
    order = res.json()
    
    print("\n--- DATOS DE PAGO ---")
    for p in order.get("payments", []):
         print(f"ID: {p.get('id')}")
         print(f"  Total Paid: {p.get('total_paid_amount')}")
         print(f"  Shipping Cost (en pago): {p.get('shipping_cost')}")
         print(f"  Status: {p.get('status')}")
         
    print("\n--- DATOS DE ENVÍO (Orden) ---")
    shipping = order.get("shipping", {})
    print(json.dumps(shipping, indent=2))
    
    shipping_id = shipping.get("id")
    if shipping_id:
        print(f"\n--- CONSULTANDO ENVÍO {shipping_id} ---")
        url_ship = f"https://api.mercadolibre.com/shipments/{shipping_id}"
        res_ship = requests.get(url_ship, headers=headers)
        shipment = res_ship.json()
        
        print("Shipping Option:")
        print(json.dumps(shipment.get("shipping_option"), indent=2))
        
        print("\nLogistic Type:", shipment.get("logistic_type"))
        print("Mode:", shipment.get("mode"))
        print("Base Cost:", shipment.get("base_cost"))

if __name__ == "__main__":
    debug_order("2000014781211692")
