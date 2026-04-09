from sqlalchemy import create_engine, text
from app.database import DATABASE_URL

def migrate():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        try:
            # Check if column exists
            result = conn.execute(text("PRAGMA table_info(productos)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'orden' not in columns:
                print("Adding 'orden' column to productos table...")
                conn.execute(text("ALTER TABLE productos ADD COLUMN orden INTEGER DEFAULT 0"))
                print("Column added successfully.")
            else:
                print("Column 'orden' already exists.")
                
            # Initialize order based on current sequence if needed
            # For now default 0 is fine, or we could script a sequence
        except Exception as e:
            print(f"Error during migration: {e}")

if __name__ == "__main__":
    migrate()
