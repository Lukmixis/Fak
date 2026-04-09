import sys
import os
import requests
sys.path.append(os.getcwd())

from app.database import SessionLocal
from app.models import MLConfig
from app.routers.mercadolibre import refresh_token_internal

def check_auth():
    db = SessionLocal()
    try:
        config = db.query(MLConfig).filter(MLConfig.id == 1).first()
        if not config:
            print("FAIL: No configuration found.")
            return

        print(f"Current Access Token (first 10): {config.access_token[:10]}...")
        if config.refresh_token:
            print(f"Current Refresh Token (first 10): {config.refresh_token[:10]}...")
        else:
            print("FAIL: No refresh token.")
            return

        # Attempt explicit refresh
        print("Attempting refresh_token_internal()...")
        success = refresh_token_internal(db)
        
        if success:
            print("SUCCESS: Token refreshed successfully!")
            print(f"New Access Token (first 10): {config.access_token[:10]}...")
        else:
            print("FAIL: Token refresh failed. Manual re-login required.")
            
    except Exception as e:
        print(f"ERROR: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    check_auth()
