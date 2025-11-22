# Local Development Guide

This guide helps you set up your local development environment for the RealEstateIntel platform.

---

## 📋 Prerequisites

### Required Software

1. **Docker Desktop** (for local infrastructure)
   - Windows: https://www.docker.com/products/docker-desktop/
   - Ensure WSL 2 backend is enabled

2. **Python 3.11+**
   - Download: https://www.python.org/downloads/
   - Verify: `python --version`

3. **.NET SDK 8**
   - Download: https://dotnet.microsoft.com/download
   - Verify: `dotnet --version`

4. **Node.js 18+**
   - Download: https://nodejs.org/
   - Verify: `node --version`

5. **Git**
   - Download: https://git-scm.com/
   - Verify: `git --version`

---

## 🚀 Quick Start

### Automated Setup

Run the automated setup script:

```powershell
.\scripts\setup-local-env.ps1
```

This will:
- ✅ Check all prerequisites
- ✅ Create `.env` file from template
- ✅ Install Python dependencies
- ✅ Install Playwright browsers
- ✅ Start Docker Compose services
- ✅ Run initial tests

### Manual Setup

If you prefer manual setup:

#### 1. Clone Repository

```powershell
git clone <your-repo-url>
cd conversations
```

#### 2. Create Environment File

```powershell
copy .env.example .env
```

Edit `.env` and configure:

```ini
# For local development with low-cost mode
AZURE_STORAGE_CONNECTION_STRING=UseDevelopmentStorage=true
SQLITE_DB_PATH=./data/realestate.db
OPENAI_API_KEY=sk-your-key-here

# Optional: Use local services instead
# REDIS_CONNECTION_STRING=redis://localhost:6379
# POSTGRES_CONNECTION_STRING=postgresql://test_user:test_password@localhost:5432/realestate_test
```

#### 3. Install Dependencies

**Python:**
```powershell
pip install -r requirements-test.txt
```

**Playwright:**
```powershell
playwright install chromium
```

**Frontend:**
```powershell
cd src/frontend
npm install
cd ../..
```

#### 4. Start Infrastructure

```powershell
docker-compose -f docker-compose.test.yml up -d
```

Wait for services to be healthy (~30 seconds).

---

## 🧪 Running Tests

### Unit Tests (Fast, No Dependencies)

```powershell
pytest tests/ -m unit -v
```

### Integration Tests (Requires Docker Services)

```powershell
# Ensure Docker services are running
docker-compose -f docker-compose.test.yml up -d

# Run integration tests
pytest tests/integration/ -m integration -v
```

### Browser Tests (Requires Playwright)

```powershell
# Run headless
pytest tests/browser/ -m browser -v

# Run with visible browser (for debugging)
pytest tests/browser/ -m browser -v --headed
```

### End-to-End Tests

```powershell
pytest tests/integration/test_e2e_flow.py -m e2e -v
```

### Test Coverage

```powershell
pytest --cov=src --cov-report=html
# View report: htmlcov/index.html
```

---

## 🏃Running Services Locally

### Python Services

**Valuation Service:**
```powershell
cd src/services/valuation-service
$env:SQLITE_DB_PATH="../../data/realestate.db"
uvicorn main:app --reload --port 8000
```

**Agent Orchestrator:**
```powershell
cd src/services/agent-orchestrator-service
$env:OPENAI_API_KEY="sk-your-key"
$env:CHROMA_PERSIST_DIR="../../data/chromadb"
uvicorn main:app --reload --port 8001
```

**Data Enrichment Service:**
```powershell
cd src/services/data-enrichment-service
$env:AZURE_STORAGE_CONNECTION_STRING="UseDevelopmentStorage=true"
python main.py
```

**Ingestion Scraper:**
```powershell
cd src/services/ingestion-scraper-service
$env:AZURE_STORAGE_CONNECTION_STRING="UseDevelopmentStorage=true"
python main.py
```

### C# Report Service

```powershell
cd src/services/report-service
dotnet run
```

### Frontend

```powershell
cd src/frontend
npm run dev
# Access at: http://localhost:5173
```

---

## 🗄️ Database Management

### SQLite (Default for Local)

**View database:**
```powershell
# Install SQLite browser
winget install DB.Browser.for.SQLite

# Open database
sqlite3 data/realestate.db
```

**Common queries:**
```sql
-- View all properties
SELECT * FROM properties LIMIT 10;

-- View valuations
SELECT * FROM valuations;

-- Count records
SELECT COUNT(*) FROM properties;
```

**Reset database:**
```powershell
Remove-Item data/realestate.db
# Will be recreated on next service start
```

### PostgreSQL (Optional for Local)

If using PostgreSQL locally:

```powershell
# Connect to local PostgreSQL
docker exec -it conversations-postgres-1 psql -U test_user -d realestate_test

# View tables
\dt

# Query data
SELECT * FROM properties;
```

---

## 📨 Messaging (Storage Queues / Kafka)

### Azure Storage Queues (Local Emulator)

**Install Azurite:**
```powershell
npm install -g azurite
```

**Start Azurite:**
```powershell
azurite --silent --location ./data/azurite --debug ./data/azurite/debug.log
```

**View queues:**
```powershell
# Install Azure Storage Explorer
winget install Microsoft.AzureStorageExplorer
```

### Kafka (Docker Compose)

**Check Kafka status:**
```powershell
docker logs conversations-kafka-1
```

**Send test message:**
```powershell
docker exec -it conversations-kafka-1 kafka-console-producer --bootstrap-server localhost:9092 --topic listings-raw
```

**Consume messages:**
```powershell
docker exec -it conversations-kafka-1 kafka-console-consumer --bootstrap-server localhost:9092 --topic listings-normalized --from-beginning
```

---

## 🔍 Debugging

### View Service Logs

**Docker services:**
```powershell
docker-compose -f docker-compose.test.yml logs -f kafka
docker-compose -f docker-compose.test.yml logs -f postgres
docker-compose -f docker-compose.test.yml logs -f redis
```

**Python services:**
- Logs print to console in JSON format
- Check for errors, warnings, and correlation IDs

### Health Checks

**Valuation Service:**
```powershell
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

**Agent Orchestrator:**
```powershell
curl http://localhost:8001/health
curl http://localhost:8001/ready
```

### Common Issues

**Port already in use:**
```powershell
# Find process using port
netstat -ano | findstr :8000

# Kill process
taskkill /PID <process_id> /F
```

**Docker services won't start:**
```powershell
# Stop all
docker-compose -f docker-compose.test.yml down

# Remove volumes
docker-compose -f docker-compose.test.yml down -v

# Restart
docker-compose -f docker-compose.test.yml up -d
```

**Import errors in tests:**
```powershell
# Set PYTHONPATH
$env:PYTHONPATH="."

# Run tests
pytest tests/
```

---

## 🛠️ Development Workflow

### 1. Create Feature Branch

```powershell
git checkout -b feature/my-new-feature
```

### 2. Make Changes

Edit code in your preferred IDE (VS Code recommended).

### 3. Run Tests

```powershell
# Unit tests
pytest tests/ -m unit

# Integration tests
pytest tests/integration/ -m integration
```

### 4. Format Code

**Python:**
```powershell
black src/
isort src/
```

**C#:**
```powershell
dotnet format
```

### 5. Commit and Push

```powershell
git add .
git commit -m "feat: add new feature"
git push origin feature/my-new-feature
```

### 6. Create Pull Request

GitHub Actions will automatically:
- ✅ Run linting
- ✅ Run tests
- ✅ Build Docker images

---

## 📁 Project Structure

```
conversations/
├── src/
│   ├── services/
│   │   ├── valuation-service/       # ML-based valuations
│   │   ├── agent-orchestrator-service/  # RAG + MCP
│   │   ├── data-enrichment-service/ # Normalization
│   │   ├── ingestion-scraper-service/  # Web scraping
│   │   ├── report-service/          # PDF generation (C#)
│   │   └── shared/                  # Abstraction layers
│   └── frontend/                    # React app
├── tests/
│   ├── integration/                 # Integration tests
│   └── browser/                     # E2E browser tests
├── infra/                           # Bicep IaC
├── scripts/                         # Deployment scripts
├── .env.example                     # Environment template
├── docker-compose.test.yml          # Local infrastructure
└── pytest.ini                       # Test configuration
```

---

## 🔐 Security Notes

- **Never commit `.env` file** (already in `.gitignore`)
- **Never commit API keys** to version control
- **Use Azure Key Vault** for production secrets
- **Rotate keys regularly**

---

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Docker Compose](https://docs.docker.com/compose/)
- [Playwright](https://playwright.dev/python/)

---

## ✅ Checklist

Before creating a PR, ensure:

- [ ] All tests pass locally
- [ ] Code is formatted (black, isort)
- [ ] No linting errors
- [ ] `.env` is not committed
- [ ] New features have tests
- [ ] Documentation updated

---

**Happy Coding! 🚀**
