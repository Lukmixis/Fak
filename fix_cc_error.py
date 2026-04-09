import sqlite3

def fix_movement():
    conn = sqlite3.connect("crm_ferronik.db")
    cursor = conn.cursor()
    
    # Update ID 39 from DEBE to HABER
    print("Updating Movimiento CC ID 39 to HABER...")
    cursor.execute("UPDATE movimientos_cc SET tipo = 'haber' WHERE id = 39")
    
    if cursor.rowcount > 0:
        print("Success: Updated 1 row.")
    else:
        print("Error: Row not found.")
        
    conn.commit()
    conn.close()

if __name__ == "__main__":
    fix_movement()
