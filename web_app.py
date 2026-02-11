from flask import Flask, render_template, jsonify
import json
import sqlite3
import os

app = Flask(__name__)
DB_PATH = 'traffic_system.db'
DATA_FILE = 'web_data.json'

def get_db_connection():
    try:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    except Exception as e:
        print(f"DB Connection Error: {e}")
        return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/stats')
def get_stats():
    # Read live volatile data (Light state, vehicle count)
    data = {}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
        except:
            data = {"status": "Offline", "vehicles": 0, "light": "OFF"}
    else:
        data = {"status": "Offline", "vehicles": 0, "light": "OFF"}
    
    return jsonify(data)

@app.route('/api/violations')
def get_violations():
    # Read persistent data from DB
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database error"}), 500
        
    try:
        violations = conn.execute('SELECT * FROM violations ORDER BY timestamp DESC LIMIT 10').fetchall()
        conn.close()
        return jsonify([dict(ix) for ix in violations])
    except Exception as e:
        print(f"DB Query Error: {e}")
        try:
            conn.close()
        except:
            pass
        return jsonify([])

if __name__ == '__main__':
    try:
        import socket
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        print(f" * 📱 Mobile/LAN URL: http://{local_ip}:5000")
        print(f" * 💻 Local URL:      http://localhost:5000")
    except:
        pass
    
    app.run(debug=True, use_reloader=False, host='0.0.0.0', port=5000)
