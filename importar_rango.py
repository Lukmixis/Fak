"""
importar_rango.py
Importa (o reimporta) todas las ventas de ML en un rango de fechas.
Si ya existen en la DB las elimina y vuelve a importar con la lógica actual.

Uso: py importar_rango.py 2026-04-07 2026-04-07
"""
import sys, requests, time
sys.path.insert(0, '.')

desde = sys.argv[1] if len(sys.argv) > 1 else "2026-04-07"
hasta = sys.argv[2] if len(sys.argv) > 2 else "2026-04-07"

from app.database import SessionLocal
from app.models import MLSale, MLConfig, MLShippingConfig
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
from datetime import datetime

db = SessionLocal()

config = db.query(MLConfig).filter(MLConfig.id == 1).first()
if not config or not config.access_token:
    print("ERROR: No hay token ML.")
    db.close()
    sys.exit(1)

shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
headers = {"Authorization": f"Bearer {config.access_token}"}

print(f"Buscando ordenes en ML del {desde} al {hasta}...")

# --- 1. Buscar ordenes en ML usando timezone ART ---
all_orders = []
limit = 50
offset = 0
total_ml = 1

while offset < total_ml:
    url = (
        f"https://api.mercadolibre.com/orders/search"
        f"?seller={config.user_id}"
        f"&order.date_created.from={desde}T00:00:00.000-03:00"
        f"&order.date_created.to={hasta}T23:59:59.999-03:00"
        f"&sort=date_desc&limit={limit}&offset={offset}"
    )
    r = requests.get(url, headers=headers, timeout=20)
    if not r.ok:
        print(f"ERROR HTTP {r.status_code}: {r.text}")
        break
    data = r.json()
    paging = data.get("paging", {})
    total_ml = paging.get("total", 0)
    results = data.get("results", [])
    if not results:
        break
    all_orders.extend(results)
    offset += limit
    print(f"  Fetched {len(results)} ordenes. Total: {len(all_orders)}/{total_ml}")

print(f"\nOrdenes encontradas en ML: {len(all_orders)}")

if not all_orders:
    print("No hay ordenes en ese rango.")
    db.close()
    sys.exit(0)

# --- 2. Obtener shipments en paralelo ---
from concurrent.futures import ThreadPoolExecutor

shipping_ids = list({
    str(o.get("shipping", {}).get("id", ""))
    for o in all_orders
    if o.get("shipping", {}).get("id")
})

shipments_data = {}

def fetch_shp(sid):
    try:
        r = requests.get(f"https://api.mercadolibre.com/shipments/{sid}", headers=headers, timeout=10)
        if r.ok:
            return sid, r.json()
    except:
        pass
    return sid, {}

print(f"Obteniendo {len(shipping_ids)} shipments...")
with ThreadPoolExecutor(max_workers=8) as ex:
    for sid, data in ex.map(fetch_shp, shipping_ids):
        if data:
            shipments_data[sid] = data

# --- 3. Borrar registros existentes de ese rango en la DB ---
order_ids_ml = [str(o.get("id")) for o in all_orders]
existentes = db.query(MLSale).filter(MLSale.order_id.in_(order_ids_ml)).all()
print(f"Registros existentes en DB para borrar: {len(existentes)}")
for e in existentes:
    db.delete(e)
db.commit()

# --- 4. Importar con la logica corregida ---
print(f"\nProcesando {len(all_orders)} ordenes...\n")
ok = 0
skip = 0
fallo = 0

for order in all_orders:
    order_id = str(order.get("id"))
    status = order.get("status", "")
    shipping_id = str(order.get("shipping", {}).get("id") or "")
    shipment_data = shipments_data.get(shipping_id, {})

    print(f"[{order_id}] status={status}", end=" -> ", flush=True)

    try:
        liq = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment_data,
            shipping_config=shipping_config,
            db_session=db,
        )

        if not liq:
            print(f"SKIP (cancelada o sin items)")
            skip += 1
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
        print(f"OK  total={liq['total_a_acreditar']:.2f}  ganancia={liq['ganancia_neta']:.2f}  tipo={liq['shipping_type']}")
        time.sleep(0.3)

    except Exception as e:
        import traceback
        print(f"ERROR: {e}")
        traceback.print_exc()
        fallo += 1

db.close()
print(f"\n=== RESULTADO ===")
print(f"Importadas: {ok}")
print(f"Saltadas:   {skip}  (canceladas / sin vinculo de producto)")
print(f"Errores:    {fallo}")
