import requests
import json

try:
    # Target port 8001 where the error is happening
    response = requests.get("http://127.0.0.1:8001/api/ventas?limit=10") 
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Sales count: {len(data)}")
    else:
        print("Error content:")
        print(response.text) # This will print the Traceback or Internal Server Error message
except Exception as e:
    print(f"Exception: {e}")
