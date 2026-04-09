"""
CRM Ferronik - Router de Vendedores y Comisiones
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List

from ..database import get_db
from ..models import Vendedor, MovimientoComision, TipoMovimientoComision, MetodoPago, DestinoCaja, Gasto, MetodoPagoGasto, Cliente, MovimientoCuentaCorriente, TipoMovimientoCC
from ..schemas import VendedorCreate, VendedorResponse, VendedorDetalleResponse, MovimientoComisionCreate

router = APIRouter()

@router.get("/", response_model=List[VendedorResponse])
def listar_vendedores(activo: bool = True, db: Session = Depends(get_db)):
    """Lista vendedores (por defecto solo activos) y calcula su saldo"""
    query = db.query(Vendedor).filter(Vendedor.activo == activo) if activo else db.query(Vendedor)
    vendedores = query.all()
    
    # Calcular y asignar saldo dinámicamente
    for v in vendedores:
        haber = db.query(func.sum(MovimientoComision.monto)).filter(
            MovimientoComision.vendedor_id == v.id, 
            MovimientoComision.tipo == TipoMovimientoComision.HABER
        ).scalar() or 0.0
        
        debe = db.query(func.sum(MovimientoComision.monto)).filter(
            MovimientoComision.vendedor_id == v.id, 
            MovimientoComision.tipo == TipoMovimientoComision.DEBE
        ).scalar() or 0.0
        
        v.saldo = haber - debe # Positivo = Le debemos al vendedor
        
    return vendedores

@router.post("/", response_model=VendedorResponse)
def crear_vendedor(vendedor: VendedorCreate, db: Session = Depends(get_db)):
    db_vendedor = Vendedor(**vendedor.dict())
    db.add(db_vendedor)
    db.commit()
    db.refresh(db_vendedor)
    db_vendedor.saldo = 0.0
    return db_vendedor

@router.get("/{vendedor_id}", response_model=VendedorDetalleResponse)
def obtener_vendedor(vendedor_id: int, db: Session = Depends(get_db)):
    vendedor = db.query(Vendedor).filter(Vendedor.id == vendedor_id).first()
    if not vendedor:
        raise HTTPException(status_code=404, detail="Vendedor no encontrado")
    
    # Calcular saldo
    haber = db.query(func.sum(MovimientoComision.monto)).filter(
        MovimientoComision.vendedor_id == vendedor.id, 
        MovimientoComision.tipo == TipoMovimientoComision.HABER
    ).scalar() or 0.0
    
    debe = db.query(func.sum(MovimientoComision.monto)).filter(
        MovimientoComision.vendedor_id == vendedor.id, 
        MovimientoComision.tipo == TipoMovimientoComision.DEBE
    ).scalar() or 0.0
    
    vendedor.saldo = haber - debe
    vendedor.movimientos = db.query(MovimientoComision).filter(
        MovimientoComision.vendedor_id == vendedor.id
    ).order_by(MovimientoComision.fecha.desc()).all()
    
    return vendedor

@router.post("/movimiento", response_model=VendedorResponse)
def registrar_pago_comision(mov: MovimientoComisionCreate, db: Session = Depends(get_db)):
    """
    Registra un pago de comisión (DEBE) o ajuste manual.
    Soporta Pago con Caja, Banco, MP, o Transferencia de Terceros (Saldo Cliente).
    """
    vendedor = db.query(Vendedor).filter(Vendedor.id == mov.vendedor_id).first()
    if not vendedor:
        raise HTTPException(status_code=404, detail="Vendedor no encontrado")
    
    nuevo_mov = MovimientoComision(
        vendedor_id=mov.vendedor_id,
        tipo=mov.tipo,
        monto=mov.monto,
        descripcion=mov.descripcion
    )
    db.add(nuevo_mov)
    
    # Procesar lógica de pago si es un DEBE (Salida de dinero para nosotros / Pago al vendedor)
    if mov.tipo == TipoMovimientoComision.DEBE and mov.metodo_pago:
        
        # Caso A: Transferencia de Terceros (Usa saldo Cliente)
        if mov.metodo_pago == "transferencia_terceros":
            if not mov.cliente_id:
                raise HTTPException(status_code=400, detail="Debe especificar un Cliente para transferencia de terceros")
            
            cliente = db.query(Cliente).filter(Cliente.id == mov.cliente_id).first()
            if not cliente:
                 raise HTTPException(status_code=404, detail="Cliente no encontrado")

            # 1. Crear Movimiento en Cuenta Corriente del Cliente (HABER = Paga/Disminuye Deuda)
            mov_cc = MovimientoCuentaCorriente(
                cliente_id=cliente.id,
                tipo=TipoMovimientoCC.HABER,
                monto=mov.monto,
                descripcion=f"Pago Comisión a {vendedor.nombre} (Compensación)"
            )
            db.add(mov_cc)
            db.flush() # Para obtener ID
            
            # 2. Registrar Gasto asociado (Para contabilidad)
            nuevo_gasto = Gasto(
                categoria="Comisiones",
                descripcion=f"Pago Comisión a {vendedor.nombre} (vía {cliente.nombre})",
                monto_neto=mov.monto,
                iva=0,
                total=mov.monto,
                metodo_pago=MetodoPagoGasto.TRANSFERENCIA_TERCEROS,
                cliente_id=cliente.id,
                movimiento_cc_id=mov_cc.id
            )
            db.add(nuevo_gasto)

        # Caso B: Pago Directo (Caja/Banco/MP)
        else:
            # Intentar mapear string a Enum de Gasto
            try:
                # Mapeo manual simple para evitar errores de string exacto
                mp_str = mov.metodo_pago
                mp_enum = MetodoPagoGasto.EFECTIVO 
                
                # Buscar en enum
                for m in MetodoPagoGasto:
                    if m.value == mp_str:
                         mp_enum = m
                         break
                
                nuevo_gasto = Gasto(
                    categoria="Comisiones",
                    descripcion=f"Pago Comisión a {vendedor.nombre} ({mov.descripcion or ''})",
                    monto_neto=mov.monto,
                    iva=0,
                    total=mov.monto,
                    metodo_pago=mp_enum,
                    destino_caja=mov.destino_caja
                )
                db.add(nuevo_gasto)
            except Exception as e:
                print(f"Error registrando gasto de comision: {e}")
                # No fallamos la request principal, solo logueamos
    
    db.commit()
    
    return obtener_vendedor(mov.vendedor_id, db)
