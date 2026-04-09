"""
CRM Ferronik - Router de Ventas
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta

from ..database import get_db
from ..models import (
    Venta, VentaItem, Producto, MovimientoStock, MovimientoCuentaCorriente,
    TipoVenta, TipoFactura, TipoMovimientoStock, TipoMovimientoCC,
    MetodoPago, EstadoEntrega, EstadoPago, EstadoCheque, Cheque, DestinoCaja,
    Vendedor, MovimientoComision, TipoMovimientoComision, Proveedor, MovimientoProveedorCC,
    TipoMovimientoProveedorCC
)
from ..schemas import VentaCreate, VentaResponse
from ..calculos_iva import calcular_venta

router = APIRouter()


@router.get("/", response_model=List[VentaResponse])
def listar_ventas(
    skip: int = 0, 
    limit: int = 100,
    tipo: str = None,
    desde: str = None,
    hasta: str = None,
    db: Session = Depends(get_db)
):
    """Lista ventas con filtros opcionales"""
    query = db.query(Venta)
    
    if tipo:
        try:
            query = query.filter(Venta.tipo_venta == TipoVenta(tipo))
        except ValueError:
            return []
    
    if desde:
        fecha_desde = datetime.fromisoformat(desde)
        query = query.filter(Venta.fecha >= fecha_desde)
    
    if hasta:
        fecha_hasta = datetime.fromisoformat(hasta)
        query = query.filter(Venta.fecha <= fecha_hasta)
    
    return query.order_by(Venta.fecha.desc()).offset(skip).limit(limit).all()


@router.get("/ultimo-precio")
def obtener_ultimo_precio(cliente_id: int, producto_codigo: str, db: Session = Depends(get_db)):
    """Obtiene el último precio que un cliente pagó por un producto"""
    last_item = db.query(VentaItem).join(Venta).filter(
        Venta.cliente_id == cliente_id,
        VentaItem.producto_codigo == producto_codigo
    ).order_by(Venta.fecha.desc()).first()
    
    if last_item:
        return {
            "precio": last_item.precio_unitario, 
            "fecha": last_item.venta.fecha,
            "unidad": last_item.unidad
        }
    return {"precio": None}


@router.get("/{venta_id}", response_model=VentaResponse)
def obtener_venta(venta_id: int, db: Session = Depends(get_db)):
    """Obtiene una venta por ID"""
    venta = db.query(Venta).filter(Venta.id == venta_id).first()
    if not venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    return venta


@router.post("/", response_model=VentaResponse)
def crear_venta(venta: VentaCreate, db: Session = Depends(get_db)):
    """
    Crea una nueva venta con calculo automatico de IVA, Ganancia, Stock y Cuenta Corriente.
    """
    
    # Validar Cliente para CC
    if venta.metodo_pago.value == "cuenta_corriente" and not venta.cliente_id:
        raise HTTPException(status_code=400, detail="Venta en Cuenta Corriente requiere seleccionar un Cliente")

    # Calcular costo total de productos
    costo_total = 0
    for item in venta.items:
        producto = db.query(Producto).filter(Producto.codigo == item.producto_codigo).first()
        if not producto:
            raise HTTPException(status_code=404, detail=f"Producto {item.producto_codigo} no encontrado")
        
        # LÓGICA MEJORADA DE CONVERSIÓN DE UNIDADES
        # Normalizar unidades
        unidad_venta = (item.unidad or "").lower().strip()
        unidad_base = (producto.unidad_preferente or "un").lower().strip()
        unidad_alt = (producto.unidad_alternativa or "").lower().strip()
        
        # Variantes comunes de cada unidad
        unidades_sinonimos = {
            "unidad": ["un", "unidad", "unidades", "u", "pz", "pieza", "piezas"],
            "metro": ["mts", "metros", "metro", "m", "mt"],
            "kg": ["kg", "kilogramo", "kilogramos", "kilo", "kilos"],
            "litro": ["lt", "litros", "litro", "lts", "l"]
        }
        
        def normalizar_unidad(unidad):
            """Normaliza una unidad a su forma canónica"""
            u = unidad.lower().strip()
            for cano, sins in unidades_sinonimos.items():
                if u in sins:
                    return cano
            return u
        
        unidad_venta_norm = normalizar_unidad(unidad_venta)
        unidad_base_norm = normalizar_unidad(unidad_base)
        unidad_alt_norm = normalizar_unidad(unidad_alt) if unidad_alt else None
        
        # Determinar el factor a aplicar
        factor = 1.0
        
        if unidad_alt_norm and producto.factor_conversion:
            # Si está vendiendo en la unidad ALTERNATIVA
            if unidad_venta_norm == unidad_alt_norm:
                factor = producto.factor_conversion
            # Si está vendiendo en la unidad BASE (preferente)
            elif unidad_venta_norm == unidad_base_norm:
                factor = 1.0
            # Si no coincide con ninguna, intentar matchear por sinónimos comunes
            elif unidad_venta in unidades_sinonimos.get(unidad_alt_norm, []):
                factor = producto.factor_conversion
        
        costo_real = producto.costo_neto * item.cantidad * factor
        costo_total += costo_real

    
    # Envío mostrador: sumar al monto ingresado y al costo
    envio_cobrado = venta.envio_cobrado or 0
    envio_costo = venta.envio_costo or 0
    monto_con_envio = venta.monto_ingresado + envio_cobrado
    costo_total += envio_costo
    
    # Determinar tipo de factura
    tipo_factura_str = venta.tipo_factura.value if venta.tipo_factura else "sin_factura"
    
    # Calcular montos segun tipo de venta
    calculo = calcular_venta(
        tipo_venta=venta.tipo_venta.value,
        tipo_factura=tipo_factura_str,
        monto=monto_con_envio,
        costo_producto_neto=costo_total,
        comision_ml=venta.ml_comision or 0,
        envio=venta.ml_envio or 0
    )
    
    # Si paga con cheque, crear el cheque primero
    cheque_id = None
    if venta.metodo_pago.value == "cheque":
        if not all([venta.cheque_numero, venta.cheque_cuit_emisor, venta.cheque_banco, 
                    venta.cheque_fecha_emision, venta.cheque_fecha_cobro]):
            raise HTTPException(
                status_code=400, 
                detail="Para pago con cheque se requieren todos los datos: numero, cuit, banco, fechas"
            )
        
        db_cheque = Cheque(
            numero=venta.cheque_numero,
            cuit_emisor=venta.cheque_cuit_emisor,
            banco=venta.cheque_banco,
            fecha_emision=venta.cheque_fecha_emision,
            fecha_cobro=venta.cheque_fecha_cobro,
            monto=calculo["total"],
            cliente_id=venta.cliente_id,
            estado=EstadoCheque.PENDIENTE
        )
        db.add(db_cheque)
        db.flush()
        cheque_id = db_cheque.id
    
    # CALCULO DE COMISIONES
    monto_comision = 0.0
    if venta.vendedor_id and venta.comision_porcentaje and venta.comision_porcentaje > 0:
        base_comisionable = 0.0
        # Regla: Factura A -> Neto (calculado previamente)
        # Regla: Factura B -> Total / 1.21
        # Regla: Sin IVA / Otro -> Total / 1.105
        
        if venta.tipo_factura == TipoFactura.A:
             base_comisionable = calculo["neto"] 
        elif venta.tipo_factura == TipoFactura.B:
             base_comisionable = calculo["total"] / 1.21
        else: 
             base_comisionable = calculo["total"] / 1.105
             
        monto_comision = base_comisionable * (venta.comision_porcentaje / 100.0)

    # Determinar Estado de Pago
    estado_pago = EstadoPago.PAGADO
    if venta.metodo_pago.value == "cuenta_corriente":
        estado_pago = EstadoPago.PENDIENTE

    # Crear la venta
    db_venta = Venta(
        tipo_venta=TipoVenta(venta.tipo_venta.value),
        tipo_factura=TipoFactura(tipo_factura_str) if tipo_factura_str != "sin_factura" else None,
        cliente_id=venta.cliente_id,
        cliente_snapshot=venta.cliente_snapshot,
        monto_ingresado=venta.monto_ingresado,
        neto=calculo["neto"],
        iva=calculo["iva"],
        total=calculo["total"],
        costo_total=costo_total,
        ganancia_neta=calculo["ganancia_neta"],
        iva_debito=calculo["iva_debito"],
        iva_credito=calculo["iva_credito"],
        metodo_pago=MetodoPago(venta.metodo_pago.value),
        destino_caja=DestinoCaja(venta.destino_caja.value) if venta.destino_caja else None,
        estado_pago=estado_pago,
        entregado=EstadoEntrega(venta.entregado.value),
        cheque_id=cheque_id,
        ml_order_id=venta.ml_order_id,
        ml_comision=venta.ml_comision or 0,
        ml_envio=venta.ml_envio or 0,
        envio_cobrado=envio_cobrado,
        envio_costo=envio_costo,
        observaciones=venta.observaciones,
        
        # Guardar info vendedor
        vendedor_id=venta.vendedor_id,
        comision_porcentaje=venta.comision_porcentaje,
        comision_monto=monto_comision,
        proveedor_id=venta.proveedor_id
    )
    db.add(db_venta)
    db.flush()  # Para obtener el ID
    
    # 2. Registrar Generación de Deuda de Comisión (Si hay monto > 0)
    if monto_comision > 0 and venta.vendedor_id:
        mov_comision = MovimientoComision(
            vendedor_id=venta.vendedor_id,
            venta_id=db_venta.id,
            tipo=TipoMovimientoComision.HABER, # Haber = Genera Credito a favor del vendedor (La empresa DEBE pagarle)
            monto=monto_comision,
            descripcion=f"Comisión Venta #{db_venta.id} ({venta.comision_porcentaje}%)"
        )
        db.add(mov_comision)
    
    # Si es CC, registrar deuda en MovimientoCuentaCorriente
    if estado_pago == EstadoPago.PENDIENTE:
        mov_cc = MovimientoCuentaCorriente(
            cliente_id=venta.cliente_id,
            tipo=TipoMovimientoCC.DEBE, # Genera Deuda
            monto=calculo["total"],
            descripcion=f"Compra Venta #{db_venta.id}",
            venta_id=db_venta.id
        )
        db.add(mov_cc)
    
    # 2. 3. Si el Destino de Fondos es PROVEEDOR, registrar pago al proveedor (HABER)
    # Comparar por valor para asegurar compatibilidad entre Schema Enum y Model Enum
    if venta.destino_caja and venta.destino_caja.value == DestinoCaja.PROVEEDOR.value:
        if not venta.proveedor_id:
             raise HTTPException(status_code=400, detail="Debe seleccionar un proveedor si el destino de fondos es Proveedor")
        
        proveedor = db.query(Proveedor).filter(Proveedor.id == venta.proveedor_id).first()
        if not proveedor:
             raise HTTPException(status_code=404, detail="Proveedor no encontrado")    
             
        # Reducir saldo CC del proveedor (o aumentar a favor)
        # HABER en Proveedor = Pago que hacemos = baja deuda
        # No se toca MovimientoCaja, porque el dinero fue directo del cliente al proveedor
        
        mov_prov = MovimientoProveedorCC(
            proveedor_id=proveedor.id,
            tipo=TipoMovimientoProveedorCC.HABER,
            monto=calculo["total"],
            descripcion=f"Cobro directo Venta #{db_venta.id} (Cliente #{venta.cliente_id or 'CF'})",
            metodo_pago=MetodoPago.TRANSFERENCIA, # Asumimos transf
            destino_caja=None
        )
        # Actualizar saldo cache si se usa
        proveedor.saldo_cc -= calculo["total"]
        
        db.add(mov_prov)
    
    # Crear items de venta y registrar salida de stock
    for item in venta.items:
        producto = db.query(Producto).filter(Producto.codigo == item.producto_codigo).first()
        
        # Determinar cantidad entregada
        # Si la venta está marcada como ENTREGADA, se entrega todo.
        # Si es PENDIENTE (Acopio), se entrega 0 inicial.
        cant_entregada = item.cantidad if venta.entregado.value == "entregado" else 0.0

        # Crear item
        db_item = VentaItem(
            venta_id=db_venta.id,
            producto_codigo=item.producto_codigo,
            cantidad=item.cantidad,
            cantidad_entregada=cant_entregada,
            precio_unitario=item.precio_unitario,
            costo_unitario=producto.costo_neto,
            unidad=item.unidad,
            factor=item.factor or 1.0
        )
        db.add(db_item)
        
        # Calcular factor real para descuento de stock
        # IMPORTANTE: Usar la misma lógica de normalización que en el cálculo de costos
        unidad_venta = (item.unidad or "").lower().strip()
        unidad_base = (producto.unidad_preferente or "un").lower().strip()
        unidad_alt = (producto.unidad_alternativa or "").lower().strip()
        
        # Variantes comunes de cada unidad
        unidades_sinonimos = {
            "unidad": ["un", "unidad", "unidades", "u", "pz", "pieza", "piezas"],
            "metro": ["mts", "metros", "metro", "m", "mt"],
            "kg": ["kg", "kilogramo", "kilogramos", "kilo", "kilos"],
            "litro": ["lt", "litros", "litro", "lts", "l"]
        }
        
        def normalizar_unidad(unidad):
            """Normaliza una unidad a su forma canónica"""
            u = unidad.lower().strip()
            for cano, sins in unidades_sinonimos.items():
                if u in sins:
                    return cano
            return u
        
        unidad_venta_norm = normalizar_unidad(unidad_venta)
        unidad_base_norm = normalizar_unidad(unidad_base)
        unidad_alt_norm = normalizar_unidad(unidad_alt) if unidad_alt else None
        
        factor_stock = 1.0
        
        # LÓGICA CORRECTA:
        # Si vendo en unidad ALTERNATIVA (metros), el factor indica cuántas unidades BASE descuento
        # Ej: Vendo 10 metros, factor=0.04 -> Descuento 10 × 0.04 = 0.4 unidades del stock
        if unidad_alt_norm and producto.factor_conversion:
            if unidad_venta_norm == unidad_alt_norm:
                # Vendiendo en unidad alternativa: aplicar factor
                factor_stock = producto.factor_conversion
            elif unidad_venta_norm == unidad_base_norm:
                # Vendiendo en unidad base: sin conversión
                factor_stock = 1.0
        
        cantidad_a_descontar = item.cantidad * factor_stock

        # Registrar salida de stock
        mov_stock = MovimientoStock(
            producto_codigo=item.producto_codigo,
            tipo=TipoMovimientoStock.SALIDA,
            cantidad=cantidad_a_descontar,
            motivo=f"Venta #{db_venta.id} ({item.cantidad} {item.unidad})"
        )
        db.add(mov_stock)
    
    db.commit()
    db.refresh(db_venta)
    return db_venta


@router.delete("/{venta_id}")
def eliminar_venta(venta_id: int, db: Session = Depends(get_db)):
    """Elimina una venta (y revierte el stock)"""
    venta = db.query(Venta).filter(Venta.id == venta_id).first()
    if not venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")
    
    # Revertir stock (agregar entrada)
    for item in venta.items:
        producto = db.query(Producto).filter(Producto.codigo == item.producto_codigo).first()
        
        # Calcular factor real para reposición de stock
        unidad_venta = (item.unidad or "").lower().strip()
        unidad_base = (producto.unidad_preferente or "un").lower().strip() if producto else "un"
        
        factor_stock = 1.0
        
        es_venta_unidad = unidad_venta in ["un", "unidad", "unidades", "u", "pz", "pieza"]
        es_stock_divisible = unidad_base in ["kg", "kilogramos", "kilo", "mts", "metros", "m", "lt", "litros"]
        
        if producto and es_venta_unidad and es_stock_divisible:
             if producto.factor_conversion and producto.factor_conversion > 0:
                 factor_stock = producto.factor_conversion

        mov_stock = MovimientoStock(
            producto_codigo=item.producto_codigo,
            tipo=TipoMovimientoStock.ENTRADA,
            cantidad=item.cantidad * factor_stock,
            motivo=f"Anulación Venta #{venta.id}"
        )
        db.add(mov_stock)
    
    # Eliminar movimientos de Cuenta Corriente asociados (Cascada manual si no está en modelo)
    # SQLAlchemy cascade puede encargarse si está configurado, pero por seguridad:
    movs_cc = db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.venta_id == venta_id).all()
    for m in movs_cc:
        db.delete(m)

    # Eliminar movimientos de Proveedor asociados (por descripción, ya que no hay FK directa aun)
    movs_prov = db.query(MovimientoProveedorCC).filter(
        MovimientoProveedorCC.descripcion.like(f"%Venta #{venta.id}%")
    ).all()
    for m in movs_prov:
        # Revertir saldo del proveedor
        prov = db.query(Proveedor).filter(Proveedor.id == m.proveedor_id).first()
        if prov:
            # Si era HABER (pago), al eliminarlo debemos sumar (devolver deuda)
            # Saldo = Compras - Pagos. Si eliminamos Pago, Saldo aumenta.
            if m.tipo == TipoMovimientoProveedorCC.HABER:
                prov.saldo_cc += m.monto
            elif m.tipo == TipoMovimientoProveedorCC.DEBE:
                prov.saldo_cc -= m.monto
        db.delete(m)

    # Eliminar movimientos de Comision asociados
    movs_com = db.query(MovimientoComision).filter(MovimientoComision.venta_id == venta_id).all()
    for m in movs_com:
        db.delete(m)

    db.delete(venta)
    db.commit()
    return {"message": "Venta eliminada y stock revertido"}


@router.put("/{venta_id}", response_model=VentaResponse)
def actualizar_venta(venta_id: int, venta_update: VentaCreate, db: Session = Depends(get_db)):
    """
    Actualiza una venta existente.
    NOTA: La edición compleja de items recalcula stock.
    Si cambia de CC a Contado, hay que ajustar CC.
    """
    db_venta = db.query(Venta).filter(Venta.id == venta_id).first()
    if not db_venta:
        raise HTTPException(status_code=404, detail="Venta no encontrada")

    # 1. Revertir stock de items actuales
    for item in db_venta.items:
        mov_stock = MovimientoStock(
            producto_codigo=item.producto_codigo,
            tipo=TipoMovimientoStock.ENTRADA,
            cantidad=item.cantidad * (item.factor or 1.0),
            motivo=f"Edición venta #{venta_id} (Reversión)"
        )
        db.add(mov_stock)
    
    # Eliminar items antiguos
    for item in db_venta.items:
        db.delete(item)
    
    # 2. Actualizar datos de cabecera
    # db_venta.fecha = datetime.now() # Opcional actualizar fecha
    db_venta.tipo_venta = TipoVenta(venta_update.tipo_venta.value)
    
    tipo_factura_str = venta_update.tipo_factura.value if venta_update.tipo_factura else "sin_factura"
    db_venta.tipo_factura = TipoFactura(tipo_factura_str) if tipo_factura_str != "sin_factura" else None
    
    db_venta.cliente_id = venta_update.cliente_id
    db_venta.cliente_snapshot = venta_update.cliente_snapshot
    db_venta.metodo_pago = MetodoPago(venta_update.metodo_pago.value)
    db_venta.destino_caja = DestinoCaja(venta_update.destino_caja.value) if venta_update.destino_caja else None
    
    # Recalcular estados
    db_venta.estado_pago = EstadoPago.PAGADO
    if venta_update.metodo_pago.value == "cuenta_corriente":
         db_venta.estado_pago = EstadoPago.PENDIENTE

    db_venta.entregado = EstadoEntrega(venta_update.entregado.value)
    db_venta.ml_order_id = venta_update.ml_order_id
    db_venta.observaciones = venta_update.observaciones

    # 3. Procesar nuevos items
    costo_total = 0
    nuevos_items = []
    
    # Envío mostrador
    envio_cobrado = venta_update.envio_cobrado or 0
    envio_costo = venta_update.envio_costo or 0
    
    for item_data in venta_update.items:
        producto = db.query(Producto).filter(Producto.codigo == item_data.producto_codigo).first()
        if not producto:
             raise HTTPException(status_code=404, detail=f"Producto {item_data.producto_codigo} no encontrado")
        
        factor = item_data.factor or 1.0
        cantidad_real = item_data.cantidad * factor
        costo_total += producto.costo_neto * cantidad_real
        
        cant_entregada = item_data.cantidad if venta_update.entregado.value == "entregado" else 0.0

        nuevo_item = VentaItem(
            venta_id=venta_id,
            producto_codigo=item_data.producto_codigo,
            cantidad=item_data.cantidad,
            cantidad_entregada=cant_entregada,
            unidad=item_data.unidad,
            factor=item_data.factor,
            precio_unitario=item_data.precio_unitario,
            costo_unitario=producto.costo_neto
        )
        nuevos_items.append(nuevo_item)
        
        # Descontar stock (Salida)
        mov_stock_salida = MovimientoStock(
            producto_codigo=item_data.producto_codigo,
            tipo=TipoMovimientoStock.SALIDA,
            cantidad=cantidad_real,
            motivo=f"Edición venta #{venta_id} (Nuevo item)"
        )
        db.add(mov_stock_salida)
    
    db.add_all(nuevos_items)

    # 4. Recalcular Totales
    costo_total += envio_costo
    monto_con_envio = venta_update.monto_ingresado + envio_cobrado
    calculo = calcular_venta(
        tipo_venta=venta_update.tipo_venta.value,
        tipo_factura=tipo_factura_str,
        monto=monto_con_envio,
        costo_producto_neto=costo_total,
        comision_ml=venta_update.ml_comision or 0,
        envio=venta_update.ml_envio or 0
    )
    
    db_venta.monto_ingresado = calculo["monto_ingresado"]
    db_venta.neto = calculo["neto"]
    db_venta.iva = calculo["iva"]
    db_venta.total = calculo["total"]
    db_venta.costo_total = calculo["costo_producto"]
    db_venta.ganancia_neta = calculo["ganancia_neta"]
    db_venta.iva_debito = calculo["iva_debito"]
    db_venta.iva_credito = calculo["iva_credito"]
    db_venta.envio_cobrado = envio_cobrado
    db_venta.envio_costo = envio_costo
    
    # 5. ACTUALIZAR CUENTA CORRIENTE
    # Borrar movimiento anterior si existia
    db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.venta_id == venta_id).delete()
    
    # Si ahora es CC, crear movimiento nuevo
    if db_venta.estado_pago == EstadoPago.PENDIENTE:
         mov_cc = MovimientoCuentaCorriente(
            cliente_id=db_venta.cliente_id,
            tipo=TipoMovimientoCC.DEBE, 
            monto=calculo["total"],
            descripcion=f"Compra Venta #{db_venta.id} (Editada)",
            venta_id=db_venta.id
        )
         db.add(mov_cc)

    db.commit()
    db.refresh(db_venta)
    return db_venta


# ============================================================
# VENTAS DEL DÍA
# ============================================================

@router.get("/hoy/resumen")
def resumen_ventas_hoy(db: Session = Depends(get_db)):
    """Resumen de ventas del día"""
    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    manana = hoy + timedelta(days=1)
    
    ventas = db.query(Venta).filter(
        Venta.fecha >= hoy,
        Venta.fecha < manana
    ).all()
    
    return {
        "fecha": hoy.strftime("%Y-%m-%d"),
        "cantidad_ventas": len(ventas),
        "total_facturado": sum(v.total for v in ventas),
        "total_neto": sum(v.neto for v in ventas),
        "ganancia_neta": sum(v.ganancia_neta for v in ventas),
        "por_tipo": {
            "mercadolibre": len([v for v in ventas if v.tipo_venta == TipoVenta.MERCADOLIBRE]),
            "mostrador_iva": len([v for v in ventas if v.tipo_venta == TipoVenta.MOSTRADOR_IVA]),
            "mostrador_sin_iva": len([v for v in ventas if v.tipo_venta == TipoVenta.MOSTRADOR_SIN_IVA])
        }
    }
