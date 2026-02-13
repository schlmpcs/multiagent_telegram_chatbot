from langchain_openai import OpenAIEmbeddings
from backend.config import settings
from typing import Optional

_embeddings_instance: Optional[OpenAIEmbeddings] = None

def get_embeddings():
    global _embeddings_instance
    if _embeddings_instance is None:
        _embeddings_instance = OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=settings.OPENAI_API_KEY,
            # Optimization: Disable token validation for speed if trusted
            check_embedding_ctx_length=False 
        )
    return _embeddings_instance
