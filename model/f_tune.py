import sys
import os
import sqlite3
import logging
from datetime import datetime
from config import DATABASE_PATH, MODEL_NAME, MODEL_TASK, CANDIDATE_LABELS, LOG_LEVEL, LOG_FORMAT, DB_TIMEOUT

# Set up logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT
)
logger = logging.getLogger(__name__)

class LogAnalyzer:
    """Log analyzer with persistent storage"""
    
    def __init__(self, db_path=None):
        self.db_path = db_path or DATABASE_PATH
        try:
            from transformers import pipeline
        except ImportError:
            raise ImportError(
                "Missing dependency 'transformers'.\n"
                "Install with: pip install -r requirements.txt\n"
                "See README.md for details."
            )

        try:
            logger.info(f"Loading model: {MODEL_NAME}")
            self.classifier = pipeline(MODEL_TASK, model=MODEL_NAME)
            logger.info("Model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load model: {e}", exc_info=True)
            raise
        
        self.init_db()
    
    def init_db(self):
        """Initialize SQLite database for log storage"""
        try:
            conn = sqlite3.connect(self.db_path, timeout=DB_TIMEOUT)
            c = conn.cursor()
            c.execute('''CREATE TABLE IF NOT EXISTS logs
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                          timestamp TEXT,
                          log_text TEXT,
                          classification TEXT,
                          severity TEXT,
                          confidence REAL)''')
            # Create index on timestamp for faster queries
            c.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON logs(timestamp)')
            c.execute('CREATE INDEX IF NOT EXISTS idx_severity ON logs(severity)')
            conn.commit()
            conn.close()
            logger.info(f"Database initialized: {self.db_path}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}", exc_info=True)
            raise
    
    def classify_severity(self, classification_result):
        """
        Map classification results to severity levels (normal, medium, alert)
        
        Args:
            classification_result (dict): Result from zero-shot classifier
        
        Returns:
            str: Severity level (normal, medium, alert)
        """
        labels = classification_result['labels']
        scores = classification_result['scores']
        
        # Map classification to severity
        severity_map = {
            "error": "alert",
            "critical": "alert",
            "warning": "medium",
            "info": "normal",
            "debug": "normal"
        }
        
        top_label = labels[0]
        severity = severity_map.get(top_label, "normal")
        
        return severity
    
    def analyze_logs(self, log_text):
        """
        Analyzes log text using Hugging Face zero-shot classification.
        
        Args:
            log_text (str): The log text to analyze
        
        Returns:
            dict: Analysis results with scores and severity
        """
        try:
            result = self.classifier(log_text, CANDIDATE_LABELS)
            result['severity'] = self.classify_severity(result)
            return result
        except Exception as e:
            logger.error(f"Classification failed for log: {log_text[:100]}", exc_info=True)
            raise
    
    def store_log(self, log_text, classification_result, timestamp=None):
        """
        Store analyzed log in database
        
        Args:
            log_text (str): Original log text
            classification_result (dict): Analysis result
            timestamp (str): Optional timestamp from router. Uses server time if None.
        """
        if timestamp is None:
            timestamp = datetime.now().isoformat()
        
        try:
            conn = sqlite3.connect(self.db_path, timeout=DB_TIMEOUT)
            c = conn.cursor()
            
            c.execute('''INSERT INTO logs (timestamp, log_text, classification, severity, confidence)
                         VALUES (?, ?, ?, ?, ?)''',
                      (timestamp,
                       log_text,
                       classification_result['labels'][0],
                       classification_result['severity'],
                       classification_result['scores'][0]))
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to store log in database: {e}", exc_info=True)
            raise

def analyze_logs(log_text):
    """
    Analyzes log text using Hugging Face zero-shot classification.
    
    Args:
        log_text (str): The log text to analyze
    
    Returns:
        dict: Analysis results with scores
    """
    analyzer = LogAnalyzer()
    return analyzer.analyze_logs(log_text)

def read_syslog(syslog_path):
    """
    Reads and parses syslog file.
    
    Args:
        syslog_path (str): Path to syslog file
    
    Returns:
        list: List of log entries
    """
    logs = []
    try:
        with open(syslog_path, 'r') as f:
            logs = [line.strip() for line in f.readlines() if line.strip()]
        return logs
    except FileNotFoundError:
        print(f"Error: Syslog file not found at {syslog_path}")
        return []
    except Exception as e:
        print(f"Error reading syslog: {e}")
        return []

def analyze_syslog(syslog_path):
    """
    Analyzes syslog file and classifies log entries.
    
    Args:
        syslog_path (str): Path to syslog file
    """
    analyzer = LogAnalyzer()
    logs = read_syslog(syslog_path)
    
    if not logs:
        print("No logs to analyze")
        return
    
    print(f"Analyzing {len(logs)} log entries from {syslog_path}\n")
    
    for i, log in enumerate(logs, 1):
        print(f"\n[{i}] Log: {log[:100]}..." if len(log) > 100 else f"\n[{i}] Log: {log}")
        result = analyzer.analyze_logs(log)
        print(f"Classification: {result['labels'][0]} | Severity: {result['severity'].upper()} (confidence: {result['scores'][0]:.2f})")
        analyzer.store_log(log, result)

def main():
    # Check if syslog path provided as argument
    if len(sys.argv) > 1:
        syslog_path = sys.argv[1]
    else:
        # Default syslog path for Linux systems
        syslog_path = "/var/log/syslog"
    
    analyze_syslog(syslog_path)

if __name__ == "__main__":
    main()