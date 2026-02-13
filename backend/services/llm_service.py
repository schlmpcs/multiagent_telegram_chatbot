from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from backend.config import settings
from backend.utils.logging_utils import setup_logger
import httpx

logger = setup_logger(__name__)

class LLMService:
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.1, 
            max_tokens=1000, 
            openai_api_key=settings.OPENAI_API_KEY,
            max_retries=1,
            timeout=45.0 
        )

    async def generate_response(self, system_prompt: str, user_query: str, context: str = "", history: list = None) -> str:
        """
        Generate a response using the LLM.
        """
        try:
            full_system_prompt = system_prompt
            if context:
                full_system_prompt += f"\n\nCONTEXT:\n{context}"
            
            messages = [
                SystemMessage(content=full_system_prompt)
            ]
            
            if history:
                for msg in history:
                    if msg["role"] == "user":
                        messages.append(HumanMessage(content=msg["content"]))
                    elif msg["role"] == "assistant":
                        messages.append(AIMessage(content=msg["content"]))

            messages.append(HumanMessage(content=user_query))
            
            response = await self.llm.ainvoke(messages)
            return response.content
        except Exception as e:
            logger.error(f"LLM Error: {e}", exc_info=True)
            return "I apologize, but I encountered an error."

    async def contextualize_query(self, history: list, latest_query: str) -> str:
        if not history:
            return latest_query
        
        system_prompt = (
            "Given a chat history and the latest user question "
            "which might reference context in the history, "
            "formulate a standalone question which can be understood "
            "without the chat history. Do NOT answer the question, "
            "just reformulate it if needed and otherwise return it as is."
        )
        
        try:
            messages = [SystemMessage(content=system_prompt)]
            # Add last 4 messages for context
            for msg in history[-4:]:
                if msg["role"] == "user":
                    messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    messages.append(AIMessage(content=msg["content"]))
            
            messages.append(HumanMessage(content=latest_query))
            
            response = await self.llm.ainvoke(messages)
            return response.content
        except Exception as e:
            logger.error(f"Contextualization Error: {e}")
            return latest_query

    async def is_informational_query(self, query: str) -> bool:
        """
        Determines if a query requires external knowledge (RAG) or is purely conversational/personal.
        Returns TRUE if it needs RAG (e.g. "What is our revenue?").
        Returns FALSE if it is conversational (e.g. "Hi", "I am a PM", "Thank you").
        """
        system_prompt = (
            "Classify the following user message.\n"
            "Return 'YES' if the user is asking for specific business information, facts, or documents (in English, Russian, or Kazakh).\n"
            "Return 'NO' if the user is greeting, giving a personal statement, saying thanks, or making small talk.\n"
            "Examples:\n"
            "- 'Привет' -> NO\n"
            "- 'Каков бюджет?' -> YES\n"
            "- 'Сәлем' -> NO\n"
            "- 'Жобаның мерзімі қандай?' -> YES"
        )
        try:
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=query)
            ]
            response = await self.llm.ainvoke(messages)
            result = response.content.strip().upper()
            return "YES" in result
        except Exception as e:
            logger.error(f"Intent Classification Error: {e}")
            return True # Fail safe: assume it is a query
