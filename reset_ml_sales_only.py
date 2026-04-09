from app.database import SessionLocal
from app.models import MLSale
from sqlalchemy import text

def reset_sales():
    db = SessionLocal()
    try:
        print("Cleaning ML Sales table...")
        db.query(MLSale).delete()
        db.commit()
        # Reset ID sequence if using SQLite or similar (optional, but good for clean look)
        try:
             db.execute(text("DELETE FROM sqlite_sequence WHERE name='ml_sales'"))
             db.commit()
        except:
             pass
        print("Done. All ML Sales deleted.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    reset_sales()
