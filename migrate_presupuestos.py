from app.database import engine, Base
from app.models import Presupuesto, PresupuestoItem

def migrate():
    print("Creando tablas de Presupuestos...")
    Base.metadata.create_all(bind=engine)
    print("Tablas creadas con éxito.")

if __name__ == "__main__":
    migrate()
