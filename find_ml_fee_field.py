import requests
import json
from app.database import SessionLocal
from app.models import MLConfig

def inspect_full_order(order_id):
    db = SessionLocal()
    config = db.query(MLConfig).first()
    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    print(f"Inspeccion completa de orden: {order_id}\n")
    r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers)
    
    if r.ok:
        order = r.json()
        
        # Buscar TODOS los campos relacionados con fees/charges
        print("=== CAMPOS RELEVANTES ===\n")
        print(f"Total Amount: {order.get('total_amount')}")
        print(f"Paid Amount: {order.get('paid_amount')}")
        
        # Items
        print("\n--- ORDER ITEMS ---")
        for item in order.get("order_items", []):
            print(f"  Item ID: {item.get('item', {}).get('id')}")
            print(f"  Unit Price: {item.get('unit_price')}")
            print(f"  Quantity: {item.get('quantity')}")
            print(f"  Sale Fee: {item.get('sale_fee')}")  # AQUI PUEDE ESTAR
            print(f"  Full Unit Price: {item.get('full_unit_price')}")
            
        # Payments - buscar fees
        print("\n--- PAYMENTS ---")
        for p in order.get("payments", []):
            print(f"  Transaction Amount: {p.get('transaction_amount')}")
            print(f"  Shipping Cost: {p.get('shipping_cost')}")
            print(f"  Marketplace Fee: {p.get('marketplace_fee')}")
            print(f"  MP Fee: {p.get('mercadopago_fee')}")
            
        # Taxes (puede tener fee info)
        if 'taxes' in order:
            print(f"\n--- TAXES ---")
            print(json.dumps(order['taxes'], indent=2))
            
        # Fees at order level
        if 'fees' in order:
            print(f"\n--- ORDER FEES ---")
            print(json.dumps(order['fees'], indent=2))
            
    else:
        print(f"Error: {r.text}")

if __name__ == "__main__":
    # Orden del Torniquete de Salazar
    inspect_full_order("2000014767875274")
