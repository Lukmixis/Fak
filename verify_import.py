
try:
    from app.routers import mercadolibre
    print("SUCCESS: app.routers.mercadolibre imported correctly.")
except ImportError as e:
    print(f"FAIL: {e}")
except Exception as e:
    print(f"FAIL: {e}")
