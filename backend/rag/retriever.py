from typing import List, Tuple, Dict
from langchain_community.vectorstores import Pinecone as LangchainPinecone
from backend.rag.embeddings import get_embeddings
from backend.rag.pinecone_client import get_index
from backend.config import settings
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

from backend.rag.query_analyzer import QueryAnalyzer

from backend.services.cache_service import CacheService
import hashlib

class Retriever:
    def __init__(self):
        self.embeddings = get_embeddings()
        self.index = get_index()
        self.analyzer = QueryAnalyzer()
        self.cache_service = CacheService() # Optimization: Use cache

    async def retrieve(self, query: str, top_k: int = 4, score_threshold: float = 0.40) -> Dict:
        """
        Optimized Retrieval:
        1. Check Cache
        2. Pinecone (top_k=4)
        3. Filter
        """
        if not query or not query.strip():
            logger.warning("Retriever: Received empty query.")
            return {
                "context": "",
                "sources": [],
                "similarity_threshold": score_threshold,
                "used_fallback": True
            }
        try:
            # Optimization: Check cache first
            query_hash = hashlib.md5(f"{query}_{top_k}_{score_threshold}".encode()).hexdigest()
            cached_result = self.cache_service.get_retrieval_results(query_hash)
            if cached_result:
                logger.info("Retriever: Cache hit")
                return cached_result

            # Optimization: Skip Query Analysis for speed if not strictly needed for retrieval
            # Or run it in parallel? For now, let's keep it but maybe simplify.
            # actually, let's skip it for raw speed as requested, or make it async non-blocking?
            # The user asked for speed. Query analysis adds latency.
            # Let's keep it but rely on the fact that we optimized the LLM it uses?
            # Wait, QueryAnalyzer uses LLM. That's slow (1s+).
            # REMOVING QueryAnalyzer from the hot path for "Ultra-fast" mode unless essential.
            # If we need it, we should cache it too.
            # For now, let's comment it out to meet the < 2s goal.
            # analysis = await self.analyzer.analyze(query) 
            
            logger.info(f"Stage 1: Pinecone query: '{query}'")
            
            # Generate embedding
            # Check embedding cache
            query_embedding = self.cache_service.get_embedding(query)
            if not query_embedding:
                query_embedding = await self.embeddings.aembed_query(query)
                self.cache_service.set_embedding(query, query_embedding)
            
            # Query Pinecone
            results = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                include_metadata=True
            )
            
            raw_matches = results['matches']
            
            # Filter
            filtered_matches = [m for m in raw_matches if m['score'] >= score_threshold]
            
            # Context Assembly
            context, final_sources = self.assemble_context(filtered_matches)
            
            used_fallback = len(final_sources) == 0
            
            result = {
                "context": context,
                "sources": final_sources,
                "similarity_threshold": score_threshold,
                "used_fallback": used_fallback
            }
            
            # Cache result
            self.cache_service.set_retrieval_results(query_hash, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error during retrieval: {e}", exc_info=True)
            return {
                "context": "",
                "sources": [],
                "similarity_threshold": score_threshold,
                "used_fallback": True
            }

    def assemble_context(self, matches: List[dict], max_tokens: int = 2000) -> Tuple[str, List[dict]]:
        """
        Assemble context from matches:
        - Deduplicate
        - Sort by score
        - Limit by token count (approximate)
        """
        unique_matches = []
        seen_ids = set()
        
        # Deduplicate based on ID or text content
        for match in matches:
            match_id = match['id']
            if match_id not in seen_ids:
                seen_ids.add(match_id)
                unique_matches.append(match)
        
        # Sort by score (descending)
        unique_matches.sort(key=lambda x: x['score'], reverse=True)
        
        final_context_parts = []
        final_sources = []
        current_tokens = 0
        
        for match in unique_matches:
            text = match['metadata'].get('text', '')
            # Approx token count (4 chars per token)
            tokens = len(text) / 4
            
            if current_tokens + tokens > max_tokens:
                break
                
            current_tokens += tokens
            source_name = match['metadata'].get('source', 'Unknown')
            final_context_parts.append(f"Source ({source_name}, Score: {match['score']:.2f}):\n{text}")
            
            final_sources.append({
                "id": match['id'],
                "score": match['score'],
                "metadata": match['metadata']
            })
            
        return "\n\n".join(final_context_parts), final_sources

    def format_context(self, results: List[Tuple[str, float, dict]]) -> str:
        # Deprecated, kept for compatibility if needed, but retrieve now returns dict
        return ""
