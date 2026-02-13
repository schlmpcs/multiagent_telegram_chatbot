from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel
import uuid


@dataclass
class FeedbackEntry:
    """Structure for individual feedback entries (inspired by RLHF project)"""
    query: str
    answer: str
    agent_used: str
    rating: str  # 'like' or 'dislike'
    chat_id: int
    message_id: str
    sources: List[Dict[str, str]] = field(default_factory=list)
    comment: Optional[str] = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        """Convert to dictionary for database storage"""
        return {
            'id': self.id,
            'timestamp': self.timestamp,
            'chat_id': self.chat_id,
            'query': self.query,
            'answer': self.answer,
            'agent_used': self.agent_used,
            'sources': str(self.sources),  # Convert to JSON string
            'rating': self.rating,
            'comment': self.comment,
            'message_id': self.message_id
        }


@dataclass
class MessageMetadata:
    """Metadata for messages to correlate with feedback"""
    message_id: str
    chat_id: int
    query: str
    answer: str
    agent_used: str
    sources: List[Dict[str, str]] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    feedback_received: bool = False

    def to_dict(self) -> dict:
        """Convert to dictionary for database storage"""
        return {
            'message_id': self.message_id,
            'chat_id': self.chat_id,
            'query': self.query,
            'answer': self.answer,
            'agent_used': self.agent_used,
            'sources': str(self.sources),
            'timestamp': self.timestamp,
            'feedback_received': 1 if self.feedback_received else 0
        }


class FeedbackStats(BaseModel):
    """Aggregated statistics for feedback analytics"""
    total_feedback: int
    like_count: int
    dislike_count: int
    satisfaction_rate: float
    by_agent: Dict[str, Dict[str, int]]
    recent_negative: List[Dict[str, str]]

    class Config:
        json_schema_extra = {
            "example": {
                "total_feedback": 100,
                "like_count": 75,
                "dislike_count": 25,
                "satisfaction_rate": 0.75,
                "by_agent": {
                    "finance": {"likes": 30, "dislikes": 10},
                    "legal": {"likes": 25, "dislikes": 8},
                    "project": {"likes": 20, "dislikes": 7}
                },
                "recent_negative": [
                    {"query": "Budget question", "comment": "Wrong information"}
                ]
            }
        }
