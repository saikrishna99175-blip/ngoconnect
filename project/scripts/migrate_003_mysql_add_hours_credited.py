import os
import sys
import mysql.connector
from mysql.connector import Error

# Add parent directory to path to import database modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def migrate():
    """Add hours_credited column to bookings table for MySQL database"""
    print("Running migration: Add hours_credited column to bookings table for MySQL")
    
    # Get database connection details from environment variables or use defaults
    db_host = os.environ.get('DB_HOST', 'localhost')
    db_user = os.environ.get('DB_USER', 'root')
    db_password = os.environ.get('DB_PASSWORD', '')
    db_name = os.environ.get('DB_NAME', 'ngo_connect')
    
    try:
        # Connect to the MySQL database
        connection = mysql.connector.connect(
            host=db_host,
            user=db_user,
            password=db_password,
            database=db_name
        )
        
        if connection.is_connected():
            cursor = connection.cursor(dictionary=True)
            
            # Check if column already exists
            cursor.execute("SHOW COLUMNS FROM bookings LIKE 'hours_credited'")
            column_exists = cursor.fetchone()
            
            if not column_exists:
                # Add the hours_credited column
                cursor.execute("ALTER TABLE bookings ADD COLUMN hours_credited FLOAT DEFAULT 0")
                connection.commit()
                print("Added hours_credited column to bookings table")
            else:
                print("hours_credited column already exists in bookings table")
            
            # Close cursor and connection
            cursor.close()
            connection.close()
            print("MySQL connection is closed")
            
            return True
    except Error as e:
        print(f"Error during migration: {e}")
        return False

if __name__ == "__main__":
    success = migrate()
    if success:
        print("Migration completed successfully")
    else:
        print("Migration failed")
        sys.exit(1)