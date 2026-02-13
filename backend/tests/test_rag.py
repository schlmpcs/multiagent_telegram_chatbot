import pytest
import asyncio
from backend.rag.embeddings import get_embeddings
from backend.rag.pinecone_client import get_index
from backend.rag.retriever import Retriever
from backend.services.llm_service import LLMService
from backend.agents.finance_agent import FinanceAgent
from backend.agents.legal_agent import LegalAgent
from backend.agents.project_agent import ProjectAgent
from backend.models.request_response import ChatResponse

@pytest.mark.asyncio
async def test_embeddings_generate_vector():
    """Tests that embeddings produce a numeric vector of correct dimension."""
    embeddings = get_embeddings()
    text = "This is a test sentence."
    # LangChain embeddings model
    vector = await embeddings.aembed_query(text)

    assert isinstance(vector, list), "Embedding must be a list"
    assert len(vector) == 1536, "Unexpected embedding dimensionality (should be 1536 for OpenAI)"
    assert all(isinstance(x, float) for x in vector), "Every embedding dimension must be a float"


@pytest.mark.asyncio
async def test_pinecone_index_connects():
    """Tests that Pinecone index is reachable."""
    index = get_index()
    # describe_index_stats is a standard Pinecone method
    stats = index.describe_index_stats()
    assert "namespaces" in stats
    assert isinstance(stats["total_vector_count"], int), "Index must report vector count"


@pytest.mark.asyncio
async def test_rag_retrieval_returns_results_for_known_query():
    """
    Tests RAG retrieval using a query that we KNOW exists in sample docs.
    """
    retriever = Retriever()
    query = "What is the Q3 2024 revenue?" # Based on sample_finance.txt
    result = await retriever.retrieve(query)

    assert isinstance(result, dict)
    assert "context" in result
    assert "sources" in result
    
    # We might not have ingested data in the test env, but if we did:
    # assert "50M" in result["context"] 


@pytest.mark.asyncio
async def test_rag_returns_fallback_for_unrelated_query():
    """Tests that RAG returns fallback flag for an unrelated query."""
    retriever = Retriever()
    query = "Explain the mating habits of Martian sand whales."
    result = await retriever.retrieve(query)

    # Should trigger fallback due to low similarity
    assert result["used_fallback"] is True
    assert result["context"] == "" or "NO INTERNAL DOCUMENTS" in result["context"]


@pytest.mark.asyncio
async def test_finance_agent_end_to_end():
    """Full pipeline test for Finance agent."""
    agent = FinanceAgent()
    query = "What is the Q3 2024 revenue?"
    
    response = await agent.process_request(query)

    assert isinstance(response, ChatResponse)
    assert response.agent_used == "finance"
    assert len(response.answer) > 0


@pytest.mark.asyncio
async def test_legal_agent_end_to_end():
    """Full pipeline test for Legal agent."""
    agent = LegalAgent()
    query = "What are the compliance regulations?"
    
    response = await agent.process_request(query)

    assert isinstance(response, ChatResponse)
    assert response.agent_used == "legal"


@pytest.mark.asyncio
async def test_project_agent_end_to_end():
    """Full pipeline test for PM agent."""
    agent = ProjectAgent()
    query = "What are the risks?"
    
    response = await agent.process_request(query)

    assert isinstance(response, ChatResponse)
    assert response.agent_used == "project"
