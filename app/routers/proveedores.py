"""
CRM Ferronik - Router de Proveedores
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import Proveedor, Compra, MovimientoProveedorCC, TipoMovimientoProveedorCC, MetodoPago, DestinoCaja
from ..schemas import ProveedorCreate, ProveedorUpdate, ProveedorResponse

router = APIRouter()


@router.get("/", response_model=List[ProveedorResponse])
def listar_proveedores(
    skip: int = 0,
    limit: int = 100,
    activo: bool = None,
    db: Session = Depends(get_db)
):
    """Lista proveedores con filtro opcional de activos"""
    query = db.query(Proveedor)
    
    if activo is not None:
        query = query.filter(Proveedor.activo == activo)
    
    proveedores = query.order_by(Proveedor.razon_social).offset(skip).limit(limit).all()
    return proveedores


@router.get("/{proveedor_id}", response_model=ProveedorResponse)
def obtener_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    """Obtiene un proveedor por ID"""
    proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    return proveedor


@router.post("/", response_model=ProveedorResponse)
def crear_proveedor(proveedor: ProveedorCreate, db: Session = Depends(get_db)):
    """Crea un nuevo proveedor"""
    # Verificar CUIT/DNI único
    existente = db.query(Proveedor).filter(Proveedor.cuit_dni == proveedor.cuit_dni).first()
    if existente:
        raise HTTPException(status_code=400, detail=f"Ya existe un proveedor con CUIT/DNI {proveedor.cuit_dni}")
    
    db_proveedor = Proveedor(
        cuit_dni=proveedor.cuit_dni,
        razon_social=proveedor.razon_social,
        rubro=proveedor.rubro,
        tiene_cc=proveedor.tiene_cc,
        saldo_cc=0,
        saldo_facturas_impagas=0,
        telefono=proveedor.telefono,
        email=proveedor.email,
        direccion=proveedor.direccion,
        observaciones=proveedor.observaciones,
        activo=True
    )
    db.add(db_proveedor)
    db.commit()
    db.refresh(db_proveedor)
    return db_proveedor


@router.put("/{proveedor_id}", response_model=ProveedorResponse)
def actualizar_proveedor(proveedor_id: int, proveedor_update: ProveedorUpdate, db: Session = Depends(get_db)):
    """Actualiza un proveedor existente"""
    db_proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    
    # Actualizar campos si se proporcionan
    if proveedor_update.razon_social is not None:
        db_proveedor.razon_social = proveedor_update.razon_social
    if proveedor_update.rubro is not None:
        db_proveedor.rubro = proveedor_update.rubro
    if proveedor_update.tiene_cc is not None:
        db_proveedor.tiene_cc = proveedor_update.tiene_cc
    if proveedor_update.telefono is not None:
        db_proveedor.telefono = proveedor_update.telefono
    if proveedor_update.email is not None:
        db_proveedor.email = proveedor_update.email
    if proveedor_update.direccion is not None:
        db_proveedor.direccion = proveedor_update.direccion
    if proveedor_update.observaciones is not None:
        db_proveedor.observaciones = proveedor_update.observaciones
    if proveedor_update.activo is not None:
        db_proveedor.activo = proveedor_update.activo
    
    db.commit()
    db.refresh(db_proveedor)
    return db_proveedor


@router.delete("/{proveedor_id}")
def eliminar_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    """Desactiva un proveedor (soft delete)"""
    db_proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    
    # Soft delete - solo desactivar
    db_proveedor.activo = False
    db.commit()
    return {"message": f"Proveedor {db_proveedor.razon_social} desactivado"}


@router.get("/{proveedor_id}/compras")
def historial_compras_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    """Historial de compras a un proveedor"""
    db_proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    
    compras = db.query(Compra).filter(Compra.proveedor_id == proveedor_id).order_by(Compra.fecha.desc()).all()
    
    return {
        "proveedor": db_proveedor.razon_social,
        "total_compras": len(compras),
        "compras": [
            {
                "id": c.id,
                "fecha": c.fecha,
                "tipo_compra": c.tipo_compra.value,
                "costo_total": c.costo_total,
                "tiene_plazo": c.tiene_plazo
            }
            for c in compras
        ]
    }


@router.get("/{proveedor_id}/movimientos-cc")
def obtener_movimientos_proveedor(proveedor_id: int, db: Session = Depends(get_db)):
    """
    Obtiene todos los movimientos de la cuenta corriente del proveedor:
    - Compras (Debe)
    - Movimientos CC (Debe/Haber)
    """
    db_proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")

    # 1. Obtener Compras (Generan Deuda -> DEBE)
    compras = db.query(Compra).filter(Compra.proveedor_id == proveedor_id).all()
    
    # 2. Obtener Movimientos CC (Pagos, ajustes, transferencias -> DEBE o HABER)
    movs_cc = db.query(MovimientoProveedorCC).filter(MovimientoProveedorCC.proveedor_id == proveedor_id).all()
    
    combined = []
    
    # Mapear Compras como movimientos
    for c in compras:
        combined.append({
            "id": f"compra-{c.id}",
            "fecha": c.fecha,
            "tipo": "debe", # Compra siempre es deuda
            "monto": c.costo_total,
            "descripcion": f"Compra #{c.id} ({c.tipo_compra.value.upper()})",
            "origen": "compra",
            "origen_id": c.id
        })
        
    # Mapear Movimientos CC
    for m in movs_cc:
        combined.append({
            "id": f"mov-{m.id}",
            "fecha": m.fecha,
            "tipo": m.tipo.value, # debe o haber
            "monto": m.monto,
            "descripcion": m.descripcion or "Movimiento Manual",
            "origen": "movimiento",
            "origen_id": m.id
        })
        
    # Ordenar por fecha descendente
    combined.sort(key=lambda x: x["fecha"], reverse=True)
    
    return {
        "proveedor_id": db_proveedor.id,
        "proveedor_nombre": db_proveedor.razon_social,
        "saldo_actual": db_proveedor.saldo_cc,
        "movimientos": combined
    }


@router.post("/{proveedor_id}/pago")
def registrar_pago_proveedor(
    proveedor_id: int,
    pago_data: dict,
    db: Session = Depends(get_db)
):
    """Registra un pago (HABER) o una deuda manual (DEBE) en la CC del proveedor"""
    db_proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    
    monto = pago_data.get("monto", 0)
    observaciones = pago_data.get("observaciones", "")
    tipo_movimiento = pago_data.get("tipo_movimiento", "pago")  # "pago" o "deuda"
    
    if monto <= 0:
        raise HTTPException(status_code=400, detail="El monto debe ser mayor a 0")
    
    if db_proveedor.tiene_cc:
        if tipo_movimiento == "deuda":
            # DEBE: Genera deuda (ej: migración de deuda antigua)
            db_proveedor.saldo_cc += monto
            tipo_mov_enum = TipoMovimientoProveedorCC.DEBE
            desc_prefix = "Deuda manual"
        else:
            # HABER: Pago que reduce deuda
            db_proveedor.saldo_cc -= monto
            tipo_mov_enum = TipoMovimientoProveedorCC.HABER
            desc_prefix = "Pago a proveedor"
        
        tipo_saldo = "CC"
        nuevo_saldo = db_proveedor.saldo_cc
        
        # Registrar movimiento
        metodo_str = pago_data.get("metodo_pago", None)
        destino_str = pago_data.get("destino_caja", None)
        
        metodo_enum = None
        if metodo_str:
            try: metodo_enum = MetodoPago(metodo_str)
            except: pass
            
        destino_enum = None
        if destino_str:
            try: destino_enum = DestinoCaja(destino_str)
            except: pass

        mov = MovimientoProveedorCC(
            proveedor_id=proveedor_id,
            tipo=tipo_mov_enum,
            monto=monto,
            descripcion=f"{desc_prefix}{' - ' + observaciones if observaciones else ''}",
            metodo_pago=metodo_enum,
            destino_caja=destino_enum
        )
        db.add(mov)

    else:
        if tipo_movimiento == "deuda":
            db_proveedor.saldo_facturas_impagas += monto
        else:
            db_proveedor.saldo_facturas_impagas -= monto
        tipo_saldo = "Facturas Impagas"
        nuevo_saldo = db_proveedor.saldo_facturas_impagas
    
    db.commit()
    db.refresh(db_proveedor)
    
    accion = "Deuda" if tipo_movimiento == "deuda" else "Pago"
    return {
        "message": f"{accion} de ${monto:.2f} registrado para {db_proveedor.razon_social}",
        "nuevo_saldo": nuevo_saldo,
        "tipo_saldo": tipo_saldo
    }


@router.post("/{proveedor_id}/recalcular-saldo")
def recalcular_saldo_proveedor(
    proveedor_id: int,
    db: Session = Depends(get_db)
):
    """
    Recalcula el saldo de un proveedor basado en compras Y movimientos de CC.
    Fórmula: Compras no pagadas - Pagos/Transferencias recibidas
    """
    db_proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    
    saldo_anterior_cc = db_proveedor.saldo_cc
    saldo_anterior_facturas = db_proveedor.saldo_facturas_impagas
    
    if db_proveedor.tiene_cc:
        # Obtener compras NO pagadas
        compras_pendientes = db.query(Compra).filter(
            Compra.proveedor_id == proveedor_id,
            Compra.pagada == False
        ).all()
        total_compras = sum(c.costo_total for c in compras_pendientes)
        
        # Obtener movimientos de CC (DEBE suma, HABER resta)
        movimientos = db.query(MovimientoProveedorCC).filter(
            MovimientoProveedorCC.proveedor_id == proveedor_id
        ).all()
        total_debe = sum(m.monto for m in movimientos if m.tipo == TipoMovimientoProveedorCC.DEBE)
        total_haber = sum(m.monto for m in movimientos if m.tipo == TipoMovimientoProveedorCC.HABER)
        
        # Saldo = Compras pendientes + Movimientos DEBE - Movimientos HABER
        db_proveedor.saldo_cc = total_compras + total_debe - total_haber
        db_proveedor.saldo_facturas_impagas = 0
    else:
        # Para No CC: solo compras a plazo no pagadas
        compras_pendientes = db.query(Compra).filter(
            Compra.proveedor_id == proveedor_id,
            Compra.pagada == False,
            Compra.tiene_plazo == True
        ).all()
        db_proveedor.saldo_facturas_impagas = sum(c.costo_total for c in compras_pendientes)
        db_proveedor.saldo_cc = 0
    
    db.commit()
    db.refresh(db_proveedor)
    
    return {
        "message": f"Saldo recalculado para {db_proveedor.razon_social}",
        "saldo_anterior_cc": saldo_anterior_cc,
        "saldo_anterior_facturas": saldo_anterior_facturas,
        "nuevo_saldo_cc": db_proveedor.saldo_cc,
        "nuevo_saldo_facturas": db_proveedor.saldo_facturas_impagas
    }


@router.post("/recalcular-todos")
def recalcular_saldos_todos(
    db: Session = Depends(get_db)
):
    """
    Recalcula el saldo de TODOS los proveedores.
    Considera compras Y movimientos de CC.
    """
    proveedores = db.query(Proveedor).all()
    resultados = []
    
    for db_proveedor in proveedores:
        saldo_anterior_cc = db_proveedor.saldo_cc
        saldo_anterior_facturas = db_proveedor.saldo_facturas_impagas
        
        if db_proveedor.tiene_cc:
            # Obtener compras NO pagadas
            compras_pendientes = db.query(Compra).filter(
                Compra.proveedor_id == db_proveedor.id,
                Compra.pagada == False
            ).all()
            total_compras = sum(c.costo_total for c in compras_pendientes)
            
            # Obtener movimientos de CC
            movimientos = db.query(MovimientoProveedorCC).filter(
                MovimientoProveedorCC.proveedor_id == db_proveedor.id
            ).all()
            total_debe = sum(m.monto for m in movimientos if m.tipo == TipoMovimientoProveedorCC.DEBE)
            total_haber = sum(m.monto for m in movimientos if m.tipo == TipoMovimientoProveedorCC.HABER)
            
            db_proveedor.saldo_cc = total_compras + total_debe - total_haber
            db_proveedor.saldo_facturas_impagas = 0
        else:
            compras_a_plazo = db.query(Compra).filter(
                Compra.proveedor_id == db_proveedor.id,
                Compra.pagada == False,
                Compra.tiene_plazo == True
            ).all()
            db_proveedor.saldo_facturas_impagas = sum(c.costo_total for c in compras_a_plazo)
            db_proveedor.saldo_cc = 0
        
        if saldo_anterior_cc != db_proveedor.saldo_cc or saldo_anterior_facturas != db_proveedor.saldo_facturas_impagas:
            resultados.append({
                "proveedor": db_proveedor.razon_social,
                "cambio": True,
                "saldo_anterior": saldo_anterior_cc + saldo_anterior_facturas,
                "saldo_nuevo": db_proveedor.saldo_cc + db_proveedor.saldo_facturas_impagas
            })
    
    db.commit()
    
    return {
        "message": f"Saldos recalculados para {len(proveedores)} proveedores",
        "proveedores_modificados": len(resultados),
        "detalles": resultados
    }


@router.delete("/{proveedor_id}/permanente")
def eliminar_proveedor_permanente(
    proveedor_id: int,
    datos: dict,
    db: Session = Depends(get_db)
):
    """Elimina un proveedor permanentemente (requiere PIN)"""
    # Verificar PIN
    pin = datos.get("pin", "")
    if pin != "123":
        raise HTTPException(status_code=403, detail="PIN incorrecto")
    
    db_proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not db_proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    
    # Verificar si tiene compras asociadas
    compras_count = db.query(Compra).filter(Compra.proveedor_id == proveedor_id).count()
    if compras_count > 0:
        raise HTTPException(
            status_code=400, 
            detail=f"No se puede eliminar: el proveedor tiene {compras_count} compra(s) asociada(s). Elimine primero las compras."
        )
    
    nombre = db_proveedor.razon_social
    
    try:
        # 1. Eliminar Movimientos de Cuenta Corriente del Proveedor
        # db.query(MovimientoProveedorCC).filter(MovimientoProveedorCC.proveedor_id == proveedor_id).delete()
        for mov in db.query(MovimientoProveedorCC).filter(MovimientoProveedorCC.proveedor_id == proveedor_id).all():
            db.delete(mov)

        # 2. Eliminar Proveedor
        db.delete(db_proveedor)
        db.commit()
    except Exception as e:
        db.rollback()
        # Check for integrity error
        if "foreign key constraint" in str(e).lower() or "integrityerror" in str(e).lower():
            raise HTTPException(status_code=400, detail="No se puede eliminar el proveedor porque tiene registros asociados no eliminables.")
        raise HTTPException(status_code=500, detail=f"Error al eliminar: {str(e)}")
    
    return {"message": f"Proveedor '{nombre}' eliminado permanentemente"}

