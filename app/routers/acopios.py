"""
CRM Ferronik - Router de Acopios (Mercadería)
Control de mercadería vendida pero no entregada.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import VentaItem, RetiroAcopio, Venta, Cliente
from ..schemas import RetiroAcopioCreate, VentaItemResponse

router = APIRouter()


@router.get("/pendientes", response_model=List[VentaItemResponse])
def listar_pendientes(cliente_id: int = None, db: Session = Depends(get_db)):
    """
    Lista items pendientes de retiro (Acopio).
    Si se pasa cliente_id, filtra por cliente.
    """
    query = db.query(VentaItem).filter(VentaItem.cantidad > VentaItem.cantidad_entregada)
    
    if cliente_id:
        query = query.join(Venta).filter(Venta.cliente_id == cliente_id)
    
    # Ordenar por venta reciente, o item
    return query.all()


@router.post("/retirar")
def retirar_mercaderia(retiro: RetiroAcopioCreate, db: Session = Depends(get_db)):
    """
    Registra un retiro parcial o total de mercadería de un acopio.
    """
    print(f"DEBUG: solicitud retirar_mercaderia recibida: {retiro}")
    item = db.query(VentaItem).filter(VentaItem.id == retiro.venta_item_id).first()
    if not item:
        print(f"DEBUG: Item no encontrado ID={retiro.venta_item_id}")
        raise HTTPException(status_code=404, detail="Item de venta no encontrado")
    
    entregado = item.cantidad_entregada if item.cantidad_entregada is not None else 0.0
    pendiente = item.cantidad - entregado
    
    # Validar que no retire más de lo disponible (tolerancia float pequeña si es necesario, pero > strict mejor)
    if retiro.cantidad > pendiente + 0.001: 
        raise HTTPException(
            status_code=400, 
            detail=f"La cantidad a retirar excede el saldo pendiente. Disponible: {pendiente}"
        )
    
    # Actualizar Item (Aseguramos que no quede None)
    item.cantidad_entregada = entregado + retiro.cantidad
    
    # Registrar Log de retiro
    log_retiro = RetiroAcopio(
        venta_item_id=item.id,
        cantidad=retiro.cantidad,
        usuario=retiro.usuario
    )
    db.add(log_retiro)
    
    db.commit()
    db.refresh(item)
    

    return {
        "message": "Retiro registrado correctamente", 
        "item_id": item.id,
        "retirado_total": item.cantidad_entregada,
        "pendiente_restante": item.cantidad - item.cantidad_entregada
    }


@router.post("/{item_id}/finalizar")
def finalizar_acopio(item_id: int, db: Session = Depends(get_db)):
    """
    Fuerza la finalización de un item de acopio, retirando todo el remanente
    automáticamente. Útil para corregir errores de decimales.
    """
    item = db.query(VentaItem).filter(VentaItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item no encontrado")
    
    entregado = item.cantidad_entregada if item.cantidad_entregada is not None else 0.0
    pendiente = item.cantidad - entregado
    
    if pendiente <= 0:
        return {"message": "El item ya estaba finalizado"}

    # Crear retiro por el remanente exacto
    log_retiro = RetiroAcopio(
        venta_item_id=item.id,
        cantidad=pendiente,
        usuario="Ajuste Finalización"
    )
    db.add(log_retiro)
    
    # Actualizar item a completado
    item.cantidad_entregada = item.cantidad
    
    db.commit()
    db.refresh(item)
    
    return {
        "message": "Item finalizado correctamente",
        "item_id": item.id,
        "ajuste_realizado": pendiente
    }

