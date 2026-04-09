"""
Script de importación manual con manejo de errores detallado
"""
from app.database import SessionLocal
from app.models import MLConfig, MLShippingConfig, MLSale
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
import requests
from datetime import datetime

db = SessionLocal()

# Config
config = db.query(MLConfig).first()
if not config or not config.access_token:
    print("ERROR: No hay token ML")
    exit(1)

headers = {"Authorization": f"Bearer {config.access_token}"}
shipping_config = db.query(MLShippingConfig).first()

# Obtener órdenes (solo las primeras 10 para test)
desde = "2026-01-01"
hasta = datetime.now().strftime("%Y-%m-%d")

url = f"https://api.mercadolibre.com/orders/search?seller={config.user_id}&order.date_created.from={desde}T00:00:00.000-03:00&order.date_created.to={hasta}T23:59:59.999-03:00&limit=10"

print(f"Consultando API ML...")
r = requests.get(url, headers=headers)
if not r.ok:
    print(f"ERROR API: {r.status_code} - {r.text}")
    exit(1)

data = r.json()
orders = data.get("results", [])
print(f"Órdenes encontradas: {len(orders)}")

# Procesar cada orden
importadas = 0
errores = 0

for order in orders:
    order_id = str(order.get("id"))
    print(f"\nProcesando orden {order_id}...")
    
    try:
        # Verificar si ya existe
        existing = db.query(MLSale).filter(MLSale.order_id == order_id).first()
        if existing:
            print(f"  SKIP: Ya existe")
            continue
        
        # Obtener shipment
        shipping_id = order.get("shipping", {}).get("id")
        shipment_data = {}
        if shipping_id:
            r_ship = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers)
            if r_ship.ok:
                shipment_data = r_ship.json()
        
        # Calcular liquidación
        liquidacion = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment_data,
            shipping_config=shipping_config,
            db_session=db
        )
        
        if not liquidacion:
            print(f"  SKIP: Sin items válidos")
            continue
        
        # Fecha
        fecha_str = order.get("date_created", "")
        try:
            fecha_venta = datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
        except:
            fecha_venta = datetime.now()
        
        # Crear venta
        ml_sale = MLSale(
            order_id=order_id,
            fecha_venta=fecha_venta,
            buyer_nickname=order.get("buyer", {}).get("nickname"),
            shipping_type=liquidacion["shipping_type"],
            items_detalle=liquidacion["items_detalle"],
            
            precio_total_neto=liquidacion["precio_total_neto"],
            ingreso_envio_comprador_neto=liquidacion["ingreso_envio_comprador_neto"],
            bonificacion_envio_neta=liquidacion["bonificacion_envio_neta"],
            
            comision_total_neta=liquidacion["comision_total_neta"],
            costo_fijo_neto=liquidacion["costo_fijo_neto"],
            financiacion_neta=liquidacion["financiacion_neta"],
            costo_envio_neto=liquidacion["costo_envio_neto"],
            costo_productos_total=liquidacion["costo_productos_total"],
            
            ganancia_neta=liquidacion["ganancia_neta"],
            margen_neto=liquidacion["margen_neto"]
        )
        db.add(ml_sale)
        db.commit()
        
        print(f"  OK: Importada (Ganancia: ${liquidacion['ganancia_neta']:.2f})")
        importadas += 1
        
    except Exception as e:
        print(f"  ERROR: {e}")
        import traceback
        traceback.print_exc()
        errores += 1
        db.rollback()

print(f"\n{'='*60}")
print(f"RESUMEN:")
print(f"  Importadas: {importadas}")
print(f"  Errores: {errores}")
print(f"{'='*60}")

db.close()
