import requests
import json

BASE_URL = "http://127.0.0.1:8000/api"

def check_alternative_routes():
    # 1. Test /api/acopios/pendientes
    print("Testing /api/acopios/pendientes?cliente_id=1 ...")
    try:
        r = requests.get(f"{BASE_URL}/acopios/pendientes?cliente_id=1")
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            print("Data:", r.json())
        else:
            print("Error:", r.text)
    except Exception as e:
        print(f"Exception: {e}")

    # 2. Test /api/acopios/retirar (POST)
    print("\nTesting /api/acopios/retirar (POST) with dummy data...")
    try:
        data = {"venta_item_id": 99999, "cantidad": 1, "usuario": "test"}
        r = requests.post(f"{BASE_URL}/acopios/retirar", json=data)
        print(f"Status: {r.status_code}")
        # Expect 404 (Item not found) or 422 if schema matches, but NOT 404 (Not Found URL)
        print("Response:", r.text)
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    check_alternative_routes()
