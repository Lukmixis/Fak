import requests
import json

def test_fetch():
    try:
        # Simular fetch a /api/ml/sales
        print("Fetching /api/ml/sales...")
        r = requests.get("http://localhost:8000/api/ml/sales")
        
        if r.status_code != 200:
            print(f"Error {r.status_code}: {r.text}")
            return

        data = r.json()
        print(f"Success. Type: {type(data)}")
        
        if isinstance(data, list):
            print(f"Items count: {len(data)}")
            if len(data) > 0:
                print("First item sample:")
                print(json.dumps(data[0], indent=2))
                
                # Simular mapeo del frontend
                try:
                    mapped = []
                    for ml in data:
                        item = {
                            "id": ml.get("id"),
                            "is_ml": True,
                            "fecha": ml.get("fecha_venta"),
                            "tipo_venta": "mercadolibre",
                            "cliente": ml.get("buyer_nickname"),
                            "total": ml.get("precio_venta") or 0
                        }
                        mapped.append(item)
                    print("Mapping SUCCESS")
                except Exception as e:
                    print(f"Mapping FAILED: {e}")
        else:
            print("Response is NOT a list. Format unexpected.")
            print(json.dumps(data, indent=2))

    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    test_fetch()
