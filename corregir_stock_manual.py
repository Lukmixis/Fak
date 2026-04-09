import sqlite3

MOVIMIENTO_ID = 203
CANTIDAD_CORRECTA = 0.4

print(f"Corrigiendo Movimiento Stock ID {MOVIMIENTO_ID} a {CANTIDAD_CORRECTA}...")

try:
    conn = sqlite3.connect("crm_ferronik.db")
    cursor = conn.cursor()
    
    cursor.execute("UPDATE movimientos_stock SET cantidad = ? WHERE id = ?", (CANTIDAD_CORRECTA, MOVIMIENTO_ID))
    
    if cursor.rowcount > 0:
        print("   [OK] Stock corregido.")
    else:
        print("   [ERROR] No se pudo encontrar/actualizar el movimiento.")

    conn.commit()
    
except Exception as e:
    print(f"Error: {e}")
finally:
    conn.close()
