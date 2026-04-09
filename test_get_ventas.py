import urllib.request
import urllib.error

def test_get_ventas():
    url = "http://127.0.0.1:8001/api/ventas?limit=10"
    print(f"Testing GET {url} ...")
    
    try:
        with urllib.request.urlopen(url) as response:
            print(f"Success: {response.status}")
            data = response.read().decode()
            print(f"Data length: {len(data)}")
            print("First 200 chars:", data[:200])
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code}")
        print(e.read().decode())
    except urllib.error.URLError as e:
        print(f"URLError: {e.reason}")

if __name__ == "__main__":
    test_get_ventas()
