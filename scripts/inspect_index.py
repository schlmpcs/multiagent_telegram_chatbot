import os
import sys
from dotenv import load_dotenv
from pinecone import Pinecone

# Add project root to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import settings

def inspect_index(query_text="2025-08-07", top_k=10):
    load_dotenv()
    
    pc = Pinecone(api_key=settings.PINECONE_API_KEY)
    index = pc.Index(settings.PINECONE_INDEX_NAME)
    
    # Generate dummy embedding (size 1536) - just utilize 'query' directly if we had the embedding model
    # Since we can't easily run the embedding model here without heavy dependencies, 
    # let's just dump the index stats or fetch by ID if we knew them.
    # Actually, we CAN run embedding if we use OpenAI API directly.
    
    try:
        from langchain_openai import OpenAIEmbeddings
        embeddings = OpenAIEmbeddings(model="text-embedding-3-small", api_key=settings.OPENAI_API_KEY)
        vector = embeddings.embed_query(query_text)
        
        results = index.query(vector=vector, top_k=top_k, include_metadata=True)
        
        print(f"\nQuerying for: '{query_text}'")
        print("-" * 50)
        for i, match in enumerate(results['matches']):
            source = match['metadata'].get('source', 'Unknown')
            # Extract filename from path if it's a full path
            filename = os.path.basename(source)
            score = match['score']
            content_preview = match['metadata'].get('text', '')[:100].replace('\n', ' ')
            
            print(f"{i+1}. Score: {score:.4f} | Source: {filename}")
            print(f"   Preview: {content_preview}...")
            print("-" * 50)
            
    except Exception as e:
        print(f"Error querying index: {e}")
        # Fallback: Just print index stats
        stats = index.describe_index_stats()
        print("\nIndex Stats:")
        print(stats)

if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "2025-08-07"
    inspect_index(query)
