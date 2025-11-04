import sqlite3
import os
import sys

# Add parent directory to path to import database modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def migrate():
    """Add hours_credited column to bookings table"""
    print("Running migration: Add hours_credited column to bookings table")
    
    # Get database path
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'instance', 'ngo_connect.db')
    
    if not os.path.exists(db_path):
        print(f"Database not found at {db_path}")
        return False
    
    try:
        # Connect to the database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if column already exists
        cursor.execute("PRAGMA table_info(bookings)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'hours_credited' not in columns:
            # Add the hours_credited column
            cursor.execute("ALTER TABLE bookings ADD COLUMN hours_credited FLOAT DEFAULT 0")
            print("Added hours_credited column to bookings table")
        else:
            print("hours_credited column already exists in bookings table")
        
        # Commit changes and close connection
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        print(f"Error during migration: {e}")
        return False

if __name__ == "__main__":
    success = migrate()
    if success:
        print("Migration completed successfully")
    else:
        print("Migration failed")
        sys.exit(1)