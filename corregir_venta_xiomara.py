import sqlite3
from datetime import datetime

VENTA_ID = 5
PROVEEDOR_ID = 2  # Juan Perimetrales
MONTO_VENTA = 80000.0
CLIENTE_NOMBRE = "Xiomara"
PRODUCTO_CODIGO = "231"
CANTIDAD_CORRECTA = 0.4 # 10 metros * 0.04

print(f"Iniciando corrección de Venta #{VENTA_ID} ({CLIENTE_NOMBRE})...")

try:
    conn = sqlite3.connect("crm_ferronik.db")
    cursor = conn.cursor()
    
    # 1. Actualizar ID en Venta
    print("1. Asignando Proveedor en Venta...")
    cursor.execute("UPDATE ventas SET proveedor_id = ? WHERE id = ?", (PROVEEDOR_ID, VENTA_ID))
    if cursor.rowcount > 0:
        print("   [OK] Venta actualizada.")
    else:
        print("   [ERROR] Venta no encontrada.")
        
    # 2. Corregir Stock
    print("2. Corrigiendo Stock...")
    cursor.execute("""
        UPDATE movimientos_stock 
        SET cantidad = ? 
        WHERE motivo LIKE ? AND producto_codigo = ? AND tipo = 'salida'
    """, (CANTIDAD_CORRECTA, f"%Venta #{VENTA_ID}%", PRODUCTO_CODIGO))
    
    if cursor.rowcount > 0:
        print(f"   [OK] Stock corregido a {CANTIDAD_CORRECTA} unidades.")
    else:
        print("   [WARNING] No se encontró el movimiento de stock para corregir. (Quizás ya se corrigió o motivo diferente)")

    # 3. Registrar Pago a Proveedor
    print("3. Registrando en Cuenta Corriente Proveedor...")
    
    # Verificar si ya existe para no duplicar
    cursor.execute("""
        SELECT id FROM movimientos_proveedor_cc 
        WHERE descripcion LIKE ? AND proveedor_id = ?
    """, (f"%Venta #{VENTA_ID}%", PROVEEDOR_ID))
    
    if cursor.fetchone():
        print("   [INFO] El movimiento en CC Proveedor ya existe. Saltando.")
    else:
        cursor.execute("""
            INSERT INTO movimientos_proveedor_cc 
            (proveedor_id, fecha, tipo, monto, descripcion, metodo_pago, destino_caja)
            VALUES (?, datetime('now'), 'haber', ?, ?, 'transferencia', NULL)
        """, (PROVEEDOR_ID, MONTO_VENTA, f"Cobro directo Venta #{VENTA_ID} (Cliente {CLIENTE_NOMBRE})"))
        
        print("   [OK] Movimiento CC registrado.")
        
        # Actualizar saldo cache del proveedor
        cursor.execute("UPDATE proveedores SET saldo_cc = saldo_cc - ? WHERE id = ?", (MONTO_VENTA, PROVEEDOR_ID))
        print("   [OK] Saldo proveedor actualizado.")

    conn.commit()
    print("\nCORRECCIÓN COMPLETADA EXITOSAMENTE.")

except Exception as e:
    print(f"\n[ERROR CRÍTICO]: {e}")
    if conn:
        conn.rollback()
finally:
    if conn:
        conn.close()
