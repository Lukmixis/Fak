
import sys
import os
import requests
import time

sys.path.append(os.getcwd())
from app.database import SessionLocal
from app.models import MLConfig

def check_status():
    db = SessionLocal()
    config = db.query(MLConfig).filter(MLConfig.id == 1).first()
    
    if not config or not config.access_token:
        print("No configurado")
        return

    headers = {"Authorization": f"Bearer {config.access_token}"}
    
    print("Probando conexión API con 1 request simple...")
    try:
        # Pedimos solo 1 item para ver si pasa
        r = requests.get(f"https://api.mercadolibre.com/users/{config.user_id}/items/search?status=active&limit=1", headers=headers)
        
        print(f"Status Code: {r.status_code}")
        
        if r.ok:
            print("[OK] Conexion EXITOSA. El bloqueo ha terminado.")
        elif r.status_code == 429:
            print("[BLOQUEADO] 429 Too Many Requests.")
            retry_after = r.headers.get("Retry-After")
            if retry_after:
                print(f"MercadoLibre pide esperar {retry_after} segundos.")
            else:
                print("No se especifico tiempo de espera, probar en 5 min.")
        else:
             print(f"Error desconocido: {r.text}")
             
    except Exception as e:
        print(f"Excepcion: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    check_status()
