import urllib.request
import json
import urllib.error
import time

def test_endpoint():
    # 1. Check health
    try:
        with urllib.request.urlopen("http://127.0.0.1:8000/api/health") as res:
            print(f"Health Check: {res.status}")
    except Exception as e:
        print(f"Health Check Failed: {e}")
        return

    # 2. Check Retiro
    url = "http://127.0.0.1:8000/api/acopios/retirar"
    data = {
        "venta_item_id": 1,
        "cantidad": 0.5, # Smaller amount to avoid emptying it if logical test works
        "usuario": "VerificationScript"
    }
    
    jsondata = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=jsondata, method='POST')
    req.add_header('Content-Type', 'application/json')
    
    print(f"POSTing to {url}...")
    
    try:
        with urllib.request.urlopen(req) as response:
            print(f"Success: {response.status}")
            print(response.read().decode())
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code}")
        print(e.read().decode())
    except urllib.error.URLError as e:
        print(f"URLError: {e.reason}")

if __name__ == "__main__":
    time.sleep(1) # Give server a sec
    test_endpoint()
