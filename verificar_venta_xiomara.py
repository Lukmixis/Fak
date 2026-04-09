import sqlite3
from datetime import datetime, timedelta

conn = sqlite3.connect("crm_ferronik.db")
cursor = conn.cursor()

# Buscar la venta de Xiomara (ventas recientes)
print("=" * 80)
print("BUSCANDO VENTA DE XIOMARA...")
print("=" * 80)

# Buscar en las últimas ventas
cursor.execute("""
    SELECT v.id, v.fecha, v.cliente_snapshot, v.total, v.metodo_pago, 
           v.destino_caja, v.proveedor_id
    FROM ventas v
    WHERE v.fecha >= datetime('now', '-1 hour')
    ORDER BY v.fecha DESC
    LIMIT 10
""")

ventas = cursor.fetchall()
print(f"\nÚltimas {len(ventas)} ventas:")
for v in ventas:
    print(f"\nVenta #{v[0]}")
    print(f"  Fecha: {v[1]}")
    print(f"  Cliente Snapshot: {v[2]}")
    print(f"  Total: ${v[3]:,.2f}")
    print(f"  Método Pago: {v[4]}")
    print(f"  Destino Caja: {v[5]}")
    print(f"  Proveedor ID: {v[6]}")

# Buscar específicamente por Xiomara
cursor.execute("""
    SELECT v.id, v.fecha, v.total, v.metodo_pago, v.destino_caja, v.proveedor_id
    FROM ventas v
    WHERE v.cliente_snapshot LIKE '%Xiomara%' OR v.cliente_snapshot LIKE '%xiomara%'
    ORDER BY v.fecha DESC
    LIMIT 1
""")

venta_xiomara = cursor.fetchone()
if venta_xiomara:
    venta_id = venta_xiomara[0]
    print("\n" + "=" * 80)
    print(f"VENTA DE XIOMARA ENCONTRADA: #{venta_id}")
    print("=" * 80)
    print(f"Total: ${venta_xiomara[2]:,.2f}")
    print(f"Método Pago: {venta_xiomara[3]}")
    print(f"Destino Caja: {venta_xiomara[4]}")
    print(f"Proveedor ID: {venta_xiomara[5]}")
    
    # Ver items de la venta
    print("\n--- ITEMS DE LA VENTA ---")
    cursor.execute("""
        SELECT producto_codigo, cantidad, unidad, precio_unitario
        FROM venta_items
        WHERE venta_id = ?
    """, (venta_id,))
    
    items = cursor.fetchall()
    for item in items:
        print(f"Producto: {item[0]}, Cantidad: {item[1]} {item[2]}, Precio: ${item[3]:,.2f}")
    
    # Ver movimientos de stock
    print("\n--- MOVIMIENTOS DE STOCK ---")
    cursor.execute("""
        SELECT ms.producto_codigo, ms.tipo, ms.cantidad, ms.motivo, ms.fecha
        FROM movimientos_stock ms
        WHERE ms.motivo LIKE ?
        ORDER BY ms.fecha DESC
    """, (f"%Venta #{venta_id}%",))
    
    movs_stock = cursor.fetchall()
    for ms in movs_stock:
        print(f"{ms[0]}: {ms[1].upper()} de {ms[2]} unidades - {ms[3]}")
    
    # Ver si hay movimiento de proveedor
    print("\n--- MOVIMIENTOS PROVEEDOR CC ---")
    cursor.execute("""
        SELECT mp.proveedor_id, mp.tipo, mp.monto, mp.descripcion
        FROM movimientos_proveedor_cc mp
        WHERE mp.descripcion LIKE ?
    """, (f"%Venta #{venta_id}%",))
    
    movs_prov = cursor.fetchall()
    if movs_prov:
        for mp in movs_prov:
            print(f"Proveedor #{mp[0]}: {mp[1]} ${mp[2]:,.2f} - {mp[3]}")
    else:
        print("⚠️  NO SE ENCONTRÓ MOVIMIENTO DE PROVEEDOR")
        print("     Esto significa que el pago no se registró en la CC del proveedor")
else:
    print("\n⚠️  No se encontró venta de Xiomara")

conn.close()
