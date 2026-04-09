"""
Investigación de endpoints de billing/liquidación de ML
para encontrar el costo exacto de envío que afecta al vendedor.
"""
import sys
import os
import requests
import json

sys.path.append(os.getcwd())

from app.database import SessionLocal
from app.models import MLConfig

def investigate_billing():
    db = SessionLocal()
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    
    if not config or not config.access_token:
        print("No hay token configurado")
        return

    headers = {"Authorization": f"Bearer {config.access_token}"}
    order_id = "2000014781211692"
    shipment_id = "46300369601"
    
    print("="*60)
    print("INVESTIGACIÓN DE ENDPOINTS DE LIQUIDACIÓN ML")
    print("="*60)
    
    # 1. Intentar /orders/{order_id}/billing_info
    print("\n1. /orders/{order_id}/billing_info")
    r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}/billing_info", headers=headers)
    print(f"   Status: {r.status_code}")
    if r.ok:
        print(json.dumps(r.json(), indent=2))
    else:
        print(f"   Error: {r.text[:200]}")
    
    # 2. Intentar /shipments/{shipment_id}/costs
    print("\n2. /shipments/{shipment_id}/costs")
    r = requests.get(f"https://api.mercadolibre.com/shipments/{shipment_id}/costs", headers=headers)
    print(f"   Status: {r.status_code}")
    if r.ok:
        print(json.dumps(r.json(), indent=2))
    else:
        print(f"   Error: {r.text[:200]}")

    # 3. Intentar /marketplace/shipments/{shipment_id}/compensation_costs
    print("\n3. /marketplace/shipments/{shipment_id}/compensation_costs")
    r = requests.get(f"https://api.mercadolibre.com/marketplace/shipments/{shipment_id}/compensation_costs", headers=headers)
    print(f"   Status: {r.status_code}")
    if r.ok:
        print(json.dumps(r.json(), indent=2))
    else:
        print(f"   Error: {r.text[:200]}")

    # 4. Intentar /shipments/{shipment_id} con más campos
    print("\n4. /shipments/{shipment_id} - Campos de costo")
    r = requests.get(f"https://api.mercadolibre.com/shipments/{shipment_id}", headers=headers)
    if r.ok:
        shp = r.json()
        print(f"   base_cost: {shp.get('base_cost')}")
        print(f"   cost_components: {shp.get('cost_components')}")
        print(f"   shipping_option.cost: {shp.get('shipping_option', {}).get('cost')}")
        print(f"   shipping_option.list_cost: {shp.get('shipping_option', {}).get('list_cost')}")
        
    # 5. Buscar en el payment info
    print("\n5. /payments/{payment_id} - Detalle de pago")
    r_order = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers)
    if r_order.ok:
        order = r_order.json()
        for p in order.get("payments", []):
            payment_id = p.get("id")
            print(f"\n   Payment {payment_id}:")
            r_pay = requests.get(f"https://api.mercadolibre.com/collections/{payment_id}", headers=headers)
            if r_pay.ok:
                pay_data = r_pay.json()
                print(f"   shipping_cost: {pay_data.get('shipping_cost')}")
                print(f"   Total: {pay_data.get('total_paid_amount')}")
                print(f"   Marketplace Fee: {pay_data.get('marketplace_fee')}")
                print(f"   Collector: {pay_data.get('collector', {}).get('id')}")
            else:
                print(f"   Error: {r_pay.status_code}")
    
    # 6. Buscar releases/billing
    print("\n6. /orders/{order_id}/payments - Endpoint de pagos")
    r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}/payments", headers=headers)
    print(f"   Status: {r.status_code}")
    if r.ok:
        print(json.dumps(r.json(), indent=2)[:1000])
    
    # 7. Billing summary (requiere period key)
    print("\n7. /billing/integration/periods")
    r = requests.get(f"https://api.mercadolibre.com/billing/integration/periods?caller.id={config.user_id}", headers=headers)
    print(f"   Status: {r.status_code}")
    if r.ok:
        print(json.dumps(r.json(), indent=2)[:500])
    else:
        print(f"   Error: {r.text[:200]}")

    db.close()

if __name__ == "__main__":
    investigate_billing()
