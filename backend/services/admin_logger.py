import json
import os
import datetime
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

ADMIN_LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "admin_logs.jsonl")

class AdminLogger:
    def __init__(self):
        # Ensure data directory exists
        data_dir = os.path.dirname(ADMIN_LOG_FILE)
        if not os.path.exists(data_dir):
            os.makedirs(data_dir, exist_ok=True)

    def log_event(self, session_id: str, query: str, action: str, details: str = ""):
        """
        Logs an event to the admin log file.
        """
        event = {
            "timestamp": datetime.datetime.now().isoformat(),
            "session_id": session_id,
            "query": query,
            "action": action,
            "details": details
        }
        
        try:
            with open(ADMIN_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
        except Exception as e:
            logger.error(f"Failed to write to admin log: {e}")

    def get_logs(self, limit: int = 50):
        """
        Retrieves the last N logs.
        """
        logs = []
        if not os.path.exists(ADMIN_LOG_FILE):
            return logs
            
        try:
            with open(ADMIN_LOG_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        logs.append(json.loads(line))
            return logs[-limit:]
        except Exception as e:
            logger.error(f"Failed to read admin logs: {e}")
            return []
