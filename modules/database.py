import sqlite3
import json
import os
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path='traffic_system.db'):
        self.db_path = db_path
        self.conn = None
        self.initialize_db()

    def get_connection(self):
        try:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            return conn
        except sqlite3.Error as e:
            print(f"Error connecting to database: {e}")
            return None

    def initialize_db(self):
        """Create tables if they don't exist."""
        conn = self.get_connection()
        if conn:
            cursor = conn.cursor()
            
            # Violations Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vehicle_number TEXT,
                    violation_type TEXT,
                    timestamp DATETIME,
                    fine_amount REAL,
                    image_path TEXT,
                    sent_challan BOOLEAN DEFAULT 0
                )
            ''')

            # Traffic Stats Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS vehicle_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    vehicle_count INTEGER,
                    avg_speed REAL
                )
            ''')
            
            conn.commit()
            conn.close()
            print("Database initialized successfully.")

    def log_violation(self, number, v_type, fine, img_path):
        """Insert a new violation record."""
        conn = self.get_connection()
        if conn:
            cursor = conn.cursor()
            timestamp = datetime.now()
            cursor.execute('''
                INSERT INTO violations (vehicle_number, violation_type, timestamp, fine_amount, image_path)
                VALUES (?, ?, ?, ?, ?)
            ''', (number, v_type, timestamp, fine, img_path))
            conn.commit()
            last_id = cursor.lastrowid
            conn.close()
            return last_id
        return None

    def get_all_violations(self):
        conn = self.get_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM violations ORDER BY timestamp DESC")
            rows = cursor.fetchall()
            conn.close()
            return rows
        return []

    def get_stats(self):
        conn = self.get_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT violation_type, COUNT(*) FROM violations GROUP BY violation_type")
            stats = cursor.fetchall()
            conn.close()
            return stats
        return []
