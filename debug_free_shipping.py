from app.database import SessionLocal
from app.models import MLConfig
import requests

def check_free_shipping(order_id):
    db = SessionLocal()
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    token = config.access_token
    db.close()
    
    # Consultar Orden
    url = f"https://api.mercadolibre.com/orders/{order_id}"
    res = requests.get(url, headers={"Authorization": f"Bearer {token}"})
    order = res.json()
    
    shipping = order.get("shipping", {})
    ship_id = shipping.get("id")
    
    print(f"Orden: {order_id}")
    print(f"Shipping ID: {ship_id}")
    
    # Consultar Shipment detallado
    if ship_id:
        res_s = requests.get(f"https://api.mercadolibre.com/shipments/{ship_id}", headers={"Authorization": f"Bearer {token}"})
        shipment = res_s.json()
        
        print(f"Modo: {shipment.get('mode')}")
        print(f"Logistic: {shipment.get('logistic_type')}")
        
        # EL DATO CLAVE
        tags = shipment.get("tags", [])
        print(f"Tags: {tags}")
        
        shipping_option = shipment.get("shipping_option") or {}
        print(f"Shipping Option Cost: {shipping_option.get('cost')}")
        print(f"Shipping Option List Cost: {shipping_option.get('list_cost')}")
        
        # Buscar free_shipping en shipping_option o en nivel raiz
        # NOTA: En la API de shipments, a veces 'shipping_option' tiene la posta
        print(f"Free Shipping (Shipping Option): {shipping_option.get('free_shipping')}")
        
if __name__ == "__main__":
    check_free_shipping("2000014781211692")
