import urllib.request
import json

def check(url):
    print(f"Checking {url}...")
    try:
        with urllib.request.urlopen(url) as response:
            print(f"  Status: {response.status}")
            print(f"  Body: {response.read().decode('utf-8')[:100]}...")
    except Exception as e:
        print(f"  Error: {e}")

check("http://127.0.0.1:8000/api/health")
check("http://127.0.0.1:8000/api/clientes")
check("http://127.0.0.1:8000/api/clientes/1/acopio-mercaderia")
