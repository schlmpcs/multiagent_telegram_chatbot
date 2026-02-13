import json
import os
from typing import List, Dict, Any
from datetime import datetime
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

class LTMStore:
    def __init__(self, data_dir: str = "data/memory"):
        self.data_dir = data_dir
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _get_file_path(self, user_id: str) -> str:
        # Sanitation for safety
        safe_uid = "".join(c for c in user_id if c.isalnum() or c in ('-', '_'))
        return os.path.join(self.data_dir, f"{safe_uid}.json")

    def load(self, user_id: str) -> List[Dict[str, Any]]:
        filepath = self._get_file_path(user_id)
        if not os.path.exists(filepath):
            return []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading LTM for {user_id}: {e}")
            return []

    def save_fact(self, user_id: str, fact: str, source: str = "system"):
        filepath = self._get_file_path(user_id)
        current_memory = self.load(user_id)
        
        new_entry = {
            "fact": fact,
            "source": source,
            "updated_at": datetime.utcnow().isoformat()
        }
        
        # Simple deduplication check
        if any(m["fact"] == fact for m in current_memory):
            return

        current_memory.append(new_entry)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(current_memory, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving LTM for {user_id}: {e}")
