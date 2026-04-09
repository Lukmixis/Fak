"""
CRM Ferronik - Router de Cheques (Chequera)
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from ..database import get_db
from ..models import Cheque, Cliente, EstadoCheque, MovimientoCuentaCorriente, TipoMovimientoCC
from ..schemas import ChequeCreate, ChequeResponse, ChequeUpdateEstado

router = APIRouter()


@router.get("/", response_model=List[ChequeResponse])
def listar_cheques(
    estado: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Lista todos los cheques, opcionalmente filtrados por estado"""
    query = db.query(Cheque)
    
    if estado:
        try:
            estado_enum = EstadoCheque(estado)
            query = query.filter(Cheque.estado == estado_enum)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Estado invalido: {estado}")
    
    return query.order_by(Cheque.fecha_cobro.asc()).offset(skip).limit(limit).all()


@router.get("/pendientes", response_model=List[ChequeResponse])
def listar_cheques_pendientes(db: Session = Depends(get_db)):
    """Lista cheques pendientes de cobro/accion"""
    return db.query(Cheque).filter(
        Cheque.estado == EstadoCheque.PENDIENTE
    ).order_by(Cheque.fecha_cobro.asc()).all()


@router.get("/por-vencer")
def cheques_por_vencer(dias: int = 7, db: Session = Depends(get_db)):
    """Lista cheques que vencen en los proximos X dias"""
    from datetime import timedelta
    
    hoy = datetime.now()
    limite = hoy + timedelta(days=dias)
    
    cheques = db.query(Cheque).filter(
        Cheque.estado == EstadoCheque.PENDIENTE,
        Cheque.fecha_cobro >= hoy,
        Cheque.fecha_cobro <= limite
    ).order_by(Cheque.fecha_cobro.asc()).all()
    
    return {
        "periodo_dias": dias,
        "cantidad": len(cheques),
        "total_monto": sum(c.monto for c in cheques),
        "cheques": cheques
    }


@router.get("/{cheque_id}", response_model=ChequeResponse)
def obtener_cheque(cheque_id: int, db: Session = Depends(get_db)):
    """Obtiene un cheque por ID"""
    cheque = db.query(Cheque).filter(Cheque.id == cheque_id).first()
    if not cheque:
        raise HTTPException(status_code=404, detail="Cheque no encontrado")
    return cheque


@router.post("/", response_model=ChequeResponse)
def crear_cheque(cheque: ChequeCreate, db: Session = Depends(get_db)):
    """Crea un nuevo cheque"""
    db_cheque = Cheque(
        numero=cheque.numero,
        cuit_emisor=cheque.cuit_emisor,
        banco=cheque.banco,
        fecha_emision=cheque.fecha_emision,
        fecha_cobro=cheque.fecha_cobro,
        monto=cheque.monto,
        cliente_id=cheque.cliente_id,
        observaciones=cheque.observaciones,
        estado=EstadoCheque.PENDIENTE
    )
    db.add(db_cheque)
    db.commit()
    db.refresh(db_cheque)
    return db_cheque


@router.put("/{cheque_id}/estado", response_model=ChequeResponse)
def cambiar_estado_cheque(
    cheque_id: int,
    update: ChequeUpdateEstado,
    db: Session = Depends(get_db)
):
    """
    Cambia el estado de un cheque.
    Si pasa a RECHAZADO y tiene cliente asociado, la deuda del cliente vuelve a subir.
    """
    cheque = db.query(Cheque).filter(Cheque.id == cheque_id).first()
    if not cheque:
        raise HTTPException(status_code=404, detail="Cheque no encontrado")
    
    estado_anterior = cheque.estado
    nuevo_estado = EstadoCheque(update.estado.value)
    
    # Si el cheque pasa a RECHAZADO y tiene cliente asociado,
    # crear un movimiento DEBE para que la deuda del cliente vuelva a subir
    if nuevo_estado == EstadoCheque.RECHAZADO and estado_anterior != EstadoCheque.RECHAZADO:
        if cheque.cliente_id:
            # Crear movimiento DEBE (aumenta la deuda del cliente)
            mov_rechazo = MovimientoCuentaCorriente(
                cliente_id=cheque.cliente_id,
                tipo=TipoMovimientoCC.DEBE,
                monto=cheque.monto,
                descripcion=f"Cheque rechazado #{cheque.numero} - {update.observaciones or 'Sin fondos'}"
            )
            db.add(mov_rechazo)
    
    # Si el cheque sale de RECHAZADO a otro estado (ej: vuelve a pendiente),
    # crear un movimiento HABER para cancelar el DEBE que se creó
    if estado_anterior == EstadoCheque.RECHAZADO and nuevo_estado != EstadoCheque.RECHAZADO:
        if cheque.cliente_id:
            # Crear movimiento HABER (reduce la deuda del cliente)
            mov_correccion = MovimientoCuentaCorriente(
                cliente_id=cheque.cliente_id,
                tipo=TipoMovimientoCC.HABER,
                monto=cheque.monto,
                descripcion=f"Corrección cheque #{cheque.numero} - Cambio a {nuevo_estado.value}"
            )
            db.add(mov_correccion)
    
    # Actualizar estado
    cheque.estado = nuevo_estado
    if update.observaciones:
        cheque.observaciones = update.observaciones
    
    db.commit()
    db.refresh(cheque)
    return cheque


@router.delete("/{cheque_id}")
def eliminar_cheque(cheque_id: int, db: Session = Depends(get_db)):
    """Elimina un cheque (solo si esta pendiente)"""
    cheque = db.query(Cheque).filter(Cheque.id == cheque_id).first()
    if not cheque:
        raise HTTPException(status_code=404, detail="Cheque no encontrado")
    
    if cheque.estado != EstadoCheque.PENDIENTE:
        raise HTTPException(
            status_code=400, 
            detail="Solo se pueden eliminar cheques pendientes"
        )
    
    db.delete(cheque)
    db.commit()
    return {"message": "Cheque eliminado correctamente"}


# ============================================================
# RESUMEN DE CHEQUERA
# ============================================================

@router.get("/resumen/general")
def resumen_chequera(db: Session = Depends(get_db)):
    """Resumen general de la chequera"""
    cheques = db.query(Cheque).all()
    
    pendientes = [c for c in cheques if c.estado == EstadoCheque.PENDIENTE]
    cobrados = [c for c in cheques if c.estado == EstadoCheque.COBRADO]
    endosados = [c for c in cheques if c.estado == EstadoCheque.ENDOSADO]
    rechazados = [c for c in cheques if c.estado == EstadoCheque.RECHAZADO]
    
    return {
        "total_cheques": len(cheques),
        "pendientes": {
            "cantidad": len(pendientes),
            "monto": sum(c.monto for c in pendientes)
        },
        "cobrados": {
            "cantidad": len(cobrados),
            "monto": sum(c.monto for c in cobrados)
        },
        "endosados": {
            "cantidad": len(endosados),
            "monto": sum(c.monto for c in endosados)
        },
        "rechazados": {
            "cantidad": len(rechazados),
            "monto": sum(c.monto for c in rechazados)
        }
    }
