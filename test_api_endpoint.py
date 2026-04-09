import requests
import sys

# Try catch to handle if server is not running or other issues
try:
    print("Testing /api/ml/sales endpoint...")
    r = requests.get("http://localhost:8000/api/ml/sales")
    print(f"Status: {r.status_code}")
    
    if r.status_code == 200:
        data = r.json()
        print(f"Items returned: {len(data)}")
        if len(data) > 0:
            print("First item sample:")
            print(data[0])
            
            # Check for typically problematic fields
            sample = data[0]
            if sample.get('producto_nombre') is None:
                print("WARNING: producto_nombre is None")
            if sample.get('ml_title') is None:
                print("WARNING: ml_title is None")
    else:
        print("Error response:")
        print(r.text)

except Exception as e:
    print(f"Connection failed: {e}")
