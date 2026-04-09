
import sys
import os
import requests
import json

# Add app to path
sys.path.append(os.getcwd())

from app.database import SessionLocal
from app.models import MLConfig

def debug_order():
    db = SessionLocal()
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    
    if not config or not config.access_token:
        print("No hay token configurado")
        return

    headers = {"Authorization": f"Bearer {config.access_token}"}
    order_id = "2000014781211692"
    
    print(f"Fetching Order {order_id}...")
    
    try:
        # Get Order
        r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers)
        if not r.ok:
            print(f"Error fetching order: {r.text}")
            return
            
        order_data = r.json()
        print("=== ORDER DATA ===")
        print(json.dumps(order_data, indent=2))
        
        # Get Shipment
        shipping_id = order_data.get("shipping", {}).get("id")
        if shipping_id:
            print(f"\nFetching Shipment {shipping_id}...")
            r_shp = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers)
            if r_shp.ok:
                shp_data = r_shp.json()
                print("=== SHIPMENT DATA ===")
                print(json.dumps(shp_data, indent=2))
                
                # Payment logic analysis
                print("\n=== ANALITICA DE PAGOS ===")
                total_paid = order_data.get("total_amount", 0) # usually products + shipping
                paid_amount = order_data.get("paid_amount", 0)
                
                print(f"Total Amount: {total_paid}")
                print(f"Paid Amount: {paid_amount}")
                
                payments = order_data.get("payments", [])
                for p in payments:
                    print(f"Payment ID: {p.get('id')}")
                    print(f"  - Total Paid: {p.get('total_paid_amount')}")
                    print(f"  - Transaction Amount: {p.get('transaction_amount')}")
                    print(f"  - Shipping Cost field: {p.get('shipping_cost')}")
                    print(f"  - Status: {p.get('status')}")

    except Exception as e:
        print(e)
    finally:
        db.close()

if __name__ == "__main__":
    debug_order()
