"""
Configuración global del CRM Ferronik
"""
import os

# Credenciales MercadoLibre
ML_APP_ID = "3644104368008464"
ML_CLIENT_SECRET = "RZyK6MvnQ6vY6wrXhTrA8pAX7ZH4RU4l"

# URL Base (Ngrok o Localhost)
# IMPORTANTE: Esta URL debe coincidir con la configurada en la App de MercadoLibre
BASE_URL = "https://preflagellated-hugo-resonantly.ngrok-free.dev"

ML_REDIRECT_URI = f"{BASE_URL}/api/ml/callback"
