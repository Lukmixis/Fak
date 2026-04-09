import sys
import os
from fastapi.routing import APIRoute

sys.path.append(os.getcwd())
from app.main import app

print("Listing all registered routes:")
for route in app.routes:
    if isinstance(route, APIRoute):
        print(f"{route.methods} {route.path}")
