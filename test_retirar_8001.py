import requests
import json

BASE_URL = "http://127.0.0.1:8001/api"

def check_retirar():
    # We need a valid venta_item_id. From previous test output, we likely have items.
    # The previous test output didn't show the body, just length 258.
    
    # 1. Get items to find an ID
    items = []
    try:
        r = requests.get(f"{BASE_URL}/clientes/1/acopio-mercaderia")
        items = r.json()
        print("Items found:", len(items))
    except:
        print("Failed to get items")
        return

    if not items:
        print("No items to test return.")
        return

    item_id = items[0]['id']
    print(f"Testing Return for Item ID: {item_id}")

    # 2. Try to return 0.0 (validation only) or small amount
    data = {
        "venta_item_id": item_id,
        "cantidad": 0.001,
        "usuario": "TestBot"
    }
    
    try:
        r = requests.post(f"{BASE_URL}/acopios/retirar", json=data)
        print(f"Status: {r.status_code}")
        print("Response:", r.text)
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    check_retirar()
