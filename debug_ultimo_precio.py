from app.database import SessionLocal
from app.models import Venta, VentaItem

db = SessionLocal()

print("--- DIAGNOSTICO ULTIMO PRECIO ---")

# 1. Buscar alguna venta, para tener datos reales de prueba
item = db.query(VentaItem).join(Venta).filter(Venta.cliente_id.isnot(None)).order_by(Venta.id.desc()).first()

if item:
    cliente_id = item.venta.cliente_id
    codigo = item.producto_codigo
    precio = item.precio_unitario
    
    print(f"Datos de prueba encontrados: Cliente ID={cliente_id}, Producto='{codigo}', Precio={precio}")
    
    # 2. Simular la query del endpoint
    last_item = db.query(VentaItem).join(Venta).filter(
        Venta.cliente_id == cliente_id,
        VentaItem.producto_codigo == codigo
    ).order_by(Venta.fecha.desc()).first()
    
    if last_item:
        print(f"✅ EXITO: El sistema encuentra el ultimo precio: ${last_item.precio_unitario} ({last_item.unidad})")
    else:
        print("❌ ERROR: La query no encuentra el item (inconsistencia extraña).")
else:
    print("⚠️ No se encontraron ventas con cliente asociado para probar.")
