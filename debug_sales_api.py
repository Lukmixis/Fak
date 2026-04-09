import requests
import json

try:
    response = requests.get('http://localhost:8000/api/ml/sales')
    if response.status_code == 200:
        data = response.json()
        print(f"Items devueltos por la API: {len(data)}")
        if len(data) > 0:
            print("Ejemplo de venta:", json.dumps(data[0], indent=2))
    else:
        print(f"Error API: {response.status_code} - {response.text}")
except Exception as e:
    print(f"Error de conexión: {e}")
