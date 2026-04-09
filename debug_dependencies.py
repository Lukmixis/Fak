from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.database import DATABASE_URL

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

def check_dependencies():
    print("--- CHECKING PRODUCT DEPENDENCIES ---")
    # Get first product
    prod_code = db.execute(text("SELECT codigo FROM productos LIMIT 1")).scalar()
    if prod_code:
        print(f"Checking Product: {prod_code}")
        
        # Check Movimientos Stock
        stock_count = db.execute(text(f"SELECT COUNT(*) FROM movimientos_stock WHERE producto_codigo = '{prod_code}'")).scalar()
        print(f"Movimientos Stock: {stock_count}")
        
        # Check Venta Items
        items_count = db.execute(text(f"SELECT COUNT(*) FROM venta_items WHERE producto_codigo = '{prod_code}'")).scalar()
        print(f"Venta Items (Items de Venta): {items_count}")
        
        # Check Compra Items
        compra_items_count = db.execute(text(f"SELECT COUNT(*) FROM compra_items WHERE producto_codigo = '{prod_code}'")).scalar()
        print(f"Compra Items: {compra_items_count}")
    else:
        print("No products found.")

    print("\n--- CHECKING CLIENT DEPENDENCIES ---")
    # Get first cliente
    client_id = db.execute(text("SELECT id FROM clientes LIMIT 1")).scalar()
    if client_id:
        print(f"Checking Client ID: {client_id}")
        
        # Check Ventas
        ventas_count = db.execute(text(f"SELECT COUNT(*) FROM ventas WHERE cliente_id = {client_id}")).scalar()
        print(f"Ventas Associated: {ventas_count}")
        
        # Check Movimientos CC
        cc_count = db.execute(text(f"SELECT COUNT(*) FROM movimientos_cc WHERE cliente_id = {client_id}")).scalar()
        print(f"Movimientos Cuenta Corriente: {cc_count}")
        
        # Check Cheques
        cheques_count = db.execute(text(f"SELECT COUNT(*) FROM cheques WHERE cliente_id = {client_id}")).scalar()
        print(f"Cheques Associated: {cheques_count}")
    else:
        print("No clients found.")

if __name__ == "__main__":
    check_dependencies()
