from app.database import SessionLocal
from app.models import MLSale
from sqlalchemy import func

def check_duplicates():
    session = SessionLocal()
    try:
        total = session.query(MLSale).count()
        print(f"Total sales: {total}")
        
        dups = session.query(MLSale.order_id, func.count(MLSale.order_id))\
            .group_by(MLSale.order_id)\
            .having(func.count(MLSale.order_id) > 1)\
            .all()
            
        print(f"Duplicate order_ids count: {len(dups)}")
        if dups:
            print(f"Example duplicate: {dups[0]}")
            
    finally:
        session.close()

if __name__ == "__main__":
    check_duplicates()
