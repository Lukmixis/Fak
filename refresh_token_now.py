from app.database import SessionLocal
from app.routers.mercadolibre import refresh_token_internal

def run_refresh():
    print("Iniciando refresco de token...")
    db = SessionLocal()
    success = refresh_token_internal(db)
    db.close()
    
    if success:
        print("✅ Token refrescado correctamente. Ya puedes importar.")
    else:
        print("❌ Error al refrescar (quizás el refresh_token también venció). Debes reconectar manualmente.")

if __name__ == "__main__":
    run_refresh()
