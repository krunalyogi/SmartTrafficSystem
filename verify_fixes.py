
import sys
import os
import sqlite3
import torch
import json

# Add project root to path
sys.path.append(os.getcwd())

from modules.database import DatabaseManager
from modules.anpr import ANPR

def test_config():
    print("Testing Config...")
    if not os.path.exists('config.json'):
        print("FAIL: config.json not found")
        return
    
    with open('config.json', 'r') as f:
        config = json.load(f)
        if config.get('system', {}).get('use_anpr'):
            print("PASS: ANPR enabled in config")
        else:
            print("FAIL: ANPR not enabled in config")

def test_database():
    print("\nTesting Database...")
    db = DatabaseManager('traffic_system.db')
    try:
        # Try to log a dummy violation
        vid = db.log_violation("TEST-001", "TEST_VIOLATION", 0, "test.jpg")
        if vid:
            print("PASS: Successfully logged violation to DB")
        else:
            print("FAIL: Failed to log violation")
            
        # Verify it exists
        rows = db.get_all_violations()
        found = any(r[1] == "TEST-001" for r in rows)
        if found:
            print("PASS: Violation record found in DB")
        else:
            print("FAIL: Violation record not found")
            
    except Exception as e:
        print(f"FAIL: Database error: {e}")

def test_anpr():
    print("\nTesting ANPR Initialization...")
    try:
        anpr = ANPR()
        print("PASS: ANPR Initialized Successfully")
        print(f"Device: {'GPU' if torch.cuda.is_available() else 'CPU'}")
    except Exception as e:
        print(f"FAIL: ANPR Initialization Failed: {e}")

if __name__ == "__main__":
    test_config()
    test_database()
    test_anpr()
