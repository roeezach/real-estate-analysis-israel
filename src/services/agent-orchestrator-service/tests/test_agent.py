"""
Enhanced unit tests for Agent Orchestrator Service
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import json


@pytest.mark.asyncio
async def test_valuation_tool_success(sample_valuation_request, sample_valuation_response):
    """Test ValuationTool successfully calls valuation service"""
    from tools.valuation_tool import ValuationTool
    
    with patch('httpx.AsyncClient') as mock_client_class:
        mock_client = AsyncMock()
        mock_response = AsyncMock()
        mock_response.json.return_value = sample_valuation_response
        mock_response.raise_for_status = Mock()
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        tool = ValuationTool()
        result = await tool.get_valuation(sample_valuation_request)
        
        assert result["investment_score"] == "Good"
        assert result["predicted_10y_value_ils"] == 3800000
        mock_client.post.assert_called_once()


@pytest.mark.asyncio
async def test_valuation_tool_fallback():
    """Test ValuationTool returns fallback on error"""
    from tools.valuation_tool import ValuationTool
    
    with patch('httpx.AsyncClient') as mock_client_class:
        mock_client = AsyncMock()
        mock_client.post = AsyncMock(side_effect=Exception("Connection error"))
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        tool = ValuationTool()
        result = await tool.get_valuation({"price_ils": 1000000})
        
        assert result["investment_score"] == "Unknown"
        assert result["confidence_score"] == 0.0


def test_rag_service_initialization():
    """Test RAG service initializes correctly"""
    with patch('chromadb.Client'), \
         patch('langchain_openai.OpenAIEmbeddings'):
        from rag.vector_store import RAGService
        
        rag = RAGService()
        assert rag.collection_name == "realestate_knowledge"


def test_rag_service_query():
    """Test RAG service query returns relevant documents"""
    with patch('chromadb.Client') as mock_client_class, \
         patch('langchain_openai.OpenAIEmbeddings') as mock_embeddings_class:
        
        # Mock embeddings
        mock_embeddings = Mock()
        mock_embeddings.embed_query.return_value = [0.1] * 1536
        mock_embeddings_class.return_value = mock_embeddings
        
        # Mock ChromaDB collection
        mock_collection = Mock()
        mock_collection.query.return_value = {
            "documents": [[
                "Tel Aviv metro construction planned",
                "Property tax averages 10000 ILS"
            ]]
        }
        mock_collection.count.return_value = 10
        
        mock_client = Mock()
        mock_client.get_collection.return_value = mock_collection
        mock_client_class.return_value = mock_client
        
        from rag.vector_store import RAGService
        
        rag = RAGService()
        results = rag.query("development plans Tel Aviv", top_k=2)
        
        assert len(results) == 2
        assert "metro" in results[0].lower()


def test_rag_service_add_knowledge():
    """Test adding knowledge to RAG"""
    with patch('chromadb.Client') as mock_client_class, \
         patch('langchain_openai.OpenAIEmbeddings') as mock_embeddings_class:
        
        mock_embeddings = Mock()
        mock_embeddings.embed_query.return_value = [0.1] * 1536
        mock_embeddings_class.return_value = mock_embeddings
        
        mock_collection = Mock()
        mock_collection.count.return_value = 5
        mock_collection.add = Mock()
        
        mock_client = Mock()
        mock_client.get_collection.return_value = mock_collection
        mock_client_class.return_value = mock_client
        
        from rag.vector_store import RAGService
        
        rag = RAGService()
        rag.add_knowledge(
            "New metro line in Haifa",
            {"city": "Haifa", "category": "infrastructure"}
        )
        
        mock_collection.add.assert_called_once()


@pytest.mark.asyncio
async def test_investment_agent_analyze_property(
    sample_valuation_request,
    sample_valuation_response
):
    """Test InvestmentAgent analyzes property correctly"""
    with patch('langchain_openai.ChatOpenAI') as mock_llm_class, \
         patch.object(Mock, 'get_valuation', new_callable=AsyncMock) as mock_valuation:
        
        # Mock LLM response
        mock_llm = Mock()
        mock_llm.invoke.return_value = Mock(
            content=json.dumps({
                "decision": "Buy",
                "confidence": 0.85,
                "reasoning": "Strong fundamentals",
                "risks": ["High property tax"],
                "opportunities": ["Metro proximity"]
            })
        )
        mock_llm_class.return_value = mock_llm
        
        # Mock valuation tool
        mock_valuation.return_value = sample_valuation_response
        
        # Mock RAG service
        mock_rag = Mock()
        mock_rag.query.return_value = ["Metro construction planned"]
        
        from agent.investment_agent import InvestmentAgent
        
        # Patch the valuation tool in the agent
        with patch.object(InvestmentAgent, '__init__', lambda x, **kwargs: None):
            agent = InvestmentAgent(rag_service=None, valuation_tool=None)
            agent.rag_service = mock_rag
            agent.valuation_tool = Mock()
            agent.valuation_tool.get_valuation = mock_valuation
            agent.llm = mock_llm
            agent.system_prompt = "Test prompt"
            
            result = await agent.analyze_property(sample_valuation_request)
            
            assert result["decision"] == "Buy"
            assert result["confidence"] == 0.85
            assert "valuation_summary" in result
            mock_valuation.assert_called_once()


@pytest.mark.asyncio
async def test_investment_agent_compare_cities():
    """Test InvestmentAgent compares cities"""
    with patch('langchain_openai.ChatOpenAI') as mock_llm_class:
        
        mock_llm = Mock()
        mock_llm.invoke.return_value = Mock(
            content="Tel Aviv shows stronger growth than Haifa"
        )
        mock_llm_class.return_value = mock_llm
        
        mock_rag = Mock()
        mock_rag.query.return_value = ["Context about city"]
        
        from agent.investment_agent import InvestmentAgent
        
        with patch.object(InvestmentAgent, '__init__', lambda x, **kwargs: None):
            agent = InvestmentAgent(rag_service=None, valuation_tool=None)
            agent.rag_service = mock_rag
            agent.llm = mock_llm
            agent.system_prompt = "Test prompt"
            
            result = await agent.compare_cities(["Tel Aviv", "Haifa"])
            
            assert "cities" in result
            assert "Tel Aviv" in result["cities"]
            assert "Haifa" in result["cities"]
