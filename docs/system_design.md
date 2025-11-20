# RealEstateIntel - System Design

## 1. Executive Summary
RealEstateIntel is a SaaS platform for identifying high-potential real estate investments in Israel. It leverages a microservices architecture to scrape data, apply deterministic ML for valuation, and use Agentic AI (RAG + MCP) to generate explained investment reports.

## 2. Services

### Ingestion Scraper Service
*   **Tech**: Python
*   **Responsibility**: Scrape Yad2, Madlan, Gov.il.
*   **Output**: `listings.raw` (Kafka)

### Data Enrichment Service
*   **Tech**: Python
*   **Responsibility**: Clean data, normalize addresses, fetch municipal data (Arnona).
*   **Input**: `listings.raw`
*   **Output**: `listings.normalized` (Kafka)

### Valuation Service
*   **Tech**: Python (Scikit-Learn, Statsmodels)
*   **Responsibility**: Predict 10y value, yield, fair rent using Classical ML. **No LLM**.
*   **Input**: `listings.normalized` or `valuation.requested`
*   **Output**: `valuation.completed`

### Agent Orchestrator Service
*   **Tech**: Python (LangChain/LangGraph)
*   **Responsibility**: Coordinate data fetching, RAG queries, and decision synthesis.
*   **Workflow**:
    1.  Receive user request.
    2.  Call Valuation Service (Tool).
    3.  Query RAG (Local context).
    4.  Synthesize decision (Buy/Pass) + Explanation.

### Report Service
*   **Tech**: C# (.NET 8)
*   **Responsibility**: Generate PDF/HTML reports.
*   **Input**: `report.generated`

### API Gateway
*   **Tech**: C# (YARP) or Python
*   **Responsibility**: Auth, Routing, Rate Limiting.

## 3. Data & Messaging
*   **Kafka Topics**: `listings.raw`, `listings.normalized`, `valuation.requested`, `valuation.completed`, `report.generated`
*   **Database**: Azure Postgres (Relational Data), Azure Blob (Raw Content).
*   **Cache**: Azure Redis.

## 4. Infrastructure
*   **Platform**: Azure Container Apps.
*   **Registry**: Azure Container Registry (ACR).
*   **Secrets**: Azure Key Vault.
