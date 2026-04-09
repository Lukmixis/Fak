import requests

try:
    response = requests.delete("http://localhost:8000/api/ml/sales/reset")
    if response.ok:
        print(f"Exito: {response.json()}")
    else:
        print(f"Error {response.status_code}: {response.text}")
except Exception as e:
    print(f"Fallo de conexión: {e}")
