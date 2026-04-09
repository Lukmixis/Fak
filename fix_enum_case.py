import sqlite3

def fix_enum_case():
    conn = sqlite3.connect("crm_ferronik.db")
    cursor = conn.cursor()
    
    # Update ID 39 from 'haber' to 'HABER'
    print("Updating Movimiento CC ID 39 to HABER (uppercase)...")
    cursor.execute("UPDATE movimientos_cc SET tipo = 'HABER' WHERE id = 39")
    
    if cursor.rowcount > 0:
        print("Success: Updated 1 row.")
    else:
        print("Error: Row not found.")
        
    conn.commit()
    conn.close()

if __name__ == "__main__":
    fix_enum_case()
