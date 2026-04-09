import requests
from app.database import SessionLocal
from app.models import MLConfig

def find_fees(order_id):
    db = SessionLocal()
    config = db.query(MLConfig).first()
    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    print(f"Buscando cargos para orden: {order_id}")
    r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers)
    
    if r.ok:
        order = r.json()
        print("\n--- DETAIL DE PAGOS ---")
        for p in order.get("payments", []):
            print(f"Pago ID: {p.get('id')}")
            print(f"Total Pagado: {p.get('total_paid_amount')}")
            print(f"Monto Fee (Comisión): {p.get('marketplace_fee')}") # A veces viene acá
            
            # Buscar detalle de fees si existe
            if 'fee_details' in p:
                print("Fee Details:")
                print(p['fee_details'])
                
            # Mercado Pago fees
            print(f"MP Fee: {p.get('mercadopago_fee')}")
            
    else:
        print(f"Error: {r.text}")

if __name__ == "__main__":
    # Usamos la orden del Alambre (Salazar) que vimos antes
    find_fees("2000014767875274") 
