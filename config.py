# CRM Ferronik - Configuración
# =============================

# Base de datos
DATABASE_URL = "sqlite:///./crm_ferronik.db"

# IVA Argentina
IVA_RATE = 0.21
IVA_MEDIO = 0.105  # Para ventas sin factura (ficticio)

# Credenciales de MercadoLibre (copiadas de ML_Ventas)
ML_CLIENT_ID = "4860133672817738"
ML_CLIENT_SECRET = "Ag7GrDuueWdx0HTuN4a8JbsFcjf69XYf"
ML_REDIRECT_URI = "https://unousted-unimmaculately-gus.ngrok-free.dev/callback"

# Servidor
HOST = "127.0.0.1"
PORT = 8000

# Comisiones MercadoLibre
COMISION_ML_PORCENTAJE = 0.12  # 12%
PRECIO_UMBRAL_CARGO_FIJO = 33900
CARGO_FIJO_NETO = 2322

# Costo de envío promedio para "acordar envío"
SHIPPING_COST_ACORDAR = 9300  # Bruto con IVA
