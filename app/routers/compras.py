"""
CRM Ferronik - Router de Compras
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta

from ..database import get_db
from ..models import (
    Compra, CompraItem, Producto, MovimientoStock, Proveedor,
    TipoCompra, TipoMovimientoStock, MetodoPago, DestinoCaja
)
from ..schemas import CompraCreate, CompraResponse

router = APIRouter()


@router.get("/", response_model=List[CompraResponse])
def listar_compras(
    skip: int = 0,
    limit: int = 100,
    tipo: str = None,
    desde: str = None,
    hasta: str = None,
    db: Session = Depends(get_db)
):
    """Lista compras con filtros opcionales"""
    query = db.query(Compra)
    
    if tipo:
        query = query.filter(Compra.tipo_compra == TipoCompra(tipo))
    
    if desde:
        fecha_desde = datetime.strptime(desde, "%Y-%m-%d")
        query = query.filter(Compra.fecha >= fecha_desde)
    
    if hasta:
        fecha_hasta = datetime.strptime(hasta, "%Y-%m-%d") + timedelta(days=1)
        query = query.filter(Compra.fecha < fecha_hasta)
    
    compras = query.order_by(Compra.fecha.desc()).offset(skip).limit(limit).all()
    
    # Agregar proveedor_tiene_cc a cada compra
    result = []
    for compra in compras:
        compra_dict = {
            "id": compra.id,
            "fecha": compra.fecha,
            "tipo_compra": compra.tipo_compra.value,
            "proveedor_id": compra.proveedor_id,
            "proveedor": compra.proveedor,
            "proveedor_tiene_cc": compra.proveedor_rel.tiene_cc if compra.proveedor_rel else None,
            "tiene_plazo": compra.tiene_plazo,
            "dias_plazo": compra.dias_plazo,
            "fecha_vencimiento": compra.fecha_vencimiento,
            "costo_neto_total": compra.costo_neto_total,
            "porcentaje_retencion_iibb": compra.porcentaje_retencion_iibb,
            "monto_retencion_iibb": compra.monto_retencion_iibb,
            "porcentaje_retencion_iva": compra.porcentaje_retencion_iva,
            "monto_retencion_iva": compra.monto_retencion_iva,
            "iva": compra.iva,
            "costo_total": compra.costo_total,
            "pagada": compra.pagada,
            "fecha_pago": compra.fecha_pago,
            "observaciones": compra.observaciones,
            "items": compra.items,
            "created_at": compra.created_at
        }
        result.append(compra_dict)
    return result


@router.get("/{compra_id}", response_model=CompraResponse)
def obtener_compra(compra_id: int, db: Session = Depends(get_db)):
    """Obtiene una compra por ID"""
    compra = db.query(Compra).filter(Compra.id == compra_id).first()
    if not compra:
        raise HTTPException(status_code=404, detail="Compra no encontrada")
    return compra


@router.post("/", response_model=CompraResponse)
def crear_compra(compra: CompraCreate, db: Session = Depends(get_db)):
    """
    Crea una nueva compra con cálculo automático de IVA (C1), retenciones y stock.
    - C1: Con IVA 21% y retenciones configurables
    - C2: Sin IVA ni retenciones
    Ambos tipos suman stock al inventario.
    """
    # Validar productos existen
    for item in compra.items:
        producto = db.query(Producto).filter(Producto.codigo == item.producto_codigo).first()
        if not producto:
            raise HTTPException(status_code=404, detail=f"Producto {item.producto_codigo} no encontrado")
    
    # Validar proveedor si se especifica
    db_proveedor = None
    if compra.proveedor_id:
        db_proveedor = db.query(Proveedor).filter(Proveedor.id == compra.proveedor_id).first()
        if not db_proveedor:
            raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    
    # Calcular fecha de vencimiento si tiene plazo
    fecha_vencimiento = None
    if compra.tiene_plazo and compra.dias_plazo:
        fecha_vencimiento = datetime.now() + timedelta(days=compra.dias_plazo)
    
    # Determinar nombre proveedor
    nombre_proveedor = db_proveedor.razon_social if db_proveedor else compra.proveedor
    
    # Crear compra
    db_compra = Compra(
        tipo_compra=TipoCompra(compra.tipo_compra.value),
        proveedor_id=compra.proveedor_id,
        proveedor=nombre_proveedor,
        tiene_plazo=compra.tiene_plazo,
        dias_plazo=compra.dias_plazo,
        fecha_vencimiento=fecha_vencimiento,
        porcentaje_retencion_iibb=compra.porcentaje_retencion_iibb if compra.tipo_compra.value == "c1" else 0,
        porcentaje_retencion_iva=compra.porcentaje_retencion_iva if compra.tipo_compra.value == "c1" else 0,
        observaciones=compra.observaciones,
        # Nuevos campos
        metodo_pago=MetodoPago(compra.metodo_pago.value) if compra.metodo_pago else None,
        destino_caja=DestinoCaja(compra.destino_caja.value) if compra.destino_caja else None
    )
    db.add(db_compra)
    db.flush()  # Para obtener el ID
    
    # Crear items y calcular totales
    costo_neto_total = 0
    
    for item in compra.items:
        costo_total_neto = item.cantidad * item.factor * item.costo_unitario_neto
        costo_neto_total += costo_total_neto
        
        db_item = CompraItem(
            compra_id=db_compra.id,
            producto_codigo=item.producto_codigo,
            cantidad=item.cantidad,
            unidad=item.unidad,
            factor=item.factor,
            costo_unitario_neto=item.costo_unitario_neto,
            costo_total_neto=costo_total_neto
        )
        db.add(db_item)
        
        # Crear movimiento de stock (ENTRADA)
        cantidad_stock = item.cantidad * item.factor  # Convertir a unidad preferente
        db_movimiento = MovimientoStock(
            producto_codigo=item.producto_codigo,
            tipo=TipoMovimientoStock.ENTRADA,
            cantidad=cantidad_stock,
            motivo=f"Compra #{db_compra.id} - {nombre_proveedor}"
        )
        db.add(db_movimiento)
    
    # Calcular montos según tipo
    db_compra.costo_neto_total = costo_neto_total
    
    if compra.tipo_compra.value == "c1":
        # C1: Con IVA y retenciones (IIBB e IVA)
        db_compra.iva = costo_neto_total * 0.21
        db_compra.monto_retencion_iibb = costo_neto_total * (compra.porcentaje_retencion_iibb / 100)
        db_compra.monto_retencion_iva = costo_neto_total * (compra.porcentaje_retencion_iva / 100)
        total_retenciones = db_compra.monto_retencion_iibb + db_compra.monto_retencion_iva
        db_compra.costo_total = costo_neto_total + db_compra.iva - total_retenciones
    else:
        # C2: Sin IVA
        db_compra.iva = 0
        db_compra.monto_retencion_iibb = 0
        db_compra.monto_retencion_iva = 0
        db_compra.costo_total = costo_neto_total
    
    # Actualizar saldo del proveedor
    # - CC: SIEMPRE suma al saldo_cc (se paga con transferencias)
    # - No CC: Solo suma a saldo_facturas_impagas si tiene_plazo (a crédito)
    if db_proveedor:
        if db_proveedor.tiene_cc:
            # Proveedor con CC: siempre suma a la cuenta corriente
            db_proveedor.saldo_cc += db_compra.costo_total
            # La compra queda como pagada=False porque se debe en CC
        elif compra.tiene_plazo:
            # Proveedor sin CC y a plazo: suma a facturas impagas
            db_proveedor.saldo_facturas_impagas += db_compra.costo_total
            # Queda pagada=False
        else:
            # Sin CC y Sin Plazo -> PAGO INMEDIATO (Contado)
            # Se marca pagada y se descuenta de caja inmediatamente (por metodo_pago)
            db_compra.pagada = True
            db_compra.fecha_pago = datetime.now()
            # No se suma a ninguna deuda
            # El flujo de caja lo detectará por db_compra.pagada = True y metodo_pago
    
    db.commit()
    db.refresh(db_compra)
    return db_compra


@router.delete("/{compra_id}")
def eliminar_compra(compra_id: int, db: Session = Depends(get_db)):
    """Elimina una compra y revierte el stock"""
    compra = db.query(Compra).filter(Compra.id == compra_id).first()
    if not compra:
        raise HTTPException(status_code=404, detail="Compra no encontrada")
    
    # Revertir stock (crear movimientos de salida)
    for item in compra.items:
        cantidad_stock = item.cantidad * item.factor
        db_movimiento = MovimientoStock(
            producto_codigo=item.producto_codigo,
            tipo=TipoMovimientoStock.SALIDA,
            cantidad=cantidad_stock,
            motivo=f"Anulación Compra #{compra_id}"
        )
        db.add(db_movimiento)
    
    # Revertir saldo del proveedor
    # - CC: SIEMPRE revertir (porque siempre se suma al crear)
    # - No CC: Solo revertir si tenía plazo Y no estaba pagada
    if compra.proveedor_id:
        db_proveedor = db.query(Proveedor).filter(Proveedor.id == compra.proveedor_id).first()
        if db_proveedor:
            if db_proveedor.tiene_cc:
                # CC: siempre revertir
                db_proveedor.saldo_cc -= compra.costo_total
            elif compra.tiene_plazo and not compra.pagada:
                # No CC: solo si tenía plazo y no estaba pagada
                db_proveedor.saldo_facturas_impagas -= compra.costo_total
    
    db.delete(compra)
    db.commit()
    return {"message": f"Compra #{compra_id} eliminada y stock revertido"}


from pydantic import BaseModel

class PagarCompraSchema(BaseModel):
    metodo_pago: MetodoPago
    destino_caja: Optional[DestinoCaja] = None

@router.post("/{compra_id}/pagar")
def marcar_compra_pagada(compra_id: int, datos_pago: PagarCompraSchema, db: Session = Depends(get_db)):
    """Marca una compra como pagada y actualiza el saldo del proveedor"""
    compra = db.query(Compra).filter(Compra.id == compra_id).first()
    if not compra:
        raise HTTPException(status_code=404, detail="Compra no encontrada")
    
    if compra.pagada:
        raise HTTPException(status_code=400, detail="La compra ya estaba pagada")
    
    # Marcar como pagada
    compra.pagada = True
    compra.fecha_pago = datetime.now()
    compra.metodo_pago = datos_pago.metodo_pago
    compra.destino_caja = datos_pago.destino_caja
    
    # Reducir saldo del proveedor (ya que se pagó)
    if compra.proveedor_id:
        db_proveedor = db.query(Proveedor).filter(Proveedor.id == compra.proveedor_id).first()
        if db_proveedor:
            if db_proveedor.tiene_cc:
                # Si tiene CC, el pago debería haber sido via MovimientoProveedorCC, no via "Marcar Pagada"
                # Pero si el usuario insiste, bajamos deuda CC.
                # Idealmente, compras CC se pagan con el módulo de pagos CC.
                db_proveedor.saldo_cc -= compra.costo_total
            else:
                db_proveedor.saldo_facturas_impagas -= compra.costo_total
    
    db.commit()
    return {
        "message": f"Compra #{compra_id} marcada como pagada",
        "fecha_pago": compra.fecha_pago
    }


@router.put("/{compra_id}", response_model=CompraResponse)
def actualizar_compra(compra_id: int, compra_update: CompraCreate, db: Session = Depends(get_db)):
    """
    Actualiza una compra existente.
    Revierte el stock anterior y aplica el nuevo.
    """
    db_compra = db.query(Compra).filter(Compra.id == compra_id).first()
    if not db_compra:
        raise HTTPException(status_code=404, detail="Compra no encontrada")
    
    # Validar productos existen
    for item in compra_update.items:
        producto = db.query(Producto).filter(Producto.codigo == item.producto_codigo).first()
        if not producto:
            raise HTTPException(status_code=404, detail=f"Producto {item.producto_codigo} no encontrado")
    
    # Revertir stock anterior (crear movimientos de salida)
    for item in db_compra.items:
        cantidad_stock = item.cantidad * item.factor
        db_movimiento = MovimientoStock(
            producto_codigo=item.producto_codigo,
            tipo=TipoMovimientoStock.SALIDA,
            cantidad=cantidad_stock,
            motivo=f"Edición Compra #{compra_id} - Reversión"
        )
        db.add(db_movimiento)
    
    # Eliminar items anteriores
    for item in db_compra.items:
        db.delete(item)
    
    # Actualizar datos de la compra
    fecha_vencimiento = None
    if compra_update.tiene_plazo and compra_update.dias_plazo:
        fecha_vencimiento = db_compra.fecha + timedelta(days=compra_update.dias_plazo)
    
    db_compra.tipo_compra = TipoCompra(compra_update.tipo_compra.value)
    db_compra.proveedor = compra_update.proveedor
    db_compra.tiene_plazo = compra_update.tiene_plazo
    db_compra.dias_plazo = compra_update.dias_plazo
    db_compra.fecha_vencimiento = fecha_vencimiento
    db_compra.porcentaje_retencion_iibb = compra_update.porcentaje_retencion_iibb if compra_update.tipo_compra.value == "c1" else 0
    db_compra.porcentaje_retencion_iva = compra_update.porcentaje_retencion_iva if compra_update.tipo_compra.value == "c1" else 0
    db_compra.observaciones = compra_update.observaciones
    # Update nuevos
    db_compra.metodo_pago = MetodoPago(compra_update.metodo_pago.value) if compra_update.metodo_pago else None
    db_compra.destino_caja = DestinoCaja(compra_update.destino_caja.value) if compra_update.destino_caja else None
    
    # Crear nuevos items y calcular totales
    costo_neto_total = 0
    
    for item in compra_update.items:
        costo_total_neto = item.cantidad * item.factor * item.costo_unitario_neto
        costo_neto_total += costo_total_neto
        
        db_item = CompraItem(
            compra_id=db_compra.id,
            producto_codigo=item.producto_codigo,
            cantidad=item.cantidad,
            unidad=item.unidad,
            factor=item.factor,
            costo_unitario_neto=item.costo_unitario_neto,
            costo_total_neto=costo_total_neto
        )
        db.add(db_item)
        
        # Crear nuevo movimiento de stock (ENTRADA)
        cantidad_stock = item.cantidad * item.factor
        db_movimiento = MovimientoStock(
            producto_codigo=item.producto_codigo,
            tipo=TipoMovimientoStock.ENTRADA,
            cantidad=cantidad_stock,
            motivo=f"Edición Compra #{compra_id} - {compra_update.proveedor}"
        )
        db.add(db_movimiento)
    
    # Recalcular montos según tipo
    db_compra.costo_neto_total = costo_neto_total
    
    if compra_update.tipo_compra.value == "c1":
        db_compra.iva = costo_neto_total * 0.21
        db_compra.monto_retencion_iibb = costo_neto_total * (compra_update.porcentaje_retencion_iibb / 100)
        db_compra.monto_retencion_iva = costo_neto_total * (compra_update.porcentaje_retencion_iva / 100)
        total_retenciones = db_compra.monto_retencion_iibb + db_compra.monto_retencion_iva
        db_compra.costo_total = costo_neto_total + db_compra.iva - total_retenciones
    else:
        db_compra.iva = 0
        db_compra.monto_retencion_iibb = 0
        db_compra.monto_retencion_iva = 0
        db_compra.costo_total = costo_neto_total
    
    db.commit()
    db.refresh(db_compra)
    return db_compra


# ============================================================
# RESUMEN
# ============================================================

@router.get("/resumen/periodo")
def resumen_compras_periodo(
    desde: str = None,
    hasta: str = None,
    db: Session = Depends(get_db)
):
    """Resumen de compras en un período"""
    query = db.query(Compra)
    
    if desde:
        fecha_desde = datetime.strptime(desde, "%Y-%m-%d")
        query = query.filter(Compra.fecha >= fecha_desde)
    
    if hasta:
        fecha_hasta = datetime.strptime(hasta, "%Y-%m-%d") + timedelta(days=1)
        query = query.filter(Compra.fecha < fecha_hasta)
    
    compras = query.all()
    
    total_c1 = sum(c.costo_total for c in compras if c.tipo_compra == TipoCompra.C1)
    total_c2 = sum(c.costo_total for c in compras if c.tipo_compra == TipoCompra.C2)
    total_iva = sum(c.iva for c in compras)
    total_retenciones_iibb = sum(c.monto_retencion_iibb for c in compras)
    total_retenciones_iva = sum(c.monto_retencion_iva for c in compras)
    
    return {
        "total_compras": len(compras),
        "compras_c1": sum(1 for c in compras if c.tipo_compra == TipoCompra.C1),
        "compras_c2": sum(1 for c in compras if c.tipo_compra == TipoCompra.C2),
        "total_c1": total_c1,
        "total_c2": total_c2,
        "total_general": total_c1 + total_c2,
        "iva_credito_fiscal": total_iva,
        "retenciones_iibb": total_retenciones_iibb,
        "retenciones_iva": total_retenciones_iva,
        "retenciones_total": total_retenciones_iibb + total_retenciones_iva
    }
