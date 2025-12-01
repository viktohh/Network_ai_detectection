# Network Syslog Analyzer with AI Classification

A real-time network log analysis system that uses AI to classify syslog messages from routers and switches into severity levels: **Normal**, **Medium**, and **Alert**.

## System Architecture

```
Router/Switch
    ↓ (syslog via UDP:514)
Syslog Server (syslog_server.py)
    ↓ (analyzes & stores)
SQLite Database (logs.db)
    ↓
Flask Web UI (app.py)
    ↓
Dashboard (Browser)
```

## Features

- **Real-time Log Analysis**: Receives syslog messages from network devices
- **AI Classification**: Uses Hugging Face transformers for semantic analysis
- **Severity Levels**: 
  - 🟢 **Normal**: Info, Debug
  - 🟡 **Medium**: Warning
  - 🔴 **Alert**: Error, Critical
- **Interactive Dashboard**: 
  - Real-time statistics
  - Severity distribution charts
  - 24-hour timeline
  - Alert notifications
  - Log filtering and search
- **Historical Data**: All logs stored in SQLite for trending and analysis

## Installation

### 1. Clone/Setup the project

```bash
cd /home/osboxes/Documents/myCode/aidetection
```

### 2. Create virtual environment (optional but recommended)

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Configuration

### On Your Router (Cisco Example)

Configure the router to send logs to your analyzer PC:

```
configure terminal
logging host 192.168.X.X     # IP of your analyzer PC
logging trap informational   # Log level
logging on
end
write memory
```

Replace `192.168.X.X` with the IP address of the PC running this tool.

## Running the System

### Terminal 1: Start the Syslog Server

Recommended ways to run the server (uses the project's `venv` so model dependencies are available):

```bash
# Start on a non-privileged port (no sudo) using the venv Python
./venv/bin/python syslog_server.py 5150

# Or use the helper script (background, logs to syslog_server.out)
./run_syslog_server.sh 5150

# To use privileged port 514 while still using the venv python:
sudo ./venv/bin/python syslog_server.py 514
```

The server will start listening for syslog messages and begin analyzing them. The model is preloaded at startup to avoid per-message initialization delays.

### Terminal 2: Start the Web Dashboard

```bash
python3 app.py
```

The Flask app will start on `http://localhost:5000`

Open your browser and navigate to:
- **http://localhost:5000** (from the analyzer PC)
- **http://192.168.X.X:5000** (from other PCs on the network)

## Usage

### From Any PC on the Network

1. Open browser
2. Go to `http://<analyzer_ip>:5100` (port 5100, not 5000)
3. View real-time logs and statistics
4. Filter by severity level (Normal, Medium, Alert)
5. Monitor alerts and trends

### Check System Health

```bash
curl "http://localhost:5100/api/health"
```

This returns database status, table status, and log count.

### Command Line Analysis

Analyze existing syslog files:

```bash
python3 model/f_tune.py /var/log/syslog
python3 model/f_tune.py /path/to/custom/logfile
```

## API Endpoints

The Flask app provides REST endpoints for integration:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check (database, tables, model status) |
| `/api/logs` | GET | Get logs (optional query: `severity`, `limit`) |
| `/api/stats` | GET | Get overall statistics |
| `/api/recent-alerts` | GET | Get recent alert-level logs |
| `/api/chart-data` | GET | Get severity distribution |
| `/api/timeline-data` | GET | Get 24h timeline data |

### Example API Calls

```bash
# Check system health
curl "http://localhost:5100/api/health"

# Get all alert logs
curl "http://localhost:5100/api/logs?severity=alert"

# Get last 50 logs
curl "http://localhost:5100/api/logs?limit=50"

# Get statistics
curl "http://localhost:5100/api/stats"
```

## Database Schema

The system uses SQLite with the following schema:

```sql
CREATE TABLE logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT,
    log_text TEXT,
    classification TEXT,
    severity TEXT,
    confidence REAL
)
```

## Classification Model

- **Model**: Facebook BART Large MNLI (Hugging Face)
- **Task**: Zero-shot classification
- **Categories**: error, warning, info, debug, critical

## Troubleshooting

### Port 514 permission denied
If you get "Permission denied" for port 514:
```bash
sudo python3 syslog_server.py
# OR
python3 syslog_server.py 5140    # Use port > 1024
```

### No logs appearing
1. Verify router is sending logs: `logging host <ip>`
2. Check firewall allows UDP 514 (or your custom port)
3. Check syslog_server.py is running
4. Verify database: `sqlite3 logs.db "SELECT COUNT(*) FROM logs;"`

### Dashboard loading slowly
- Logs table may be large
- Query limits: Default 100 logs per page
- Clear old logs: `sqlite3 logs.db "DELETE FROM logs WHERE timestamp < datetime('now', '-30 days');"`

### Model download takes long
First run downloads the BART model (~1.6GB). This is cached locally after first use.

## Project Structure

```
aidetection/
├── model/
│   └── f_tune.py              # Core analyzer with LogAnalyzer class
├── app.py                      # Flask web server
├── syslog_server.py           # UDP syslog receiver
├── requirements.txt           # Python dependencies
├── templates/
│   └── index.html             # Dashboard HTML
├── static/
│   ├── css/
│   │   └── style.css          # Dashboard styling
│   └── js/
│       └── dashboard.js       # Dashboard interactivity
└── logs.db                    # SQLite database (auto-created)
```

## Performance Notes

- **CPU**: Moderate - transformer inference takes ~500ms per log
- **Memory**: ~2GB for transformer model + ~100MB for 10k logs
- **Storage**: ~1-2KB per log in database
- **Network**: Minimal - UDP syslog is very lightweight

For high-volume logging (1000+ logs/hour), consider:
- Batch processing logs
- Using GPU acceleration (CUDA)
- Filtering non-critical logs before analysis

## Recent Improvements

- **Logging**: Added comprehensive Python logging to both server and Flask app for better debugging
- **Error Handling**: Graceful error handling for database failures, analyzer crashes, and network errors
- **Configuration**: Centralized `config.py` for easy customization via environment variables
- **Health Checks**: `/api/health` endpoint to monitor system status
- **Database Optimization**: Added indexes on `timestamp` and `severity` for faster queries
- **Router Timestamps**: Now captures the router's own timestamp from syslog messages instead of server time
- **Model Preloading**: AI model is loaded at server startup, not on first log (faster processing)
- **UDP Buffer**: Increased UDP message buffer from 1024 to 4096 bytes

## Security Considerations

- Run syslog server in isolated network segment
- Use firewall rules to limit syslog sources
- Regularly backup logs.db
- Consider authentication for web dashboard (add reverse proxy)

## Future Enhancements

- [ ] Email alerts for critical events
- [ ] Integration with Slack/Teams
- [ ] Machine learning model fine-tuning
- [ ] Log pattern detection and anomaly detection
- [ ] Export reports (CSV, PDF)
- [ ] User authentication
- [ ] HTTPS support

## License

MIT

## Support

For issues or questions:
1. Check the Troubleshooting section
2. Review logs in database: `sqlite3 logs.db`
3. Check server output for error messages
