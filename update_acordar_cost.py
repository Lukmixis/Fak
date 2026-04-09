from app.database import SessionLocal
from app.models import MLShippingConfig

db = SessionLocal()
config = db.query(MLShippingConfig).filter(MLShippingConfig.id == 1).first()

if not config:
    print("Creando configuración de envío inicial...")
    config = MLShippingConfig(
        id=1,
        flex_cercano=4500,
        flex_medio=6800,
        flex_lejano=9800,
        acordar_envio=9500  # Nuevo valor solicitado
    )
    db.add(config)
else:
    print(f"Actualizando costo Acordar (Anterior: ${config.acordar_envio})")
    config.acordar_envio = 9500

db.commit()
print("Configuración actualizada: Acordar Envío = $9.500 (Bruto)")
db.close()
