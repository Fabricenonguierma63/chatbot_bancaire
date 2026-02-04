
import sys
import os

# Add project root to path
sys.path.insert(0, os.getcwd())

from models.database_models import Session
from config.database import db_config

def test_session_creation():
    print("Testing session creation...")
    
    # 1. Create session
    try:
        print("Creating session...")
        token = Session.create(client_id="test_user", ip_address="127.0.0.1", user_agent="TestScript")
        print(f"Session created with token: {token}")
    except Exception as e:
        print(f"Failed to create session: {e}")
        return

    if not token:
        print("Error: Token is None")
        return

    # 2. Try to retrieve it immediately
    print(f"Retrieving session with token: {token}")
    session = Session.get_by_token(token)
    
    if session:
        print("SUCCESS: Session found!")
        print(session)
    else:
        print("FAILURE: Session NOT found! (Likely missing commit)")

if __name__ == "__main__":
    test_session_creation()
