from app.database import SessionLocal
from app.models import Cliente, Venta, VentaItem

db = SessionLocal()

# Buscar cliente
cliente = db.query(Cliente).filter(Cliente.nombre.ilike("%Bruno%")).first()

if not cliente:
    print("X No se encontro un cliente con nombre 'Bruno'")
else:
    print(f"OK Cliente encontrado: {cliente.nombre} (ID: {cliente.id})")
    print(f"Saldo CC actual: ${cliente.saldo_cuenta_corriente}")
    
    # Buscar ultimas ventas
    ventas = db.query(Venta).filter(Venta.cliente_id == cliente.id).order_by(Venta.fecha.desc()).limit(5).all()
    
    print("\n--- ÚLTIMAS VENTAS DE BRUNO ---")
    for v in ventas:
        print(f"ID: {v.id} | Fecha: {v.fecha} | Total: ${v.total} | Estado Pago: {v.estado_pago.value}")
        print(f"   Items:")
        for item in v.items:
            print(f"   - {item.producto_codigo} (Cant: {item.cantidad}) - ${item.precio_unitario}")
        print("-" * 30)

db.close()
