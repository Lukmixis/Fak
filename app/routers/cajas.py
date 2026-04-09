from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import Dict

from ..database import get_db
from ..models import (
    Venta, Gasto, MovimientoCuentaCorriente, MovimientoProveedorCC, Cheque, Compra,
    MetodoPago, DestinoCaja, TipoMovimientoCC, TipoMovimientoProveedorCC,
    EstadoCheque, EstadoPago, MetodoPagoGasto, TipoVenta
)

router = APIRouter()

@router.get("/resumen")
def obtener_resumen_cajas(db: Session = Depends(get_db)):
    """
    Calcula el saldo actual de las 4 cajas:
    - Efectivo
    - Banco Santander
    - Mercado Pago
    - Cheques (Cartera)
    """
    
    # 1. EFECTIVO
    # Ingresos: Ventas Efectivo + Cobros CC Efectivo
    ventas_efectivo = db.query(func.sum(Venta.total)).filter(
        Venta.metodo_pago == MetodoPago.EFECTIVO,
        Venta.estado_pago == EstadoPago.PAGADO
    ).scalar() or 0
    
    cobros_cc_efectivo = db.query(func.sum(MovimientoCuentaCorriente.monto)).filter(
        MovimientoCuentaCorriente.tipo == TipoMovimientoCC.HABER, # El cliente paga
        MovimientoCuentaCorriente.metodo_pago == MetodoPago.EFECTIVO
    ).scalar() or 0
    
    # Egresos: Gastos Efectivo + Pagos Proveedores Efectivo
    gastos_efectivo = db.query(func.sum(Gasto.total)).filter(
        Gasto.metodo_pago == MetodoPagoGasto.EFECTIVO
    ).scalar() or 0
    
    pagos_prov_efectivo = db.query(func.sum(MovimientoProveedorCC.monto)).filter(
        MovimientoProveedorCC.tipo == TipoMovimientoProveedorCC.HABER,
        MovimientoProveedorCC.metodo_pago == MetodoPago.EFECTIVO
    ).scalar() or 0
    
    compras_efectivo = db.query(func.sum(Compra.costo_total)).filter(
        Compra.pagada == True,
        Compra.metodo_pago == MetodoPago.EFECTIVO
    ).scalar() or 0

    saldo_efectivo = (ventas_efectivo + cobros_cc_efectivo) - (gastos_efectivo + pagos_prov_efectivo + compras_efectivo)


    # 2. BANCO SANTANDER
    # Ingresos: Ventas Transf (Destino Santander) + Cobros CC Transf (Destino Santander) + Cheques Cobrados
    ventas_santander = db.query(func.sum(Venta.total)).filter(
        Venta.metodo_pago == MetodoPago.TRANSFERENCIA,
        Venta.destino_caja == DestinoCaja.SANTANDER,
        Venta.estado_pago == EstadoPago.PAGADO
    ).scalar() or 0
    
    cobros_cc_santander = db.query(func.sum(MovimientoCuentaCorriente.monto)).filter(
        MovimientoCuentaCorriente.tipo == TipoMovimientoCC.HABER,
        MovimientoCuentaCorriente.metodo_pago == MetodoPago.TRANSFERENCIA,
        MovimientoCuentaCorriente.destino_caja == DestinoCaja.SANTANDER
    ).scalar() or 0
    
    cheques_cobrados = db.query(func.sum(Cheque.monto)).filter(
        Cheque.estado == EstadoCheque.COBRADO
    ).scalar() or 0
    
    # Egresos: Gastos Transf (Destino Santander) + Pagos Prov Transf (Destino Santander) + Compras Transf (Destino Santander)
    # Nota: En Gasto, MovProv y Compra, "destino_caja" se interpreta como "Origen de fondos" para nosotros.
    gastos_santander_real = db.query(func.sum(Gasto.total)).filter(
        Gasto.metodo_pago == MetodoPagoGasto.TRANSFERENCIA, # Solo propia
        Gasto.destino_caja == DestinoCaja.SANTANDER
    ).scalar() or 0
    
    pagos_prov_santander = db.query(func.sum(MovimientoProveedorCC.monto)).filter(
        MovimientoProveedorCC.tipo == TipoMovimientoProveedorCC.HABER,
        MovimientoProveedorCC.metodo_pago == MetodoPago.TRANSFERENCIA,
        MovimientoProveedorCC.destino_caja == DestinoCaja.SANTANDER
    ).scalar() or 0
    
    compras_santander = db.query(func.sum(Compra.costo_total)).filter(
        Compra.pagada == True,
        Compra.metodo_pago == MetodoPago.TRANSFERENCIA,
        Compra.destino_caja == DestinoCaja.SANTANDER
    ).scalar() or 0

    saldo_santander = (ventas_santander + cobros_cc_santander + cheques_cobrados) - (gastos_santander_real + pagos_prov_santander + compras_santander)


    # 3. MERCADO PAGO
    # Ingresos: Ventas ML + Ventas Transf (Destino MP) + Cobros CC Transf (Destino MP)
    
    ingresos_mp = db.query(func.sum(Venta.total)).filter(
        Venta.estado_pago == EstadoPago.PAGADO,
        or_(
            Venta.metodo_pago == MetodoPago.MERCADOPAGO,
            (Venta.metodo_pago == MetodoPago.TRANSFERENCIA) & (Venta.destino_caja == DestinoCaja.MERCADOPAGO)
        )
    ).scalar() or 0
    
    cobros_cc_mp = db.query(func.sum(MovimientoCuentaCorriente.monto)).filter(
        MovimientoCuentaCorriente.tipo == TipoMovimientoCC.HABER,
        or_(
            MovimientoCuentaCorriente.metodo_pago == MetodoPago.MERCADOPAGO,
            (MovimientoCuentaCorriente.metodo_pago == MetodoPago.TRANSFERENCIA) & (MovimientoCuentaCorriente.destino_caja == DestinoCaja.MERCADOPAGO)
        )
    ).scalar() or 0
    
    # Egresos
    gastos_mp = db.query(func.sum(Gasto.total)).filter(
        Gasto.metodo_pago == MetodoPagoGasto.TRANSFERENCIA,
        Gasto.destino_caja == DestinoCaja.MERCADOPAGO
    ).scalar() or 0
    
    pagos_prov_mp = db.query(func.sum(MovimientoProveedorCC.monto)).filter(
        MovimientoProveedorCC.tipo == TipoMovimientoProveedorCC.HABER,
        MovimientoProveedorCC.metodo_pago == MetodoPago.TRANSFERENCIA,
        MovimientoProveedorCC.destino_caja == DestinoCaja.MERCADOPAGO
    ).scalar() or 0
    
    compras_mp = db.query(func.sum(Compra.costo_total)).filter(
        Compra.pagada == True,
        or_(
             Compra.metodo_pago == MetodoPago.MERCADOPAGO,
             (Compra.metodo_pago == MetodoPago.TRANSFERENCIA) & (Compra.destino_caja == DestinoCaja.MERCADOPAGO)
        )
    ).scalar() or 0
    
    saldo_mercadopago = (ingresos_mp + cobros_cc_mp) - (gastos_mp + pagos_prov_mp + compras_mp)


    # 4. CHEQUES (Cartera)
    # Suma: Cheques pendientes
    saldo_cheques = db.query(func.sum(Cheque.monto)).filter(
        Cheque.estado == EstadoCheque.PENDIENTE
    ).scalar() or 0


    return {
        "efectivo": saldo_efectivo,
        "santander": saldo_santander,
        "mercado_pago": saldo_mercadopago,
        "cheques_cartera": saldo_cheques
    }


@router.get("/movimientos/{caja}")
def obtener_detalle_caja(caja: str, limit: int = 50, db: Session = Depends(get_db)):
    """
    Obtiene los ultimos movimientos de una caja especifica.
    Caja puede ser: 'efectivo', 'santander', 'mercadopago', 'cheques'
    """
    movimientos = []
    
    # 1. EFECTIVO
    if caja == "efectivo":
        # Ingresos
        ventas = db.query(Venta).filter(Venta.metodo_pago == MetodoPago.EFECTIVO, Venta.estado_pago == EstadoPago.PAGADO).order_by(Venta.fecha.desc()).limit(limit).all()
        for v in ventas:
             movimientos.append({"fecha": v.fecha, "descripcion": f"Venta #{v.id} - {v.cliente_snapshot or 'Cliente'}", "monto": v.total, "tipo": "ingreso"})
             
        cobros = db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.tipo == TipoMovimientoCC.HABER, MovimientoCuentaCorriente.metodo_pago == MetodoPago.EFECTIVO).order_by(MovimientoCuentaCorriente.fecha.desc()).limit(limit).all()
        for c in cobros:
             movimientos.append({"fecha": c.fecha, "descripcion": f"Cobro CC #{c.id} - {c.cliente.nombre}", "monto": c.monto, "tipo": "ingreso"})
             
        # Egresos
        gastos = db.query(Gasto).filter(Gasto.metodo_pago == MetodoPagoGasto.EFECTIVO).order_by(Gasto.fecha.desc()).limit(limit).all()
        for g in gastos:
             movimientos.append({"fecha": g.fecha, "descripcion": f"Gasto: {g.categoria} - {g.descripcion or ''}", "monto": g.total, "tipo": "egreso"})
             
        pagos = db.query(MovimientoProveedorCC).filter(MovimientoProveedorCC.tipo == TipoMovimientoProveedorCC.HABER, MovimientoProveedorCC.metodo_pago == MetodoPago.EFECTIVO).order_by(MovimientoProveedorCC.fecha.desc()).limit(limit).all()
        for p in pagos:
             movimientos.append({"fecha": p.fecha, "descripcion": f"Pago Proveedor {p.proveedor.razon_social}", "monto": p.monto, "tipo": "egreso"})

        compras = db.query(Compra).filter(Compra.pagada == True, Compra.metodo_pago == MetodoPago.EFECTIVO).order_by(Compra.fecha.desc()).limit(limit).all()
        for c in compras:
             movimientos.append({"fecha": c.fecha, "descripcion": f"Compra Contado #{c.id} - {c.proveedor}", "monto": c.costo_total, "tipo": "egreso"})


    # 2. SANTANDER
    elif caja == "santander":
        # Ingresos
        ventas = db.query(Venta).filter(Venta.metodo_pago == MetodoPago.TRANSFERENCIA, Venta.destino_caja == DestinoCaja.SANTANDER, Venta.estado_pago == EstadoPago.PAGADO).order_by(Venta.fecha.desc()).limit(limit).all()
        for v in ventas:
             movimientos.append({"fecha": v.fecha, "descripcion": f"Venta Transf #{v.id}", "monto": v.total, "tipo": "ingreso"})
        
        cobros = db.query(MovimientoCuentaCorriente).filter(MovimientoCuentaCorriente.tipo == TipoMovimientoCC.HABER, MovimientoCuentaCorriente.metodo_pago == MetodoPago.TRANSFERENCIA, MovimientoCuentaCorriente.destino_caja == DestinoCaja.SANTANDER).order_by(MovimientoCuentaCorriente.fecha.desc()).limit(limit).all()
        for c in cobros:
             movimientos.append({"fecha": c.fecha, "descripcion": f"Cobro Transf #{c.id} - {c.cliente.nombre}", "monto": c.monto, "tipo": "ingreso"})
        
        cheques = db.query(Cheque).filter(Cheque.estado == EstadoCheque.COBRADO).order_by(Cheque.fecha_cobro.desc()).limit(limit).all()
        for ch in cheques:
             movimientos.append({"fecha": ch.fecha_cobro, "descripcion": f"Cheque Cobrado #{ch.numero} - {ch.banco}", "monto": ch.monto, "tipo": "ingreso"})

        # Egresos
        gastos = db.query(Gasto).filter(Gasto.metodo_pago == MetodoPagoGasto.TRANSFERENCIA, Gasto.destino_caja == DestinoCaja.SANTANDER).order_by(Gasto.fecha.desc()).limit(limit).all()
        for g in gastos:
             movimientos.append({"fecha": g.fecha, "descripcion": f"Gasto Transf: {g.categoria}", "monto": g.total, "tipo": "egreso"})
        
        pagos = db.query(MovimientoProveedorCC).filter(MovimientoProveedorCC.tipo == TipoMovimientoProveedorCC.HABER, MovimientoProveedorCC.metodo_pago == MetodoPago.TRANSFERENCIA, MovimientoProveedorCC.destino_caja == DestinoCaja.SANTANDER).order_by(MovimientoProveedorCC.fecha.desc()).limit(limit).all()
        for p in pagos:
             movimientos.append({"fecha": p.fecha, "descripcion": f"Pago Prov Transf {p.proveedor.razon_social}", "monto": p.monto, "tipo": "egreso"})
             
        compras = db.query(Compra).filter(Compra.pagada == True, Compra.metodo_pago == MetodoPago.TRANSFERENCIA, Compra.destino_caja == DestinoCaja.SANTANDER).order_by(Compra.fecha.desc()).limit(limit).all()
        for c in compras:
             movimientos.append({"fecha": c.fecha, "descripcion": f"Compra Transf #{c.id} - {c.proveedor}", "monto": c.costo_total, "tipo": "egreso"})


    # 3. MERCADOPAGO
    elif caja == "mercadopago":
        # Ingresos
        ventas_mp = db.query(Venta).filter(
            Venta.estado_pago == EstadoPago.PAGADO,
            or_(
                Venta.metodo_pago == MetodoPago.MERCADOPAGO,
                (Venta.metodo_pago == MetodoPago.TRANSFERENCIA) & (Venta.destino_caja == DestinoCaja.MERCADOPAGO)
            )
        ).order_by(Venta.fecha.desc()).limit(limit).all()
        for v in ventas_mp:
             desc = "Venta MP" if v.metodo_pago == MetodoPago.MERCADOPAGO else "Venta Transf MP"
             movimientos.append({"fecha": v.fecha, "descripcion": f"{desc} #{v.id} - {v.cliente_snapshot}", "monto": v.total, "tipo": "ingreso"})

        cobros_mp = db.query(MovimientoCuentaCorriente).filter(
            MovimientoCuentaCorriente.tipo == TipoMovimientoCC.HABER,
            or_(
                MovimientoCuentaCorriente.metodo_pago == MetodoPago.MERCADOPAGO,
                (MovimientoCuentaCorriente.metodo_pago == MetodoPago.TRANSFERENCIA) & (MovimientoCuentaCorriente.destino_caja == DestinoCaja.MERCADOPAGO)
            )
        ).order_by(MovimientoCuentaCorriente.fecha.desc()).limit(limit).all()
        for c in cobros_mp:
             movimientos.append({"fecha": c.fecha, "descripcion": f"Cobro MP #{c.id} - {c.cliente.nombre}", "monto": c.monto, "tipo": "ingreso"})

        # Egresos
        gastos = db.query(Gasto).filter(Gasto.metodo_pago == MetodoPagoGasto.TRANSFERENCIA, Gasto.destino_caja == DestinoCaja.MERCADOPAGO).order_by(Gasto.fecha.desc()).limit(limit).all()
        for g in gastos:
             movimientos.append({"fecha": g.fecha, "descripcion": f"Gasto MP: {g.categoria}", "monto": g.total, "tipo": "egreso"})
        
        pagos = db.query(MovimientoProveedorCC).filter(MovimientoProveedorCC.tipo == TipoMovimientoProveedorCC.HABER, MovimientoProveedorCC.metodo_pago == MetodoPago.TRANSFERENCIA, MovimientoProveedorCC.destino_caja == DestinoCaja.MERCADOPAGO).order_by(MovimientoProveedorCC.fecha.desc()).limit(limit).all()
        for p in pagos:
             movimientos.append({"fecha": p.fecha, "descripcion": f"Pago Prov MP {p.proveedor.razon_social}", "monto": p.monto, "tipo": "egreso"})

        compras = db.query(Compra).filter(
            Compra.pagada == True, 
            or_(
                Compra.metodo_pago == MetodoPago.MERCADOPAGO,
                (Compra.metodo_pago == MetodoPago.TRANSFERENCIA) & (Compra.destino_caja == DestinoCaja.MERCADOPAGO)
            )
        ).order_by(Compra.fecha.desc()).limit(limit).all()
        for c in compras:
             movimientos.append({"fecha": c.fecha, "descripcion": f"Compra MP #{c.id} - {c.proveedor}", "monto": c.costo_total, "tipo": "egreso"})


    # 4. CHEQUES
    elif caja == "cheques":
        cheques = db.query(Cheque).filter(Cheque.estado == EstadoCheque.PENDIENTE).order_by(Cheque.fecha_emision.desc()).limit(limit).all()
        for ch in cheques:
             movimientos.append({"fecha": ch.fecha_emision, "descripcion": f"Cheque en Cartera #{ch.numero} - {ch.banco} ({ch.cuit_emisor})", "monto": ch.monto, "tipo": "ingreso"})


    # Ordenar y cortar
    movimientos.sort(key=lambda x: x["fecha"], reverse=True)
    movimientos = movimientos[:limit]
    
    return movimientos
