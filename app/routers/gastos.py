from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db
from ..models import Gasto, MetodoPagoGasto, Cliente, MovimientoCuentaCorriente, TipoMovimientoCC, DestinoCaja

router = APIRouter()

# Schemas
class GastoCreate(BaseModel):
    categoria: str
    descripcion: Optional[str] = None
    monto_neto: float
    iva: float = 0
    total: float
    proveedor: Optional[str] = None # Nombre del proveedor/receptor
    metodo_pago: str # "efectivo", "transferencia", "transferencia_terceros"
    cliente_id: Optional[int] = None # Requerido si metodo_pago es transf_terceros
    destino_caja: Optional[str] = None # Para transferencias propias: "santander", "mercadopago"

class GastoResponse(GastoCreate):
    id: int
    fecha: datetime

    class Config:
        from_attributes = True

@router.get("/", response_model=List[GastoResponse])
def listar_gastos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Lista todos los gastos ordenados por fecha descendente"""
    gastos = db.query(Gasto).order_by(Gasto.fecha.desc()).offset(skip).limit(limit).all()
    return gastos

@router.get("/{gasto_id}", response_model=GastoResponse)
def obtener_gasto(gasto_id: int, db: Session = Depends(get_db)):
    """Obtiene un gasto por ID"""
    gasto = db.query(Gasto).filter(Gasto.id == gasto_id).first()
    if not gasto:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    return gasto

@router.post("/", response_model=GastoResponse)
def crear_gasto(gasto: GastoCreate, db: Session = Depends(get_db)):
    """Registra un nuevo gasto"""
    
    # Validar metodo de pago
    try:
        metodo = MetodoPagoGasto(gasto.metodo_pago)
    except ValueError:
        raise HTTPException(status_code=400, detail="Metodo de pago invalido")

    mov_cc_id = None

    # Logica Transferencia de Terceros
    if metodo == MetodoPagoGasto.TRANSFERENCIA_TERCEROS:
        if not gasto.cliente_id:
            raise HTTPException(status_code=400, detail="Debe especificar un cliente para Transferencia de Terceros")
        
        cliente = db.query(Cliente).filter(Cliente.id == gasto.cliente_id).first()
        if not cliente:
            raise HTTPException(status_code=404, detail="Cliente no encontrado")
            
        # Generar movimiento en CC del cliente (HABER = Resta Deuda / Paga)
        movimiento_cc = MovimientoCuentaCorriente(
            cliente_id=cliente.id,
            tipo=TipoMovimientoCC.HABER,
            monto=gasto.total,
            descripcion=f"Pago Gasto por Cuenta de Terceros: {gasto.categoria} - {gasto.descripcion or ''}"
        )
        db.add(movimiento_cc)
        db.flush() # Para obtener ID
        mov_cc_id = movimiento_cc.id
    
    
    # Validar destino si es necesario (opcional)
    destino_enum = None
    if gasto.destino_caja:
        try:
            destino_enum = DestinoCaja(gasto.destino_caja)
        except ValueError:
             pass # O manejar error

    nuevo_gasto = Gasto(
        categoria=gasto.categoria,
        descripcion=gasto.descripcion,
        monto_neto=gasto.monto_neto,
        iva=gasto.iva,
        total=gasto.total,
        proveedor=gasto.proveedor,
        metodo_pago=metodo,
        destino_caja=destino_enum,
        cliente_id=gasto.cliente_id if metodo == MetodoPagoGasto.TRANSFERENCIA_TERCEROS else None,
        movimiento_cc_id=mov_cc_id
    )
    
    db.add(nuevo_gasto)
    db.commit()
    db.refresh(nuevo_gasto)
    return nuevo_gasto

@router.put("/{gasto_id}", response_model=GastoResponse)
def actualizar_gasto(gasto_id: int, gasto_update: GastoCreate, db: Session = Depends(get_db)):
    """Actualiza un gasto existente"""
    db_gasto = db.query(Gasto).filter(Gasto.id == gasto_id).first()
    if not db_gasto:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    
    # Validar nuevo metodo
    try:
        nuevo_metodo = MetodoPagoGasto(gasto_update.metodo_pago)
    except ValueError:
        raise HTTPException(status_code=400, detail="Metodo de pago invalido")

    # Si hay un cambio que afecte la CC, es complejo.
    # Estrategia: Si tenia Movimiento CC, lo eliminamos. Si el nuevo requiere, lo creamos.
    
    # 1. Limpieza previa (Si tenia movimiento asociado)
    if db_gasto.movimiento_cc_id:
        mov_previo = db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.id == db_gasto.movimiento_cc_id).first()
        if mov_previo:
            db.delete(mov_previo)
        db_gasto.movimiento_cc_id = None
    
    # 2. Verificar si el nuevo estado requiere Movimiento CC
    if nuevo_metodo == MetodoPagoGasto.TRANSFERENCIA_TERCEROS:
        if not gasto_update.cliente_id:
            raise HTTPException(status_code=400, detail="Debe especificar un cliente")
            
        cliente = db.query(Cliente).filter(Cliente.id == gasto_update.cliente_id).first()
        if not cliente:
            raise HTTPException(status_code=404, detail="Cliente no encontrado")
            
        nuevo_mov_cc = MovimientoCuentaCorriente(
            cliente_id=cliente.id,
            tipo=TipoMovimientoCC.HABER,
            monto=gasto_update.total,
            descripcion=f"Pago Gasto por Cuenta de Terceros: {gasto_update.categoria} - {gasto_update.descripcion or ''} (Editado)"
        )
        db.add(nuevo_mov_cc)
        db.flush()
        db_gasto.movimiento_cc_id = nuevo_mov_cc.id
        db_gasto.cliente_id = cliente.id
    else:
        db_gasto.cliente_id = None

    # 3. Actualizar datos base
    db_gasto.categoria = gasto_update.categoria
    db_gasto.descripcion = gasto_update.descripcion
    db_gasto.monto_neto = gasto_update.monto_neto
    db_gasto.iva = gasto_update.iva
    db_gasto.total = gasto_update.total
    # Actualizar destino
    if gasto_update.destino_caja:
        try:
            db_gasto.destino_caja = DestinoCaja(gasto_update.destino_caja)
        except ValueError:
            pass

    db_gasto.proveedor = gasto_update.proveedor
    db_gasto.metodo_pago = nuevo_metodo
    
    db.commit()
    db.refresh(db_gasto)
    return db_gasto

@router.delete("/{gasto_id}")
def eliminar_gasto(gasto_id: int, db: Session = Depends(get_db)):
    """Elimina un gasto"""
    gasto = db.query(Gasto).filter(Gasto.id == gasto_id).first()
    if not gasto:
        raise HTTPException(status_code=404, detail="Gasto no encontrado")
    
    # Si tiene movimiento asociado, eliminarlo
    if gasto.movimiento_cc_id:
        mov = db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.id == gasto.movimiento_cc_id).first()
        if mov:
            db.delete(mov)

    db.delete(gasto)
    db.commit()
    return {"message": "Gasto eliminado"}
