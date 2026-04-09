"""
CRM Ferronik - Router de Productos
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..models import Producto, MovimientoStock, TipoMovimientoStock, VentaItem
from ..schemas import (
    ProductoCreate, ProductoResponse, 
    MovimientoStockCreate, MovimientoStockResponse
)

router = APIRouter()


@router.get("/", response_model=List[ProductoResponse])
def listar_productos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Lista todos los productos, ordenados por 'orden' custom"""
    productos = db.query(Producto).order_by(Producto.orden.asc(), Producto.codigo.asc()).offset(skip).limit(limit).all()
    return productos


@router.post("/reordenar")
def reordenar_productos(orden_data: List[dict], db: Session = Depends(get_db)):
    """
    Recibe una lista de dicts: [{"codigo": "...", "orden": 0}, ...]
    Actualiza el campo 'orden' para cada producto.
    """
    for item in orden_data:
        codigo = item.get("codigo")
        nuevo_orden = item.get("orden")
        
        if codigo is not None and nuevo_orden is not None:
            # Update directo para velocidad
            db.query(Producto).filter(Producto.codigo == codigo).update({"orden": nuevo_orden})
    
    db.commit()
    return {"message": "Orden actualizado"}


@router.get("/{codigo}", response_model=ProductoResponse)
def obtener_producto(codigo: str, db: Session = Depends(get_db)):
    """Obtiene un producto por código"""
    producto = db.query(Producto).filter(Producto.codigo == codigo).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@router.post("/", response_model=ProductoResponse)
def crear_producto(producto: ProductoCreate, db: Session = Depends(get_db)):
    """Crea un nuevo producto"""
    # Verificar si ya existe
    existente = db.query(Producto).filter(Producto.codigo == producto.codigo).first()
    if existente:
        raise HTTPException(status_code=400, detail="Ya existe un producto con ese código")
    
    db_producto = Producto(**producto.model_dump())
    db.add(db_producto)
    db.commit()
    db.refresh(db_producto)
    return db_producto


@router.put("/{codigo}", response_model=ProductoResponse)
def actualizar_producto(codigo: str, producto: ProductoCreate, db: Session = Depends(get_db)):
    """Actualiza un producto existente"""
    db_producto = db.query(Producto).filter(Producto.codigo == codigo).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    for key, value in producto.model_dump().items():
        if key != "codigo":  # No cambiar el código
            setattr(db_producto, key, value)
    
    db.commit()
    db.refresh(db_producto)
    return db_producto


@router.delete("/{codigo}")
def eliminar_producto(codigo: str, db: Session = Depends(get_db)):
    """Elimina un producto"""
    db_producto = db.query(Producto).filter(Producto.codigo == codigo).first()
    if not db_producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    # Deep delete: Eliminar dependencias manualmente
    # Verificar si hay ventas activas (Items de venta)
    item_venta = db.query(VentaItem).filter(VentaItem.producto_codigo == codigo).first()
    if item_venta:
         raise HTTPException(status_code=400, detail="No se puede eliminar el producto porque es parte de ventas existentes. Elimine las ventas primero.")

    try:
        # 1. Eliminar Movimientos Stock (Historial de stock)
        # db.query(MovimientoStock).filter(MovimientoStock.producto_codigo == codigo).delete()
        for mov in db.query(MovimientoStock).filter(MovimientoStock.producto_codigo == codigo).all():
            db.delete(mov)

        # 2. Eliminar Items de Compra (si existieran y se permite)
        # db.query(CompraItem).filter(CompraItem.producto_codigo == codigo).delete()

        # 3. Eliminar Producto
        db.delete(db_producto)
        db.commit()
    except Exception as e:
        db.rollback()
        # Check for integrity error (foreign key constraint)
        if "foreign key constraint" in str(e).lower() or "integrityerror" in str(e).lower():
            raise HTTPException(status_code=400, detail="No se puede eliminar el producto porque tiene dependencias protegidas.")
        raise HTTPException(status_code=500, detail=f"Error al eliminar: {str(e)}")
    
    return {"message": "Producto eliminado correctamente"}


# ============================================================
# MOVIMIENTOS DE STOCK
# ============================================================

@router.get("/{codigo}/stock", response_model=List[MovimientoStockResponse])
def listar_movimientos_stock(codigo: str, db: Session = Depends(get_db)):
    """Lista los movimientos de stock de un producto"""
    producto = db.query(Producto).filter(Producto.codigo == codigo).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    return producto.movimientos_stock


@router.post("/{codigo}/stock", response_model=MovimientoStockResponse)
def registrar_movimiento_stock(codigo: str, movimiento: MovimientoStockCreate, db: Session = Depends(get_db)):
    """Registra un movimiento de stock (entrada/salida)"""
    producto = db.query(Producto).filter(Producto.codigo == codigo).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    db_movimiento = MovimientoStock(
        producto_codigo=codigo,
        tipo=TipoMovimientoStock(movimiento.tipo.value),
        cantidad=movimiento.cantidad,
        motivo=movimiento.motivo
    )
    db.add(db_movimiento)
    db.commit()
    db.refresh(db_movimiento)
    return db_movimiento


@router.get("/{codigo}/stock-actual")
def obtener_stock_actual(codigo: str, db: Session = Depends(get_db)):
    """Obtiene el stock actual de un producto"""
    producto = db.query(Producto).filter(Producto.codigo == codigo).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    
    return {
        "codigo": codigo,
        "nombre": producto.nombre,
        "inventario_inicial": producto.inventario_inicial,
        "stock_actual": producto.stock_actual
    }
