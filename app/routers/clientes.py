"""
CRM Ferronik - Router de Clientes
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import Cliente, MovimientoCuentaCorriente, TipoMovimientoCC, Venta, VentaItem, Proveedor, MovimientoProveedorCC, TipoMovimientoProveedorCC, Cheque, EstadoCheque
from ..schemas import (
    ClienteCreate, ClienteResponse, CuentaCorrienteDetalleResponse, 
    ClienteCreate, ClienteResponse, CuentaCorrienteDetalleResponse, 
    VentaItemResponse, MovimientoCCCreate, FormaPagoMovimientoCCEnum
)
from ..models import MetodoPago, DestinoCaja

router = APIRouter()


@router.get("/{cliente_id}/acopio-mercaderia", response_model=List[VentaItemResponse])
def obtener_acopio_mercaderia(cliente_id: int, db: Session = Depends(get_db)):
    """
    Obtiene los items comprados por el cliente que aun no han sido retirados
    (Acopio de mercadería).
    """
    print(f"DEBUG: Accediendo a acopio-mercaderia cliente_id={cliente_id}")
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    # Items de ventas de este cliente donde cantidad_entregada < cantidad
    items_pendientes = (
        db.query(VentaItem)
        .join(Venta)
        .filter(Venta.cliente_id == cliente_id)
        .filter(VentaItem.cantidad_entregada < VentaItem.cantidad)
        .all()
    )
    
    return items_pendientes


@router.get("/", response_model=List[ClienteResponse])
def listar_clientes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Lista todos los clientes"""
    clientes = db.query(Cliente).offset(skip).limit(limit).all()
    return clientes


@router.get("/{cliente_id}", response_model=ClienteResponse)
def obtener_cliente(cliente_id: int, db: Session = Depends(get_db)):
    """Obtiene un cliente por ID"""
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente


@router.post("/", response_model=ClienteResponse)
def crear_cliente(cliente: ClienteCreate, db: Session = Depends(get_db)):
    """Crea un nuevo cliente"""
    db_cliente = Cliente(**cliente.model_dump())
    db.add(db_cliente)
    db.commit()
    db.refresh(db_cliente)
    return db_cliente


@router.put("/{cliente_id}", response_model=ClienteResponse)
def actualizar_cliente(cliente_id: int, cliente: ClienteCreate, db: Session = Depends(get_db)):
    """Actualiza un cliente existente"""
    db_cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not db_cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    for key, value in cliente.model_dump().items():
        setattr(db_cliente, key, value)
    
    db.commit()
    db.refresh(db_cliente)
    return db_cliente


@router.delete("/{cliente_id}")
def eliminar_cliente(cliente_id: int, db: Session = Depends(get_db)):
    """Elimina un cliente"""
    db_cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not db_cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    # Deep delete: Eliminar dependencias manualmente (CC y Cheques)
    # Ventas deberian estar eliminadas o bloquear
    if db_cliente.ventas:
        raise HTTPException(status_code=400, detail="No se puede eliminar el cliente porque tiene ventas asociadas.")

    try:
        # 1. Eliminar Cheques
        # db.query(Cheque).filter(Cheque.cliente_id == cliente_id).delete()
        for cheque in db.query(Cheque).filter(Cheque.cliente_id == cliente_id).all():
            db.delete(cheque)
            
        # 2. Eliminar Movimientos CC
        # db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.cliente_id == cliente_id).delete()
        for mov in db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.cliente_id == cliente_id).all():
            db.delete(mov)

        # 3. Eliminar Cliente
        db.delete(db_cliente)
        db.commit()
    except Exception as e:
        db.rollback()
        # Check for integrity error
        if "foreign key constraint" in str(e).lower() or "integrityerror" in str(e).lower():
            raise HTTPException(status_code=400, detail="No se puede eliminar el cliente porque tiene ventas o registros asociados que no se pudieron limpiar automÃ¡ticamente.")
        raise HTTPException(status_code=500, detail=f"Error al eliminar: {str(e)}")
    
    return {"message": "Cliente eliminado correctamente"}


@router.get("/{cliente_id}/cuenta-corriente", response_model=CuentaCorrienteDetalleResponse)
def obtener_cuenta_corriente(cliente_id: int, db: Session = Depends(get_db)):
    """Obtiene el detalle de la cuenta corriente (Financiero)"""
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    return _calcular_cc_response(cliente)


@router.post("/{cliente_id}/movimiento-cc", response_model=CuentaCorrienteDetalleResponse)
def registrar_movimiento_cc(cliente_id: int, movimiento: MovimientoCCCreate, db: Session = Depends(get_db)):
    """
    Registra un movimiento manual en la cuenta corriente (Ej: Pago de deuda).
    Si es transferencia a terceros, también reduce el saldo CC del proveedor.
    Si es cheque, crea el cheque en la chequera.
    """
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    # Validar coincidencia de ID
    if movimiento.cliente_id != cliente_id:
        raise HTTPException(status_code=400, detail="El ID de cliente en el cuerpo no coincide con la URL")
    
    # Construir descripción
    descripcion = movimiento.descripcion or ""
    
    # Manejar transferencia a terceros (proveedor)
    if movimiento.forma_pago == FormaPagoMovimientoCCEnum.TRANSFERENCIA_TERCEROS:
        if not movimiento.proveedor_id:
            raise HTTPException(status_code=400, detail="Debe especificar un proveedor para transferencia a terceros")
        
        proveedor = db.query(Proveedor).filter(Proveedor.id == movimiento.proveedor_id).first()
        if not proveedor:
            raise HTTPException(status_code=404, detail="Proveedor no encontrado")
        if not proveedor.tiene_cc:
            raise HTTPException(status_code=400, detail="El proveedor no tiene cuenta corriente")
        
        # Reducir saldo CC del proveedor (puede quedar negativo = saldo a favor nuestro)
        proveedor.saldo_cc -= movimiento.monto
        
        # Registrar movimiento en la CC del proveedor (HABER = reduce deuda)
        mov_proveedor = MovimientoProveedorCC(
            proveedor_id=proveedor.id,
            tipo=TipoMovimientoProveedorCC.HABER,
            monto=movimiento.monto,
            descripcion=f"Transferencia de cliente {cliente.nombre}",
            metodo_pago=MetodoPago.TRANSFERENCIA if movimiento.metodo_pago else None, # Asumimos transferencia si viene de 3eros
            destino_caja=None # Al proveedor no le importa nuestra caja destino, pero si quisieramos trackear...
        )
        db.add(mov_proveedor)
        
        # Agregar info del proveedor a la descripción
        if descripcion:
            descripcion = f"{descripcion} - Transf. a {proveedor.razon_social}"
        else:
            descripcion = f"Transferencia a terceros: {proveedor.razon_social}"
    
    # Manejar pago con cheque
    if movimiento.forma_pago == FormaPagoMovimientoCCEnum.CHEQUE:
        # Validar que vengan todos los datos del cheque
        if not all([movimiento.cheque_numero, movimiento.cheque_cuit_emisor, movimiento.cheque_banco,
                    movimiento.cheque_fecha_emision, movimiento.cheque_fecha_cobro]):
            raise HTTPException(
                status_code=400,
                detail="Para pago con cheque se requieren todos los datos: número, CUIT emisor, banco, fecha emisión, fecha cobro"
            )
        
        # Crear el cheque en la chequera
        db_cheque = Cheque(
            numero=movimiento.cheque_numero,
            cuit_emisor=movimiento.cheque_cuit_emisor,
            banco=movimiento.cheque_banco,
            fecha_emision=movimiento.cheque_fecha_emision,
            fecha_cobro=movimiento.cheque_fecha_cobro,
            monto=movimiento.monto,
            cliente_id=cliente_id,
            estado=EstadoCheque.PENDIENTE,
            observaciones=f"Pago CC - {descripcion}" if descripcion else "Pago de cuenta corriente"
        )
        db.add(db_cheque)
        
        # Agregar número de cheque a la descripción
        if descripcion:
            descripcion = f"{descripcion} - Cheque #{movimiento.cheque_numero}"
        else:
            descripcion = f"Cheque #{movimiento.cheque_numero}"
    
    # Agregar forma de pago a la descripción si no está ya incluida (LEGACY compatibility)
    forma_pago_texto = {
        FormaPagoMovimientoCCEnum.EFECTIVO: "Efectivo",
        FormaPagoMovimientoCCEnum.TRANSFERENCIA: "Transferencia",
        FormaPagoMovimientoCCEnum.TRANSFERENCIA_TERCEROS: "Transf. Terceros",
        FormaPagoMovimientoCCEnum.CHEQUE: "Cheque"
    }.get(movimiento.forma_pago, "")
    
    if forma_pago_texto and forma_pago_texto.lower() not in descripcion.lower():
        if descripcion:
            descripcion = f"[{forma_pago_texto}] {descripcion}"
        else:
            descripcion = f"[{forma_pago_texto}]"
    
    # Mapeo de FormaPagoMovimientoCCEnum a MetodoPago (Model)
    metodo_pago_model = None
    if movimiento.forma_pago == FormaPagoMovimientoCCEnum.EFECTIVO:
        metodo_pago_model = MetodoPago.EFECTIVO
    elif movimiento.forma_pago == FormaPagoMovimientoCCEnum.TRANSFERENCIA:
        metodo_pago_model = MetodoPago.TRANSFERENCIA
    elif movimiento.forma_pago == FormaPagoMovimientoCCEnum.CHEQUE:
        metodo_pago_model = MetodoPago.CHEQUE
        
    destino_caja_model = None
    if movimiento.destino_caja:
        try:
             destino_caja_model = DestinoCaja(movimiento.destino_caja.value)
        except ValueError:
             pass

    novo_mov = MovimientoCuentaCorriente(
        cliente_id=cliente_id,
        tipo=TipoMovimientoCC(movimiento.tipo.value),
        monto=movimiento.monto,
        descripcion=descripcion,
        metodo_pago=metodo_pago_model,
        destino_caja=destino_caja_model
    )
    db.add(novo_mov)
    db.commit()
    db.refresh(cliente)  # Refrescar relación
    
    return _calcular_cc_response(cliente)


@router.delete("/{cliente_id}/movimiento-cc/{movimiento_id}", response_model=CuentaCorrienteDetalleResponse)
def eliminar_movimiento_cc(cliente_id: int, movimiento_id: int, db: Session = Depends(get_db)):
    """Elimina un movimiento de cuenta corriente"""
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
        
    mov = db.query(MovimientoCuentaCorriente).filter(
        MovimientoCuentaCorriente.id == movimiento_id,
        MovimientoCuentaCorriente.cliente_id == cliente_id
    ).first()
    
    if not mov:
        raise HTTPException(status_code=404, detail="Movimiento no encontrado")
        
    # Verificar si está asociado a una venta
    if mov.venta_id:
        # Si está asociado a venta, mejor no borrarlo desde aquí para integridad
        raise HTTPException(status_code=400, detail="No se puede eliminar manualmente un movimiento generado por una venta. Debe eliminar la venta.")
        
    db.delete(mov)
    db.commit()
    db.refresh(cliente)
    
    return _calcular_cc_response(cliente)


def _calcular_cc_response(cliente: Cliente) -> dict:
    debe = sum(m.monto for m in cliente.movimientos_cc if m.tipo == TipoMovimientoCC.DEBE)
    haber = sum(m.monto for m in cliente.movimientos_cc if m.tipo == TipoMovimientoCC.HABER)
    saldo = debe - haber
    
    return {
        "cliente_id": cliente.id,
        "cliente_nombre": cliente.nombre,
        "saldo_total": saldo,
        "movimientos": cliente.movimientos_cc
    }


