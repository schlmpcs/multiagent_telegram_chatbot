from pydantic import BaseModel
from typing import List, Optional
from .agent_types import AgentType

class ChatRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    agent_type: Optional[AgentType] = None  # If None, will be classified

class Source(BaseModel):
    title: str
    url: Optional[str] = None
    snippet: Optional[str] = None

class ChatResponse(BaseModel):
    answer: str
    agent_used: AgentType
    sources: List[Source] = []
