# Infrastructure as Code (Bicep)

This directory contains Azure Bicep templates for deploying RealEstateIntel infrastructure.

## Structure

```
infra/
├── main.bicep                    # Main orchestration template
├── parameters.test.json          # Test environment parameters
├── parameters.prod.json          # Production environment parameters
└── modules/                      # Reusable modules
    ├── container-registry.bicep  # Azure Container Registry
    ├── event-hubs.bicep          # Event Hubs (Kafka)
    ├── redis.bicep               # Azure Cache for Redis
    ├── postgres.bicep            # PostgreSQL Flexible Server
    ├── storage.bicep             # Storage Account + Containers
    ├── key-vault.bicep           # Key Vault for secrets
    ├── app-insights.bicep        # Application Insights + Log Analytics
    ├── container-apps-env.bicep  # Container Apps Environment
    └── container-app.bicep       # Container App (reusable)
```

## Quick Deploy

### Prerequisites

- Azure CLI installed and logged in
- Bicep CLI installed (comes with Azure CLI)
- OpenAI API key
- PostgreSQL admin password

### Deploy Test Environment

```powershell
# Set variables
$resourceGroup = "rg-realestateintel-test"
$location = "eastus"

# Create resource group
az group create --name $resourceGroup --location $location

# Deploy
az deployment group create `
    --resource-group $resourceGroup `
    --template-file main.bicep `
    --parameters parameters.test.json
```

### Deploy Production Environment

```powershell
# Set variables
$resourceGroup = "rg-realestateintel-prod"
$location = "eastus"

# Create resource group
az group create --name $resourceGroup --location $location

# Deploy
az deployment group create `
    --resource-group $resourceGroup `
    --template-file main.bicep `
    --parameters parameters.prod.json
```

## Parameters

### Required Parameters

| Parameter               | Type         | Description                        |
| ----------------------- | ------------ | ---------------------------------- |
| `environment`           | string       | Environment name: `test` or `prod` |
| `location`              | string       | Azure region (e.g., `eastus`)      |
| `openAiApiKey`          | secureString | OpenAI API key                     |
| `postgresAdminPassword` | secureString | PostgreSQL admin password          |

### Parameter Files

Edit `parameters.test.json` or `parameters.prod.json` to customize:

- Location
- Resource SKUs
- Scaling settings

**Note**: Secrets should reference Azure Key Vault, not be hardcoded.

## Modules

### container-registry.bicep

Creates Azure Container Registry for Docker images.

**Parameters:**

- `name`: Registry name (must be globally unique)
- `location`: Azure region
- `sku`: `Basic`, `Standard`, or `Premium`

**Outputs:**

- `loginServer`: ACR login server URL
- `adminUsername`: Admin username
- `adminPassword`: Admin password

### event-hubs.bicep

Creates Event Hubs namespace and hubs for Kafka messaging.

**Parameters:**

- `namespaceName`: Namespace name
- `location`: Azure region
- `sku`: `Basic` or `Standard`
- `eventHubNames`: Array of hub names

**Outputs:**

- `kafkaEndpoint`: Kafka connection endpoint
- `primaryConnectionString`: Connection string

### redis.bicep

Creates Azure Cache for Redis.

**Parameters:**

- `name`: Cache name
- `location`: Azure region
- `sku`: `Basic`, `Standard`, or `Premium`
- `capacity`: Cache size (0-6)

**Outputs:**

- `hostName`: Redis hostname
- `sslPort`: SSL port (6380)
- `connectionString`: Full connection string

### postgres.bicep

Creates PostgreSQL Flexible Server.

**Parameters:**

- `serverName`: Server name
- `administratorLogin`: Admin username
- `administratorPassword`: Admin password
- `databaseName`: Database name
- `sku`: SKU name (e.g., `Standard_B1ms`)

**Outputs:**

- `fqdn`: Fully qualified domain name
- `connectionString`: PostgreSQL connection string

### storage.bicep

Creates Storage Account with blob containers.

**Parameters:**

- `name`: Storage account name
- `location`: Azure region
- `sku`: `Standard_LRS`, `Standard_GRS`, etc.
- `containerNames`: Array of container names

**Outputs:**

- `name`: Storage account name
- `connectionString`: Connection string

### key-vault.bicep

Creates Key Vault for secrets management.

**Parameters:**

- `name`: Key Vault name
- `location`: Azure region
- `secrets`: Array of secret objects

**Outputs:**

- `name`: Key Vault name
- `uri`: Key Vault URI

### container-app.bicep

Reusable module for creating Container Apps.

**Parameters:**

- `name`: Container App name
- `containerAppsEnvId`: Environment ID
- `containerImage`: Docker image
- `containerPort`: Exposed port
- `environmentVariables`: Array of env vars
- `secrets`: Array of secrets
- `cpu`: CPU allocation (e.g., `0.5`)
- `memory`: Memory allocation (e.g., `1.0Gi`)
- `minReplicas`: Minimum replicas
- `maxReplicas`: Maximum replicas
- `externalIngress`: Enable external ingress

**Outputs:**

- `fqdn`: Fully qualified domain name
- `principalId`: Managed identity principal ID

## Customization

### Change Resource SKUs

Edit the parameters file:

```json
{
  "parameters": {
    "environment": {
      "value": "test"
    }
  }
}
```

Or override at deployment:

```powershell
az deployment group create `
    --resource-group $resourceGroup `
    --template-file main.bicep `
    --parameters environment=test location=westus
```

### Add New Container App

1. Add to `main.bicep`:

```bicep
module myNewService 'modules/container-app.bicep' = {
  name: 'myNewService'
  params: {
    name: 'ca-my-service'
    location: location
    containerAppsEnvId: containerAppsEnv.outputs.id
    containerImage: '${containerRegistry.outputs.loginServer}/my-service:latest'
    containerPort: 8080
    environmentVariables: [
      {
        name: 'MY_VAR'
        value: 'my-value'
      }
    ]
    cpu: '0.5'
    memory: '1.0Gi'
    minReplicas: 0
    maxReplicas: 3
    externalIngress: true
  }
}
```

2. Add output:

```bicep
output myNewServiceUrl string = 'https://${myNewService.outputs.fqdn}'
```

### Add Secrets

Secrets should be stored in Key Vault. To add a new secret:

```bicep
module keyVault 'modules/key-vault.bicep' = {
  params: {
    secrets: [
      {
        name: 'my-new-secret'
        value: myNewSecretValue
      }
    ]
  }
}
```

Reference in Container App:

```bicep
secrets: [
  {
    name: 'my-new-secret'
    keyVaultUrl: '${keyVault.outputs.uri}secrets/my-new-secret'
    identity: 'system'
  }
]
environmentVariables: [
  {
    name: 'MY_SECRET'
    secretRef: 'my-new-secret'
  }
]
```

## Validation

### Validate Templates

```powershell
# Validate main template
az deployment group validate `
    --resource-group $resourceGroup `
    --template-file main.bicep `
    --parameters parameters.test.json
```

### What-If Analysis

```powershell
# See what changes will be made
az deployment group what-if `
    --resource-group $resourceGroup `
    --template-file main.bicep `
    --parameters parameters.test.json
```

## Troubleshooting

### Deployment Fails

```powershell
# View deployment errors
az deployment group show `
    --resource-group $resourceGroup `
    --name main `
    --query properties.error

# View deployment operations
az deployment operation group list `
    --resource-group $resourceGroup `
    --name main
```

### Resource Name Conflicts

If a resource name is taken, the deployment will fail. Either:

1. Choose a different name in parameters
2. Delete the existing resource
3. Use `uniqueString()` function in Bicep for auto-generated names

### Quota Errors

Request quota increases in Azure Portal → Subscriptions → Usage + quotas

## Best Practices

1. **Use modules**: Break down templates into reusable modules
2. **Parameter files**: Use separate files for test/prod
3. **Key Vault references**: Never hardcode secrets
4. **Managed identities**: Use system-assigned identities for Container Apps
5. **Resource tagging**: Tag all resources with environment, project, owner
6. **What-if**: Always run what-if before production deployments
7. **Version control**: Commit all Bicep files to git
8. **CI/CD**: Use GitHub Actions for automated deployments

## Cost Optimization

- Use `minReplicas: 0` for dev/test environments
- Start with Basic/Standard SKUs, upgrade as needed
- Enable auto-scaling based on metrics
- Use lifecycle policies for blob storage
- Set up cost alerts and budgets

## Security

- Enable RBAC on Key Vault
- Use managed identities (no passwords in code)
- Disable public access where possible
- Enable Azure Defender for Container Apps
- Rotate secrets regularly
- Use private endpoints for production

## Next Steps

1. Customize parameters for your environment
2. Deploy to test environment first
3. Validate all services are running
4. Set up monitoring and alerts
5. Deploy to production when ready

For detailed deployment instructions, see `docs/azure-deployment.md`.
