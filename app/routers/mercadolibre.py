from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from sqlalchemy.orm import Session
from fastapi.responses import RedirectResponse
import os
import requests
import asyncio
import json
from datetime import datetime, timedelta
from ..database import get_db, SessionLocal
from ..models import MLConfig, MLItem, MLSale, MLShippingConfig, MovimientoStock, TipoMovimientoStock, Producto
from ..schemas import MLItemLink

router = APIRouter()

from ..config import ML_APP_ID, ML_CLIENT_SECRET, ML_REDIRECT_URI

ML_AUTH_URL = "https://auth.mercadolibre.com.ar/authorization"
ML_TOKEN_URL = "https://api.mercadolibre.com/oauth/token"


# ============================================================
# AUTENTICACIÓN MERCADOLIBRE
# ============================================================

@router.get("/auth")
def iniciar_auth_ml():
    """Redirige al usuario a la página de autenticación de ML"""
    auth_url = f"{ML_AUTH_URL}?response_type=code&client_id={ML_APP_ID}&redirect_uri={ML_REDIRECT_URI}"
    return RedirectResponse(url=auth_url)


@router.get("/callback")
def callback_ml(code: str, db: Session = Depends(get_db)):
    """Recibe el código de autorización y obtiene el access_token"""
    
    payload = {
        "grant_type": "authorization_code",
        "client_id": ML_APP_ID,
        "client_secret": ML_CLIENT_SECRET,
        "code": code,
        "redirect_uri": ML_REDIRECT_URI
    }
    
    try:
        r = requests.post(ML_TOKEN_URL, json=payload)
        r.raise_for_status()
        
        data = r.json()
        
        # Guardar/actualizar config
        config = db.query(MLConfig).filter(MLConfig.id == 1).first()
        if not config:
            config = MLConfig(id=1)
            db.add(config)
        
        config.access_token = data.get("access_token")
        config.refresh_token = data.get("refresh_token")
        config.expires_in = data.get("expires_in")
        config.token_type = data.get("token_type")
        config.user_id = data.get("user_id")
        config.scope = data.get("scope")
        
        db.commit()
        
        return RedirectResponse(url="/mercadolibre/productos")
        
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener token: {str(e)}")


def refresh_token_internal(db: Session) -> bool:
    """Intenta refrescar el token usando el refresh_token guardado"""
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    if not config or not config.refresh_token:
        print("Error Refresh: No hay refresh_token")
        return False
        
    payload = {
        "grant_type": "refresh_token",
        "client_id": ML_APP_ID,
        "client_secret": ML_CLIENT_SECRET,
        "refresh_token": config.refresh_token
    }
    
    try:
        print("Intentando refrescar token ML...")
        r = requests.post(ML_TOKEN_URL, json=payload)
        r.raise_for_status()
        
        data = r.json()
        
        # Actualizar DB
        config.access_token = data.get("access_token")
        config.refresh_token = data.get("refresh_token") # El refresh token rota tambien!
        config.expires_in = data.get("expires_in")
        config.token_type = data.get("token_type")
        config.user_id = data.get("user_id") or config.user_id
        config.scope = data.get("scope")
        config.updated_at = datetime.utcnow()
        
        db.commit()
        print("Token refrescado exitosamente")
        return True
        
    except Exception as e:
        print(f"Error al refrescar token: {e}")
        return False


@router.post("/refresh")
def force_refresh_token(db: Session = Depends(get_db)):
    """Endpoint para forzar el refresco del token manual o desde frontend"""
    success = refresh_token_internal(db)
    if not success:
        raise HTTPException(status_code=400, detail="No se pudo refrescar el token. Probablemente el refresh_token expiró o es inválido. Por favor reconecta.")
    return {"message": "Token refrescado correctamente", "connected": True}


@router.get("/status")
def get_ml_status(db: Session = Depends(get_db)):
    """Obtiene el estado de la conexión con ML"""
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    
    if not config or not config.access_token:
        return {
            "connected": False,
            "user_id": None,
            "message": "No conectado. Haz clic en 'Conectar' para autorizar."
        }
    
    # Calcular si el token está próximo a vencer
    expiry_time = config.updated_at + timedelta(seconds=config.expires_in) if config.expires_in else None
    expires_soon = False
    
    if expiry_time:
        time_left = expiry_time - datetime.utcnow()
        expires_soon = time_left.total_seconds() < 3600  # Menos de 1 hora
    
    return {
        "connected": True,
        "user_id": config.user_id,
        "expires_soon": expires_soon,
        "message": "Conectado a MercadoLibre"
    }


# ============================================================
# CONFIGURACIÓN DE ENVÍOS
# ============================================================

@router.get("/shipping/config")
def get_shipping_config(db: Session = Depends(get_db)):
    """Obtiene la configuración de costos de envío"""
    config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
    
    if not config:
        # Crear config por defecto
        config = MLShippingConfig(
            id=1,
            flex_cercano=4500.0,
            flex_medio=5500.0,
            flex_lejano=7500.0,
            acordar_envio=0.0
        )
        db.add(config)
        db.commit()
        db.refresh(config)
    
    return {
        "flex_cercano": config.flex_cercano,
        "flex_medio": config.flex_medio,
        "flex_lejano": config.flex_lejano,
        "acordar_envio": config.acordar_envio
    }


@router.post("/shipping/config")
def update_shipping_config(
    flex_cercano: float,
    flex_medio: float,
    flex_lejano: float,
    acordar_envio: float,
    db: Session = Depends(get_db)
):
    """Actualiza la configuración de costos de envío"""
    config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
    
    if not config:
        config = MLShippingConfig(id=1)
        db.add(config)
    
    config.flex_cercano = flex_cercano
    config.flex_medio = flex_medio
    config.flex_lejano = flex_lejano
    config.acordar_envio = acordar_envio
    
    db.commit()
    
    return {"status": "success", "message": "Configuración actualizada"}


# ============================================================
# VINCULACIÓN DE ITEMS ML CON PRODUCTOS LOCALES
# ============================================================

@router.get("/items/active")
def listar_items_activos(db: Session = Depends(get_db)):
    """Lista items activos en ML (hasta 1000) usando Multiget"""
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    if not config or not config.access_token:
        raise HTTPException(status_code=400, detail="No hay token de ML. Conecte primero.")
    
    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    try:
        # 1. Obtener TODOS los IDs de items activos (search devuelve max 50 por def, paginamos manual o limit alto)
        # ML Users/Items/Search limita a 100 por pagina en scroll, pero scroll es complejo. 
        # Usaremos offset simple hasta 1000 items que es razonable.
        
        all_item_ids = []
        offset = 0
        limit = 100
        
        while True:
            r = requests.get(
                f"https://api.mercadolibre.com/users/{config.user_id}/items/search?status=active&limit={limit}&offset={offset}",
                headers=headers
            )
            r.raise_for_status()
            data = r.json()
            results = data.get("results", [])
            
            if not results:
                break
                
            all_item_ids.extend(results)
            offset += limit
            
            # Safety break
            if len(all_item_ids) >= 1000 or len(results) < limit:
                break
        
        print(f"DEBUG: Encontrados {len(all_item_ids)} items activos")

        # 2. Obtener detalles usando MULTIGET (max 20 items por call)
        items_data = []
        chunk_size = 20
        
        # Precargar items vinculados de la BD para hacerlo rápido
        db_items = db.query(MLItem).filter(MLItem.variation_id == None).all()
        linked_map = {item.ml_id: item for item in db_items}
        
        for i in range(0, len(all_item_ids), chunk_size):
            chunk = all_item_ids[i:i + chunk_size]
            ids_str = ",".join(chunk)
            
            # Call Multiget
            r_multi = requests.get(f"https://api.mercadolibre.com/items?ids={ids_str}", headers=headers)
            
            if r_multi.ok:
                multi_data = r_multi.json()
                
                for item_resp in multi_data:
                    if item_resp.get("code") == 200:
                        item_info = item_resp.get("body")
                        ml_id = item_info.get("id")
                        
                        # Buscar si está vinculado localmente
                        ml_item = linked_map.get(ml_id)
                        
                        items_data.append({
                            "ml_id": ml_id,
                            "title": item_info.get("title"),
                            "price": item_info.get("price"),
                            "available_quantity": item_info.get("available_quantity"),
                            "sold_quantity": item_info.get("sold_quantity"),
                            "permalink": item_info.get("permalink"),
                            "thumbnail": item_info.get("thumbnail"),
                            "has_variations": len(item_info.get("variations", [])) > 0,
                            "linked_to": ml_item.producto_codigo if ml_item else None,
                            "is_excluded": ml_item.is_excluded if ml_item else False,
                            "stock_multiplier": ml_item.stock_multiplier if ml_item else 1.0
                        })
        
        return {"items": items_data}
        
    except requests.exceptions.RequestException as e:
        print(f"ERROR ML API: {e}")
        raise HTTPException(status_code=500, detail=f"Error consultando ML: {str(e)}")


@router.post("/link")
def vincular_item(link: MLItemLink, db: Session = Depends(get_db)):
    """Vincula un item de ML con un producto local"""
    
    # Verificar que el producto existe
    producto = db.query(Producto).filter(Producto.codigo == link.producto_codigo).first()
    if not producto:
        raise HTTPException(status_code=404, detail=f"Producto {link.producto_codigo} no encontrado")
    
    # Verificar si ya existe
    ml_item = db.query(MLItem).filter(
        MLItem.ml_id == link.ml_id,
        MLItem.variation_id == None
    ).first()
    
    if ml_item:
        # Actualizar
        ml_item.producto_codigo = link.producto_codigo
        ml_item.stock_multiplier = link.stock_multiplier
        ml_item.is_excluded = False
    else:
        # Crear nuevo
        ml_item = MLItem(
            ml_id=link.ml_id,
            producto_codigo=link.producto_codigo,
            stock_multiplier=link.stock_multiplier,
            is_excluded=False
        )
        db.add(ml_item)
    
    db.commit()
    
    return {"status": "success", "message": f"Item {link.ml_id} vinculado a {link.producto_codigo}"}


@router.post("/exclude/{ml_item_id}")
def excluir_item(ml_item_id: str, db: Session = Depends(get_db)):
    """Excluye un item para que no se trackee"""
    ml_item = db.query(MLItem).filter(
        MLItem.ml_id == ml_item_id,
        MLItem.variation_id == None
    ).first()
    
    if not ml_item:
        # Crear con is_excluded=True
        ml_item = MLItem(
            ml_id=ml_item_id,
            producto_codigo="EXCLUIDO",
            is_excluded=True
        )
        db.add(ml_item)
    else:
        ml_item.is_excluded = True
    
    db.commit()
    
    return {"status": "success", "message": f"Item {ml_item_id} excluido"}


# ============================================================
# WEBHOOKS - PROCESAMIENTO EN TIEMPO REAL
# ============================================================

# ============================================================
# WEBHOOKS - PROCESAMIENTO EN TIEMPO REAL
# ============================================================

@router.post("/webhooks")
@router.post("/notifications")  # Alias para cubrir la URL que está llamando ML
async def recibir_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Recibe notificaciones de MercadoLibre"""
    try:
        body = await request.json()
    except:
        return {"status": "error", "message": "Invalid JSON"}
    
    topic = body.get("topic")
    resource = body.get("resource")
    
    print(f"Webhook recibido: topic={topic}, resource={resource}")
    
    if topic == "orders_v2":
        # Programar procesamiento en background
        background_tasks.add_task(delayed_process_notification, resource)
    
    return {"status": "ok"}


def get_valid_token_headers(db: Session, force_refresh=False):
    """Obtiene headers con token válido, refrescando si es necesario"""
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    
    if force_refresh or (config and config.expires_in and config.updated_at):
        # Chequeo preventivo simple o forzado
        if force_refresh:
            refresh_token_internal(db)
            config = db.query(MLConfig).filter(MLConfig.id == 1).first()
            
    if not config or not config.access_token:
        return None
        
    return {"Authorization": f"Bearer {config.access_token}"}


async def delayed_process_notification(resource: str):
    """Procesa la orden COMPLETA luego de una espera"""
    print(f"Background: Waiting 60s to process {resource}...")
    await asyncio.sleep(60) # Esperar 60s para asegurar que ML propague costos de envio/taxes
    
    db = SessionLocal()
    order_id = "Unknown"
    
    try:
        from ..ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
        
        # 1. Obtener headers iniciales
        headers = get_valid_token_headers(db)
        if not headers:
            print("Background: No ML token avaliable")
            return

        order_url = f"https://api.mercadolibre.com{resource}"
        
        # 2. Fetch Order con auto-refresh
        r = requests.get(order_url, headers=headers)
        if r.status_code == 401:
            print("Background: Token expirado (401). Refrescando...")
            if refresh_token_internal(db):
                headers = get_valid_token_headers(db) # Reload headers
                r = requests.get(order_url, headers=headers) # Retry
        
        if not r.ok:
            print(f"Background: Error fetching order {resource}: {r.status_code} {r.text}")
            return
            
        order = r.json()
        order_id = str(order.get("id"))
        
        # Verificar existencia
        if db.query(MLSale).filter(MLSale.order_id == order_id).first():
            print(f"Background: Order {order_id} already exists. Skipping.")
            return

        # 3. Fetch Shipment Data con auto-refresh
        shipping_id = str(order.get("shipping", {}).get("id"))
        shipment_data = {}
        if shipping_id:
             ship_url = f"https://api.mercadolibre.com/shipments/{shipping_id}"
             r_ship = requests.get(ship_url, headers=headers)
             
             if r_ship.status_code == 401:
                 # Si expiró justo entre llamadas
                 refresh_token_internal(db)
                 headers = get_valid_token_headers(db)
                 r_ship = requests.get(ship_url, headers=headers)
                 
             if r_ship.ok:
                 shipment_data = r_ship.json()

        # Config envios
        shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
        
        # PROCESAR ORDEN COMPLETA (no item por item)
        liquidacion = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment_data,
            shipping_config=shipping_config,
            db_session=db
        )
        
        if not liquidacion:
            print(f"Background: No valid items in order {order_id}")
            return
        
        # Fecha
        f_str = order.get("date_created", "").replace("Z", "+00:00")
        fecha = datetime.fromisoformat(f_str) if f_str else datetime.now()
        
        # Crear UNA SOLA venta para toda la orden
        new_sale = MLSale(
            order_id=order_id,
            fecha_venta=fecha,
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
        db.add(new_sale)
        
        # Crear movimientos de stock para cada item (solo si está vinculado)
        items_procesados_list = liquidacion.get("items_procesados", []) # Fix: usar .get
        if isinstance(items_procesados_list, str):
            items_procesados_list = json.loads(items_procesados_list)
            
        for item_detalle in items_procesados_list:
            # Skip items sin vincular
            if item_detalle.get("necesita_vinculacion", False):
                continue
            if item_detalle.get("codigo") == "SIN_VINCULAR": # Fix .get
                continue
                
            mov = MovimientoStock(
                producto_codigo=item_detalle["codigo"],
                tipo=TipoMovimientoStock.SALIDA,
                cantidad=item_detalle["cantidad"],
                motivo=f"Venta ML - Orden {order_id}"
            )
            db.add(mov)
        
        db.commit()
        print(f"Background: SUCCESS - Created grouped sale for order {order_id}")

    except Exception as e:
        print(f"Background Error processing {order_id}: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


# ============================================================
# RECALCULAR VENTAS CON total_a_acreditar = 0
# ============================================================

@router.post("/sales/recalcular-corruptas")
def recalcular_ventas_corruptas(db: Session = Depends(get_db)):
    """
    Busca todas las ventas con total_a_acreditar=0, las re-fetchea desde ML
    y recalcula sus valores con la lógica correcta de /collections.
    """
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    if not config or not config.access_token:
        raise HTTPException(status_code=400, detail="No hay token ML. Conectar primero.")

    shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
    headers = {"Authorization": f"Bearer {config.access_token}"}

    ventas_corruptas = db.query(MLSale).filter(
        (MLSale.total_a_acreditar == None) | (MLSale.total_a_acreditar == 0)
    ).all()

    if not ventas_corruptas:
        return {"status": "ok", "message": "No hay ventas con total_a_acreditar=0.", "fixed": 0, "failed": 0}

    from ..ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
    import time as _time

    fixed = 0
    failed = 0
    detalles = []

    for sale in ventas_corruptas:
        order_id = sale.order_id
        try:
            r_order = requests.get(f"https://api.mercadolibre.com/orders/{order_id}", headers=headers, timeout=15)
            if not r_order.ok:
                failed += 1
                detalles.append({"order_id": order_id, "status": "error", "detalle": f"HTTP {r_order.status_code}"})
                continue

            order = r_order.json()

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
                detalles.append({"order_id": order_id, "status": "skip", "detalle": "Sin items válidos o cancelada"})
                continue

            nuevo_total = liq.get("total_a_acreditar", 0)
            if nuevo_total == 0:
                failed += 1
                detalles.append({"order_id": order_id, "status": "still_zero", "detalle": "Sigue siendo 0, posible token expirado"})
                continue

            sale.total_a_acreditar           = liq["total_a_acreditar"]
            sale.precio_total_neto           = liq["precio_total_neto"]
            sale.ingreso_envio_comprador_neto = liq["ingreso_envio_comprador_neto"]
            sale.bonificacion_envio_neta     = liq["bonificacion_envio_neta"]
            sale.comision_total_neta         = liq["comision_total_neta"]
            sale.costo_fijo_neto             = liq["costo_fijo_neto"]
            sale.financiacion_neta           = liq["financiacion_neta"]
            sale.costo_envio_neto            = liq["costo_envio_neto"]
            sale.costo_productos_total       = liq["costo_productos_total"]
            sale.ganancia_neta               = liq["ganancia_neta"]
            sale.margen_neto                 = liq["margen_neto"]
            sale.shipping_type               = liq["shipping_type"]

            fixed += 1
            detalles.append({
                "order_id": order_id,
                "status": "ok",
                "total_a_acreditar": liq["total_a_acreditar"],
                "ganancia_neta": liq["ganancia_neta"],
            })
            _time.sleep(0.3)

        except Exception as e:
            failed += 1
            detalles.append({"order_id": order_id, "status": "exception", "detalle": str(e)})

    if fixed > 0:
        db.commit()

    return {
        "status": "completed",
        "ventas_con_error": len(ventas_corruptas),
        "fixed": fixed,
        "failed": failed,
        "detalles": detalles,
    }



# ============================================================
# REIMPORTAR VENTAS (borra y vuelve a importar un rango)
# ============================================================

@router.post("/sales/reimportar")
def reimportar_ventas(
    desde: str,   # YYYY-MM-DD
    hasta: str,   # YYYY-MM-DD
    db: Session = Depends(get_db)
):
    """
    Borra las ventas existentes del rango indicado y las reimporta
    desde ML con la lógica de cálculo actualizada.
    Útil para corregir registros con valores erróneos.
    """
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    if not config or not config.access_token:
        raise HTTPException(status_code=400, detail="No hay token ML. Conectar primero.")

    shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
    headers = {"Authorization": f"Bearer {config.access_token}"}

    try:
        desde_dt = datetime.strptime(desde, "%Y-%m-%d")
        hasta_dt = datetime.strptime(hasta, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido. Usar YYYY-MM-DD.")

    # --- 1. Borrar ventas del rango ---
    ventas_existentes = db.query(MLSale).filter(
        MLSale.fecha_venta >= desde_dt,
        MLSale.fecha_venta <= hasta_dt
    ).all()

    order_ids_borrados = [v.order_id for v in ventas_existentes]
    for v in ventas_existentes:
        db.delete(v)
    db.commit()
    print(f"Reimportar: borradas {len(order_ids_borrados)} ventas del {desde} al {hasta}")

    # --- 2. Buscar órdenes en ML para el rango ---
    all_orders = []
    limit = 50
    offset = 0
    total = 1

    try:
        while offset < total:
            url = (
                f"https://api.mercadolibre.com/orders/search"
                f"?seller={config.user_id}"
                f"&order.date_created.from={desde}T00:00:00.000-03:00"
                f"&order.date_created.to={hasta}T23:59:59.999-03:00"
                f"&sort=date_desc&limit={limit}&offset={offset}"
            )
            r = requests.get(url, headers=headers, timeout=15)
            r.raise_for_status()
            data = r.json()
            paging = data.get("paging", {})
            total = paging.get("total", 0)
            results = data.get("results", [])
            if not results:
                break
            all_orders.extend(results)
            offset += limit
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error buscando órdenes en ML: {e}")

    # --- 3. Obtener shipments ---
    from concurrent.futures import ThreadPoolExecutor, as_completed

    shipping_ids = [str(o.get("shipping", {}).get("id", "")) for o in all_orders if o.get("shipping", {}).get("id")]
    shipments_data = {}

    def fetch_shp(sid):
        try:
            r = requests.get(f"https://api.mercadolibre.com/shipments/{sid}", headers=headers, timeout=10)
            if r.ok:
                return sid, r.json()
        except:
            pass
        return sid, {}

    with ThreadPoolExecutor(max_workers=8) as ex:
        for sid, data in ex.map(fetch_shp, shipping_ids):
            if data:
                shipments_data[sid] = data

    # --- 4. Procesar e importar ---
    from ..ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
    import time as _time

    imported = 0
    skipped = 0

    for order in all_orders:
        order_id = str(order.get("id"))
        shipping_id = str(order.get("shipping", {}).get("id") or "")
        shipment = shipments_data.get(shipping_id, {})

        liq = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment,
            shipping_config=shipping_config,
            db_session=db,
        )

        if not liq:
            skipped += 1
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
        imported += 1
        _time.sleep(0.3)

    db.commit()

    return {
        "status": "completed",
        "desde": desde,
        "hasta": hasta,
        "ventas_borradas": len(order_ids_borrados),
        "ordenes_encontradas": len(all_orders),
        "ventas_importadas": imported,
        "ventas_saltadas": skipped,
        "message": f"Borradas {len(order_ids_borrados)}, reimportadas {imported} ventas."
    }


# ============================================================
# IMPORTAR VENTAS HISTÓRICAS
# ============================================================

@router.get("/sales/import")
def import_historical_sales(
    desde: str = None,  # Formato: YYYY-MM-DD
    hasta: str = None,
    db: Session = Depends(get_db)
):
    """Importa ventas históricas de MercadoLibre para un rango de fechas"""
    
    # Obtener config ML
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    if not config or not config.access_token:
        raise HTTPException(status_code=400, detail="No hay token de ML. Conecte primero.")
    
    # Fechas por defecto: mes actual
    if not desde:
        desde = datetime.now().replace(day=1).strftime("%Y-%m-%d")
    if not hasta:
        hasta = datetime.now().strftime("%Y-%m-%d")
    
    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    # Buscar órdenes con paginación
    all_orders = []
    limit = 50
    offset = 0
    total = 1  # Inicial para entrar al loop
    
    try:
        while offset < total:
            orders_url = f"https://api.mercadolibre.com/orders/search?seller={config.user_id}&order.date_created.from={desde}T00:00:00.000-03:00&order.date_created.to={hasta}T23:59:59.999-03:00&sort=date_desc&limit={limit}&offset={offset}"
            
            r = requests.get(orders_url, headers=headers)
            r.raise_for_status()
            data = r.json()
            
            paging = data.get("paging", {})
            total = paging.get("total", 0)
            results = data.get("results", [])
            
            if not results:
                break
                
            all_orders.extend(results)
            offset += limit
            
            print(f"DEBUG: Fetched {len(results)} orders. Total so far: {len(all_orders)}/{total}")
            
    except requests.exceptions.RequestException as e:
        print(f"Error fetching orders: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo órdenes: {str(e)}")
    
    print(f"DEBUG: Total orders found: {len(all_orders)}")
    
    # Obtener shipments en paralelo
    shipping_ids = []
    for order in all_orders:
        shp_id = order.get("shipping", {}).get("id")
        if shp_id:
            shipping_ids.append(str(shp_id))

    shipments_data = {}
    
    if shipping_ids:
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        def fetch_shipment(sid):
            try:
                url = f"https://api.mercadolibre.com/shipments/{sid}"
                r_shp = requests.get(url, headers=headers)
                if r_shp.ok:
                    return sid, r_shp.json()
            except:
                pass
            return sid, None

        print(f"DEBUG: Fetching {len(shipping_ids)} shipments in parallel...")
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(fetch_shipment, sid) for sid in shipping_ids]
            for future in as_completed(futures):
                sid, data = future.result()
                if data:
                    shipments_data[sid] = data

    # Procesar órdenes
    imported = 0
    skipped = 0
    
    shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
    
    from ..ml_liquidacion_agrupada import calcular_liquidacion_orden_completa
    
    for order in all_orders:
        order_id = str(order.get("id"))
        
        # Verificar si ya existe
        existing = db.query(MLSale).filter(MLSale.order_id == order_id).first()
        if existing:
            skipped += 1
            continue
        
        # Obtener shipment data
        shipping_id = str(order.get("shipping", {}).get("id"))
        shipment = shipments_data.get(shipping_id, {})
        
        # PROCESAR ORDEN COMPLETA
        liquidacion = calcular_liquidacion_orden_completa(
            order=order,
            shipment_data=shipment,
            shipping_config=shipping_config,
            db_session=db
        )
        
        if not liquidacion:
            # No hay items válidos en esta orden
            continue
        
        # Fecha de la orden
        fecha_str = order.get("date_created", "")
        try:
            fecha_venta = datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
        except:
            fecha_venta = datetime.now()
        
        # Crear venta agrupada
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

    
    db.commit()
    
    return {
        "status": "completed",
        "desde": desde,
        "hasta": hasta,
        "orders_found": len(all_orders),
        "sales_imported": imported,
        "sales_skipped": skipped,
        "message": f"Se importaron {imported} ventas agrupadas. {skipped} ya existían."
    }


# ============================================================
# LISTAR VENTAS
# ============================================================

@router.get("/sales/db")
def listar_ventas_ml_db(limit: int = 2000, db: Session = Depends(get_db)):
    """Lista las ventas de MercadoLibre (agrupadas) directamente de la BD"""
    
    sales = db.query(MLSale).order_by(MLSale.fecha_venta.desc()).limit(limit).all()
    
    result = []
    for sale in sales:
        # Parsear items solo para evitar problemas de JSON string en frontend si fuera necesario,
        # pero para simplicidad, lo pasamos como string y dejamos que el frontend lo parsee,
        # O mejor, lo parseamos aquí para que sea un API limpia.
        
        # Como el frontend espera nombres de campos que coinciden con el modelo MLSale
        # (visto en el renderTable del html: precio_total_neto, comision_total_neta, etc)
        # Vamos a construir un dict que machee eso.
        
        sale_dict = {
            "order_id": sale.order_id,
            "fecha_venta": sale.fecha_venta.isoformat(),
            "buyer_nickname": sale.buyer_nickname,
            "shipping_type": sale.shipping_type,
            "items_detalle": sale.items_detalle,
            
            "total_a_acreditar": sale.total_a_acreditar or 0,
            "precio_total_neto": sale.precio_total_neto,
            "ingreso_envio_comprador_neto": sale.ingreso_envio_comprador_neto,
            "bonificacion_envio_neta": sale.bonificacion_envio_neta,
            
            "comision_total_neta": sale.comision_total_neta,
            "costo_fijo_neto": sale.costo_fijo_neto,
            "financiacion_neta": sale.financiacion_neta,
            "costo_envio_neto": sale.costo_envio_neto,
            "costo_productos_total": sale.costo_productos_total,
            "costo_envio_manual": sale.costo_envio_manual,
            
            "ganancia_neta": sale.ganancia_neta,
            "margen_neto": sale.margen_neto
        }
        result.append(sale_dict)
    
    return result


# ============================================================
# EDITAR COSTO ENVÍO POR VENTA (Acordar)
# ============================================================

@router.patch("/sales/{order_id}/envio")
def editar_costo_envio_venta(
    order_id: str,
    costo_envio: float,
    db: Session = Depends(get_db)
):
    """
    Edita el costo de envío de una venta (principalmente Acordar) y recalcula la ganancia.
    El costo_envio es el monto BRUTO (con IVA incluido). Se divide por 1.21 internamente.
    """
    sale = db.query(MLSale).filter(MLSale.order_id == order_id).first()
    if not sale:
        raise HTTPException(status_code=404, detail=f"Venta {order_id} no encontrada")
    
    # Guardar el costo manual
    sale.costo_envio_manual = costo_envio
    
    # Recalcular ganancia con la nueva fórmula
    total_a_acreditar = sale.total_a_acreditar or 0
    ingreso_neto = total_a_acreditar / 1.21
    costo_productos = sale.costo_productos_total or 0
    
    # Determinar costo envío neto
    if sale.shipping_type == "mercado_envios":
        costo_envio_neto = 0  # ME2: ya incluido en total_a_acreditar
    elif sale.shipping_type and sale.shipping_type.startswith("flex"):
        # Para flex, usamos el costo de zona (no el manual)
        shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
        costo_envio_neto = getattr(shipping_config, sale.shipping_type, 7500.0) if shipping_config else 7500.0
    else:
        # Acordar: el manual / 1.21
        costo_envio_neto = costo_envio / 1.21
    
    sale.costo_envio_neto = round(costo_envio_neto, 2)
    sale.ganancia_neta = round(ingreso_neto - costo_envio_neto - costo_productos, 2)
    sale.margen_neto = round((sale.ganancia_neta / costo_productos * 100) if costo_productos > 0 else 0, 2)
    
    db.commit()
    db.refresh(sale)
    
    return {
        "status": "success",
        "order_id": order_id,
        "costo_envio_manual": sale.costo_envio_manual,
        "costo_envio_neto": sale.costo_envio_neto,
        "ganancia_neta": sale.ganancia_neta,
        "margen_neto": sale.margen_neto
    }


# ============================================================
# REPORTES DE ML
# ============================================================

@router.get("/reports/iva")
def reporte_iva_ml(mes: int = None, anio: int = None, db: Session = Depends(get_db)):
    """
    Calcula el balance de IVA estimado para ventas de MercadoLibre.
    IVA Débito: 21% sobre el precio neto de venta.
    IVA Crédito: 21% sobre costos de ML (comisión, envío, cargos) y sobre costo de mercadería.
    """
    now = datetime.now()
    mes = mes or now.month
    anio = anio or now.year
    
    # Calcular rango de fechas
    fecha_inicio = datetime(anio, mes, 1)
    if mes == 12:
        fecha_fin = datetime(anio + 1, 1, 1)
    else:
        fecha_fin = datetime(anio, mes + 1, 1)
        
    ventas = db.query(MLSale).filter(
        MLSale.fecha_venta >= fecha_inicio,
        MLSale.fecha_venta < fecha_fin
    ).all()
    
    iva_debito = 0.0
    iva_credito_ml = 0.0
    iva_credito_mercaderia = 0.0
    
    for v in ventas:
        # IVA Débito (Ventas)
        # Asumimos que precio_total_neto es base imponible
        iva_debito += (v.precio_total_neto or 0) * 0.21
        
        # IVA Crédito (Servicios ML)
        # Comisiones, cargos fijos, envios, financiación... todo factura A de ML
        costos_ml_netos = (
            (v.comision_total_neta or 0) + 
            (v.costo_fijo_neto or 0) + 
            (v.financiacion_neta or 0) + 
            (v.costo_envio_neto or 0)
        )
        iva_credito_ml += costos_ml_netos * 0.21
        
        # IVA Crédito (Mercadería)
        # Asumimos compra en blanco con 21%
        iva_credito_mercaderia += (v.costo_productos_total or 0) * 0.21
        
    total_iva_credito = iva_credito_ml + iva_credito_mercaderia
    saldo_iva = iva_debito - total_iva_credito
    
    return {
        "periodo": f"{mes}-{anio}",
        "iva_debito_total": iva_debito,
        "iva_credito_total": total_iva_credito,
        "desglose_credito": {
            "servicios_ml": iva_credito_ml,
            "mercaderia": iva_credito_mercaderia
        },
        "saldo_iva": saldo_iva # Positivo = A pagar, Negativo = A favor
    }


@router.delete("/sales/reset")
def reset_sales(db: Session = Depends(get_db)):
    """
    ELIMINA TODAS LAS VENTAS DE ML.
    Útil para reiniciar y re-importar si hubo duplicados o errores.
    """
    try:
        num_deleted = db.query(MLSale).delete()
        db.commit()
        return {"message": f"Se eliminaron {num_deleted} ventas. Ahora puedes importar nuevamente."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# ENDPOINTS PARA MANEJO DE VARIANTES
# ============================================================

@router.get("/item/{ml_item_id}/variants")
def get_item_variants(ml_item_id: str, db: Session = Depends(get_db)):
    """Obtiene las variantes de una publicación de ML"""
    config = db.query(MLConfig).first()
    if not config or not config.access_token:
        raise HTTPException(status_code=400, detail="No hay token ML")
    
    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    # Obtener info del item desde ML
    try:
        r = requests.get(f"https://api.mercadolibre.com/items/{ml_item_id}", headers=headers)
        r.raise_for_status()
        item_data = r.json()
        
        variations = item_data.get("variations", [])
        
        if not variations:
            return {
                "ml_item_id": ml_item_id,
                "title": item_data.get("title"),
                "has_variations": False,
                "variations": []
            }
        
        # Formatear variantes
        formatted_variations = []
        for var in variations:
            var_id = str(var.get("id"))
            
            # Obtener vinculación actual si existe
            ml_item_link = db.query(MLItem).filter(
                MLItem.ml_id == ml_item_id,
                MLItem.variation_id == var_id
            ).first()
            
            # Formatear atributos
            attrs = {}
            for attr_combo in var.get("attribute_combinations", []):
                attrs[attr_combo.get("name")] = attr_combo.get("value_name")
            
            formatted_variations.append({
                "variation_id": var_id,
                "attributes": attrs,
                "price": var.get("price"),
                "available_quantity": var.get("available_quantity"),
                "sold_quantity": var.get("sold_quantity"),
                "picture_id": var.get("picture_ids", [None])[0] if var.get("picture_ids") else None,
                "linked_to": ml_item_link.producto_codigo if ml_item_link else None,
                "is_excluded": ml_item_link.is_excluded if ml_item_link else False
            })
        
        return {
            "ml_item_id": ml_item_id,
            "title": item_data.get("title"),
            "has_variations": True,
            "variations": formatted_variations
        }
        
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=500, detail=f"Error consultando ML API: {str(e)}")


@router.post("/link/variant")
def link_variant_to_product(
    ml_item_id: str,
    variation_id: str,
    producto_codigo: str,
    stock_multiplier: float = 1.0,
    db: Session = Depends(get_db)
):
    """Vincula una variante específica de ML a un producto local"""
    
    # Verificar que el producto existe
    producto = db.query(Producto).filter(Producto.codigo == producto_codigo).first()
    if not producto:
        raise HTTPException(status_code=404, detail=f"Producto {producto_codigo} no encontrado")
    
    # Verificar si ya existe vinculación
    existing = db.query(MLItem).filter(
        MLItem.ml_id == ml_item_id,
        MLItem.variation_id == variation_id
    ).first()
    
    if existing:
        # Actualizar
        existing.producto_codigo = producto_codigo
        existing.stock_multiplier = stock_multiplier
        existing.is_excluded = False
    else:
        # Obtener info de ML
        config = db.query(MLConfig).first()
        if not config or not config.access_token:
            raise HTTPException(status_code=400, detail="No hay token ML")
        
        headers = {"Authorization": f"Bearer {config.access_token}"}
        
        try:
            r = requests.get(f"https://api.mercadolibre.com/items/{ml_item_id}", headers=headers)
            r.raise_for_status()
            item_data = r.json()
            
            # Buscar la variante específica
            var_data = None
            for var in item_data.get("variations", []):
                if str(var.get("id")) == variation_id:
                    var_data = var
                    break
            
            if not var_data:
                raise HTTPException(status_code=404, detail="Variante no encontrada")
            
            # Extraer primer atributo como nombre/valor
            attrs = var_data.get("attribute_combinations", [])
            attr_name = attrs[0].get("name") if attrs else None
            attr_value = attrs[0].get("value_name") if attrs else None
            
            # Crear nueva vinculación
            new_link = MLItem(
                ml_id=ml_item_id,
                variation_id=variation_id,
                variation_attribute_name=attr_name,
                variation_attribute_value=attr_value,
                producto_codigo=producto_codigo,
                title=item_data.get("title"),
                price=var_data.get("price"),
                permalink=item_data.get("permalink"),
                thumbnail=var_data.get("picture_ids", [None])[0] if var_data.get("picture_ids") else None,
                stock_multiplier=stock_multiplier,
                is_excluded=False
            )
            db.add(new_link)
        
        except requests.exceptions.RequestException as e:
            raise HTTPException(status_code=500, detail=f"Error consultando ML: {str(e)}")
    
    db.commit()
    
    return {"status": "success", "message": f"Variante {variation_id} vinculada a {producto_codigo}"}


# ============================================================
# LISTAR VENTAS
# ============================================================

@router.get("/sales")
def listar_ventas_ml(db: Session = Depends(get_db)):
    """Lista las ventas de MercadoLibre (agrupadas) - CON AUTO-SYNC DIARIO"""
    
    # --- AUTO-SYNC: Intentar traer ventas de HOY si no se ha hecho recientemente ---
    # Para simplicidad y robustez, intentaremos sincronizar ventas de las ultimas 24hs
    # cada vez que se carga este endpoint, pero atrapando errores para no bloquear la UI si ML falla.
    try:
        config = db.query(MLConfig).filter(MLConfig.id == 1).first()
        if config and config.access_token:
            # Fechas: Hoy y Ayer (por si quedo algo pendiente de la noche)
            hoy = datetime.now()
            ayer = hoy - timedelta(days=1)
            
            # Formato ISO para ML
            desde_iso = ayer.strftime("%Y-%m-%dT00:00:00.000-03:00")
            hasta_iso = hoy.strftime("%Y-%m-%dT23:59:59.999-03:00")
            
            headers = {"Authorization": f"Bearer {config.access_token}"}
            
            # Buscar ordenes recientes
            orders_url = f"https://api.mercadolibre.com/orders/search?seller={config.user_id}&order.date_created.from={desde_iso}&order.date_created.to={hasta_iso}&sort=date_desc&limit=50"
            
            r = requests.get(orders_url, headers=headers, timeout=5) # Timeout corto para no colgar UI
            if r.status_code == 401:
                # Intento refresh rapido
                if refresh_token_internal(db):
                    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
                    headers = {"Authorization": f"Bearer {config.access_token}"}
                    r = requests.get(orders_url, headers=headers, timeout=5)

            if r.ok:
                data = r.json()
                results = data.get("results", [])
                
                # Obtener shipping config y prepararse para importar
                shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
                from ..ml_liquidacion_agrupada import calcular_liquidacion_orden_completa

                imported_count = 0
                
                for order in results:
                    order_id = str(order.get("id"))
                    
                    # Chequear si ya existe en BD para no procesar al pedo
                    if db.query(MLSale).filter(MLSale.order_id == order_id).first():
                        continue

                    # Es nueva! Procesar.
                    # Necesitamos envio
                    shipping_id = str(order.get("shipping", {}).get("id"))
                    shipment_data = {}
                    if shipping_id:
                        try:
                            # Fetch envio
                            r_shp = requests.get(f"https://api.mercadolibre.com/shipments/{shipping_id}", headers=headers, timeout=3)
                            if r_shp.ok:
                                shipment_data = r_shp.json()
                        except: pass 

                    # Calcular liquidacion
                    liquidacion = calcular_liquidacion_orden_completa(
                        order=order,
                        shipment_data=shipment_data,
                        shipping_config=shipping_config,
                        db_session=db
                    )
                    
                    if liquidacion:
                         # Crear objeto venta
                        f_str = order.get("date_created", "")
                        try:
                            fecha_venta = datetime.fromisoformat(f_str.replace("Z", "+00:00"))
                        except:
                            fecha_venta = datetime.now()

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
                        
                        # Movimientos de stock
                        items_procesados_list = liquidacion.get("items_procesados", [])
                        if isinstance(items_procesados_list, str):
                            items_procesados_list = json.loads(items_procesados_list)
                            
                        for item_detalle in items_procesados_list:
                            if item_detalle.get("necesita_vinculacion", False): continue
                            if item_detalle.get("codigo") == "SIN_VINCULAR": continue
                                
                            mov = MovimientoStock(
                                producto_codigo=item_detalle["codigo"],
                                tipo=TipoMovimientoStock.SALIDA,
                                cantidad=item_detalle["cantidad"],
                                motivo=f"Venta ML - Orden {order_id}"
                            )
                            db.add(mov)

                        imported_count += 1
                
                if imported_count > 0:
                    db.commit()
                    print(f"Auto-Sync: Importadas {imported_count} ventas nuevas.")

    except Exception as e:
        print(f"Auto-Sync Error (non-blocking): {e}")
        # No hacemos raise para que devuelva al menos lo que tiene en BD

    
    # Obtener últimas 2000 ventas de BD (ahora incluyendo las nuevas si hubo)
    sales = db.query(MLSale).order_by(MLSale.fecha_venta.desc()).limit(2000).all()
    
    result = []
    for sale in sales:
        # 1. Parsear items para sacar nombres y codigos
        try:
            items_data = json.loads(sale.items_detalle) if sale.items_detalle else []
        except:
            items_data = []

        prod_codes = []
        prod_names = []
        total_qty = 0
        
        for item in items_data:
            # item structure from ml_liquidacion_agrupada:
            # {"ml_item_id":..., "codigo":..., "cantidad":..., "precio_unit_bruto":...}
            codigo = item.get("codigo", "?")
            qty = item.get("cantidad", 1)
            total_qty += qty
            
            prod_codes.append(codigo)
            
            # Buscar nombre producto
            if codigo != "SIN_VINCULAR" and codigo != "?":
                producto = db.query(Producto).filter(Producto.codigo == codigo).first()
                if producto:
                    prod_names.append(f"{producto.nombre} (x{qty})")
                else:
                    prod_names.append(f"{codigo} (x{qty})")
            else:
                prod_names.append(f"Sin Vincular (x{qty})")

        str_codigos = ", ".join(prod_codes) if prod_codes else "Sin items"
        str_nombres = ", ".join(prod_names) if prod_names else "Sin items"
        
        # 2. Calcular valores para display (Brutos aproximados)
        # Dashboard espera 'precio_venta'
        # Usamos try/except para evitar crash por valores None
        try:
             # precio_total_neto es base imponible, aprox x1.21 para visualizacion bruta (no contable)
             precio_venta_bruto = (sale.precio_total_neto or 0) * 1.21
        except:
             precio_venta_bruto = 0

        # Mapeo seguro con defaults 0
        def safe_float(val):
            return round(val, 2) if val is not None else 0.0

        result.append({
            "id": sale.id,
            "order_id": sale.order_id,
            "producto_codigo": str_codigos, 
            "producto_nombre": str_nombres,
            "ml_title": str_nombres, 
            "fecha_venta": sale.fecha_venta.isoformat() if sale.fecha_venta else datetime.now().isoformat(),
            "cantidad": total_qty,
            "buyer_nickname": sale.buyer_nickname or "Cliente",
            "shipping_type": sale.shipping_type or "unknown",
            
            # Frontend usa precio_venta
            "precio_venta": safe_float(precio_venta_bruto),
            
            # Frontend usa comision_neta
            # NOTA: En la version anterior habia un typo sale.comision_total_neto.
            # Verificamos modelo: class MLSale tiene 'comision_total_neta'
            "comision_neta": safe_float(sale.comision_total_neta),
            
            # Frontend usa envio_neto
            "envio_neto": safe_float(sale.costo_envio_neto),
            
            "costo_producto": safe_float(sale.costo_productos_total),
            "ganancia_neta": safe_float(sale.ganancia_neta),
            "margen_neto": safe_float(sale.margen_neto)
        })
        
    return result
