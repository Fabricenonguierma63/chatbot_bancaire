
import sys
import os

# Add project root to path
sys.path.insert(0, os.getcwd())

from config.database import db_config

def list_functions():
    print("Listing functions...")
    query = """
    SELECT routine_name, routine_type 
    FROM information_schema.routines 
    WHERE routine_schema = 'public'
    """
    try:
        results = db_config.execute_query(query)
        for row in results:
            print(f"{row['routine_type']} {row['routine_name']}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    list_functions()
