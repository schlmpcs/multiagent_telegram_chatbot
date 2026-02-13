from pinecone import Pinecone, ServerlessSpec
from backend.config import settings
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

_pc_client = None
_index_instance = None

def get_index():
    global _pc_client, _index_instance
    
    if _index_instance:
        return _index_instance

    try:
        if _pc_client is None:
            _pc_client = Pinecone(api_key=settings.PINECONE_API_KEY)
            
        index_name = settings.PINECONE_INDEX_NAME
        
        # Optimization: Skip existence check in hot path. 
        # Assume index exists or handle error if not.
        # Only check/create on startup if needed, but for query speed, just get index.
        
        _index_instance = _pc_client.Index(index_name)
        return _index_instance
            
    except Exception as e:
        logger.error(f"Error getting Pinecone index: {e}")
        raise e

def ensure_index_exists():
    """Call this on startup only"""
    global _pc_client
    if _pc_client is None:
        _pc_client = Pinecone(api_key=settings.PINECONE_API_KEY)
        
    index_name = settings.PINECONE_INDEX_NAME
    existing_indexes = [i.name for i in _pc_client.list_indexes()]
    
    if index_name not in existing_indexes:
        logger.info(f"Creating index {index_name}...")
        _pc_client.create_index(
            name=index_name,
            dimension=1536,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region=settings.PINECONE_ENV)
        )
