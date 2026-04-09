import requests
import json

BASE_URL = "http://127.0.0.1:8000/api"

def check_acopio():
    print("1. Fetching clients...")
    try:
        r = requests.get(f"{BASE_URL}/clientes")
        if r.status_code != 200:
            print(f"Error fetching clients: {r.status_code}")
            return
        
        clientes = r.json()
        print(f"Found {len(clientes)} clients.")
        
        if not clientes:
            print("No clients found. Cannot test acopio.")
            return

        first_client = clientes[0]
        client_id = first_client['id']
        print(f"Testing with Client ID: {client_id} (Name: {first_client['nombre']})")

        print(f"2. Fetching acopio for Client {client_id}...")
        url = f"{BASE_URL}/clientes/{client_id}/acopio-mercaderia"
        print(f"URL: {url}")
        
        r_acopio = requests.get(url)
        print(f"Status: {r_acopio.status_code}")
        
        if r_acopio.status_code == 200:
            data = r_acopio.json()
            print("Acopio Data:", json.dumps(data, indent=2))
        else:
            print("Error Response:", r_acopio.text)
            
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    check_acopio()
