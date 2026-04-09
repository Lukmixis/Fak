import sys
import os
import urllib.request
import json

# Setup path
sys.path.append(os.getcwd())

print("Testing via HTTP (urllib)...")
    urls = [
        "http://127.0.0.1:8000/api/clientes/1",
        "http://127.0.0.1:8000/api/clientes/1/cuenta-corriente",
        "http://127.0.0.1:8000/api/clientes/1/acopio-mercaderia"
    ]
    
    for url in urls:
        print(f"\nRequesting {url}...")
        try:
            with urllib.request.urlopen(url) as response:
                print(f"  Status: {response.status}")
                print(f"  OK")
        except Exception as e:
            print(f"  Failed: {e}")
        
except urllib.error.HTTPError as e:
    print(f"HTTP Error: {e.code} - {e.reason}")
    print(e.read().decode('utf-8'))
except urllib.error.URLError as e:
    print(f"URL Error: {e.reason}")
    print("Is the server running on localhost:8000?")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()

