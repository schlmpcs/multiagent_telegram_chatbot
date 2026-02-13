from cachetools import TTLCache
from typing import Optional, Any

class CacheService:
    def __init__(self):
        # Level 1: Query Cache (Exact match) - 1000 items, 15 min TTL
        self.query_cache = TTLCache(maxsize=1000, ttl=900)
        
        # Level 2: Embedding Cache - 2000 items, 1 hour TTL
        self.embedding_cache = TTLCache(maxsize=2000, ttl=3600)
        
        # Level 3: Retrieval Cache - 1000 items, 15 min TTL
        self.retrieval_cache = TTLCache(maxsize=1000, ttl=900)

    def get_query_response(self, query: str) -> Optional[Any]:
        return self.query_cache.get(query)

    def set_query_response(self, query: str, response: Any):
        self.query_cache[query] = response

    def get_embedding(self, text: str) -> Optional[Any]:
        return self.embedding_cache.get(text)

    def set_embedding(self, text: str, embedding: Any):
        self.embedding_cache[text] = embedding

    def get_retrieval_results(self, query_hash: str) -> Optional[Any]:
        return self.retrieval_cache.get(query_hash)

    def set_retrieval_results(self, query_hash: str, results: Any):
        self.retrieval_cache[query_hash] = results
