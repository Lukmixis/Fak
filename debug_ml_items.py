import sys
import os
from sqlalchemy import text, inspect

# Add current dir to path
sys.path.append(os.getcwd())

from app.database import engine

def debug_table():
    print(">>> START DEBUG ML_ITEMS <<<")
    inspector = inspect(engine)
    if not inspector.has_table("ml_items"):
        print("Table ml_items DOES NOT EXIST.")
    else:
        print("Table ml_items EXISTS.")
        columns = [c['name'] for c in inspector.get_columns("ml_items")]
        print(f"Columns: {columns}")
        
    print(">>> END DEBUG ML_ITEMS <<<")

if __name__ == "__main__":
    debug_table()
