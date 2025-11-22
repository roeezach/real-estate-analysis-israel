# RealEstateIntel

RealEstateIntel is a microservices-based SaaS platform designed to identify high-potential real estate investments in Israel. It combines data scraping, classical ML valuation, and agentic AI workflows to provide comprehensive investment reports.

## Architecture Overview

The system is composed of the following microservices:

- **ingestion-scraper-service (Python)**: Scrapes Yad2, Madlan, and other sources using Playwright.
- **data-enrichment-service (Python)**: Normalizes data and adds geospatial context via Kafka consumer/producer.
- **valuation-service (Python)**: Deterministic ML models for property valuation (No LLM).
- **agent-orchestrator-service (Python)**: MCP + RAG for decision making and narrative generation using OpenAI GPT-4.
- **report-service (C#)**: Generates PDF/HTML investment reports.
- **frontend (React/TS)**: User dashboard built with Vite.

## Infrastructure

- **Cloud**: Azure (Container Apps, PostgreSQL, Redis, Event Hubs, Storage, Key Vault)
- **Messaging**: Azure Event Hubs (Kafka-compatible)
- **CI/CD**: GitHub Actions
- **IaC**: Azure Bicep templates

## Quick Start - Azure Deployment

Deploy the complete platform to Azure in under 30 minutes:

```powershell
# Prerequisites: Azure CLI, Docker, PowerShell 7+
# Clone repository
git clone https://github.com/yourusername/RealEstateIntel.git
cd RealEstateIntel

# Deploy to Azure (creates all infrastructure and services)
.\scripts\deploy-to-azure.ps1 `
    -Environment test `
    -OpenAiApiKey "sk-your-openai-key" `
    -PostgresAdminPassword "YourSecurePassword123!"
```

**See [Azure Quick Start Guide](docs/azure-quick-start.md) for detailed instructions.**

## Documentation

- **[Azure Deployment Guide](docs/azure-deployment.md)** - Complete deployment instructions, architecture, cost estimates
- **[Azure Quick Start](docs/azure-quick-start.md)** - Get running in 30 minutes
- **[Infrastructure Guide](infra/README.md)** - Bicep templates and IaC documentation
- **[System Design](docs/system_design.md)** - Architecture and design decisions
- **[Copilot Instructions](.github/copilot-instructions.md)** - AI agent guidance for developers

## Repository Structure

```
RealEstateIntel/
├── src/
│   ├── services/              # Microservices
│   │   ├── agent-orchestrator-service/  # RAG + LLM orchestration (FastAPI, port 8001)
│   │   ├── data-enrichment-service/     # Kafka consumer/producer
│   │   ├── ingestion-scraper-service/   # Playwright scrapers
│   │   ├── report-service/              # PDF generation (C#)
│   │   └── valuation-service/           # ML valuation API (FastAPI, port 8000)
│   ├── frontend/              # React + Vite SPA
│   └── shared/                # Shared utilities (Event Hubs helpers)
├── infra/                     # Azure Bicep IaC templates
│   ├── main.bicep             # Main orchestration
│   ├── modules/               # Reusable modules
│   └── parameters.*.json      # Environment parameters
├── scripts/                   # Deployment automation
│   ├── deploy-to-azure.ps1    # One-command deployment
│   └── setup-github-secrets.ps1  # CI/CD setup
├── docs/                      # Documentation
└── .github/
    └── workflows/             # GitHub Actions CI/CD
```

## Technology Stack

### Backend Services

- **Python 3.11+**: FastAPI, LangChain, Scikit-learn, Playwright
- **C# .NET 8**: ASP.NET Core, QuestPDF
- **Messaging**: Azure Event Hubs (Kafka)
- **Caching**: Azure Cache for Redis
- **Database**: Azure Database for PostgreSQL
- **Vector Store**: ChromaDB (Azure Blob Storage)

### Frontend

- **React 18**: UI framework
- **TypeScript**: Type safety
- **Vite**: Build tool
- **Nginx**: Static file server

### AI/ML

- **OpenAI GPT-4**: LLM for synthesis (agent-orchestrator only)
- **Scikit-learn**: ML models for valuation
- **ChromaDB**: Vector database for RAG
- **OpenAI Embeddings**: Text embeddings

### Infrastructure

- **Azure Container Apps**: Serverless containers
- **Azure Bicep**: Infrastructure as Code
- **GitHub Actions**: CI/CD pipelines
- **Application Insights**: Monitoring and telemetry

## Local Development

### Prerequisites

- Docker Desktop
- Python 3.11+
- Node.js 18+
- .NET 8 SDK (for report-service)

### Run Services Locally

Each service has its own README with detailed instructions. Quick start:

```powershell
# Valuation Service
cd src/services/valuation-service
pip install -r requirements.txt
uvicorn main:app --port 8000

# Agent Orchestrator Service
cd src/services/agent-orchestrator-service
pip install -r requirements.txt
# Set OPENAI_API_KEY environment variable
uvicorn main:app --port 8001

# Frontend
cd src/frontend
npm install
npm run dev
```

### Docker Compose (Local Testing)

```powershell
# Start infrastructure services (Kafka, Redis, PostgreSQL)
docker-compose -f docker-compose.test.yml up -d
```

## Cost Estimates

### Test Environment

- **Monthly**: ~$85-105 (Azure resources) + ~$10-50 (OpenAI API)
- **Daily**: ~$3-5
- **Hourly**: ~$0.12-0.20

### Production Environment

- **Monthly**: ~$525-675 (Azure resources) + ~$200-500 (OpenAI API)
- Scales automatically based on load

See [Azure Deployment Guide](docs/azure-deployment.md) for detailed cost breakdown.

## Deployment Options

### 1. Automated Deployment (Recommended)

Use the PowerShell deployment script for one-command setup:

```powershell
.\scripts\deploy-to-azure.ps1 -Environment test -OpenAiApiKey "..." -PostgresAdminPassword "..."
```

### 2. GitHub Actions CI/CD

Configure secrets and use workflows for automated builds and deployments.

### 3. Manual Bicep Deployment

Deploy infrastructure manually using Azure CLI and Bicep templates.

See [deployment documentation](docs/azure-deployment.md) for details.

## Monitoring

All services include:

- **Application Insights**: Distributed tracing, metrics, logs
- **Structured Logging**: JSON logs with correlation IDs
- **Health Checks**: `/health` and `/ready` endpoints
- **Custom Metrics**: LLM token usage, Kafka message processing

Access monitoring:

```powershell
# View Container App logs
az containerapp logs show --name ca-agent-orchestrator --resource-group rg-realestateintel-test --follow

# Open Application Insights in Azure Portal
az monitor app-insights component show --resource-group rg-realestateintel-test
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Follow existing code patterns (see `.github/copilot-instructions.md`)
4. Write tests for new functionality
5. Commit changes (`git commit -m 'Add amazing feature'`)
6. Push to branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## License

This project is proprietary software. All rights reserved.

## Support

- **Issues**: Open an issue in GitHub
- **Documentation**: See `docs/` directory
- **Architecture**: See `docs/system_design.md`
