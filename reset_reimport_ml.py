"""
Reset ML sales and re-import with corrected Total a Acreditar formula.
This fixes the bug where buyer's shipping payment was not included.

Ejecutar: py reset_reimport_ml.py
"""
from app.database import SessionLocal
from app.models import MLSale, MLConfig, MLShippingConfig
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
from datetime import datetime
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

db = SessionLocal()

# 1. Check ML token
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
if not config or not config.access_token:
    print("[ERROR] No hay token de ML. Conecte primero.")
    db.close()
    exit(1)

headers = {"Authorization": f"Bearer {config.access_token}"}

# 2. Count existing sales
existing_count = db.query(MLSale).count()
print(f"[INFO] Ventas existentes en DB: {existing_count}")

# 3. Reset all sales
print("[INFO] Eliminando ventas existentes...")
db.query(MLSale).delete()
db.commit()
print("[OK] Ventas eliminadas")

# 4. Fetch all orders (Jan + Feb 2026)
print("[INFO] Descargando ordenes de ML...")
all_orders = []

for periodo in [("2026-01-01", "2026-01-31"), ("2026-02-01", "2026-02-28")]:
    desde, hasta = periodo
    offset = 0
    limit = 50
    total = 1

    while offset < total:
        url = f"https://api.mercadolibre.com/orders/search?seller={config.user_id}&order.date_created.from={desde}T00:00:00.000-03:00&order.date_created.to={hasta}T23:59:59.999-03:00&sort=date_desc&limit={limit}&offset={offset}"
        r = requests.get(url, headers=headers)
        
        if not r.ok:
            print(f"[ERROR] API: {r.status_code} - {r.text[:200]}")
            break
        
        data = r.json()
        paging = data.get("paging", {})
        total = paging.get("total", 0)
        results = data.get("results", [])
        
        if not results:
            break
        
        all_orders.extend(results)
        offset += limit
        print(f"  Periodo {desde}: {len(all_orders)} ordenes descargadas...", end="\r")
    
    print(f"  Periodo {desde} a {hasta}: {len([o for o in all_orders])} ordenes total")

print(f"[OK] Total ordenes encontradas: {len(all_orders)}")

# 5. Fetch shipments in parallel
print("[INFO] Descargando datos de envio...")
shipping_ids = []
for order in all_orders:
    shp_id = order.get("shipping", {}).get("id")
    if shp_id:
        shipping_ids.append(str(shp_id))

shipments_data = {}

def fetch_shipment(sid):
    try:
        url = f"https://api.mercadolibre.com/shipments/{sid}"
        r_shp = requests.get(url, headers=headers)
        if r_shp.ok:
            return sid, r_shp.json()
    except:
        pass
    return sid, None

with ThreadPoolExecutor(max_workers=10) as executor:
    futures = [executor.submit(fetch_shipment, sid) for sid in shipping_ids]
    for future in as_completed(futures):
        sid, data = future.result()
        if data:
            shipments_data[sid] = data

print(f"[OK] {len(shipments_data)} envios descargados")

# 6. Process and create sales
print("[INFO] Procesando ordenes con formula corregida...")
shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()

imported = 0
skipped = 0
errors = 0

for order in all_orders:
    order_id = str(order.get("id"))
    
    # Check duplicate
    existing = db.query(MLSale).filter(MLSale.order_id == order_id).first()
    if existing:
        skipped += 1
        continue
    
    shipping_id = str(order.get("shipping", {}).get("id"))
    shipment = shipments_data.get(shipping_id, {})
    
    try:
        liquidacion = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment,
            shipping_config=shipping_config,
            db_session=db
        )
        
        if not liquidacion:
            continue
        
        fecha_str = order.get("date_created", "")
        try:
            fecha_venta = datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
        except:
            fecha_venta = datetime.now()
        
        ml_sale = MLSale(
            order_id=order_id,
            fecha_venta=fecha_venta,
            buyer_nickname=order.get("buyer", {}).get("nickname"),
            shipping_type=liquidacion["shipping_type"],
            items_detalle=liquidacion["items_detalle"],
            
            total_a_acreditar=liquidacion["total_a_acreditar"],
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
        imported += 1
        
    except Exception as e:
        errors += 1
        print(f"  [ERROR] Orden {order_id}: {e}")

db.commit()

print(f"\n{'='*50}")
print(f"[RESULTADO]")
print(f"  Importadas: {imported}")
print(f"  Saltadas (sin vincular): {len(all_orders) - imported - skipped - errors}")
print(f"  Duplicadas: {skipped}")
print(f"  Errores: {errors}")
print(f"{'='*50}")

# Show example
example = db.query(MLSale).filter(MLSale.order_id == "2000015071164806").first()
if example:
    print(f"\nVenta ejemplo (Order #2000015071164806):")
    print(f"  Total a Acreditar: ${example.total_a_acreditar:,.2f}")
    print(f"  Ingreso Neto:      ${example.total_a_acreditar / 1.21:,.2f}")
    print(f"  Costo Envio:       ${example.costo_envio_neto:,.2f}")
    print(f"  Costo Productos:   ${example.costo_productos_total:,.2f}")
    print(f"  Ganancia Neta:     ${example.ganancia_neta:,.2f}")
    print(f"  Tipo Envio:        {example.shipping_type}")

db.close()
print("\nCompletado!")
