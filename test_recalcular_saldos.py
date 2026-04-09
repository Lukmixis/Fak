import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import Proveedor, MovimientoProveedorCC, Compra, TipoMovimientoProveedorCC

# Configuración de DB directa
SQLALCHEMY_DATABASE_URL = "sqlite:///./crm_ferronik.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def test_recalculo():
    print("Iniciando prueba de recálculo de saldos...")
    db = SessionLocal()
    try:
        proveedores = db.query(Proveedor).all()
        print(f"Encontrados {len(proveedores)} proveedores.")
        
        for db_proveedor in proveedores:
            print(f"\nProcesando proveedor: {db_proveedor.razon_social} (ID: {db_proveedor.id})")
            print(f"Tiene CC: {db_proveedor.tiene_cc}")
            
            if db_proveedor.tiene_cc:
                # Compras pendientes
                compras_pendientes = db.query(Compra).filter(
                    Compra.proveedor_id == db_proveedor.id,
                    Compra.pagada == False
                ).all()
                total_compras = sum(c.costo_total for c in compras_pendientes)
                print(f"  Total Compras Pendientes: {total_compras}")
                
                # Movimientos CC
                print("  Consultando movimientos CC...")
                movimientos = db.query(MovimientoProveedorCC).filter(
                    MovimientoProveedorCC.proveedor_id == db_proveedor.id
                ).all()
                
                print(f"  Encontrados {len(movimientos)} movimientos.")
                for m in movimientos:
                    print(f"    - Mov ID {m.id}: Tipo={m.tipo}, Monto={m.monto}")
                
                total_debe = sum(m.monto for m in movimientos if m.tipo == TipoMovimientoProveedorCC.DEBE)
                total_haber = sum(m.monto for m in movimientos if m.tipo == TipoMovimientoProveedorCC.HABER)
                
                print(f"  Total DEBE: {total_debe}")
                print(f"  Total HABER: {total_haber}")
                
                nuevo_saldo = total_compras + total_debe - total_haber
                print(f"  Nuevo Saldo Calculado: {nuevo_saldo}")
                
            else:
                print("  Sin CC, calculando facturas impagas...")
                pass
                
        print("\n[ÉXITO] Prueba completada sin errores.")
        
    except Exception as e:
        print("\n" + "="*50)
        print("ERROR CAPTURADO DURANTE LA EJECUCIÓN")
        print("="*50)
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_recalculo()
