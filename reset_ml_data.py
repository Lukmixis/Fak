"""
Script para resetear y reimportar ventas de MercadoLibre
Elimina datos antiguos (ventas y stock) y reimporta desde 01/01/2026
"""
import sys
import os
import requests
from datetime import datetime

# Añadir directorio actual al path
sys.path.append(os.getcwd())

from app.database import SessionLocal
from sqlalchemy import text

def reset_and_reimport():
    print("!!! Iniciando proceso de reseteo y reimportacion...")
    # Eliminada confirmación manual ya que fue autorizado por el usuario
    
    db = SessionLocal()
    try:
        print("\n1. Eliminando datos antiguos...")
        
        # 1. Borrar movimientos de stock asociados
        deleted_stock = db.execute(text("DELETE FROM movimientos_stock WHERE motivo LIKE 'Venta ML - Orden%'"))
        print(f"   [OK] Movimientos de stock eliminados: {deleted_stock.rowcount}")
        
        # 2. DROP TABLE ml_sales para asegurar que se recree con constraints (UNIQUE)
        print("   [-] Dropping table ml_sales...")
        db.execute(text("DROP TABLE IF EXISTS ml_sales"))
        db.commit()
        
        # 3. Recrear tabla
        print("   [+] Recreating table ml_sales with proper constraints...")
        from app.models import MLSale
        from app.database import engine
        MLSale.__table__.create(bind=engine)
        
        print("   [OK] Base de datos limpia y esquema actualizado.")
        
    except Exception as e:
        print(f"   [ERROR] Error restaurando DB: {e}")
        db.rollback()
        return
    finally:
        db.close()

    # 3. Reimportar
    print("\n2. Reimportando ventas (Enero 2026 a la fecha)...")
    
    # Rango de fechas
    desde = "2026-01-01"
    hasta = datetime.now().strftime("%Y-%m-%d")
    
    url = f"http://localhost:8000/api/ml/sales/import?desde={desde}&hasta={hasta}"
    
    try:
        print(f"   Connecting to {url}...")
        response = requests.get(url, timeout=300) # Timeout largo (5 mins)
        
        if response.status_code == 200:
            data = response.json()
            print("\nIMPORTACION EXITOSA!")
            print(f"   - Ventas encontradas: {data.get('orders_found')}")
            print(f"   - Ventas importadas: {data.get('sales_imported')}")
            print(f"   - Omitidas: {data.get('sales_skipped')}")
            print("\nEl Dashboard deberia estar actualizado ahora.")
        else:
            print(f"\n[ERROR] Error en la API: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.ConnectionError:
        print("\n[ERROR] No se pudo conectar con el servidor Backend (localhost:8000).")
        print("ASEGURATE DE QUE EL SERVIDOR ESTE CORRIENDO (py -m uvicorn app.main:app)")
    except Exception as e:
        print(f"\n[ERROR] Ocurrio un error: {e}")

if __name__ == "__main__":
    reset_and_reimport()
