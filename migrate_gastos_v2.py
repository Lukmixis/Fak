from sqlalchemy import create_engine, text
from app.database import DATABASE_URL

def migrate_gastos_v2():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        try:
            print("Migrating GASTOS table (v2)...")
            
            # Check existing columns
            result = conn.execute(text("PRAGMA table_info(gastos)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'movimiento_cc_id' not in columns:
                print("Adding 'movimiento_cc_id' column...")
                conn.execute(text("ALTER TABLE gastos ADD COLUMN movimiento_cc_id INTEGER REFERENCES movimientos_cc(id)"))
                
            print("Migration v2 completed successfully.")
            
        except Exception as e:
            print(f"Error during migration: {e}")

if __name__ == "__main__":
    migrate_gastos_v2()
