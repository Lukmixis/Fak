import sqlite3

def fix_enums():
    conn = sqlite3.connect('crm_ferronik.db')
    cursor = conn.cursor()
    
    print("Fixing enums in ventas table...")
    
    # 1. Fix estado_pago: 'pagado' -> 'PAGADO'
    cursor.execute("UPDATE ventas SET estado_pago = 'PAGADO' WHERE estado_pago = 'pagado'")
    cursor.execute("UPDATE ventas SET estado_pago = 'PENDIENTE' WHERE estado_pago = 'pendiente'")
    
    # 2. Fix entregado: 'entregado' -> 'ENTREGADO' etc
    cursor.execute("UPDATE ventas SET entregado = 'ENTREGADO' WHERE entregado = 'entregado'")
    cursor.execute("UPDATE ventas SET entregado = 'PENDIENTE' WHERE entregado = 'pendiente'")
    
    # 3. Fix metodo_pago
    cursor.execute("UPDATE ventas SET metodo_pago = 'EFECTIVO' WHERE metodo_pago = 'efectivo'")
    cursor.execute("UPDATE ventas SET metodo_pago = 'TRANSFERENCIA' WHERE metodo_pago = 'transferencia'")
    cursor.execute("UPDATE ventas SET metodo_pago = 'CHEQUE' WHERE metodo_pago = 'cheque'")
    cursor.execute("UPDATE ventas SET metodo_pago = 'CUENTA_CORRIENTE' WHERE metodo_pago = 'cuenta_corriente'")
    
    # 4. Fix tipo_venta
    cursor.execute("UPDATE ventas SET tipo_venta = 'MOSTRADOR_IVA' WHERE tipo_venta = 'mostrador_iva'")
    cursor.execute("UPDATE ventas SET tipo_venta = 'MOSTRADOR_SIN_IVA' WHERE tipo_venta = 'mostrador_sin_iva'")
    cursor.execute("UPDATE ventas SET tipo_venta = 'MERCADOLIBRE' WHERE tipo_venta = 'mercadolibre'")

    conn.commit()
    print(f"Update committed. Affected rows: {conn.total_changes}")
    conn.close()

if __name__ == "__main__":
    fix_enums()
