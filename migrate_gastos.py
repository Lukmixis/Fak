from sqlalchemy import create_engine, text
from app.database import DATABASE_URL

def migrate_gastos():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        try:
            print("Migrating GASTOS table...")
            
            # Check existing columns
            result = conn.execute(text("PRAGMA table_info(gastos)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'metodo_pago' not in columns:
                print("Adding 'metodo_pago' column...")
                conn.execute(text("ALTER TABLE gastos ADD COLUMN metodo_pago VARCHAR(50) DEFAULT 'efectivo'"))
            
            if 'cliente_id' not in columns:
                print("Adding 'cliente_id' column...")
                conn.execute(text("ALTER TABLE gastos ADD COLUMN cliente_id INTEGER REFERENCES clientes(id)"))
                
            print("Migration completed successfully.")
            
        except Exception as e:
            print(f"Error during migration: {e}")

if __name__ == "__main__":
    migrate_gastos()
