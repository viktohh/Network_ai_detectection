#!/usr/bin/env python3
"""
UDP Syslog Server
Receives syslog messages from router/switch and stores them in the database.
Configure on router: logging host <server_ip>
"""

import socket
import threading
import sys
import os
import re
import logging
from datetime import datetime
from model.f_tune import LogAnalyzer
from config import SYSLOG_HOST, SYSLOG_PORT, LOG_LEVEL, LOG_FORMAT, MAX_UDP_MESSAGE_SIZE

# Set up logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT
)
logger = logging.getLogger(__name__)

class SyslogServer:
    """UDP Syslog Server for receiving network logs"""
    
    def __init__(self, host=None, port=None):
        self.host = host or SYSLOG_HOST
        self.port = port or SYSLOG_PORT
        self.sock = None
        self.analyzer = None
        self.running = False
    
    def start(self):
        """Start the syslog server"""
        try:
            # Create UDP socket
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind((self.host, self.port))
            self.running = True
            
            logger.info(f"Syslog Server listening on {self.host}:{self.port}")
            logger.info(f"Running with Python: {sys.executable}")
            venv = os.environ.get('VIRTUAL_ENV', None)
            if venv:
                logger.info(f"Virtualenv: {venv}")
            logger.info("Waiting for messages from router/switch...")

            # Preload AI model once at startup
            try:
                logger.info("Initializing AI model at startup (this may take a minute)...")
                self.analyzer = LogAnalyzer()
                logger.info("Model ready, processing logs...")
            except Exception as e:
                logger.error(f"Error initializing AI model at startup: {e}", exc_info=True)
                raise

            # Start receiving in main thread
            self.receive_logs()
            
        except PermissionError:
            logger.error(f"Port {self.port} requires root privileges")
            logger.error("Try running with sudo or use a port > 1024")
            sys.exit(1)
        except Exception as e:
            logger.error(f"Error starting server: {e}", exc_info=True)
            sys.exit(1)
    
    def receive_logs(self):
        """Receive and process syslog messages"""
        try:
            while self.running:
                try:
                    data, addr = self.sock.recvfrom(MAX_UDP_MESSAGE_SIZE)
                    message = data.decode('utf-8', errors='ignore')
                    
                    # Process log
                    self.process_log(message, addr)
                    
                except socket.timeout:
                    continue
                except Exception as e:
                    logger.error(f"Error processing message: {e}", exc_info=True)
                    
        except KeyboardInterrupt:
            logger.info("Shutting down syslog server...")
            self.stop()
    
    def extract_timestamp(self, message):
        """Extract timestamp from syslog message"""
        try:
            # Try to parse standard syslog timestamp format: "Mon DD HH:MM:SS"
            # Example: "Nov 30 14:23:45"
            match = re.match(r'\w+\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}', message)
            if match:
                timestamp_str = match.group(0)
                # Parse with current year
                try:
                    dt = datetime.strptime(f"{datetime.now().year} {timestamp_str}", "%Y %b %d %H:%M:%S")
                    return dt.isoformat()
                except ValueError:
                    pass
        except Exception:
            pass
        # Fall back to server time if extraction fails
        return datetime.now().isoformat()
    
    def process_log(self, message, source_addr):
        """Process and analyze received log message"""
        try:
            # Extract router timestamp from message
            router_timestamp = self.extract_timestamp(message)
            
            # Remove syslog header if present
            if message.startswith('<'):
                # Extract priority and message
                try:
                    end_bracket = message.index('>')
                    message = message[end_bracket + 1:].strip()
                except ValueError:
                    pass
            
            # Extract just the message part (remove timestamp and hostname)
            parts = message.split(' ', 3)
            if len(parts) >= 4:
                log_message = parts[3]
            else:
                log_message = message
            
            # Analyze the log with error handling
            try:
                result = self.analyzer.analyze_logs(log_message)
            except Exception as e:
                logger.error(f"Failed to analyze log: {e}", exc_info=True)
                return
            
            # Store in database with router timestamp
            try:
                self.analyzer.store_log(log_message, result, router_timestamp)
            except Exception as e:
                logger.error(f"Failed to store log: {e}", exc_info=True)
                return
            
            # Log to console
            severity = result['severity'].upper()
            classification = result['labels'][0]
            confidence = result['scores'][0]
            
            severity_symbol = {
                'ALERT': '🚨',
                'MEDIUM': '⚠️',
                'NORMAL': '✓'
            }.get(severity, '•')
            
            logger.info(f"{severity_symbol} [{severity}] {classification:<10} "
                       f"(conf: {confidence:.2f}) | {log_message[:60]}")
            
        except Exception as e:
            logger.error(f"Error processing log: {e}", exc_info=True)
    
    def stop(self):
        """Stop the syslog server"""
        self.running = False
        if self.sock:
            self.sock.close()
        logger.info("Syslog server stopped")

if __name__ == '__main__':
    # Check if port is specified
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 514
    
    print("""
    ╔════════════════════════════════════════╗
    ║   Network Syslog Server                ║
    ║   Real-time Log Analysis               ║
    ╚════════════════════════════════════════╝
    """)
    
    server = SyslogServer(port=port)
    server.start()
