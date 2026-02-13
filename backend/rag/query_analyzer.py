from typing import List, Dict
from backend.services.llm_service import LLMService
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

class QueryAnalyzer:
    def __init__(self):
        self.llm_service = LLMService()

    async def analyze(self, query: str) -> Dict:
        """
        Analyze the query to extract keywords, synonyms, and intent.
        """
        system_prompt = """You are a Query Analyzer for a corporate chatbot.
Analyze the user query and output a JSON object with:
1. "keywords": List of important keywords from the query.
2. "synonyms": List of top 3 synonyms for the main keywords to expand search.
3. "intent": The likely intent (e.g., "financial_inquiry", "legal_check", "project_status").

Output ONLY valid JSON."""

        try:
            response = await self.llm_service.generate_response(
                system_prompt=system_prompt,
                user_query=query
            )
            
            # Basic cleaning to ensure JSON
            response = response.replace("```json", "").replace("```", "").strip()
            
            import json
            analysis = json.loads(response)
            return analysis
        except Exception as e:
            logger.error(f"Error analyzing query: {e}")
            # Fallback
            return {
                "keywords": query.split(),
                "synonyms": [],
                "intent": "general"
            }
