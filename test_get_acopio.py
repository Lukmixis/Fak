import urllib.request
import urllib.error

def test_get_acopios(cliente_id):
    url = f"http://127.0.0.1:8000/api/clientes/{cliente_id}/acopio-mercaderia"
    print(f"Testing GET {url} ...")
    
    try:
        with urllib.request.urlopen(url) as response:
            print(f"Success: {response.status}")
            print(response.read().decode())
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code}")
        print(e.read().decode())
    except urllib.error.URLError as e:
        print(f"URLError: {e.reason}")

if __name__ == "__main__":
    # Test with valid ID (assuming 1 exists or at least matches route)
    test_get_acopios(1)
    
    # Test with invalid ID type to see if it causes 404
    test_get_acopios("undefined")
