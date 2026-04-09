import requests
from app.database import SessionLocal
from app.models import MLConfig

# Test simple de importacion
db = SessionLocal()
config = db.query(MLConfig).first()

if not config or not config.access_token:
    print("ERROR: No hay token ML")
    exit(1)

headers = {"Authorization": f"Bearer {config.access_token}"}

# Obtener una orden de prueba
url = f"https://api.mercadolibre.com/orders/search?seller={config.user_id}&limit=1"
r = requests.get(url, headers=headers)

if not r.ok:
    print(f"ERROR API: {r.status_code} - {r.text}")
    exit(1)

data = r.json()
print(f"API OK - Ordenes encontradas: {data.get('paging', {}).get('total', 0)}")

# Probar la funcion de liquidacion con una orden real
if data.get("results"):
    order = data["results"][0]
    order_id = order.get("id")
    print(f"\nProbando con orden: {order_id}")
    
    # Obtener shipment
    shipping_id = order.get("shipping", {}).get("id")
    shipment_data = {}
    if shipping_id:
        r_ship = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers)
        if r_ship.ok:
            shipment_data = r_ship.json()
            print(f"Shipment obtenido: {shipping_id}")
    
    # Obtener config
    from app.models import MLShippingConfig
    shipping_config = db.query(MLShippingConfig).first()
    
    # Llamar a la funcion
    from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
    
    try:
        liquidacion = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment_data,
            shipping_config=shipping_config,
            db_session=db
        )
        
        if liquidacion:
            print("\nLiquidacion calculada OK:")
            print(f"  Precio total neto: ${liquidacion['precio_total_neto']}")
            print(f"  Ganancia neta: ${liquidacion['ganancia_neta']}")
            print(f"  Items procesados: {len(liquidacion['items_procesados'])}")
        else:
            print("\nERROR: La funcion retorno None")
            
    except Exception as e:
        print(f"\nERROR en calcular_liquidacion_orden_completa:")
        print(str(e))
        import traceback
        traceback.print_exc()

db.close()
