# Azure Deployment Guide for RealEstateIntel

Complete guide for deploying RealEstateIntel microservices platform to Azure Container Apps with all required infrastructure.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Manual Deployment](#manual-deployment)
- [CI/CD with GitHub Actions](#cicd-with-github-actions)
- [Architecture Overview](#architecture-overview)
- [Cost Estimation](#cost-estimation)
- [Monitoring & Troubleshooting](#monitoring--troubleshooting)

## Prerequisites

### Required Tools

- **Azure CLI** (v2.50+): [Install](https://docs.microsoft.com/en-us/cli/azure/install-azure-cli)
- **Docker Desktop**: [Install](https://www.docker.com/products/docker-desktop)
- **PowerShell** 7+ (for deployment scripts)
- **Git**: [Install](https://git-scm.com/downloads)
- **GitHub CLI** (optional, for GitHub Actions setup): [Install](https://cli.github.com/)

### Azure Account Requirements

- Active Azure subscription
- Contributor or Owner role on subscription
- Sufficient quota for:
  - Container Apps: 10+ vCPUs
  - Event Hubs: Standard tier namespace
  - Redis Cache: Basic tier
  - PostgreSQL: Basic or Standard tier

### API Keys & Secrets

- **OpenAI API Key**: Get from [OpenAI Platform](https://platform.openai.com/api-keys)
- **PostgreSQL Admin Password**: Create a strong password (min 8 chars, uppercase, lowercase, numbers, symbols)

## Quick Start

### Option 1: One-Command Deployment (PowerShell)

```powershell
# Clone repository
git clone https://github.com/yourusername/RealEstateIntel.git
cd RealEstateIntel

# Run deployment script
.\scripts\deploy-to-azure.ps1 `
    -Environment test `
    -Location eastus `
    -OpenAiApiKey "sk-your-openai-key" `
    -PostgresAdminPassword "YourSecurePassword123!"
```

**What this does:**

1. Creates Azure resource group
2. Deploys all infrastructure (Container Apps, Event Hubs, Redis, PostgreSQL, Storage, Key Vault)
3. Builds and pushes Docker images to Azure Container Registry
4. Deploys all 6 microservices
5. Outputs service URLs

**Estimated time:** 20-25 minutes

### Option 2: GitHub Actions CI/CD

See [CI/CD with GitHub Actions](#cicd-with-github-actions) section below.

## Manual Deployment

### Step 1: Azure Login

```powershell
# Login to Azure
az login

# Set subscription (if you have multiple)
az account set --subscription "Your Subscription Name"

# Verify current subscription
az account show
```

### Step 2: Create Resource Group

```powershell
$environment = "test"  # or "prod"
$location = "eastus"
$resourceGroup = "rg-realestateintel-$environment"

az group create `
    --name $resourceGroup `
    --location $location `
    --tags "environment=$environment" "project=RealEstateIntel"
```

### Step 3: Deploy Infrastructure with Bicep

```powershell
# Store secrets in temporary Key Vault for deployment
$tempKvName = "kv-deploy-temp$(Get-Random -Maximum 9999)"

az keyvault create `
    --name $tempKvName `
    --resource-group $resourceGroup `
    --location $location `
    --enabled-for-template-deployment true

# Set Key Vault access policy for current user
$currentUser = (az account show | ConvertFrom-Json).user.name
az keyvault set-policy `
    --name $tempKvName `
    --upn $currentUser `
    --secret-permissions get list set delete

# Store secrets
az keyvault secret set `
    --vault-name $tempKvName `
    --name "openai-api-key" `
    --value "sk-your-openai-key"

az keyvault secret set `
    --vault-name $tempKvName `
    --name "postgres-admin-password" `
    --value "YourSecurePassword123!"

# Get Key Vault ID for parameter file
$kvId = az keyvault show --name $tempKvName --query id -o tsv

# Create parameter file with Key Vault references
@{
    '$schema' = 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#'
    'contentVersion' = '1.0.0.0'
    'parameters' = @{
        'environment' = @{ 'value' = $environment }
        'location' = @{ 'value' = $location }
        'openAiApiKey' = @{
            'reference' = @{
                'keyVault' = @{ 'id' = $kvId }
                'secretName' = 'openai-api-key'
            }
        }
        'postgresAdminPassword' = @{
            'reference' = @{
                'keyVault' = @{ 'id' = $kvId }
                'secretName' = 'postgres-admin-password'
            }
        }
    }
} | ConvertTo-Json -Depth 10 | Out-File -FilePath "infra/parameters.temp.json"

# Deploy infrastructure
az deployment group create `
    --resource-group $resourceGroup `
    --template-file "infra/main.bicep" `
    --parameters "infra/parameters.temp.json" `
    --name "main-deployment-$(Get-Date -Format 'yyyyMMdd-HHmmss')"

# Get outputs
$outputs = az deployment group show `
    --resource-group $resourceGroup `
    --name "main-deployment-*" `
    --query "properties.outputs" | ConvertFrom-Json

Write-Host "ACR Login Server: $($outputs.containerRegistryLoginServer.value)"
Write-Host "Frontend URL: $($outputs.frontendUrl.value)"
Write-Host "Agent Service URL: $($outputs.agentServiceUrl.value)"
```

### Step 4: Build and Push Docker Images

```powershell
# Get ACR credentials
$acrName = ($outputs.containerRegistryLoginServer.value -split '\.')[0]
az acr login --name $acrName

# Build and push each service
$services = @(
    "valuation-service",
    "agent-orchestrator-service",
    "data-enrichment-service",
    "ingestion-scraper-service",
    "report-service",
    "frontend"
)

foreach ($service in $services) {
    $imageName = "$($outputs.containerRegistryLoginServer.value)/${service}:latest"

    docker build -t $imageName "src/services/$service"
    docker push $imageName
}
```

### Step 5: Verify Deployment

```powershell
# List all Container Apps
az containerapp list `
    --resource-group $resourceGroup `
    --query "[].{Name:name, URL:properties.configuration.ingress.fqdn, Status:properties.runningStatus}" `
    --output table

# Check logs for a specific service
az containerapp logs show `
    --name "ca-agent-orchestrator" `
    --resource-group $resourceGroup `
    --follow
```

## CI/CD with GitHub Actions

### Setup

1. **Configure GitHub Secrets**

Run the setup script:

```powershell
.\scripts\setup-github-secrets.ps1 `
    -GitHubRepo "yourusername/RealEstateIntel" `
    -SubscriptionId "your-azure-subscription-id" `
    -OpenAiApiKey "sk-your-openai-key" `
    -PostgresAdminPassword "YourSecurePassword123!"
```

Or manually add secrets in GitHub:

- Go to repository → Settings → Secrets and variables → Actions
- Add the following secrets:
  - `AZURE_CLIENT_ID`
  - `AZURE_CLIENT_SECRET`
  - `AZURE_TENANT_ID`
  - `AZURE_SUBSCRIPTION_ID`
  - `ACR_LOGIN_SERVER`
  - `ACR_USERNAME`
  - `ACR_PASSWORD`
  - `OPENAI_API_KEY`
  - `POSTGRES_ADMIN_PASSWORD`

2. **Workflows Available**

- **build-and-push.yml**: Builds Docker images on every push to `main` or `develop`
- **deploy-infrastructure.yml**: Deploys/updates Azure infrastructure (manual trigger)
- **deploy-services.yml**: Updates Container Apps with new images (manual trigger)

3. **Deploy Infrastructure**

- Go to Actions tab → "Deploy Azure Infrastructure"
- Click "Run workflow"
- Select environment (test/prod)
- Click "Run workflow"

4. **Deploy Services**

- Go to Actions tab → "Deploy Container Apps"
- Click "Run workflow"
- Select environment and service
- Click "Run workflow"

## Architecture Overview

### Azure Resources Created

| Resource                   | Name Pattern                      | Purpose                             |
| -------------------------- | --------------------------------- | ----------------------------------- |
| Resource Group             | `rg-realestateintel-{env}`        | Container for all resources         |
| Container Registry         | `acrrealestateintel{hash}`        | Docker image repository             |
| Container Apps Environment | `cae-realestateintel-{env}`       | Shared environment for containers   |
| Container App - Valuation  | `ca-valuation`                    | ML valuation API (port 8000)        |
| Container App - Agent      | `ca-agent-orchestrator`           | RAG + LLM orchestration (port 8001) |
| Container App - Enrichment | `ca-data-enrichment`              | Kafka consumer/producer             |
| Container App - Scraper    | `ca-ingestion-scraper`            | Playwright scrapers                 |
| Container App - Report     | `ca-report-service`               | PDF generation (port 8080)          |
| Container App - Frontend   | `ca-frontend`                     | React SPA (port 80)                 |
| Event Hubs Namespace       | `ehns-realestateintel-{env}`      | Kafka-compatible messaging          |
| Event Hub                  | `listings-raw`                    | Raw scraped data                    |
| Event Hub                  | `listings-normalized`             | Enriched data                       |
| Event Hub                  | `listings-dlq`                    | Dead letter queue                   |
| Redis Cache                | `redis-realestateintel-{env}`     | Deduplication cache                 |
| PostgreSQL Server          | `psql-realestateintel-{env}`      | Relational database                 |
| Storage Account            | `strealestateintel{hash}`         | Blob storage                        |
| - Blob Container           | `chromadb`                        | Vector store persistence            |
| - Blob Container           | `models`                          | ML model artifacts                  |
| - Blob Container           | `reports`                         | Generated PDFs                      |
| Key Vault                  | `kv-realestateintel-{env}`        | Secrets management                  |
| Application Insights       | `appi-realestateintel-{env}`      | Monitoring & telemetry              |
| Log Analytics Workspace    | `appi-realestateintel-{env}-logs` | Centralized logging                 |

### Service Communication Flow

```
┌─────────────┐
│   Frontend  │ (React SPA)
└──────┬──────┘
       │ HTTPS
       ▼
┌──────────────────────┐
│ Agent Orchestrator   │ (FastAPI, port 8001)
│ - RAG (ChromaDB)     │
│ - LLM (OpenAI GPT-4) │
└──────┬───────────────┘
       │ HTTP
       ▼
┌──────────────────┐
│ Valuation Service│ (FastAPI, port 8000)
│ - ML Models      │
│ - Predictions    │
└──────────────────┘

┌─────────────────┐      ┌──────────────────┐      ┌────────────────┐
│ Scraper Service │─────▶│ Event Hub (raw)  │─────▶│ Enrichment     │
│ (Playwright)    │      └──────────────────┘      │ Service        │
└─────────────────┘                                 └────────┬───────┘
                                                             │
                                                             ▼
                                                    ┌──────────────────┐
                                                    │Event Hub         │
                                                    │(normalized)      │
                                                    └──────────────────┘
```

## Cost Estimation

### Test Environment (Monthly)

| Resource                | SKU/Tier                 | Estimated Cost     |
| ----------------------- | ------------------------ | ------------------ |
| Container Apps (6 apps) | Consumption, low traffic | $30-50             |
| Event Hubs              | Basic, 1 TU              | $11                |
| Redis Cache             | Basic C0 (250MB)         | $16                |
| PostgreSQL              | Basic, 1 vCore, 32GB     | $25                |
| Storage Account         | Standard LRS, 50GB       | $2                 |
| Key Vault               | Standard                 | $1                 |
| Application Insights    | 5GB/month                | Free               |
| **Total**               |                          | **~$85-105/month** |

**Plus:** OpenAI API usage (variable, ~$10-50/month for testing)

### Production Environment (Monthly)

| Resource                | SKU/Tier                        | Estimated Cost      |
| ----------------------- | ------------------------------- | ------------------- |
| Container Apps (6 apps) | Consumption, moderate traffic   | $150-300            |
| Event Hubs              | Standard, 2 TU                  | $44                 |
| Redis Cache             | Standard C1 (1GB)               | $75                 |
| PostgreSQL              | General Purpose, 2 vCore, 128GB | $120                |
| Storage Account         | Standard GRS, 500GB             | $20                 |
| Key Vault               | Standard                        | $1                  |
| Application Insights    | 50GB/month                      | $115                |
| **Total**               |                                 | **~$525-675/month** |

**Plus:** OpenAI API usage (variable, ~$200-500/month for production)

### Cost Optimization Tips

1. **Container Apps**: Set `minReplicas: 0` for dev/test to scale to zero when idle
2. **Event Hubs**: Use Basic tier for test, upgrade to Standard only if needed
3. **Redis**: Start with Basic C0, upgrade if memory is insufficient
4. **PostgreSQL**: Use Burstable tier for test, scale up for production
5. **Storage**: Enable lifecycle management to archive old data to Cool tier
6. **OpenAI**: Monitor token usage, implement caching for repeated queries

## Monitoring & Troubleshooting

### Access Application Insights

```powershell
# Get Application Insights details
$resourceGroup = "rg-realestateintel-test"
az monitor app-insights component show `
    --resource-group $resourceGroup `
    --query "[0].{Name:name, InstrumentationKey:instrumentationKey, ConnectionString:connectionString}"
```

### View Container App Logs

```powershell
# Stream logs in real-time
az containerapp logs show `
    --name "ca-agent-orchestrator" `
    --resource-group $resourceGroup `
    --follow

# View recent logs
az containerapp logs show `
    --name "ca-valuation" `
    --resource-group $resourceGroup `
    --tail 100
```

### Check Service Health

```powershell
# Check all Container Apps status
az containerapp list `
    --resource-group $resourceGroup `
    --query "[].{Name:name, Status:properties.runningStatus, Replicas:properties.template.scale.minReplicas}" `
    --output table

# Test health endpoints
$frontendUrl = (az containerapp show --name "ca-frontend" --resource-group $resourceGroup --query "properties.configuration.ingress.fqdn" -o tsv)
curl "https://$frontendUrl/health"
```

### Common Issues

**Issue: Container App fails to start**

- Check logs: `az containerapp logs show --name {app-name} --resource-group {rg}`
- Verify image exists in ACR: `az acr repository show-tags --name {acr-name} --repository {service-name}`
- Check environment variables and secrets are set correctly

**Issue: Services can't communicate**

- Verify all services are in the same Container Apps Environment
- Check `VALUATION_SERVICE_URL` points to correct internal FQDN
- Review Network settings and ingress configuration

**Issue: High costs**

- Check Container Apps replica counts: scale down `maxReplicas` if too high
- Review Event Hubs throughput units: reduce if underutilized
- Monitor Application Insights data ingestion: implement sampling if over quota

**Issue: OpenAI API errors**

- Verify API key is correctly set in Key Vault
- Check OpenAI account quota and billing
- Review rate limits and implement exponential backoff

### Debugging Commands

```powershell
# View Container App environment variables
az containerapp show `
    --name "ca-agent-orchestrator" `
    --resource-group $resourceGroup `
    --query "properties.template.containers[0].env"

# Check Container Apps Environment
az containerapp env show `
    --name "cae-realestateintel-test" `
    --resource-group $resourceGroup

# List Event Hubs and consumer groups
az eventhubs eventhub list `
    --namespace-name "ehns-realestateintel-test" `
    --resource-group $resourceGroup `
    --output table

# Check Redis connectivity
$redisName = (az redis list --resource-group $resourceGroup --query "[0].name" -o tsv)
az redis show --name $redisName --resource-group $resourceGroup
```

## Next Steps

After successful deployment:

1. **Test the application**: Visit the frontend URL and test property search
2. **Set up monitoring alerts**: Configure Application Insights alerts for failures and performance
3. **Configure backups**: Enable Azure Backup for PostgreSQL database
4. **Implement authentication**: Add Azure AD B2C or Auth0 for user authentication
5. **Setup custom domain**: Configure custom domain and SSL certificate for frontend
6. **Review security**: Enable Azure Security Center recommendations
7. **Optimize costs**: Review Cost Management + Billing, set up budgets and alerts

## Support

For issues or questions:

- Review logs in Application Insights
- Check Azure Portal for service health
- Consult Azure documentation: [https://docs.microsoft.com/azure](https://docs.microsoft.com/azure)
- Open an issue in GitHub repository
