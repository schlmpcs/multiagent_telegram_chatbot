from enum import Enum

class AgentType(str, Enum):
    FINANCE = "finance"
    LEGAL = "legal"
    PROJECT = "project"
    GENERAL = "general"  # Fallback
