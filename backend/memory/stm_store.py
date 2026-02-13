from typing import List, Dict, Deque
from collections import deque

class STMStore:
    def __init__(self, max_history: int = 10):
        # session_id -> deque of messages
        self._store: Dict[str, Deque[Dict[str, str]]] = {}
        self.max_history = max_history

    def get(self, session_id: str) -> List[Dict[str, str]]:
        if session_id not in self._store:
            return []
        return list(self._store[session_id])

    def add(self, session_id: str, role: str, content: str):
        if session_id not in self._store:
            self._store[session_id] = deque(maxlen=self.max_history)
        self._store[session_id].append({"role": role, "content": content})

    def clear(self, session_id: str):
        if session_id in self._store:
            del self._store[session_id]
