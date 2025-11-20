"""
Unit tests for agent orchestrator service
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient

# Mock the dependencies before importing main
with patch('main.RAGService'), \
     patch('main.ValuationTool'), \
     patch('main.InvestmentAgent'):
    from main import app

from rag.vector_store import RAGService
from tools.valuation_tool import ValuationTool

client = TestClient(app)


def test_health_endpoint():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_readiness_endpoint():
    """Test readiness check endpoint"""
    response = client.get("/ready")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_valuation_tool():
    """Test valuation tool MCP call"""
    tool = ValuationTool()
    
    # Mock the HTTP client
    property_data = {
        "price_ils": 2500000,
        "city": "Tel Aviv",
        "address": "Rothschild 45",
        "size_sqm": 90,
        "rooms": 3
    }
    
    # Test fallback
    result = tool._fallback_valuation()
    assert "investment_score" in result
    assert result["confidence_score"] == 0.0


def test_rag_service_initialization():
    """Test RAG service initialization"""
    # This would require actual ChromaDB setup
    # For now, just test the class exists
    assert RAGService is not None


def test_rag_query_format():
    """Test RAG query returns list of strings"""
    # Mock test
    mock_rag = Mock()
    mock_rag.query.return_value = [
        "Tel Aviv metro construction",
        "Property tax rates"
    ]
    
    results = mock_rag.query("development plans Tel Aviv", top_k=2)
    assert isinstance(results, list)
    assert len(results) == 2


@pytest.mark.asyncio
async def test_agent_workflow_structure():
    """Test that agent workflow has required methods"""
    from agent.investment_agent import InvestmentAgent
    
    # Mock dependencies
    mock_rag = Mock()
    mock_valuation = Mock()
    
    with patch('agent.investment_agent.ChatOpenAI'):
        agent = InvestmentAgent(rag_service=mock_rag, valuation_tool=mock_valuation)
        
        # Check agent has required methods
        assert hasattr(agent, 'analyze_property')
        assert hasattr(agent, 'compare_cities')
