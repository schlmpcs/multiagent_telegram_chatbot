import pytest
from backend.agents.finance_agent import FinanceAgent
from backend.models.agent_types import AgentType

@pytest.mark.asyncio
async def test_finance_agent_initialization():
    agent = FinanceAgent()
    assert agent.agent_type == AgentType.FINANCE
    assert "Finance Assistant" in agent.system_prompt

# Add more tests mocking LLM and Retriever
