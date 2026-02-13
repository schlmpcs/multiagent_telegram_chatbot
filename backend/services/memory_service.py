from typing import List, Dict
from collections import deque

class MemoryService:
    def __init__(self, max_history: int = 10):
        # Dictionary to store history: session_id -> list of messages
        # Using deque to automatically keep only the last N messages
        self._store: Dict[str, deque] = {}
        self.max_history = max_history

    def get_history(self, session_id: str) -> List[Dict[str, str]]:
        if session_id not in self._store:
            return []
        return list(self._store[session_id])

    def add_message(self, session_id: str, role: str, content: str):
        if session_id not in self._store:
            self._store[session_id] = deque(maxlen=self.max_history)
        
        self._store[session_id].append({"role": role, "content": content})

    def clear_history(self, session_id: str):
        if session_id in self._store:
            del self._store[session_id]
