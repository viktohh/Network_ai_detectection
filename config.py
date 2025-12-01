"""
Configuration file for Network Syslog Analyzer
Set environment variables to override defaults.
"""

import os

# Database
DATABASE_PATH = os.getenv('ANALYZER_DB_PATH', 'logs.db')

# Syslog Server
SYSLOG_HOST = os.getenv('ANALYZER_SYSLOG_HOST', '0.0.0.0')
SYSLOG_PORT = int(os.getenv('ANALYZER_SYSLOG_PORT', '5150'))

# Flask Web Server
FLASK_HOST = os.getenv('ANALYZER_FLASK_HOST', '0.0.0.0')
FLASK_PORT = int(os.getenv('ANALYZER_FLASK_PORT', '5100'))
FLASK_DEBUG = os.getenv('ANALYZER_FLASK_DEBUG', 'True').lower() == 'true'

# AI Model
MODEL_NAME = os.getenv('ANALYZER_MODEL', 'facebook/bart-large-mnli')
MODEL_TASK = os.getenv('ANALYZER_MODEL_TASK', 'zero-shot-classification')
CANDIDATE_LABELS = ['error', 'warning', 'info', 'debug', 'critical']

# Logging
LOG_LEVEL = os.getenv('ANALYZER_LOG_LEVEL', 'INFO')
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# Performance
MAX_UDP_MESSAGE_SIZE = int(os.getenv('ANALYZER_MAX_UDP_SIZE', '4096'))
DB_TIMEOUT = float(os.getenv('ANALYZER_DB_TIMEOUT', '10.0'))
