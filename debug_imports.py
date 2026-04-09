try:
    print("1. Importando models...")
    from app import models
    print("Models importado OK")
    
    print("2. Importando schemas...")
    from app import schemas
    print("Schemas importado OK")
    
    print("3. Importando routers.ventas...")
    from app.routers import ventas
    print("Routers.ventas importado OK")
    
    print("4. Importando routers.vendedores...")
    from app.routers import vendedores
    print("Routers.vendedores importado OK")
    
except Exception as e:
    import traceback
    traceback.print_exc()
