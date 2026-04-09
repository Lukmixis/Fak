from app.database import SessionLocal
from app.models import MLSale
import requests
import json
from app.models import MLConfig

db = SessionLocal()
sale = db.query(MLSale).filter(MLSale.buyer_nickname == "DRHANSO").order_by(MLSale.fecha_venta.desc()).first()

if sale:
    print(f"Orden encontrada: {sale.order_id}")
    print(f"Shipping Type guardado: {sale.shipping_type}")
    print(f"Fecha: {sale.fecha_venta}")
    
    # Consultar API para ver datos reales
    config = db.query(MLConfig).first()
    if config and config.access_token:
        headers = {"Authorization": f"Bearer {config.access_token}"}
        
        # 1. Ver Orden
        r_order = requests.get(f"https://api.mercadolibre.com/orders/{sale.order_id}", headers=headers)
        if r_order.ok:
            order_data = r_order.json()
            shipping_data = order_data.get("shipping", {})
            print("\n--- DATOS DE ORDEN (Shipping) ---")
            print(json.dumps(shipping_data, indent=2))
            
            shipping_id = shipping_data.get("id")
            if shipping_id:
                # 2. Ver Shipment
                r_ship = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers)
                if r_ship.ok:
                    ship_data = r_ship.json()
                    print("\n--- DATOS DE SHIPMENT ---")
                    print(f"Logistic Type: {ship_data.get('logistic_type')}")
                    print(f"Shipping Option: {json.dumps(ship_data.get('shipping_option'), indent=2)}")
                    print(f"Mode: {ship_data.get('mode')}")
                    print(f"Tags: {ship_data.get('tags')}")
                    print("Status details:", json.dumps(ship_data.get("status_history", {}), indent=2))
                else:
                    print(f"Error consultando shipment {shipping_id}")
        else:
            print(f"Error consultando orden {sale.order_id}")
else:
    print("No se encontró venta de DRHANSO")
