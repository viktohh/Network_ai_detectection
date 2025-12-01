from flask import Flask, render_template, jsonify, request
from datetime import datetime, timedelta
import sqlite3
import os
import logging
from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG, DATABASE_PATH, LOG_LEVEL, LOG_FORMAT

# Set up logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['DATABASE'] = DATABASE_PATH

def get_db_connection():
    """Get database connection"""
    try:
        conn = sqlite3.connect(app.config['DATABASE'], timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn
    except sqlite3.OperationalError as e:
        logger.error(f"Database connection failed: {e}")
        return None

@app.route('/')
def index():
    """Render main dashboard"""
    return render_template('index.html')

@app.route('/api/health')
def health():
    """Health check endpoint"""
    health_status = {'status': 'ok', 'checks': {}}
    
    # Check database
    try:
        conn = get_db_connection()
        if conn:
            c = conn.cursor()
            c.execute('SELECT COUNT(*) FROM logs')
            count = c.fetchone()[0]
            conn.close()
            health_status['checks']['database'] = 'ok'
            health_status['checks']['log_count'] = count
        else:
            health_status['status'] = 'error'
            health_status['checks']['database'] = 'connection failed'
    except Exception as e:
        logger.error(f"Health check database error: {e}")
        health_status['status'] = 'error'
        health_status['checks']['database'] = str(e)
    
    # Check if logs table exists
    try:
        conn = get_db_connection()
        if conn:
            c = conn.cursor()
            c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='logs'")
            if not c.fetchone():
                health_status['checks']['logs_table'] = 'missing'
                health_status['status'] = 'error'
            else:
                health_status['checks']['logs_table'] = 'ok'
            conn.close()
    except Exception as e:
        logger.error(f"Health check table error: {e}")
        health_status['checks']['logs_table'] = str(e)
    
    status_code = 200 if health_status['status'] == 'ok' else 503
    return jsonify(health_status), status_code

@app.route('/api/logs')
def get_logs():
    """Get logs with optional filtering"""
    try:
        severity = request.args.get('severity', None)
        limit = request.args.get('limit', 100, type=int)
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database unavailable'}), 503
        
        c = conn.cursor()
        
        if severity:
            query = 'SELECT * FROM logs WHERE severity = ? ORDER BY timestamp DESC LIMIT ?'
            c.execute(query, (severity, limit))
        else:
            query = 'SELECT * FROM logs ORDER BY timestamp DESC LIMIT ?'
            c.execute(query, (limit,))
        
        logs = c.fetchall()
        conn.close()
        
        return jsonify([dict(log) for log in logs])
    except Exception as e:
        logger.error(f"Error fetching logs: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def get_stats():
    """Get statistics about logs"""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database unavailable'}), 503
        
        c = conn.cursor()
        
        # Total logs
        c.execute('SELECT COUNT(*) as count FROM logs')
        total = c.fetchone()['count']
        
        # Severity breakdown
        c.execute('SELECT severity, COUNT(*) as count FROM logs GROUP BY severity')
        severity_stats = {row['severity']: row['count'] for row in c.fetchall()}
        
        # Last 24 hours stats
        twentyfour_ago = (datetime.now() - timedelta(hours=24)).isoformat()
        c.execute('SELECT COUNT(*) as count FROM logs WHERE timestamp > ?', (twentyfour_ago,))
        last_24h = c.fetchone()['count']
        
        # Alert count
        c.execute('SELECT COUNT(*) as count FROM logs WHERE severity = "alert"')
        alerts = c.fetchone()['count']
        
        conn.close()
        
        return jsonify({
            'total_logs': total,
            'severity_breakdown': severity_stats,
            'last_24h': last_24h,
            'alert_count': alerts
        })
    except Exception as e:
        logger.error(f"Error fetching stats: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/recent-alerts')
def get_recent_alerts():
    """Get recent alert severity logs"""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database unavailable'}), 503
        
        c = conn.cursor()
        
        c.execute('SELECT * FROM logs WHERE severity = "alert" ORDER BY timestamp DESC LIMIT 20')
        alerts = c.fetchall()
        conn.close()
        
        return jsonify([dict(alert) for alert in alerts])
    except Exception as e:
        logger.error(f"Error fetching recent alerts: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/chart-data')
def get_chart_data():
    """Get data for severity distribution chart"""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database unavailable'}), 503
        
        c = conn.cursor()
        
        c.execute('''SELECT severity, COUNT(*) as count FROM logs GROUP BY severity''')
        data = {row['severity']: row['count'] for row in c.fetchall()}
        
        conn.close()
        
        return jsonify({
            'normal': data.get('normal', 0),
            'medium': data.get('medium', 0),
            'alert': data.get('alert', 0)
        })
    except Exception as e:
        logger.error(f"Error fetching chart data: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/timeline-data')
def get_timeline_data():
    """Get logs grouped by hour for timeline"""
    try:
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database unavailable'}), 503
        
        c = conn.cursor()
        
        c.execute('''SELECT 
                     strftime('%Y-%m-%d %H:00:00', timestamp) as hour,
                     severity,
                     COUNT(*) as count
                     FROM logs
                     WHERE timestamp > datetime('now', '-24 hours')
                     GROUP BY hour, severity
                     ORDER BY hour''')
        
        rows = c.fetchall()
        conn.close()
        
        # Format data for timeline chart
        timeline = {}
        for row in rows:
            hour = row['hour']
            if hour not in timeline:
                timeline[hour] = {'normal': 0, 'medium': 0, 'alert': 0}
            timeline[hour][row['severity']] = row['count']
        
        return jsonify(timeline)
    except Exception as e:
        logger.error(f"Error fetching timeline data: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    logger.info(f"Starting Flask app on {FLASK_HOST}:{FLASK_PORT}")
    app.run(debug=FLASK_DEBUG, host=FLASK_HOST, port=FLASK_PORT)
