from flask import Flask, render_template, request, jsonify
import mysql.connector
from datetime import datetime, timedelta

app = Flask(__name__)

DB_CONFIG = {
    'host': 'localhost',
    'database': 'sensor',
    'user': 'root',
    'password': ''
}

latest_realtime_data = {
    'vibration': None,
    'timestamp': None
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


# ---------- PAGE ----------
@app.route('/')
def index():
    return render_template('dashboard.html')


# ---------- REALTIME ----------
@app.route('/api/vibration/realtime', methods=['POST'])
def receive_realtime():
    global latest_realtime_data
    data = request.json

    vibration = data.get('vibration')
    timestamp = data.get('timestamp', datetime.now().isoformat())

    latest_realtime_data = {
        'vibration': vibration,
        'timestamp': timestamp
    }

    return jsonify({'status': 'success'}), 200


@app.route('/api/vibration/realtime', methods=['GET'])
def get_realtime():
    return jsonify(latest_realtime_data)


# ---------- STORE DATA ----------
@app.route('/api/vibration/store', methods=['POST'])
def store_vibration():
    data = request.json
    vibration = data.get('vibration')

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO vibration (value) VALUES (%s)",
        (vibration,)
    )

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'status': 'success'}), 200


# ---------- STATISTICS & HISTORY ----------
@app.route('/api/vibration/history', methods=['GET'])
def get_history():
    period = request.args.get('period', '24h')

    if period == '1h':
        time_delta = timedelta(hours=1)
    elif period == '24h':
        time_delta = timedelta(hours=24)
    elif period == '7d':
        time_delta = timedelta(days=7)
    else:
        time_delta = timedelta(hours=24)

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    # Stats
    cur.execute("""
        SELECT
            AVG(value) as avg_value,
            MIN(value) as min_value,
            MAX(value) as max_value,
            COUNT(*) as total_readings
        FROM vibration
        WHERE timestamp >= DATE_SUB(NOW(), INTERVAL %s SECOND)
    """, (int(time_delta.total_seconds()),))

    stats = cur.fetchone()

    # History
    cur.execute("""
        SELECT 
            DATE_FORMAT(timestamp, '%Y-%m-%d %H:%i:00') as time,
            AVG(value) as vibration
        FROM vibration
        WHERE timestamp >= DATE_SUB(NOW(), INTERVAL %s SECOND)
        GROUP BY time
        ORDER BY time
    """, (int(time_delta.total_seconds()),))

    history = cur.fetchall()

    cur.close()
    conn.close()

    return jsonify(history)


# ---------- RUN ----------
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
