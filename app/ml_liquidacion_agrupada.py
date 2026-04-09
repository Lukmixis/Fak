"""
Cálculo de liquidación para órdenes agrupadas de MercadoLibre
Procesa la orden COMPLETA, no item por item

FÓRMULA NUEVA (Feb 2026):
  Total a Acreditar = Precio Bruto - Comisión - Impuestos (- Envío ML si ME2)
  Ingreso Neto = Total a Acreditar / 1.21
  
  ME2:     Ganancia = Ingreso Neto - Costo Productos
  Flex:    Ganancia = Ingreso Neto - Costo Flex (zona) - Costo Productos
  Acordar: Ganancia = Ingreso Neto - (Costo Acordar / 1.21) - Costo Productos
"""
import json

def calcular_liquidacion_orden_completa(
    order: dict,
    shipment_data: dict,
    shipping_config,
    db_session,
    costo_envio_override: float = None
) -> dict:
    """
    Calcula la liquidación de una ORDEN COMPLETA de MercadoLibre
    
    Args:
        order: datos de la orden de ML API
        shipment_data: datos del envío de ML API
        shipping_config: MLShippingConfig con costos de envío
        db_session: sesión de SQLAlchemy
        costo_envio_override: costo de envío manual (para Acordar, overridea config)
    
    Returns:
        dict con todos los montos y detalles de items
    """
    from app.models import MLItem, Producto
    
    # --- FILTRO: No importar órdenes canceladas/reembolsadas ---
    order_status = order.get("status", "")
    if order_status == "cancelled":
        print(f"DEBUG: Orden cancelada, no se importa")
        return None
    
    # Verificar que al menos un pago esté aprobado (no todos refunded)
    payments = order.get("payments", [])
    has_approved = any(p.get("status") == "approved" for p in payments)
    if payments and not has_approved:
        print(f"DEBUG: Todos los pagos reembolsados/rechazados, no se importa")
        return None
    
    # --- PASO 1: Procesar todos los items de la orden ---
    items_procesados = []
    precio_total_bruto = 0
    comision_total_bruta = 0
    costo_fijo_total_bruto = 0
    financiacion_total_bruta = 0
    costo_productos_total = 0
    
    print(f"DEBUG: Procesando {len(order.get('order_items', []))} items")
    
    for order_item in order.get("order_items", []):
        item_data = order_item.get("item", {})
        ml_item_id = item_data.get("id")
        unit_price = order_item.get("unit_price", 0)
        quantity = order_item.get("quantity", 1)
        sale_fee_unit = order_item.get("sale_fee", 0) or 0
        sale_fee = sale_fee_unit * quantity  # Comisión TOTAL de la línea
        
        financing_fee = order_item.get("financing_fee", 0) or 0
        
        print(f"DEBUG: Item {ml_item_id} (x{quantity}) - Fee Unit: {sale_fee_unit} - Fee Total: {sale_fee}")
        
        # Extraer datos de variante si existen
        variation_id = item_data.get("variation_id")
        variation_attrs = item_data.get("variation_attributes", [])
        
        # Buscar ML Item y Producto
        # PRIORIDAD: 1) Buscar por variante exacta, 2) Buscar por publicación general
        ml_item = None
        
        if variation_id:
            ml_item = db_session.query(MLItem).filter(
                MLItem.ml_id == ml_item_id,
                MLItem.variation_id == str(variation_id)
            ).first()
            print(f"  Variante: {variation_id}")
        
        if not ml_item:
            ml_item = db_session.query(MLItem).filter(
                MLItem.ml_id == ml_item_id,
                MLItem.variation_id == None
            ).first()
        
        producto = None
        costo_producto = 0
        cantidad_consumida = quantity
        producto_codigo = "SIN_VINCULAR"
        necesita_vinculacion = False
        
        if ml_item:
            if ml_item.is_excluded:
                print(f"  SKIP: Está excluido")
                continue
            
            producto = db_session.query(Producto).filter(Producto.codigo == ml_item.producto_codigo).first()
            if producto:
                cantidad_consumida = quantity * (ml_item.stock_multiplier or 1)
                costo_producto = (producto.costo_neto or 0) * cantidad_consumida
                producto_codigo = producto.codigo
                print(f"  OK: {producto.codigo} - {producto.nombre}")
            else:
                print(f"  WARNING: Producto {ml_item.producto_codigo} no existe")
                producto_codigo = ml_item.producto_codigo
                necesita_vinculacion = True
        else:
            if variation_id:
                print(f"  WARNING: Variante {variation_id} no vinculada - Costo 0")
            else:
                print(f"  WARNING: No vinculado - Se importará con costo 0")
            necesita_vinculacion = True
        
        # Calcular precio de este item
        precio_item_bruto = unit_price * quantity
        
        # Detectar costo fijo (solo en ventas < $33.999)
        costo_fijo_item = 0
        if precio_item_bruto < 33999:
            porcentaje_base = 0.135
            costo_fijo_item = max(0, sale_fee - (precio_item_bruto * porcentaje_base))
        
        # Acumular totales
        precio_total_bruto += precio_item_bruto
        comision_total_bruta += sale_fee
        costo_fijo_total_bruto += costo_fijo_item
        financiacion_total_bruta += financing_fee
        costo_productos_total += costo_producto
        
        if necesita_vinculacion:
            print(f"DEBUG: Orden descartada por tener items sin vincular ({ml_item_id})")
            return None

        # Guardar detalle del item
        items_procesados.append({
            "ml_item_id": ml_item_id,
            "codigo": producto_codigo,
            "cantidad": quantity,
            "cantidad_consumida": cantidad_consumida,
            "precio_unit_bruto": unit_price,
            "precio_unit_neto": round(unit_price / 1.21, 2),
            "sale_fee_neto": round(sale_fee / 1.21, 2),
            "costo_producto": round(costo_producto, 2),
            "necesita_vinculacion": False
        })
    
    # Si no hay items procesados (todos excluidos), retornar None
    if not items_procesados:
        print("DEBUG: No hay items válidos para procesar")
        return None

    # --- PASO 2-4: Calcular neto usando la función robusta centralizada ---
    from app.ml_calcular_neto import calcular_neto_orden
    from app.models import MLConfig

    ml_config = db_session.query(MLConfig).filter(MLConfig.id == 1).first()
    access_token = ml_config.access_token if ml_config else ""

    # Armar costos flex desde shipping_config del CRM
    costos_flex = {
        "flex_cercano": getattr(shipping_config, "flex_cercano", 4500) if shipping_config else 4500,
        "flex_medio":   getattr(shipping_config, "flex_medio",   6500) if shipping_config else 6500,
        "flex_lejano":  getattr(shipping_config, "flex_lejano",  8500) if shipping_config else 8500,
    }
    costo_acordar = costo_envio_override if costo_envio_override is not None else (
        getattr(shipping_config, "acordar_envio", 9500) if shipping_config else 9500
    )

    neto = calcular_neto_orden(
        order=order,
        shipment=shipment_data,
        access_token=access_token,
        costos_flex=costos_flex,
        costo_acordar=costo_acordar,
        debug=True,
    )

    if not neto.get("valida", True):
        print(f"DEBUG: Orden inválida para calcular neto: {neto.get('motivo')}")
        return None

    shipping_type       = neto["shipping_type"]
    total_a_acreditar   = neto["total_acreditado"]
    ingreso_neto        = neto["ingreso_neto"]
    costo_envio_neto    = neto["costo_envio_neto"]
    bonificacion_flex   = neto["bonificacion_flex"]
    comision_total_neta = neto["comision_ml"]
    costo_fijo_neto     = neto["costo_fijo_neto"]
    financiacion_neta   = neto["financiacion_neta"]
    ingreso_envio_comprador_neto = neto["ingreso_envio_comprador"]

    # Ganancia = Ingreso Neto - Costo Envío - Costo Productos
    ganancia_neta = ingreso_neto - costo_envio_neto - costo_productos_total
    margen_neto   = (ganancia_neta / costo_productos_total * 100) if costo_productos_total > 0 else 0

    print(
        f"DEBUG: Ganancia = {ingreso_neto:.2f} (ingreso neto) "
        f"- {costo_envio_neto:.2f} (envío) "
        f"- {costo_productos_total:.2f} (productos) = {ganancia_neta:.2f}"
    )

    # Valores legacy para compatibilidad con columnas existentes
    precio_total_neto = precio_total_bruto / 1.21

    # --- PASO 5: Retornar resultado ---
    return {
        "shipping_type":    shipping_type,
        "items_detalle":    json.dumps(items_procesados),

        # Total acreditado (calculado por ml_calcular_neto)
        "total_a_acreditar": round(total_a_acreditar, 2),

        # Desglose de cargos (netos s/IVA)
        "precio_total_neto":             round(precio_total_neto, 2),
        "ingreso_envio_comprador_neto":  round(ingreso_envio_comprador_neto, 2),
        "bonificacion_envio_neta":       round(bonificacion_flex, 2),
        "comision_total_neta":           round(comision_total_neta, 2),
        "costo_fijo_neto":               round(costo_fijo_neto, 2),
        "financiacion_neta":             round(financiacion_neta, 2),
        "costo_envio_neto":              round(costo_envio_neto, 2),
        "costo_productos_total":         round(costo_productos_total, 2),

        # Resultado
        "ganancia_neta": round(ganancia_neta, 2),
        "margen_neto":   round(margen_neto, 2),

        # Metadata para movimientos de stock
        "items_procesados": items_procesados,
    }


