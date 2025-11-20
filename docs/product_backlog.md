# Product Backlog

## Epic 1: Ingestion Engine
*   [ ] **Story**: Implement Yad2 Scraper (Python/Playwright) to fetch listings.
*   [ ] **Story**: Implement Madlan Scraper.
*   [ ] **Story**: Redis Deduplication logic to avoid processing same listing twice.
*   [ ] **Story**: Kafka Producer setup for `listings.raw`.

## Epic 2: Valuation Brain (ML)
*   [ ] **Story**: Data cleaning pipeline (Pandas) to normalize raw JSON.
*   [ ] **Story**: Train Linear Regression baseline model on historical data.
*   [ ] **Story**: Implement Time Series forecasting (Prophet) for neighborhood trends.
*   [ ] **Story**: Create gRPC/Kafka interface for `valuation-service`.

## Epic 3: Agentic Insights
*   [ ] **Story**: Setup RAG pipeline (Vector DB) with municipal data.
*   [ ] **Story**: Define MCP Tools for accessing Valuation Service.
*   [ ] **Story**: Implement Agent control flow (LangGraph) for "Analyze Property".
*   [ ] **Story**: Prompt Engineering for "Investment Analyst" persona.

## Epic 4: Reports & UI
*   [ ] **Story**: Create React Dashboard skeleton.
*   [ ] **Story**: Implement Property Search UI.
*   [ ] **Story**: C# Report Service for PDF generation.
*   [ ] **Story**: API Gateway setup with Auth.

## Epic 5: Ops & Cost
*   [ ] **Story**: Terraform/Bicep scripts for Azure Container Apps.
*   [ ] **Story**: GitHub Actions CI pipelines for all services.
*   [ ] **Story**: GitHub Actions CD pipeline for auto-deploy.
