from backend.agents.agent_classifier import AgentClassifier
from backend.agents.finance_agent import FinanceAgent
from backend.agents.legal_agent import LegalAgent
from backend.agents.project_agent import ProjectAgent
from backend.services.telegram_service import TelegramService
from backend.services.feedback_service import FeedbackService
from backend.memory.memory_manager import MemoryManager

# Singleton instances
classifier = AgentClassifier()
finance_agent = FinanceAgent()
legal_agent = LegalAgent()
project_agent = ProjectAgent()
telegram_service = TelegramService()
feedback_service = FeedbackService()
memory_manager = MemoryManager()

def get_classifier():
    return classifier

def get_finance_agent():
    return finance_agent

def get_legal_agent():
    return legal_agent

def get_project_agent():
    return project_agent

def get_telegram_service():
    return telegram_service

def get_feedback_service():
    return feedback_service

def get_memory_manager():
    return memory_manager
