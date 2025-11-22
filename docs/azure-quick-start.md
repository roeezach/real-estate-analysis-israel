# RealEstateIntel - Azure Deployment Quick Start

Get your RealEstateIntel platform running on Azure in under 30 minutes.

## Prerequisites Checklist

- [ ] Azure account with active subscription
- [ ] Azure CLI installed (`az --version`)
- [ ] Docker Desktop installed and running
- [ ] PowerShell 7+ installed
- [ ] OpenAI API key ready
- [ ] Git repository cloned locally

## Quick Deployment Steps

### 1. Prepare Your Environment (2 minutes)

```powershell
# Clone the repository
git clone https://github.com/yourusername/RealEstateIntel.git
cd RealEstateIntel

# Login to Azure
az login

# Verify subscription
az account show

# If you have multiple subscriptions, set the correct one:
az account set --subscription "Your Subscription Name"
```

### 2. Set Your Configuration (1 minute)

```powershell
# Set these variables
$ENVIRONMENT = "test"  # or "prod"
$OPENAI_API_KEY = "sk-your-openai-api-key-here"
$POSTGRES_PASSWORD = "YourSecurePass123!"  # Strong password
```

### 3. Run Deployment Script (20-25 minutes)

```powershell
.\scripts\deploy-to-azure.ps1 `
    -Environment $ENVIRONMENT `
    -Location eastus `
    -OpenAiApiKey $OPENAI_API_KEY `
    -PostgresAdminPassword $POSTGRES_PASSWORD
```

**This script will:**

1. ✅ Create Azure resource group
2. ✅ Deploy 12+ Azure resources (Container Apps, Event Hubs, Redis, PostgreSQL, Storage, Key Vault)
3. ✅ Build 6 Docker images
4. ✅ Push images to Azure Container Registry
5. ✅ Deploy all microservices
6. ✅ Output service URLs

### 4. Verify Deployment (2 minutes)

The script outputs URLs for your services. Open the frontend URL in your browser:

```powershell
# The script will output something like:
# Frontend URL: https://ca-frontend.nicegrass-12345678.eastus.azurecontainerapps.io
# Agent API: https://ca-agent-orchestrator.nicegrass-12345678.eastus.azurecontainerapps.io
```

Visit the frontend URL to test the application.

### 5. Check Service Health

```powershell
# List all deployed services
az containerapp list `
    --resource-group "rg-realestateintel-$ENVIRONMENT" `
    --query "[].{Name:name, URL:properties.configuration.ingress.fqdn, Status:properties.runningStatus}" `
    --output table
```

## What Was Created?

Your deployment created these Azure resources:

| Resource                 | Purpose                                                                 | Cost (test env)    |
| ------------------------ | ----------------------------------------------------------------------- | ------------------ |
| **6 Container Apps**     | Microservices (frontend, agent, valuation, enrichment, scraper, report) | ~$30-50/mo         |
| **Event Hubs**           | Message streaming (Kafka-compatible)                                    | ~$11/mo            |
| **Redis Cache**          | Deduplication & caching                                                 | ~$16/mo            |
| **PostgreSQL**           | Relational database                                                     | ~$25/mo            |
| **Storage Account**      | Blob storage for ChromaDB & models                                      | ~$2/mo             |
| **Key Vault**            | Secrets management                                                      | ~$1/mo             |
| **Application Insights** | Monitoring & logs                                                       | Free tier          |
| **Total**                |                                                                         | **~$85-105/month** |

_Plus OpenAI API usage (variable)_

## Next Steps

### Test the Application

1. **Search for properties** via the frontend
2. **Test the agent API** directly:

   ```powershell
   $agentUrl = "https://your-agent-url.azurecontainerapps.io"

   curl -X POST "$agentUrl/agent/analyze" `
       -H "Content-Type: application/json" `
       -d '{
         "address": "Rothschild 45",
         "city": "Tel Aviv",
         "price_ils": 2500000,
         "size_sqm": 90,
         "rooms": 3,
         "floor": 4,
         "year_built": 2015
       }'
   ```

### Monitor Your Services

```powershell
# View logs for agent service
az containerapp logs show `
    --name "ca-agent-orchestrator" `
    --resource-group "rg-realestateintel-$ENVIRONMENT" `
    --follow
```

### Set Up CI/CD (Optional)

```powershell
# Configure GitHub Actions
.\scripts\setup-github-secrets.ps1 `
    -GitHubRepo "yourusername/RealEstateIntel" `
    -SubscriptionId "your-subscription-id" `
    -OpenAiApiKey $OPENAI_API_KEY `
    -PostgresAdminPassword $POSTGRES_PASSWORD
```

## Common Issues & Solutions

### Issue: Deployment fails with "Resource quota exceeded"

**Solution**: Request quota increase in Azure Portal → Subscriptions → Usage + quotas

### Issue: Docker build fails

**Solution**:

```powershell
# Ensure Docker Desktop is running
docker ps

# If not running, start Docker Desktop and try again
```

### Issue: Services show "Unhealthy" status

**Solution**:

```powershell
# Check logs
az containerapp logs show `
    --name "ca-agent-orchestrator" `
    --resource-group "rg-realestateintel-test" `
    --tail 50

# Common fixes:
# 1. Verify OpenAI API key is valid
# 2. Check all environment variables are set
# 3. Ensure services can communicate (same Container Apps Environment)
```

### Issue: High OpenAI costs

**Solution**:

- Monitor usage in OpenAI dashboard
- Implement response caching in the agent service
- Set usage limits in OpenAI account settings

## Clean Up (When Done Testing)

To delete all resources and stop incurring costs:

```powershell
# WARNING: This deletes EVERYTHING
az group delete `
    --name "rg-realestateintel-$ENVIRONMENT" `
    --yes `
    --no-wait
```

## Cost Management

### Daily Monitoring

```powershell
# Check current month costs
az consumption usage list `
    --start-date (Get-Date).AddDays(-30).ToString("yyyy-MM-dd") `
    --end-date (Get-Date).ToString("yyyy-MM-dd") `
    | ConvertFrom-Json `
    | Select-Object -First 10
```

### Set Budget Alert

1. Go to Azure Portal → Cost Management + Billing
2. Create budget: $150/month for test environment
3. Set alert at 80% ($120)
4. Add your email for notifications

## Getting Help

- **Azure Documentation**: [https://docs.microsoft.com/azure/container-apps](https://docs.microsoft.com/azure/container-apps)
- **Deployment Guide**: See `docs/azure-deployment.md` for detailed instructions
- **Architecture**: See `docs/system_design.md` for system architecture
- **Issues**: Open issue on GitHub repository

## Success Checklist

- [ ] All 6 Container Apps show "Running" status
- [ ] Frontend URL loads successfully in browser
- [ ] Agent API responds to test requests
- [ ] Application Insights shows telemetry data
- [ ] No errors in Container App logs
- [ ] Costs are within expected range ($3-5/day for test)

**Congratulations! Your RealEstateIntel platform is now running on Azure! 🎉**
