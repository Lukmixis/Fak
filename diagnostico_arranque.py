import sys
import traceback

print("--- INICIANDO DIAGNOSTICO DE ARRANQUE ---")

try:
    print("1. Intentando importar app.main...")
    from app import main
    print("✅ app.main importado correctamente.")
except Exception:
    print("❌ ERROR CRITICO AL IMPORTAR app.main:")
    traceback.print_exc()
    sys.exit(1)

print("--- DIAGNOSTICO FINALIZADO OK ---")
