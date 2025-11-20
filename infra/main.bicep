// Main Bicep template for RealEstateIntel Azure Infrastructure
// Deploys: Container Registry, Container Apps, Event Hubs, Redis, PostgreSQL, Storage, Key Vault, App Insights

targetScope = 'resourceGroup'

@description('Environment name (test or prod)')
@allowed([
  'test'
  'prod'
])
param environment string = 'test'

@description('Location for all resources')
param location string = resourceGroup().location

@description('OpenAI API Key for agent orchestrator')
@secure()
param openAiApiKey string

@description('PostgreSQL admin password')
@secure()
param postgresAdminPassword string

@description('Enable Event Hubs')
param enableEventHubs bool = true

@description('Enable Redis')
param enableRedis bool = true

@description('Enable PostgreSQL')
param enablePostgres bool = true

@description('Container Apps Min Replicas')
param containerAppsMinReplicas int = 0

@description('Container Apps CPU')
param containerAppsCpu string = '0.5'

@description('Container Apps Memory')
param containerAppsMemory string = '1.0Gi'

// Variables
var resourceNamePrefix = 'realestateintel-${environment}'
var uniqueSuffix = uniqueString(resourceGroup().id)

// Container Registry
module containerRegistry 'modules/container-registry.bicep' = {
  name: 'containerRegistry'
  params: {
    name: 'acr${replace(resourceNamePrefix, '-', '')}${uniqueSuffix}'
    location: location
    sku: environment == 'prod' ? 'Standard' : 'Basic'
  }
}

// Event Hubs (Kafka replacement)
module eventHubs 'modules/event-hubs.bicep' = if (enableEventHubs) {
  name: 'eventHubs'
  params: {
    namespaceName: 'ehns-${resourceNamePrefix}'
    location: location
    sku: environment == 'prod' ? 'Standard' : 'Basic'
    eventHubNames: [
      'listings-raw'
      'listings-normalized'
      'listings-dlq'
    ]
  }
}

// Redis Cache
module redis 'modules/redis.bicep' = if (enableRedis) {
  name: 'redis'
  params: {
    name: 'redis-${resourceNamePrefix}-${uniqueSuffix}'
    location: location
    sku: environment == 'prod' ? 'Standard' : 'Basic'
    capacity: environment == 'prod' ? 1 : 0
  }
}

// PostgreSQL Database
module postgres 'modules/postgres.bicep' = if (enablePostgres) {
  name: 'postgres'
  params: {
    serverName: 'psql-${resourceNamePrefix}-${uniqueSuffix}'
    location: location
    administratorLogin: 'realestate_admin'
    administratorPassword: postgresAdminPassword
    databaseName: 'realestate_${environment}'
    sku: environment == 'prod' ? 'Standard_B2s' : 'Standard_B1ms'
  }
}

// Storage Account (for ChromaDB, ML models, and Queues if Event Hubs disabled)
module storage 'modules/storage.bicep' = {
  name: 'storage'
  params: {
    name: 'st${replace(resourceNamePrefix, '-', '')}${uniqueSuffix}'
    location: location
    sku: environment == 'prod' ? 'Standard_GRS' : 'Standard_LRS'
    containerNames: [
      'chromadb'
      'models'
      'reports'
      'data' // For SQLite
    ]
    queueNames: enableEventHubs ? [] : [
      'listings-raw'
      'listings-normalized'
      'listings-dlq'
    ]
  }
}

// Key Vault - We'll store secrets here and reference them in Container Apps
module keyVault 'modules/key-vault.bicep' = {
  name: 'keyVault'
  params: {
    name: 'kv-${uniqueSuffix}'
    location: location
    secrets: [
      {
        name: 'openai-api-key'
        value: openAiApiKey
      }
      {
        name: 'storage-connection-string'
        value: 'DefaultEndpointsProtocol=https;AccountName=${storage.outputs.name};EndpointSuffix=${environment().suffixes.storage};AccountKey=${listKeys(storage.outputs.id, '2021-09-01').keys[0].value}'
      }
    ]
  }
}

// Store connection strings as secrets in Key Vault (using Azure CLI or portal after deployment)
// This is more secure than passing them through Bicep outputs
// The Container Apps will use managed identity to access these secrets

// Application Insights
module appInsights 'modules/app-insights.bicep' = {
  name: 'appInsights'
  params: {
    name: 'appi-${resourceNamePrefix}'
    location: location
  }
}

// Container Apps Environment
module containerAppsEnv 'modules/container-apps-env.bicep' = {
  name: 'containerAppsEnv'
  params: {
    name: 'cae-${resourceNamePrefix}'
    location: location
    logAnalyticsWorkspaceId: appInsights.outputs.workspaceId
  }
}

// Container Apps - Valuation Service
module valuationService 'modules/container-app.bicep' = {
  name: 'valuationService'
  params: {
    name: 'ca-valuation'
    location: location
    containerAppsEnvId: containerAppsEnv.outputs.id
    containerImage: '${containerRegistry.outputs.loginServer}/valuation-service:latest'
    containerPort: 8000
    environmentVariables: union([
      {
        name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
        value: appInsights.outputs.connectionString
      }
      {
        name: 'STORAGE_CONNECTION_STRING'
        secretRef: 'storage-connection-string'
      }
      {
        name: 'SQLITE_DB_PATH'
        value: '/mnt/data/realestate.db'
      }
    ], enableEventHubs ? [
      {
        name: 'KAFKA_BROKER'
        value: eventHubs.outputs.kafkaEndpoint
      }
    ] : [], enablePostgres ? [
      {
        name: 'POSTGRES_CONNECTION_STRING'
        secretRef: 'postgres-connection-string'
      }
    ] : [])
    secrets: union([
      {
        name: 'storage-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ], enablePostgres ? [
      {
        name: 'postgres-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ] : [])
    volumeMounts: [
      {
        volumeName: 'data-storage'
        mountPath: '/mnt/data'
      }
    ]
    volumes: [
      {
        name: 'data-storage'
        storageType: 'AzureFile'
        storageName: 'data'
      }
    ]
    cpu: containerAppsCpu
    memory: containerAppsMemory
    minReplicas: containerAppsMinReplicas
    maxReplicas: environment == 'prod' ? 5 : 2
    externalIngress: true
  }
}

// Container Apps - Agent Orchestrator Service
module agentService 'modules/container-app.bicep' = {
  name: 'agentService'
  params: {
    name: 'ca-agent-orchestrator'
    location: location
    containerAppsEnvId: containerAppsEnv.outputs.id
    containerImage: '${containerRegistry.outputs.loginServer}/agent-orchestrator-service:latest'
    containerPort: 8001
    environmentVariables: [
      {
        name: 'OPENAI_API_KEY'
        secretRef: 'openai-api-key'
      }
      {
        name: 'VALUATION_SERVICE_URL'
        value: 'https://${valuationService.outputs.fqdn}'
      }
      {
        name: 'CHROMA_PERSIST_DIR'
        value: '/mnt/chromadb'
      }
      {
        name: 'STORAGE_CONNECTION_STRING'
        secretRef: 'storage-connection-string'
      }
      {
        name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
        value: appInsights.outputs.connectionString
      }
    ]
    secrets: [
      {
        name: 'openai-api-key'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
      {
        name: 'storage-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ]
    volumeMounts: [
      {
        volumeName: 'chromadb-storage'
        mountPath: '/mnt/chromadb'
      }
    ]
    volumes: [
      {
        name: 'chromadb-storage'
        storageType: 'AzureFile'
        storageName: 'chromadb'
      }
    ]
    cpu: containerAppsCpu
    memory: containerAppsMemory
    minReplicas: containerAppsMinReplicas
    maxReplicas: environment == 'prod' ? 10 : 3
    externalIngress: true
  }
}

// Container Apps - Data Enrichment Service
module enrichmentService 'modules/container-app.bicep' = {
  name: 'enrichmentService'
  params: {
    name: 'ca-data-enrichment'
    location: location
    containerAppsEnvId: containerAppsEnv.outputs.id
    containerImage: '${containerRegistry.outputs.loginServer}/data-enrichment-service:latest'
    containerPort: 0
    environmentVariables: union([
      {
        name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
        value: appInsights.outputs.connectionString
      }
      {
        name: 'STORAGE_CONNECTION_STRING'
        secretRef: 'storage-connection-string'
      }
      {
        name: 'AZURE_STORAGE_CONNECTION_STRING'
        secretRef: 'storage-connection-string'
      }
    ], enableEventHubs ? [
      {
        name: 'KAFKA_BROKER'
        value: eventHubs.outputs.kafkaEndpoint
      }
      {
        name: 'EVENTHUB_CONNECTION_STRING'
        secretRef: 'eventhub-connection-string'
      }
    ] : [])
    secrets: union([
      {
        name: 'storage-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ], enableEventHubs ? [
      {
        name: 'eventhub-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ] : [])
    cpu: containerAppsCpu
    memory: containerAppsMemory
    minReplicas: 1
    maxReplicas: environment == 'prod' ? 5 : 2
    externalIngress: false
  }
}

// Container Apps - Ingestion Scraper Service
module scraperService 'modules/container-app.bicep' = {
  name: 'scraperService'
  params: {
    name: 'ca-ingestion-scraper'
    location: location
    containerAppsEnvId: containerAppsEnv.outputs.id
    containerImage: '${containerRegistry.outputs.loginServer}/ingestion-scraper-service:latest'
    containerPort: 0
    environmentVariables: union([
      {
        name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
        value: appInsights.outputs.connectionString
      }
      {
        name: 'STORAGE_CONNECTION_STRING'
        secretRef: 'storage-connection-string'
      }
      {
        name: 'AZURE_STORAGE_CONNECTION_STRING'
        secretRef: 'storage-connection-string'
      }
    ], enableEventHubs ? [
      {
        name: 'KAFKA_BROKER'
        value: eventHubs.outputs.kafkaEndpoint
      }
      {
        name: 'EVENTHUB_CONNECTION_STRING'
        secretRef: 'eventhub-connection-string'
      }
    ] : [], enableRedis ? [
      {
        name: 'REDIS_CONNECTION_STRING'
        secretRef: 'redis-connection-string'
      }
    ] : [])
    secrets: union([
      {
        name: 'storage-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ], enableEventHubs ? [
      {
        name: 'eventhub-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ] : [], enableRedis ? [
      {
        name: 'redis-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ] : [])
    cpu: containerAppsCpu
    memory: containerAppsMemory
    minReplicas: 0
    maxReplicas: 2
    externalIngress: false
  }
}

// Container Apps - Report Service
module reportService 'modules/container-app.bicep' = {
  name: 'reportService'
  params: {
    name: 'ca-report-service'
    location: location
    containerAppsEnvId: containerAppsEnv.outputs.id
    containerImage: '${containerRegistry.outputs.loginServer}/report-service:latest'
    containerPort: 8080
    environmentVariables: [
      {
        name: 'STORAGE_CONNECTION_STRING'
        secretRef: 'storage-connection-string'
      }
      {
        name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
        value: appInsights.outputs.connectionString
      }
    ]
    secrets: [
      {
        name: 'storage-connection-string'
        keyVaultUrl: keyVault.outputs.secretUri
        identity: 'system'
      }
    ]
    cpu: containerAppsCpu
    memory: containerAppsMemory
    minReplicas: containerAppsMinReplicas
    maxReplicas: environment == 'prod' ? 5 : 2
    externalIngress: true
  }
}

// Container Apps - Frontend
module frontend 'modules/container-app.bicep' = {
  name: 'frontend'
  params: {
    name: 'ca-frontend'
    location: location
    containerAppsEnvId: containerAppsEnv.outputs.id
    containerImage: '${containerRegistry.outputs.loginServer}/frontend:latest'
    containerPort: 80
    environmentVariables: [
      {
        name: 'VITE_API_BASE_URL'
        value: 'https://${agentService.outputs.fqdn}'
      }
      {
        name: 'VITE_ENVIRONMENT'
        value: environment
      }
    ]
    secrets: []
    cpu: '0.25'
    memory: '0.5Gi'
    minReplicas: containerAppsMinReplicas
    maxReplicas: environment == 'prod' ? 10 : 3
    externalIngress: true
  }
}

// Outputs
output containerRegistryLoginServer string = containerRegistry.outputs.loginServer
output agentServiceUrl string = 'https://${agentService.outputs.fqdn}'
output frontendUrl string = 'https://${frontend.outputs.fqdn}'
output valuationServiceUrl string = 'https://${valuationService.outputs.fqdn}'
output reportServiceUrl string = 'https://${reportService.outputs.fqdn}'
output keyVaultName string = keyVault.outputs.name
output appInsightsInstrumentationKey string = appInsights.outputs.instrumentationKey
