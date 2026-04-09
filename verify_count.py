from app.database import SessionLocal
from app.models import MLSale
from sqlalchemy import func

def check_count():
    session = SessionLocal()
    try:
        count = session.query(MLSale).count()
        print(f"Total rows in MLSale: {count}")
        
        dups = session.query(MLSale.order_id, func.count(MLSale.order_id))\
            .group_by(MLSale.order_id)\
            .having(func.count(MLSale.order_id) > 1)\
            .all()
        print(f"Duplicate order_ids: {len(dups)}")
    except Exception as e:
        print(e)
    finally:
        session.close()

if __name__ == "__main__":
    check_count()
