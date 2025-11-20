# Agent Orchestrator Service

## Overview
Intelligent agent that orchestrates investment analysis using **RAG (Retrieval Augmented Generation)** and **MCP (Model Context Protocol)** tools.

**IMPORTANT**: LLM is used ONLY for synthesis and explanation, NOT for numeric predictions.

## Features
- **RAG Pipeline**: ChromaDB vector store for local knowledge
- **MCP Tools**: Calls Valuation Service for ML predictions
- **Investment Agent**: LangChain-based decision synthesis
- **LLM Synthesis**: GPT-4 for reasoning and explanation
- **Context Enrichment**: Tax laws, infrastructure, schools, neighborhoods

## Technology Stack
- **Python 3.11+**
- **FastAPI**: REST API
- **LangChain**: Agent framework
- **OpenAI GPT-4**: LLM for synthesis
- **ChromaDB**: Vector database for RAG
- **OpenAI Embeddings**: Text embeddings

## Configuration
Environment variables (see `.env.example`):
```bash
OPENAI_API_KEY=your_openai_api_key
VALUATION_SERVICE_URL=http://localhost:8000
CHROMA_PERSIST_DIR=./chroma_db
```

## Running Locally

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Service
```bash
uvicorn main:app --host 0.0.0.0 --port 8001
```

### Run Tests
```bash
pytest tests/
```

## Docker

### Build Image
```bash
docker build -t agent-orchestrator-service .
```

### Run Container
```bash
docker run -p 8001:8001 \
  -e OPENAI_API_KEY=sk-... \
  -e VALUATION_SERVICE_URL=http://valuation:8000 \
  agent-orchestrator-service
```

## API Endpoints

### Analyze Property
```bash
POST /agent/analyze
Content-Type: application/json

{
  "address": "Rothschild 45",
  "city": "Tel Aviv",
  "price_ils": 2500000,
  "size_sqm": 90,
  "rooms": 3,
  "floor": 4,
  "year_built": 2015
}
```

**Response:**
```json
{
  "decision": "Buy",
  "confidence": 0.85,
  "reasoning": "Strong fundamentals with metro construction...",
  "valuation_summary": {
    "current_value_ils": 2600000,
    "predicted_10y_value_ils": 3800000,
    ...
  },
  "local_context": [
    "Tel Aviv metro construction planned for 2025-2030",
    "Property tax (Arnona) averages 10000 ILS annually"
  ],
  "risks": ["High property tax", "Market volatility"],
  "opportunities": ["Metro proximity", "Growing tech hub"]
}
```

### Compare Cities
```bash
POST /agent/compare
Content-Type: application/json

{
  "cities": ["Tel Aviv", "Haifa", "Be'er Sheva"]
}
```

### Query RAG
```bash
POST /rag/query?query=development plans Tel Aviv
```

## Agent Workflow

```mermaid
graph TD
    A[User Request] --> B[Agent Orchestrator]
    B --> C[Call Valuation Service<br/>ML Predictions]
    B --> D[Query RAG<br/>Local Context]
    C --> E[LLM Synthesis]
    D --> E
    E --> F[Investment Decision<br/>+ Explanation]
```

### Step-by-Step
1. **User request** for property analysis
2. **Agent calls Valuation Service** (HTTP MCP tool) → Gets ML numbers
3. **Agent queries RAG** → Gets local context (tax, transport, schools)
4. **LLM synthesizes** decision based on facts
5. **Returns** decision + reasoning + risks + opportunities

## RAG Knowledge Base

### Sample Knowledge
- City development plans
- Property tax (Arnona) rates
- Public transport infrastructure
- School zones and education quality
- Neighborhood demographics
- Market trends

### Extensibility
```python
from rag.vector_store import RAGService

rag = RAGService()
rag.add_knowledge(
    content="New metro line in Haifa opening 2026",
    metadata={"city": "Haifa", "category": "infrastructure"}
)
```

## LLM Usage

**CRITICAL**: LLM does NOT make predictions. It only:
- Explains ML model outputs
- Synthesizes context from RAG
- Identifies risks and opportunities
- Provides investment reasoning

**Temperature**: 0.2 (low for factual analysis)

## Code Quality
- Type hints for all functions
- Async/await for I/O operations
- Comprehensive tests with mocks
- Pydantic validation

## Monitoring
- LLM token usage tracking
- RAG query performance
- Agent decision distribution
- MCP tool call success rates
