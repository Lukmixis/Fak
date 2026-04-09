"""
Script para forzar la importación completa de ventas de MercadoLibre.
Se conecta a la DB, obtiene el token, y descarga todas las ventas de los últimos 2 meses.
(O el rango que se desee configurar).
"""
import sys
import os
import requests
import json
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

# Agregar path raiz para poder importar 'app'
sys.path.append(os.getcwd())

from app.database import SessionLocal
from app.models import MLConfig, MLSale, MLShippingConfig, MovimientoStock, TipoMovimientoStock
from app.ml_liquidacion_agrupada import calcular_liquidacion_orden_completa

def run_import():
    db = SessionLocal()
    
    try:
        print("Iniciando importación masiva de ventas ML...")
        
        # 1. Configuración
        config = db.query(MLConfig).filter(MLConfig.id == 1).first()
        if not config or not config.access_token:
            print("ERROR: No hay token de MercadoLibre configurado.")
            return

        user_id = config.user_id
        
        # Fechas (Desde Enero 2026)
        hasta = datetime.now()
        desde = datetime(2026, 1, 1)
        
        desde_str = desde.strftime("%Y-%m-%d")
        hasta_str = hasta.strftime("%Y-%m-%d")
        
        print(f"Rango de fechas: {desde_str} a {hasta_str}")
        
        headers = {"Authorization": f"Bearer {config.access_token}"}
        
        # 2. Descargar Órdenes
        all_orders = []
        limit = 50
        offset = 0
        total = 1 
        
        print("Descargando lista de órdenes...")
        
        while offset < total:
            orders_url = f"https://api.mercadolibre.com/orders/search?seller={user_id}&order.date_created.from={desde_str}T00:00:00.000-03:00&order.date_created.to={hasta_str}T23:59:59.999-03:00&sort=date_desc&limit={limit}&offset={offset}"
            
            try:
                r = requests.get(orders_url, headers=headers)
                
                # Check 401 (Refresh Token needed) - Simple retry logic here
                if r.status_code == 401:
                    print("Token expirado. Refrescando...")
                    # Refresh
                    payload = {
                        "grant_type": "refresh_token",
                        "client_id": "YOUR_APP_ID", # Wait, I don't have APP_ID here easily unless I verify config.py. 
                        # Assuming token is valid or previously refreshed. 
                        # To keep script simple, I assume valid token. If it fails, user needs to re-auth in browser.
                    }
                    print("ERROR: Token expirado. Por favor reconecta MercadoLibre desde el sistema.")
                    return

                r.raise_for_status()
                data = r.json()
                
                paging = data.get("paging", {})
                total = paging.get("total", 0)
                results = data.get("results", [])
                
                if not results:
                    break
                    
                all_orders.extend(results)
                offset += limit
                
                print(f"  -> {len(all_orders)} / {total} órdenes descargadas...")
                
            except Exception as e:
                print(f"Error descargando órdenes: {e}")
                break
        
        print(f"Total órdenes encontradas: {len(all_orders)}")
        
        # 3. Descargar Shipments (Paralelo)
        shipping_ids = []
        for order in all_orders:
            shp_id = order.get("shipping", {}).get("id")
            if shp_id:
                shipping_ids.append(str(shp_id))

        shipments_data = {}
        if shipping_ids:
            print(f"Descargando datos de envío ({len(shipping_ids)})...")
            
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
                completed_count = 0
                for future in as_completed(futures):
                    sid, data = future.result()
                    if data:
                        shipments_data[sid] = data
                    completed_count += 1
                    if completed_count % 50 == 0:
                        print(f"  -> {completed_count} envíos procesados...")

        # 4. Procesar y guardar localmente
        print("Procesando y guardando ventas...")
        
        shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
        
        imported = 0
        updated = 0
        skipped = 0
        
        for order in all_orders:
            order_id = str(order.get("id"))
            
            # Obtener shipment data
            shipping_id = str(order.get("shipping", {}).get("id"))
            shipment = shipments_data.get(shipping_id, {})
            
            # CALCULAR LIQUIDACION
            liquidacion = calcular_liquidacion_orden_completa(
                order=order,
                shipment_data=shipment,
                shipping_config=shipping_config,
                db_session=db
            )
            
            if not liquidacion:
                skipped += 1
                continue
            
            # Fecha
            fecha_str = order.get("date_created", "")
            try:
                fecha_venta = datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
            except:
                fecha_venta = datetime.now()
            
            # Buscar si ya existe
            existing = db.query(MLSale).filter(MLSale.order_id == order_id).first()
            
            if existing:
                # OPTIONAL: Update existing record with new calculation logic?
                # User specifically asked to "load all sales now" usually implying update or fill gaps.
                # Given we changed the logic significantly, UPDATING existing records is safer to ensure consistency.
                
                existing.shipping_type = liquidacion["shipping_type"]
                existing.items_detalle = liquidacion["items_detalle"]
                existing.precio_total_neto = liquidacion["precio_total_neto"]
                existing.ingreso_envio_comprador_neto = liquidacion["ingreso_envio_comprador_neto"]
                existing.bonificacion_envio_neta = liquidacion["bonificacion_envio_neta"]
                existing.comision_total_neta = liquidacion["comision_total_neta"]
                existing.costo_fijo_neto = liquidacion["costo_fijo_neto"]
                existing.financiacion_neta = liquidacion["financiacion_neta"]
                existing.costo_envio_neto = liquidacion["costo_envio_neto"]
                existing.costo_productos_total = liquidacion["costo_productos_total"]
                existing.ganancia_neta = liquidacion["ganancia_neta"]
                existing.margen_neto = liquidacion["margen_neto"]
                
                updated += 1
            else:
                # Create new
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
                imported += 1
                
                # CREAR MOVIMIENTOS DE STOCK PARA NUEVAS VENTAS
                for item_detalle in liquidacion["items_procesados"]:
                    if item_detalle.get("necesita_vinculacion", False):
                        continue
                    if item_detalle["codigo"] == "SIN_VINCULAR":
                        continue
                        
                    mov = MovimientoStock(
                        producto_codigo=item_detalle["codigo"],
                        tipo=TipoMovimientoStock.SALIDA,
                        cantidad=item_detalle["cantidad"],
                        motivo=f"Venta ML - Orden {order_id}"
                    )
                    db.add(mov)

        db.commit()
        print("---------------------------------------------------")
        print(f"PROCESO FINALIZADO:")
        print(f"Total Órdenes: {len(all_orders)}")
        print(f"Importadas Nuevas: {imported}")
        print(f"Actualizadas: {updated}")
        print(f"Skipped (Error/Vacío): {skipped}")
        print("---------------------------------------------------")

    except Exception as e:
        print(f"ERROR FATAL: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_import()
