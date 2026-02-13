from typing import Optional
from backend.rag.retriever import Retriever
from backend.services.llm_service import LLMService
# from backend.services.memory_service import MemoryService # Deprecated
from backend.models.request_response import ChatResponse, AgentType, Source
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

from backend.tools.web_search import WebSearchTool
from backend.services.admin_logger import AdminLogger

class BaseAgent:
    def __init__(self, agent_type: AgentType, system_prompt: str):
        self.agent_type = agent_type
        self.system_prompt = system_prompt
        self.retriever = Retriever()
        self.llm_service = LLMService()
        self.web_search_tool = WebSearchTool()
        self.admin_logger = AdminLogger()
        # self.memory_service = MemoryService() # Deprecated

    async def process_request(self, query: str, session_id: str = None) -> ChatResponse:
        # Optimization: Check Query Cache (Level 1)
        cached_response = self.retriever.cache_service.get_query_response(query)
        if cached_response:
            logger.info("BaseAgent: Query Cache hit")
            return cached_response

        # Use global MemoryManager
        from backend.dependencies import memory_manager
        
        # 1. Load Memory Context
        memory_context = ""
        user_id = session_id 
        if session_id:
            memory_context = memory_manager.get_context(user_id, session_id)

        # 2. Contextualize Query
        stm_history = memory_manager.stm.get(session_id) if session_id else []
        
        standalone_query = query
        if stm_history:
             standalone_query = await self.llm_service.contextualize_query(stm_history, query)
             logger.info(f"Contextualized Query: '{query}' -> '{standalone_query}'")

        # 3. Retrieve
        retrieval_result = await self.retriever.retrieve(standalone_query)
        context = retrieval_result["context"]
        sources_data = retrieval_result["sources"]
        used_fallback = retrieval_result["used_fallback"]
        
        # 4. Generate response
        if used_fallback:
            # Check if it's a Greeting/Statement vs an actual Query
            is_query = await self.llm_service.is_informational_query(query)
            
            if is_query:
                # INTERNET FALLBACK
                logger.info("No RAG results found. Attempting Web Search...")
                search_results = self.web_search_tool.search(standalone_query)
                
                context = f"STRICT INSTRUCTION: The internal knowledge base had no information. Use the following WEB SEARCH RESULTS to answer the user's question. Explicitly mention that this information is from the internet.\n\nWEB SEARCH RESULTS:\n{search_results}"
                
                self.admin_logger.log_event(
                    session_id=session_id if session_id else "unknown",
                    query=query,
                    action="WEB_SEARCH_FALLBACK",
                    details=f"Query: {standalone_query}"
                )
            else:
                logger.info("No RAG results but query is conversational. Proceeding without context.")
                context = ""

        # Enhanced System Prompt with Memory
        full_system_prompt = f"{self.system_prompt}\n\n{memory_context}"
        
        answer = await self.llm_service.generate_response(
            system_prompt=full_system_prompt,
            user_query=query,
            context=context,
            history=[] # History is baked into system prompt via memory_context
        )
        
        # 5. Extract & Save Memory
        if session_id:
            memory_manager.add_interaction(session_id, query, answer)
            await memory_manager.extract_and_save_facts(user_id, query, answer)
        
        # 6. Format sources
        sources = []
        for src in sources_data:
            sources.append(Source(
                title=src['metadata'].get('source', 'Unknown'),
                snippet=src['metadata'].get('text', '')[:200] + "...",
                url=src['metadata'].get('url')
            ))
            
        response = ChatResponse(
            answer=answer,
            agent_used=self.agent_type,
            sources=sources
        )
        
        # Set Cache
        self.retriever.cache_service.set_query_response(query, response)
        
        return response
