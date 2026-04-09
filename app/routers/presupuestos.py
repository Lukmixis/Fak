from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from ..models import Presupuesto, PresupuestoItem, TipoFactura, EstadoPresupuesto
from ..schemas import PresupuestoCreate, PresupuestoResponse

router = APIRouter()

@router.post("/", response_model=PresupuestoResponse)
def crear_presupuesto(presupuesto: PresupuestoCreate, db: Session = Depends(get_db)):
    # Mapeo Enum schemas -> models
    try:
        tipo_fc = TipoFactura(presupuesto.tipo_factura.value)
    except:
        tipo_fc = TipoFactura.B

    nuevo_presupuesto = Presupuesto(
        cliente_id=presupuesto.cliente_id,
        nombre_cliente=presupuesto.nombre_cliente,
        cuit_cliente=presupuesto.cuit_cliente,
        direccion_cliente=presupuesto.direccion_cliente,
        telefono_cliente=presupuesto.telefono_cliente,
        email_cliente=presupuesto.email_cliente,
        tipo_factura=tipo_fc,
        estado=EstadoPresupuesto.BORRADOR,
        subtotal=presupuesto.subtotal,
        descuento_global=0.0,
        costo_envio=presupuesto.costo_envio,
        descripcion_envio=presupuesto.descripcion_envio,
        iva_total=presupuesto.iva_total,
        total=presupuesto.total,
        validez_dias=presupuesto.validez_dias,
        metodo_pago_texto=presupuesto.metodo_pago_texto,
        observaciones=presupuesto.observaciones
    )
    db.add(nuevo_presupuesto)
    db.flush()

    for item in presupuesto.items:
        nuevo_item = PresupuestoItem(
            presupuesto_id=nuevo_presupuesto.id,
            producto_codigo=item.producto_codigo,
            descripcion=item.descripcion,
            cantidad=item.cantidad,
            unidad=item.unidad,
            precio_unitario=item.precio_unitario,
            iva_tasa=item.iva_tasa,
            subtotal=item.subtotal
        )
        db.add(nuevo_item)
    
    db.commit()
    db.refresh(nuevo_presupuesto)
    return nuevo_presupuesto

@router.get("/", response_model=List[PresupuestoResponse])
def listar_presupuestos(db: Session = Depends(get_db)):
    # Retorna los últimos 100 para no saturar
    return db.query(Presupuesto).order_by(Presupuesto.fecha.desc()).limit(100).all()

@router.get("/{id}", response_model=PresupuestoResponse)
def obtener_presupuesto(id: int, db: Session = Depends(get_db)):
    p = db.query(Presupuesto).filter(Presupuesto.id == id).first()
    if not p: raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    return p

@router.delete("/{id}")
def eliminar_presupuesto(id: int, db: Session = Depends(get_db)):
    p = db.query(Presupuesto).filter(Presupuesto.id == id).first()
    if not p: raise HTTPException(status_code=404, detail="Presupuesto no encontrado")
    db.delete(p)
    db.commit()
    return {"message": "Presupuesto eliminado"}

@router.put("/{id}", response_model=PresupuestoResponse)
def actualizar_presupuesto(id: int, presupuesto: PresupuestoCreate, db: Session = Depends(get_db)):
    db_presupuesto = db.query(Presupuesto).filter(Presupuesto.id == id).first()
    if not db_presupuesto:
        raise HTTPException(status_code=404, detail="Presupuesto no encontrado")

    # Mapeo Enum
    try:
        tipo_fc = TipoFactura(presupuesto.tipo_factura.value)
    except:
        tipo_fc = TipoFactura.B

    # Actualizar campos cabecera
    db_presupuesto.cliente_id = presupuesto.cliente_id
    db_presupuesto.nombre_cliente = presupuesto.nombre_cliente
    db_presupuesto.cuit_cliente = presupuesto.cuit_cliente
    db_presupuesto.tipo_factura = tipo_fc
    db_presupuesto.validez_dias = presupuesto.validez_dias
    db_presupuesto.metodo_pago_texto = presupuesto.metodo_pago_texto
    db_presupuesto.observaciones = presupuesto.observaciones
    db_presupuesto.costo_envio = presupuesto.costo_envio
    db_presupuesto.descripcion_envio = presupuesto.descripcion_envio
    db_presupuesto.subtotal = presupuesto.subtotal
    db_presupuesto.iva_total = presupuesto.iva_total
    db_presupuesto.total = presupuesto.total
    
    # Actualizar Items (Borrar y Recrear)
    db.query(PresupuestoItem).filter(PresupuestoItem.presupuesto_id == id).delete()
    
    for item in presupuesto.items:
        nuevo_item = PresupuestoItem(
            presupuesto_id=id,
            producto_codigo=item.producto_codigo,
            descripcion=item.descripcion,
            cantidad=item.cantidad,
            unidad=item.unidad,
            precio_unitario=item.precio_unitario,
            iva_tasa=item.iva_tasa,
            subtotal=item.subtotal
        )
        db.add(nuevo_item)
        
    db.commit()
    db.refresh(db_presupuesto)
    return db_presupuesto
