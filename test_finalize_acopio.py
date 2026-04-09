import requests
import json

BASE_URL = "http://127.0.0.1:8001/api"

def test_finalize():
    # 1. Get acopios for client 1
    item_id = 1
    print(f"Attempting to finalize Item ID {item_id}...")

    url = f"{BASE_URL}/acopios/{item_id}/finalizar"
    try:
        r = requests.post(url)
        print(f"Status: {r.status_code}")
        print("Response:", r.text)
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_finalize()
