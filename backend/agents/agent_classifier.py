from backend.models.agent_types import AgentType
from backend.services.llm_service import LLMService

class AgentClassifier:
    def __init__(self):
        self.llm_service = LLMService()

    async def classify(self, query: str) -> AgentType:
        system_prompt = """You are an intelligent router for AVC Bot (AVC Group's internal assistant).
Classify the user query into one of the following categories, regardless of whether the query is in English, Russian, or Kazakh:

- finance: Questions about budgets (бюджет), revenue (выручка/табыс), expenses (расходы/шығындар), taxes (налоги/салықтар), financial reports.
- legal: Questions about contracts (договоры/келісімшарттар), compliance (комплаенс), regulations (законы/заңдар), NDAs.
- project: Questions about tasks (задачи/тапсырмалар), deadlines (сроки/мерзімдер), project status (статус проекта), risks.
- general: Everything else (greetings, general questions).

Reply ONLY with the category name (finance, legal, project, or general)."""
        
        response = await self.llm_service.generate_response(system_prompt, query)
        response = response.strip().lower()
        
        if "finance" in response:
            return AgentType.FINANCE
        elif "legal" in response:
            return AgentType.LEGAL
        elif "project" in response:
            return AgentType.PROJECT
        else:
            return AgentType.GENERAL
