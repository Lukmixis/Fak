"""
CRM Ferronik - Router de Reportes
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import Optional

from ..database import get_db
from ..models import Venta, Gasto, Cliente, Producto
from ..calculos_iva import calcular_balance_iva
from ..schemas import BalanceIVAResponse, ResumenVentasResponse

router = APIRouter()


@router.get("/balance-iva", response_model=BalanceIVAResponse)
def obtener_balance_iva(
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Calcula el balance de IVA (débito - crédito fiscal).
    
    - IVA Débito: IVA de las ventas (lo que debemos)
    - IVA Crédito: IVA de compras/costos (a favor)
    - Saldo positivo: A pagar
    - Saldo negativo: A favor
    """
    query = db.query(Venta)
    
    if desde:
        query = query.filter(Venta.fecha >= datetime.fromisoformat(desde))
    if hasta:
        query = query.filter(Venta.fecha <= datetime.fromisoformat(hasta))
    
    ventas = query.all()
    
    return calcular_balance_iva(ventas)


@router.get("/resumen-ventas", response_model=ResumenVentasResponse)
def resumen_ventas(
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Resumen general de ventas"""
    query = db.query(Venta)
    
    if desde:
        query = query.filter(Venta.fecha >= datetime.fromisoformat(desde))
    if hasta:
        query = query.filter(Venta.fecha <= datetime.fromisoformat(hasta))
    
    ventas = query.all()
    
    return {
        "total_ventas": len(ventas),
        "facturado_bruto": sum(v.total for v in ventas),
        "facturado_neto": sum(v.neto for v in ventas),
        "ganancia_neta": sum(v.ganancia_neta for v in ventas),
        "balance_iva": calcular_balance_iva(ventas)
    }


@router.get("/resumen-mensual")
def resumen_mensual(
    mes: int = None,
    anio: int = None,
    db: Session = Depends(get_db)
):
    """Resumen de un mes específico"""
    ahora = datetime.now()
    mes = mes or ahora.month
    anio = anio or ahora.year
    
    # Primer día del mes
    inicio_mes = datetime(anio, mes, 1)
    
    # Primer día del mes siguiente
    if mes == 12:
        fin_mes = datetime(anio + 1, 1, 1)
    else:
        fin_mes = datetime(anio, mes + 1, 1)
    
    ventas = db.query(Venta).filter(
        Venta.fecha >= inicio_mes,
        Venta.fecha < fin_mes
    ).all()
    
    gastos = db.query(Gasto).filter(
        Gasto.fecha >= inicio_mes,
        Gasto.fecha < fin_mes
    ).all()
    
    total_ventas = sum(v.total for v in ventas)
    total_neto_ventas = sum(v.neto for v in ventas)
    ganancia_bruta = sum(v.ganancia_neta for v in ventas)
    total_gastos = sum(g.total for g in gastos)
    
    return {
        "periodo": f"{anio}-{mes:02d}",
        "ventas": {
            "cantidad": len(ventas),
            "total_bruto": total_ventas,
            "total_neto": total_neto_ventas,
            "ganancia_bruta": ganancia_bruta
        },
        "gastos": {
            "cantidad": len(gastos),
            "total": total_gastos
        },
        "resultado_neto": ganancia_bruta - total_gastos,
        "balance_iva": calcular_balance_iva(ventas)
    }


@router.get("/flujo-caja")
def flujo_caja(
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Flujo de caja: ingresos vs egresos.
    Se construye automáticamente a partir de ventas y gastos.
    """
    # Por defecto, último mes
    if not desde:
        desde = (datetime.now() - timedelta(days=30)).isoformat()
    if not hasta:
        hasta = datetime.now().isoformat()
    
    fecha_desde = datetime.fromisoformat(desde)
    fecha_hasta = datetime.fromisoformat(hasta)
    
    # Ingresos (ventas)
    ventas = db.query(Venta).filter(
        Venta.fecha >= fecha_desde,
        Venta.fecha <= fecha_hasta
    ).all()
    
    # Egresos (gastos)
    gastos = db.query(Gasto).filter(
        Gasto.fecha >= fecha_desde,
        Gasto.fecha <= fecha_hasta
    ).all()
    
    total_ingresos = sum(v.total for v in ventas)
    total_egresos = sum(g.total for g in gastos)
    
    # Movimientos diarios
    movimientos = []
    
    for v in ventas:
        movimientos.append({
            "fecha": v.fecha.isoformat(),
            "tipo": "ingreso",
            "concepto": f"Venta #{v.id} ({v.tipo_venta.value})",
            "monto": v.total
        })
    
    for g in gastos:
        movimientos.append({
            "fecha": g.fecha.isoformat(),
            "tipo": "egreso",
            "concepto": f"{g.categoria}: {g.descripcion or 'Sin descripción'}",
            "monto": g.total
        })
    
    # Ordenar por fecha
    movimientos.sort(key=lambda x: x["fecha"])
    
    return {
        "periodo": {
            "desde": desde,
            "hasta": hasta
        },
        "resumen": {
            "total_ingresos": total_ingresos,
            "total_egresos": total_egresos,
            "saldo": total_ingresos - total_egresos
        },
        "movimientos": movimientos
    }


@router.get("/productos-mas-vendidos")
def productos_mas_vendidos(
    limite: int = 10,
    desde: Optional[str] = None,
    hasta: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Top de productos más vendidos"""
    from ..models import VentaItem
    
    query = db.query(
        VentaItem.producto_codigo,
        func.sum(VentaItem.cantidad).label("total_vendido"),
        func.sum(VentaItem.cantidad * VentaItem.precio_unitario).label("total_facturado")
    ).join(Venta)
    
    if desde:
        query = query.filter(Venta.fecha >= datetime.fromisoformat(desde))
    if hasta:
        query = query.filter(Venta.fecha <= datetime.fromisoformat(hasta))
    
    resultados = query.group_by(VentaItem.producto_codigo)\
                      .order_by(func.sum(VentaItem.cantidad).desc())\
                      .limit(limite)\
                      .all()
    
    productos_vendidos = []
    for codigo, cantidad, facturado in resultados:
        producto = db.query(Producto).filter(Producto.codigo == codigo).first()
        productos_vendidos.append({
            "codigo": codigo,
            "nombre": producto.nombre if producto else "Desconocido",
            "cantidad_vendida": cantidad,
            "total_facturado": facturado
        })
    
    return productos_vendidos


@router.get("/clientes-con-acopio")
def clientes_con_acopio(db: Session = Depends(get_db)):
    """
    Lista clientes con saldo de acopio (Mercadería pendiente de retiro).
    Calculado como Suma(cantidad_pendiente * precio_unitario) de items vendidos no entregados.
    """
    from ..models import VentaItem
    
    # Items pendientes: cantidad_entregada < cantidad
    items_pendientes = (
        db.query(VentaItem)
        .join(Venta)
        .filter(VentaItem.cantidad_entregada < VentaItem.cantidad)
        .all()
    )
    
    # Agrupar por cliente
    clientes_map = {}
    
    for item in items_pendientes:
        cliente_id = item.venta.cliente_id
        if not cliente_id:
            continue
            
        if cliente_id not in clientes_map:
            cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
            if not cliente: continue
            
            clientes_map[cliente_id] = {
                "id": cliente.id,
                "nombre": cliente.nombre,
                "saldo": 0.0
            }
            
        cantidad_pendiente = item.cantidad - item.cantidad_entregada
        valor_pendiente = cantidad_pendiente * item.precio_unitario
        clientes_map[cliente_id]["saldo"] += valor_pendiente
    
    clientes_con_saldo = list(clientes_map.values())
    
    # Ordenar por saldo descendente
    clientes_con_saldo.sort(key=lambda x: x["saldo"], reverse=True)
    
    return {
        "total_acopios": sum(c["saldo"] for c in clientes_con_saldo),
        "clientes": clientes_con_saldo
    }
