"""
fix_ventas_cero.py
Busca todas las ventas con total_a_acreditar=0, las borra y reimporta desde ML.
Uso: py fix_ventas_cero.py
"""
import sys, requests, time
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import MLSale, MLConfig, MLShippingConfig
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
from datetime import datetime
from sqlalchemy import or_

db = SessionLocal()

# --- 1. Listar ventas con total=0 ---
ventas_cero = db.query(MLSale).filter(
    or_(MLSale.total_a_acreditar == None, MLSale.total_a_acreditar == 0)
).order_by(MLSale.fecha_venta).all()

print(f"Ventas con total_a_acreditar=0: {len(ventas_cero)}")
for v in ventas_cero:
    print(f"  {v.order_id} | {v.fecha_venta.strftime('%Y-%m-%d')} | ganancia={v.ganancia_neta}")

if not ventas_cero:
    print("Nada que corregir.")
    db.close()
    sys.exit(0)

print()
confirm = input(f"Presiona ENTER para reimportar las {len(ventas_cero)} ventas (o Ctrl+C para cancelar): ")

# --- 2. Config ML ---
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
if not config or not config.access_token:
    print("ERROR: No hay token ML.")
    db.close()
    sys.exit(1)

shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

order_ids = [v.order_id for v in ventas_cero]

# --- 3. Borrar ---
for v in ventas_cero:
    db.delete(v)
db.commit()
print(f"Borradas {len(order_ids)} ventas. Reimportando...\n")

# --- 4. Re-fetchear y recalcular ---
ok = 0
fallo = 0

for order_id in order_ids:
    print(f"[{order_id}] Procesando...", end=" ", flush=True)
    try:
        r = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers, timeout=15)
        if not r.ok:
            print(f"ERROR HTTP {r.status_code}")
            fallo += 1
            continue

        order = r.json()

        if order.get("status") == "cancelled":
            print(f"SKIP (cancelada)")
            continue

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
            print(f"SKIP (sin items/vinculo)")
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
        db.commit()
        ok += 1
        print(f"OK total={liq['total_a_acreditar']:.2f} ganancia={liq['ganancia_neta']:.2f}")
        time.sleep(0.4)

    except Exception as e:
        import traceback
        print(f"EXCEPTION: {e}")
        traceback.print_exc()
        fallo += 1

db.close()
print(f"\n=== RESULTADO ===")
print(f"OK:     {ok}")
print(f"Fallo:  {fallo}")
