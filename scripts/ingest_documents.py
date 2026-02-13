import os
import sys
import asyncio
import hashlib
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.rag.document_loader import load_documents, split_documents
from backend.rag.embeddings import get_embeddings
from backend.rag.pinecone_client import get_index
from backend.utils.logging_utils import setup_logger

load_dotenv()
logger = setup_logger(__name__)

async def ingest():
    data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        logger.info(f"Created {data_dir}. Please put documents there.")
        return

    logger.info("Loading documents...")
    docs = load_documents(data_dir)
    if not docs:
        logger.info("No documents found.")
        return

    logger.info(f"Loaded {len(docs)} documents. Splitting...")
    chunks = split_documents(docs)
    logger.info(f"Created {len(chunks)} chunks.")

    logger.info("Embedding and upserting to Pinecone...")
    embeddings = get_embeddings()
    index = get_index()

    # Batch upsert
    batch_size = 100
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i+batch_size]
        vectors = []
        texts = [doc.page_content for doc in batch]
        embeds = await embeddings.aembed_documents(texts)
        
        for j, doc in enumerate(batch):
            metadata = {
                "text": doc.page_content,
                "source": doc.metadata.get("source", "unknown"),
                "page": doc.metadata.get("page", 0)
            }
            # ID must be ASCII. Use hash of source + index
            source = doc.metadata.get('source', 'doc')
            unique_str = f"{source}_{i+j}"
            vector_id = hashlib.md5(unique_str.encode("utf-8", errors="ignore")).hexdigest()
            
            vectors.append({
                "id": vector_id,
                "values": embeds[j],
                "metadata": metadata
            })
            
        index.upsert(vectors=vectors)
        logger.info(f"Upserted batch {i//batch_size + 1}")

    logger.info("Ingestion complete.")

if __name__ == "__main__":
    asyncio.run(ingest())
