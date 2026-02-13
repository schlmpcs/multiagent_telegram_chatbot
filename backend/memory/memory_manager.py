from typing import List, Dict, Any
import re
from backend.memory.stm_store import STMStore
from backend.memory.ltm_store import LTMStore
from backend.services.llm_service import LLMService
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

class MemoryManager:
    def __init__(self):
        self.stm = STMStore()
        self.ltm = LTMStore()
        # Singleton LLM service or injected? 
        # For simplicity, we instantiate here, or better, pass as dependency.
        # But BaseAgent usually has LLMService.
        # Let's instantiate for extraction logic.
        self.llm = LLMService()

    def get_context(self, user_id: str, session_id: str) -> str:
        """
        Builds the memory context string for the System Prompt.
        """
        # 1. STM
        stm_history = self.stm.get(session_id)
        stm_str = "No recent history."
        if stm_history:
            stm_str = ""
            for msg in stm_history:
                role = "User" if msg["role"] == "user" else "Assistant"
                stm_str += f"{role}: {msg['content']}\n"

        # 2. LTM
        ltm_facts = self.ltm.load(user_id)
        ltm_str = "No long-term facts known."
        if ltm_facts:
            ltm_str = "- " + "\n- ".join([f["fact"] for f in ltm_facts])

        return f"""
Short-term memory (last interactions):
{stm_str}

Long-term memory (persistent knowledge):
{ltm_str}
"""

    def add_interaction(self, session_id: str, query: str, answer: str):
        self.stm.add(session_id, "user", query)
        self.stm.add(session_id, "assistant", answer)

    async def extract_and_save_facts(self, user_id: str, query: str, answer: str):
        """
        Uses LLM to extract potential long-term facts.
        """
        # Safety Filter (Pre-check): Don't even try if query contains obviously sensitive patterns?
        # Maybe overkill. Let LLM extract, then filter.

        extraction_prompt = f"""
Analyze the following interaction. Extract any stable, non-sensitive facts about the user or the project that should be remembered for the future.
Ignore: Greetings, small talk, questions about documents, one-off informational queries.
Focus on: User's name, role, specific project assignments, recurring preferences.

User: {query}
Assistant: {answer}

Return ONLY a bulleted list of facts. If none, return "NO_FACTS".
"""
        extracted = await self.llm.generate_response(
            system_prompt="You are a Memory Extractor. Extract only stable facts.",
            user_query=extraction_prompt
        )

        if "NO_FACTS" in extracted:
            return

        # Parse bullets
        facts = [line.strip("- ").strip() for line in extracted.split("\n") if line.strip().startswith("-")]

        for fact in facts:
            if self._is_safe(fact):
                logger.info(f"Saving new LTM fact for {user_id}: {fact}")
                self.ltm.save_fact(user_id, fact)
            else:
                logger.warning(f"Rejected unsafe memory fact: {fact}")

    def _is_safe(self, fact: str) -> bool:
        """
        Safety filter to reject PII and Financial Data.
        """
        # Regex for credit cards, SSN, Phone numbers (simple)
        
        # Phone (simple 10 digit)
        if re.search(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', fact):
            return False
            
        # Email
        if re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', fact):
            return False
            
        # 6+ consecutive digits (potential ID/Finance)
        if re.search(r'\d{6,}', fact):
            return False
            
        return True
