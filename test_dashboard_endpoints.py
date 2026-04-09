# Test de los nuevos endpoints del Dashboard

import requests
import json

BASE_URL = "http://localhost:8000/api/ventas"

print("=" * 60)
print("TEST 1: Resumen del día (con desglose ML)")
print("=" * 60)

try:
    response = requests.get(f"{BASE_URL}/hoy/resumen")
    if response.ok:
        data = response.json()
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("TEST 2: Ventas diarias (últimos 14 días)")
print("=" * 60)

try:
    response = requests.get(f"{BASE_URL}/ventas/diarias?dias=14")
    if response.ok:
        data = response.json()
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("FIN DE LAS PRUEBAS")
print("=" * 60)
