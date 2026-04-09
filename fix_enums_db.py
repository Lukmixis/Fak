import sqlite3

print("Corrigiendo valores de ENUM en movimientos_proveedor_cc...")

try:
    conn = sqlite3.connect("crm_ferronik.db")
    cursor = conn.cursor()
    
    # Corregir haber -> HABER
    cursor.execute("UPDATE movimientos_proveedor_cc SET tipo = 'HABER' WHERE tipo = 'haber'")
    changes_haber = cursor.rowcount
    print(f"Corregidos 'haber' -> 'HABER': {changes_haber}")

    # Corregir debe -> DEBE
    cursor.execute("UPDATE movimientos_proveedor_cc SET tipo = 'DEBE' WHERE tipo = 'debe'")
    changes_debe = cursor.rowcount
    print(f"Corregidos 'debe' -> 'DEBE': {changes_debe}")

    # Corregir metodo_pago en movimientos_proveedor_cc
    print("\nCorrigiendo metodo_pago en movimientos_proveedor_cc...")
    mapping = {
        'transferencia': 'TRANSFERENCIA',
        'efectivo': 'EFECTIVO',
        'cheque': 'CHEQUE',
        'mercadopago': 'MERCADOPAGO',
        'cuenta_corriente': 'CUENTA_CORRIENTE'
    }
    for old, new in mapping.items():
        cursor.execute(f"UPDATE movimientos_proveedor_cc SET metodo_pago = '{new}' WHERE metodo_pago = '{old}'")
        if cursor.rowcount > 0:
            print(f"  Corregido '{old}' -> '{new}': {cursor.rowcount}")

    # Corregir metodo_pago en ventas (por si acaso)
    print("\nCorrigiendo metodo_pago en ventas...")
    for old, new in mapping.items():
        cursor.execute(f"UPDATE ventas SET metodo_pago = '{new}' WHERE metodo_pago = '{old}'")
        if cursor.rowcount > 0:
            print(f"  Corregido '{old}' -> '{new}': {cursor.rowcount}")
    
    conn.commit()
    print("[OK] Corrección finalizada.")

except Exception as e:
    print(f"[ERROR] {e}")

finally:
    if conn:
        conn.close()
