# Azure Environment Configuration

This file tracks environment-specific settings for Azure deployments.

## Environments

### Test Environment

- **Resource Group**: `rg-realestateintel-test`
- **Location**: `eastus`
- **Purpose**: Development and testing
- **Scaling**: Minimal (scale-to-zero enabled)
- **Cost Target**: ~$85-105/month

### Production Environment

- **Resource Group**: `rg-realestateintel-prod`
- **Location**: `eastus`
- **Purpose**: Production workloads
- **Scaling**: Auto-scale enabled
- **Cost Target**: ~$525-675/month

## Service Endpoints

### Test

- Frontend: `https://ca-frontend.{env-hash}.eastus.azurecontainerapps.io`
- Agent API: `https://ca-agent-orchestrator.{env-hash}.eastus.azurecontainerapps.io`
- Valuation API: `https://ca-valuation.{env-hash}.eastus.azurecontainerapps.io`

### Production

- Frontend: `https://ca-frontend.{env-hash}.eastus.azurecontainerapps.io`
- Agent API: `https://ca-agent-orchestrator.{env-hash}.eastus.azurecontainerapps.io`
- Valuation API: `https://ca-valuation.{env-hash}.eastus.azurecontainerapps.io`

## Configuration Differences

| Setting                     | Test             | Production              |
| --------------------------- | ---------------- | ----------------------- |
| Container Apps min replicas | 0                | 1                       |
| Container Apps max replicas | 2-3              | 5-10                    |
| Event Hubs tier             | Basic            | Standard                |
| Event Hubs throughput       | 1 TU             | 2 TU                    |
| Redis tier                  | Basic C0 (250MB) | Standard C1 (1GB)       |
| PostgreSQL tier             | Burstable B1ms   | General Purpose 2 vCore |
| Storage redundancy          | LRS              | GRS                     |
| Backup retention            | 7 days           | 30 days                 |
| Log retention               | 30 days          | 90 days                 |

## Secrets Management

All secrets are stored in Azure Key Vault. Never commit secrets to git.

### Required Secrets

- `openai-api-key`: OpenAI API key for GPT-4
- `postgres-connection-string`: PostgreSQL connection string
- `redis-connection-string`: Redis connection string
- `eventhub-connection-string`: Event Hubs connection string
- `storage-connection-string`: Storage account connection string

### Accessing Secrets

```powershell
# Get secret from Key Vault
az keyvault secret show `
    --vault-name "kv-realestateintel-test-{hash}" `
    --name "openai-api-key" `
    --query value -o tsv
```

## Monitoring

### Application Insights

- Workspace: `appi-realestateintel-{env}`
- Retention: 30 days (test), 90 days (prod)
- Sampling: Adaptive

### Alerts Configured

- Container App unhealthy (test: disabled, prod: enabled)
- High error rate (>5% in 5 minutes)
- High OpenAI token usage (>100k tokens/hour)
- Database connection failures

## Deployment History

Track deployments here:

| Date       | Environment | Version | Deployed By | Notes              |
| ---------- | ----------- | ------- | ----------- | ------------------ |
| YYYY-MM-DD | test        | v1.0.0  | username    | Initial deployment |
