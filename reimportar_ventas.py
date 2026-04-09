"""
reimportar_ventas.py
Borra las ventas de un rango de fechas y las reimporta con la lógica corregida.
Uso: py reimportar_ventas.py 2026-04-01 2026-04-07
"""
import sys, requests, time
sys.path.insert(0, '.')

desde = sys.argv[1] if len(sys.argv) > 1 else "2026-04-01"
hasta = sys.argv[2] if len(sys.argv) > 2 else "2026-04-07"

from app.database import SessionLocal
from app.models import MLSale, MLConfig, MLShippingConfig, MovimientoStock
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
from datetime import datetime

db = SessionLocal()

# --- 1. Borrar ventas del rango ---
desde_dt = datetime.strptime(desde, "%Y-%m-%d")
hasta_dt = datetime.strptime(hasta, "%Y-%m-%d").replace(hour=23, minute=59, second=59)

ventas_del_rango = db.query(MLSale).filter(
    MLSale.fecha_venta >= desde_dt,
    MLSale.fecha_venta <= hasta_dt
).all()

order_ids_borrados = [v.order_id for v in ventas_del_rango]
print(f"Ventas a borrar: {len(ventas_del_rango)}")
for v in ventas_del_rango:
    print(f"  - {v.order_id} | total={v.total_a_acreditar} | ganancia={v.ganancia_neta}")

if not order_ids_borrados:
    print("Nada para reimportar.")
    db.close()
    sys.exit(0)

confirm = input(f"\n¿Borrar y reimportar {len(order_ids_borrados)} ventas? [s/N]: ").strip().lower()
if confirm != "s":
    print("Cancelado.")
    db.close()
    sys.exit(0)

# Borrar
for v in ventas_del_rango:
    db.delete(v)
db.commit()
print(f"Borradas {len(order_ids_borrados)} ventas.")

# --- 2. Reimportar desde ML ---
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
if not config or not config.access_token:
    print("ERROR: No hay token ML.")
    db.close()
    sys.exit(1)

shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

importadas = 0
fallidas = 0

for order_id in order_ids_borrados:
    print(f"\n[{order_id}] Reimportando...")
    try:
        r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers, timeout=15)
        if not r.ok:
            print(f"  ERROR {r.status_code}")
            fallidas += 1
            continue

        order = r.json()

        shipping_id = str(order.get("shipping", {}).get("id") or "")
        shipment_data = {}
        if shipping_id and shipping_id not in ("", "None", "0"):
            r_shp = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers, timeout=10)
            if r_shp.ok:
                shipment_data = r_shp.json()

        liq = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment_data,
            shipping_config=shipping_config,
            db_session=db,
        )

        if not liq:
            print(f"  SKIP: sin items válidos")
            continue

        fecha_str = order.get("date_created", "")
        try:
            fecha_venta = datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
        except:
            fecha_venta = datetime.now()

        from app.models import MLSale as _MLSale
        ml_sale = _MLSale(
            order_id=order_id,
            fecha_venta=fecha_venta,
            buyer_nickname=order.get("buyer", {}).get("nickname"),
            shipping_type=liq["shipping_type"],
            items_detalle=liq["items_detalle"],
            total_a_acreditar=liq["total_a_acreditar"],
            precio_total_neto=liq["precio_total_neto"],
            ingreso_envio_comprador_neto=liq["ingreso_envio_comprador_neto"],
            bonificacion_envio_neta=liq["bonificacion_envio_neta"],
            comision_total_neta=liq["comision_total_neta"],
            costo_fijo_neto=liq["costo_fijo_neto"],
            financiacion_neta=liq["financiacion_neta"],
            costo_envio_neto=liq["costo_envio_neto"],
            costo_productos_total=liq["costo_productos_total"],
            ganancia_neta=liq["ganancia_neta"],
            margen_neto=liq["margen_neto"],
        )
        db.add(ml_sale)
        importadas += 1
        print(f"  OK: total_a_acreditar={liq['total_a_acreditar']:.2f} | ganancia={liq['ganancia_neta']:.2f}")
        time.sleep(0.5)

    except Exception as e:
        import traceback
        print(f"  EXCEPTION: {e}")
        traceback.print_exc()
        fallidas += 1

db.commit()
db.close()
print(f"\n=== RESULTADO ===")
print(f"Reimportadas: {importadas}")
print(f"Fallidas:     {fallidas}")
