# Azure Student Deployment Guide
## Ultra-Low-Cost Configuration for $100 Student Credit

> **⚠️ IMPORTANT**: This deployment is optimized for **DEVELOPMENT/TESTING ONLY**. It is **NOT suitable for production** due to architectural trade-offs made for cost reduction.

---

## 📊 Cost Breakdown

### Monthly Cost Estimate

| Resource | Standard Cost | Student Cost | Savings |
|----------|--------------|--------------|---------|
| Event Hubs | $11/month | **$0** (Storage Queues) | $11 |
| Redis Cache | $16/month | **$0** (In-Memory) | $16 |
| PostgreSQL | $25/month | **$0** (SQLite) | $25 |
| Container Apps | $15-30/month | $7-13/month (scale-to-zero) | $8-17 |
| Storage Account | $5/month | **FREE** (first 5GB) | $5 |
| Container Registry | $5/month | $5/month (Basic SKU) | $0 |
| Key Vault | **FREE** | **FREE** (first 10k ops) | $0 |
| App Insights | **FREE** | **FREE** (first 5GB) | $0 |
| **TOTAL** | **$77-92/month** | **$12-18/month** | **~$65-75** |

### Credit Duration
With $100 Azure student credit:
- **Idle state** (~$7-10/month): **10-14 months**
- **Moderate usage** (~$12-18/month): **5-8 months**
- **Heavy usage** (~$20-30/month): **3-5 months**

---

## 🔄 Architecture Changes

### Messaging: Storage Queues vs Event Hubs

**Standard Deployment:**
- Uses Azure Event Hubs (Kafka-compatible)
- Cost: $11/month minimum
- High throughput, parallel processing

**Student Deployment:**
- Uses Azure Storage Queues
- Cost: FREE (included in storage account)
- Lower throughput, simple queue semantics

**Impact:**
- ✅ Message delivery still guaranteed
- ⚠️ No Kafka compatibility
- ⚠️ Lower maximum throughput (2000 msg/sec vs unlimited)
- ⚠️ No consumer groups (single consumer pattern)

### Database: SQLite vs PostgreSQL

**Standard Deployment:**
- Azure Database for PostgreSQL
- Cost: $25/month minimum
- Fully managed, high availability

**Student Deployment:**
- SQLite on Azure File Share
- Cost: FREE (storage included)
- Single-file database

**Impact:**
- ✅ Full SQL support
- ✅ No connection limits for read operations
- ⚠️ **NO concurrent writes** (single writer only)
- ⚠️ Data persists on File Share (must be careful with deletions)
- ⚠️ No automatic backups
- ⚠️ Performance depends on File Share I/O

### Caching: In-Memory vs Redis

**Standard Deployment:**
- Azure Cache for Redis
- Cost: $16/month minimum
- Distributed cache, high performance

**Student Deployment:**
- In-memory caching (`functools.lru_cache`)
- Cost: FREE
- Local to each container instance

**Impact:**
- ✅ Fast (in-process)
- ⚠️ Cache lost on service restart
- ⚠️ No shared cache between instances
- ⚠️ Deduplication may re-scrape after restart

### Scaling: Aggressive Scale-to-Zero

**Configuration:**
- `minReplicas: 0` on all Container Apps
- `cpu: 0.25` (minimum)
- `memory: 0.5Gi` (minimum)

**Impact:**
- ✅ **Massive cost savings** when idle
- ⚠️ Cold start latency: **10-30 seconds**
- ⚠️ First request after idle triggers warm-up
- ⚠️ OOM risk with minimal memory

---

## 🚀 Deployment Steps

### Prerequisites

1. **Azure Student Account**
   - Sign up at: https://azure.microsoft.com/en-us/free/students/
   - Verify you have $100 credit

2. **Install Required Tools**
   ```powershell
   # Azure CLI
   winget install Microsoft.AzureCLI
   
   # Docker Desktop
   winget install Docker.DockerDesktop
   
   # .NET SDK 8
   winget install Microsoft.DotNet.SDK.8
   
   # Node.js 18+
   winget install OpenJS.NodeJS
   
   # Python 3.11+
   winget install Python.Python.3.11
   ```

3. **Get OpenAI API Key**
   - Sign up at: https://platform.openai.com/
   - Create API key for GPT-4 access

### Step 1: Clone and Setup

```powershell
# Clone repository
git clone <your-repo-url>
cd conversations

# Create .env file
copy .env.example .env

# Edit .env and add your OpenAI API key
notepad .env
```

### Step 2: Local Testing (Optional but Recommended)

```powershell
# Run setup script
.\scripts\setup-local-env.ps1

# Start Docker services
docker-compose -f docker-compose.test.yml up -d

# Run unit tests
pytest tests/ -m unit

# Run integration tests
pytest tests/integration/ -m integration
```

### Step 3: Deploy to Azure

```powershell
# Login to Azure
az login

# Set your subscription (if you have multiple)
az account set --subscription "Azure for Students"

# Deploy using student script
.\scripts\deploy-to-azure-student.ps1 `
    -OpenAiApiKey "sk-your-key-here" `
    -Location "eastus"
```

**Deployment will take 10-15 minutes.**

### Step 4: Verify Deployment

After deployment completes, you'll see:
```
Frontend URL: https://ca-frontend-xyz.eastus.azurecontainerapps.io
Agent API: https://ca-agent-orchestrator-xyz.eastus.azurecontainerapps.io
Valuation API: https://ca-valuation-xyz.eastus.azurecontainerapps.io
```

**Test the services:**
```powershell
# Health check
curl https://ca-valuation-xyz.eastus.azurecontainerapps.io/health

# Test valuation API
curl -X POST https://ca-valuation-xyz.eastus.azurecontainerapps.io/valuation/predict `
  -H "Content-Type: application/json" `
  -d '{
    "price_ils": 2500000,
    "city": "Tel Aviv",
    "address": "Rothschild 45",
    "size_sqm": 90,
    "rooms": 3
  }'
```

---

## 💰 Cost Monitoring

### Set Up Budget Alert

```powershell
# Create budget (alerts at 80% of $20/month)
az consumption budget create `
  --budget-name "student-monthly-budget" `
  --amount 20 `
  --time-grain Monthly `
  --start-date $(Get-Date -Format "yyyy-MM-01") `
  --end-date "2025-12-31"
```

### Daily Cost Tracking

```powershell
# Check current month costs
az consumption usage list `
  --start-date $(Get-Date -Format "yyyy-MM-01") `
  --end-date $(Get-Date -Format "yyyy-MM-dd") `
  --query "[].{Service:instanceName, Cost:pretaxCost}" `
  --output table
```

### View in Azure Portal

1. Go to: https://portal.azure.com/#blade/Microsoft_Azure_CostManagement/Menu/overview
2. Select "Cost analysis"
3. Filter by resource group: `rg-realestateintel-student`
4. View daily/monthly breakdown

---

## 🛑 Cost Optimization Tips

### 1. Stop Services When Not Using

Services auto-scale to zero after 30 minutes of inactivity, but you can force it:

```powershell
# Stop all services
az containerapp update --name ca-valuation --resource-group rg-realestateintel-student --min-replicas 0
az containerapp update --name ca-agent-orchestrator --resource-group rg-realestateintel-student --min-replicas 0
az containerapp update --name ca-frontend --resource-group rg-realestateintel-student --min-replicas 0
```

### 2. Delete When Not Needed

```powershell
# Delete entire resource group
az group delete --name rg-realestateintel-student --yes
```

**Cost after deletion: $0/month**

### 3. Monitor Storage Usage

Storage Queues and Blobs can accumulate. Clean up monthly:

```powershell
# List storage accounts
az storage account list --resource-group rg-realestateintel-student

# Delete old queues/blobs via Portal
```

---

## 🔧 Troubleshooting

### Cold Start Too Slow

**Problem:** 30+ second cold starts  
**Solution:** Increase `minReplicas` to 1 for critical services
```powershell
az containerapp update --name ca-valuation --min-replicas 1
```
**Cost Impact:** +$3-5/month per service

### Out of Memory Errors

**Problem:** Services crashing with OOM  
**Solution:** Increase memory allocation
```powershell
az containerapp update --name ca-valuation --memory "1.0Gi"
```
**Cost Impact:** +$2-4/month per service

### SQLite Database Locked

**Problem:** "database is locked" errors  
**Solution:** 
- Ensure only ONE instance of valuation service
- Check `maxReplicas` is set to 1 for write-heavy services

### Storage Queue Messages Stuck

**Problem:** Messages not being processed  
**Solution:**
- Check service logs in Application Insights
- Verify `AZURE_STORAGE_CONNECTION_STRING` is set
- Restart consumer services

---

## 📈 Upgrade Path to Production

When ready to scale to production:

### 1. Update Parameters

Edit `infra/parameters.prod.json`:
```json
{
  "enableEventHubs": true,
  "enableRedis": true,
  "enablePostgres": true,
  "containerAppsMinReplicas": 1,
  "containerAppsCpu": "1.0",
  "containerAppsMemory": "2.0Gi"
}
```

### 2. Migrate Data

```powershell
# Export SQLite data
sqlite3 realestate.db .dump > backup.sql

# Import to PostgreSQL
psql $POSTGRES_CONNECTION_STRING < backup.sql
```

### 3. Re-deploy

```powershell
.\scripts\deploy-to-azure.ps1 -Environment prod
```

**Expected Production Cost:** $85-105/month

---

## 📚 Additional Resources

- [Azure Container Apps Pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/)
- [Azure Storage Pricing](https://azure.microsoft.com/en-us/pricing/details/storage/)
- [Azure for Students FAQ](https://azure.microsoft.com/en-us/free/students/)

---

## ✅ Quick Reference

### Useful Commands

```powershell
# Check deployment status
az group deployment list --resource-group rg-realestateintel-student

# View Container App logs
az containerapp logs show --name ca-valuation --resource-group rg-realestateintel-student

# Scale up a service
az containerapp update --name ca-valuation --min-replicas 1 --max-replicas 3

# Get service URLs
az containerapp show --name ca-frontend --resource-group rg-realestateintel-student --query properties.configuration.ingress.fqdn
```

### Environment Variable Reference

| Variable | Student Value | Production Value |
|----------|---------------|------------------|
| `enableEventHubs` | `false` | `true` |
| `enableRedis` | `false` | `true` |
| `enablePostgres` | `false` | `true` |
| `AZURE_STORAGE_CONNECTION_STRING` | ✅ Required | ✅ Required |
| `SQLITE_DB_PATH` | `/mnt/data/realestate.db` | N/A |
| `REDIS_CONNECTION_STRING` | N/A | ✅ Required |
| `POSTGRES_CONNECTION_STRING` | N/A | ✅ Required |

---

**Questions or Issues?** Check Application Insights logs or contact support.

**Remember:** This is a learning/development deployment. Always monitor costs and stop services when not in use! 🎓💰
