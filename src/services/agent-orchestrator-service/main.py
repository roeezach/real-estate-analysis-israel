"""
Agent Orchestrator Service
Uses RAG + MCP to orchestrate investment analysis
LLM is used ONLY for synthesis and explanation - NOT for numeric predictions
"""
import logging
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from agent.investment_agent import InvestmentAgent
from rag.vector_store import RAGService
from tools.valuation_tool import ValuationTool

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="RealEstateIntel Agent Orchestrator", version="1.0.0")

# Initialize components
rag_service = RAGService()
valuation_tool = ValuationTool()
investment_agent = InvestmentAgent(rag_service=rag_service, valuation_tool=valuation_tool)


class AnalysisRequest(BaseModel):
    """Request for property investment analysis"""
    address: str = Field(..., description="Full property address")
    city: str = Field(..., description="City name")
    price_ils: float = Field(..., description="Listing price in ILS")
    size_sqm: float = Field(None, description="Property size in sqm")
    rooms: int = Field(None, description="Number of rooms")
    floor: int = Field(None, description="Floor number")
    year_built: int = Field(None, description="Construction year")


class ComparisonRequest(BaseModel):
    """Request to compare multiple neighborhoods"""
    cities: List[str] = Field(..., description="List of cities to compare")


class InvestmentDecision(BaseModel):
    """Agent's investment decision output"""
    decision: str  # "Buy", "Hold", "Pass"
    confidence: float
    reasoning: str
    valuation_summary: Dict[str, Any]
    local_context: List[str]
    risks: List[str]
    opportunities: List[str]


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "agent-orchestrator"}


@app.get("/ready")
async def readiness_check():
    """Readiness check"""
    try:
        # Check if RAG is initialized
        if not rag_service.is_ready():
            return {"status": "not_ready", "reason": "RAG service not initialized"}
        return {"status": "ready"}
    except Exception as e:
        return {"status": "not_ready", "reason": str(e)}


@app.post("/agent/analyze", response_model=InvestmentDecision)
async def analyze_property(request: AnalysisRequest) -> InvestmentDecision:
    """
    Analyze a property for investment potential
    The agent:
    1. Calls Valuation Service (ML) for numeric predictions
    2. Queries RAG for local context
    3. Uses LLM ONLY to synthesize and explain the decision
    """
    try:
        logger.info(f"Analyzing property: {request.address}, {request.city}")
        
        # Run agent workflow
        result = await investment_agent.analyze_property(request.dict())
        
        return InvestmentDecision(**result)
    
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/agent/compare")
async def compare_neighborhoods(request: ComparisonRequest):
    """
    Compare multiple neighborhoods/cities for investment
    Uses agent to synthesize comparative analysis
    """
    try:
        logger.info(f"Comparing cities: {request.cities}")
        
        result = await investment_agent.compare_cities(request.cities)
        
        return result
    
    except Exception as e:
        logger.error(f"Comparison error: {e}")
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")


@app.post("/rag/query")
async def query_rag(query: str):
    """
    Query the RAG knowledge base directly
    Useful for debugging and testing
    """
    try:
        results = rag_service.query(query, top_k=3)
        return {"query": query, "results": results}
    
    except Exception as e:
        logger.error(f"RAG query error: {e}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
