from app.database import SessionLocal
from app.models import MLSale

def check_data():
    db = SessionLocal()
    count = db.query(MLSale).count()
    print(f"Total MLSales in DB: {count}")
    
    if count > 0:
        sale = db.query(MLSale).first()
        print(f"First Sale ID: {sale.id}")
        print(f"Order ID: {sale.order_id}")
        print(f"Items: {sale.items_detalle}")
        print(f"Total Neto: {sale.precio_total_neto}")
    
    db.close()

if __name__ == "__main__":
    check_data()
