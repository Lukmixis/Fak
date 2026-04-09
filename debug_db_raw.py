import sqlite3

def check_raw_data():
    conn = sqlite3.connect('crm_ferronik.db')
    cursor = conn.cursor()
    
    print("--- RAW DATA FROM ventas ---")
    try:
        cursor.execute("SELECT id, estado_pago, entregado FROM ventas LIMIT 5")
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print(e)
    finally:
        conn.close()

if __name__ == "__main__":
    check_raw_data()
