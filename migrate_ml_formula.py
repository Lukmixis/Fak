"""
Migracion: Agregar columnas total_a_acreditar y costo_envio_manual a ml_sales
y recalcular todas las ventas existentes con la nueva formula.

Ejecutar: py migrate_ml_formula.py
"""
import shutil
import os
from datetime import datetime

# Backup de la DB
DB_PATH = os.path.join(os.path.dirname(__file__), "crm_ferronik.db")
BACKUP_PATH = DB_PATH + f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

if os.path.exists(DB_PATH):
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print(f"[OK] Backup creado: {BACKUP_PATH}")
else:
    print("[WARN] No se encontro la base de datos, continuando de todas formas...")

from app.database import SessionLocal, engine
from sqlalchemy import text

db = SessionLocal()

# --- PASO 1: Agregar columnas si no existen ---
try:
    db.execute(text("ALTER TABLE ml_sales ADD COLUMN total_a_acreditar FLOAT DEFAULT 0.0"))
    print("[OK] Columna 'total_a_acreditar' agregada")
except Exception as e:
    if "duplicate column" in str(e).lower():
        print("[INFO] Columna 'total_a_acreditar' ya existe")
    else:
        print(f"[WARN] Error agregando total_a_acreditar: {e}")

try:
    db.execute(text("ALTER TABLE ml_sales ADD COLUMN costo_envio_manual FLOAT"))
    print("[OK] Columna 'costo_envio_manual' agregada")
except Exception as e:
    if "duplicate column" in str(e).lower():
        print("[INFO] Columna 'costo_envio_manual' ya existe")
    else:
        print(f"[WARN] Error agregando costo_envio_manual: {e}")

db.commit()

# --- PASO 2: Recalcular ventas existentes ---
from app.models import MLSale, MLShippingConfig

shipping_config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()
sales = db.query(MLSale).all()

print(f"\nRecalculando {len(sales)} ventas con la nueva formula...")

updated = 0
for sale in sales:
    # Recalcular total_a_acreditar desde los datos guardados
    # total_a_acreditar = precio_bruto - comision_bruta - impuestos
    precio_bruto = (sale.precio_total_neto or 0) * 1.21
    comision_bruta = (sale.comision_total_neta or 0) * 1.21
    impuestos = sale.costo_fijo_neto or 0  # En la vieja formula, costo_fijo incluia impuestos
    
    total_a_acreditar = precio_bruto - comision_bruta - impuestos
    
    # Para ME2, restar el costo de envio que ML cobra (ya estaba guardado como costo_envio_neto)
    if sale.shipping_type == "mercado_envios":
        costo_envio_ml = (sale.costo_envio_neto or 0) * 1.21  # Aproximacion del bruto
        total_a_acreditar -= costo_envio_ml
    
    sale.total_a_acreditar = round(total_a_acreditar, 2)
    
    # Recalcular ganancia con nueva formula
    ingreso_neto = total_a_acreditar / 1.21
    costo_productos = sale.costo_productos_total or 0
    
    if sale.shipping_type == "mercado_envios":
        costo_envio_neto = 0  # Ya incluido en total_a_acreditar
    elif sale.shipping_type and sale.shipping_type.startswith("flex") and shipping_config:
        costo_envio_neto = getattr(shipping_config, sale.shipping_type, 7500.0)
    elif sale.shipping_type == "acordar" and shipping_config:
        costo_acordar = shipping_config.acordar_envio or 9500
        costo_envio_neto = costo_acordar / 1.21
    else:
        costo_envio_neto = 0
    
    sale.costo_envio_neto = round(costo_envio_neto, 2)
    sale.ganancia_neta = round(ingreso_neto - costo_envio_neto - costo_productos, 2)
    sale.margen_neto = round((sale.ganancia_neta / costo_productos * 100) if costo_productos > 0 else 0, 2)
    
    updated += 1

db.commit()
print(f"[OK] {updated} ventas recalculadas exitosamente")

# Mostrar un ejemplo
if sales:
    s = sales[0]
    print(f"\nEjemplo (Order #{s.order_id}):")
    print(f"   Total a Acreditar: ${s.total_a_acreditar:,.2f}")
    print(f"   Ingreso Neto:      ${s.total_a_acreditar / 1.21:,.2f}")
    print(f"   Costo Envio Neto:  ${s.costo_envio_neto:,.2f}")
    print(f"   Costo Productos:   ${s.costo_productos_total:,.2f}")
    print(f"   Ganancia Neta:     ${s.ganancia_neta:,.2f}")
    print(f"   Margen:            {s.margen_neto:.1f}%")
    print(f"   Tipo Envio:        {s.shipping_type}")

db.close()
print("\nMigracion completada!")
