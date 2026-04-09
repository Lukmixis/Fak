# recalcular_ventas_corruptas.py
# Elimina ventas con total_a_acreditar=0 y las reimporta consultando ML API de nuevo.
# Uso: py recalcular_ventas_corruptas.py

import sys, json, time, requests
sys.path.insert(0, '.')

from app.database import SessionLocal
from app.models import MLSale, MLConfig, MLShippingConfig
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
from datetime import datetime

db = SessionLocal()

# ---- 1. Encontrar ventas con total_a_acreditar=0 (o muy bajo) ----
ventas_corruptas = db.query(MLSale).filter(
    (MLSale.total_a_acreditar == None) | (MLSale.total_a_acreditar == 0)
).order_by(MLSale.fecha_venta.desc()).all()

print(f"Ventas con total_a_acreditar=0: {len(ventas_corruptas)}")
for v in ventas_corruptas:
    print(f"  - {v.order_id} | {v.fecha_venta} | ganancia: {v.ganancia_neta}")

if not ventas_corruptas:
    print("No hay ventas para corregir.")
    db.close()
    sys.exit(0)

# ---- 2. Obtener config ML ----
config = db.query(MLConfig).filter(MLConfig.id == 1).first()
if not config or not config.access_token:
    print("ERROR: No hay token de ML. Conectar primero desde el panel.")
    db.close()
    sys.exit(1)

shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

# ---- 3. Por cada venta corrupta: re-fetchear y recalcular ----
fixed = 0
failed = 0

for sale in ventas_corruptas:
    order_id = sale.order_id
    print(f"\n[{order_id}] Refetcheando desde ML...")

    try:
        # Obtener orden
        r_order = requests.get(
            f"https://api.mercadolibre.com/orders/{order_id}",
            headers=headers, timeout=15
        )
        if not r_order.ok:
            print(f"  ERROR: {r_order.status_code} al obtener orden")
            failed += 1
            continue

        order = r_order.json()

        # Obtener shipment
        shipping_id = str(order.get("shipping", {}).get("id", "") or "")
        shipment_data = {}
        if shipping_id and shipping_id != "None":
            r_shp = requests.get(
                f"https://api.mercadolibre.com/shipments/{shipping_id}",
                headers=headers, timeout=10
            )
            if r_shp.ok:
                shipment_data = r_shp.json()

        # Recalcular liquidación con el nuevo módulo
        liq = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment_data,
            shipping_config=shipping_config,
            db_session=db,
        )

        if not liq:
            print(f"  SKIP: calcular_liquidacion retornó None (cancelada o sin items)")
            continue

        if liq.get("total_a_acreditar", 0) == 0:
            print(f"  AVISO: sigue siendo 0. Puede que /collections siga fallando o la orden tiene total=0.")
            failed += 1
            continue

        # Actualizar la venta en la DB
        sale.total_a_acreditar          = liq["total_a_acreditar"]
        sale.precio_total_neto          = liq["precio_total_neto"]
        sale.ingreso_envio_comprador_neto = liq["ingreso_envio_comprador_neto"]
        sale.bonificacion_envio_neta    = liq["bonificacion_envio_neta"]
        sale.comision_total_neta        = liq["comision_total_neta"]
        sale.costo_fijo_neto            = liq["costo_fijo_neto"]
        sale.financiacion_neta          = liq["financiacion_neta"]
        sale.costo_envio_neto           = liq["costo_envio_neto"]
        sale.costo_productos_total      = liq["costo_productos_total"]
        sale.ganancia_neta              = liq["ganancia_neta"]
        sale.margen_neto                = liq["margen_neto"]
        sale.shipping_type              = liq["shipping_type"]

        print(f"  OK: total_a_acreditar={liq['total_a_acreditar']:.2f} | ganancia={liq['ganancia_neta']:.2f}")
        fixed += 1

        # Esperar un poco para no saturar la API
        time.sleep(0.5)

    except Exception as e:
        import traceback
        print(f"  EXCEPTION: {e}")
        traceback.print_exc()
        failed += 1

# ---- 4. Commit ----
if fixed > 0:
    db.commit()
    print(f"\n✅ Corregidas: {fixed} ventas.")
else:
    print("\nNo se realizaron cambios.")

if failed > 0:
    print(f"⚠️  Fallidas (sin cambios): {failed}")

db.close()
