# Azure Deployment Script for RealEstateIntel
# This script deploys the complete infrastructure and services to Azure

param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('test', 'prod')]
    [string]$Environment,
    
    [Parameter(Mandatory=$false)]
    [string]$Location = 'eastus',
    
    [Parameter(Mandatory=$false)]
    [string]$SubscriptionId,
    
    [Parameter(Mandatory=$true)]
    [string]$OpenAiApiKey,
    
    [Parameter(Mandatory=$true)]
    [string]$PostgresAdminPassword
)

# Set error action preference
$ErrorActionPreference = 'Stop'

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "RealEstateIntel Azure Deployment" -ForegroundColor Cyan
Write-Host "Environment: $Environment" -ForegroundColor Cyan
Write-Host "Location: $Location" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Login to Azure if not already logged in
Write-Host "`nChecking Azure login status..." -ForegroundColor Yellow
$account = az account show 2>$null | ConvertFrom-Json
if (-not $account) {
    Write-Host "Not logged in. Logging in to Azure..." -ForegroundColor Yellow
    az login
}

# Set subscription if provided
if ($SubscriptionId) {
    Write-Host "`nSetting subscription to: $SubscriptionId" -ForegroundColor Yellow
    az account set --subscription $SubscriptionId
}

$subscription = az account show | ConvertFrom-Json
Write-Host "Using subscription: $($subscription.name) ($($subscription.id))" -ForegroundColor Green

# Variables
$resourceGroupName = "rg-realestateintel-$Environment"
$deploymentName = "realestateintel-$(Get-Date -Format 'yyyyMMdd-HHmmss')"

# Step 1: Create Resource Group
Write-Host "`n[1/5] Creating Resource Group: $resourceGroupName" -ForegroundColor Yellow
az group create `
    --name $resourceGroupName `
    --location $Location `
    --tags "environment=$Environment" "project=RealEstateIntel" "managed-by=bicep"

if ($LASTEXITCODE -ne 0) {
    throw "Failed to create resource group"
}
Write-Host "Resource group created successfully" -ForegroundColor Green

# Step 2: Create temporary Key Vault for deployment secrets
Write-Host "`n[2/5] Creating temporary Key Vault for deployment secrets" -ForegroundColor Yellow
$tempKvName = "kv-deploy-$(Get-Random -Maximum 9999)"
az keyvault create `
    --name $tempKvName `
    --resource-group $resourceGroupName `
    --location $Location `
    --enable-rbac-authorization false `
    --enabled-for-template-deployment true

# Grant current user access to Key Vault
$currentUserId = $subscription.user.name
az keyvault set-policy `
    --name $tempKvName `
    --upn $currentUserId `
    --secret-permissions get list set delete

# Store secrets
Write-Host "Storing deployment secrets in Key Vault..." -ForegroundColor Yellow
az keyvault secret set --vault-name $tempKvName --name "openai-api-key" --value $OpenAiApiKey | Out-Null
az keyvault secret set --vault-name $tempKvName --name "postgres-admin-password" --value $PostgresAdminPassword | Out-Null

$kvId = (az keyvault show --name $tempKvName --query id -o tsv)
Write-Host "Temporary Key Vault created: $tempKvName" -ForegroundColor Green

# Step 3: Deploy infrastructure using Bicep
Write-Host "`n[3/5] Deploying infrastructure with Bicep" -ForegroundColor Yellow
Write-Host "This may take 10-15 minutes..." -ForegroundColor Gray

# Create parameter file with Key Vault references
$parametersJson = @{
    '$schema' = 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#'
    'contentVersion' = '1.0.0.0'
    'parameters' = @{
        'environment' = @{ 'value' = $Environment }
        'location' = @{ 'value' = $Location }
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
} | ConvertTo-Json -Depth 10

$tempParamFile = New-TemporaryFile
$parametersJson | Out-File -FilePath $tempParamFile.FullName -Encoding UTF8

az deployment group create `
    --name $deploymentName `
    --resource-group $resourceGroupName `
    --template-file "infra/main.bicep" `
    --parameters $tempParamFile.FullName `
    --verbose

if ($LASTEXITCODE -ne 0) {
    Remove-Item $tempParamFile -Force
    throw "Infrastructure deployment failed"
}

Remove-Item $tempParamFile -Force
Write-Host "Infrastructure deployed successfully" -ForegroundColor Green

# Step 4: Get deployment outputs
Write-Host "`n[4/5] Retrieving deployment outputs" -ForegroundColor Yellow
$outputs = az deployment group show `
    --resource-group $resourceGroupName `
    --name $deploymentName `
    --query properties.outputs `
    --output json | ConvertFrom-Json

$acrLoginServer = $outputs.containerRegistryLoginServer.value
$agentServiceUrl = $outputs.agentServiceUrl.value
$frontendUrl = $outputs.frontendUrl.value
$valuationServiceUrl = $outputs.valuationServiceUrl.value
$reportServiceUrl = $outputs.reportServiceUrl.value

Write-Host "`nDeployment Outputs:" -ForegroundColor Cyan
Write-Host "  ACR Login Server: $acrLoginServer" -ForegroundColor White
Write-Host "  Frontend URL: $frontendUrl" -ForegroundColor White
Write-Host "  Agent Service URL: $agentServiceUrl" -ForegroundColor White
Write-Host "  Valuation Service URL: $valuationServiceUrl" -ForegroundColor White

# Step 5: Build and push Docker images
Write-Host "`n[5/5] Building and pushing Docker images" -ForegroundColor Yellow

# Login to ACR
Write-Host "Logging in to Azure Container Registry..." -ForegroundColor Gray
az acr login --name ($acrLoginServer -split '\.')[0]

$services = @(
    @{ Name = 'valuation-service'; Path = 'src/services/valuation-service' }
    @{ Name = 'agent-orchestrator-service'; Path = 'src/services/agent-orchestrator-service' }
    @{ Name = 'data-enrichment-service'; Path = 'src/services/data-enrichment-service' }
    @{ Name = 'ingestion-scraper-service'; Path = 'src/services/ingestion-scraper-service' }
    @{ Name = 'report-service'; Path = 'src/services/report-service' }
    @{ Name = 'frontend'; Path = 'src/frontend' }
)

foreach ($service in $services) {
    Write-Host "`nBuilding $($service.Name)..." -ForegroundColor Yellow
    
    if ($service.Name -eq 'frontend') {
        docker build `
            -t "$acrLoginServer/$($service.Name):latest" `
            -t "$acrLoginServer/$($service.Name):$(Get-Date -Format 'yyyyMMdd-HHmmss')" `
            --build-arg VITE_API_BASE_URL=$agentServiceUrl `
            --build-arg VITE_REPORT_SERVICE_URL=$reportServiceUrl `
            --build-arg VITE_ENVIRONMENT=$Environment `
            $service.Path
    } else {
        docker build `
            -t "$acrLoginServer/$($service.Name):latest" `
            -t "$acrLoginServer/$($service.Name):$(Get-Date -Format 'yyyyMMdd-HHmmss')" `
            $service.Path
    }
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to build $($service.Name)" -ForegroundColor Red
        continue
    }
    
    Write-Host "Pushing $($service.Name)..." -ForegroundColor Yellow
    docker push "$acrLoginServer/$($service.Name):latest"
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "$($service.Name) built and pushed successfully" -ForegroundColor Green
    } else {
        Write-Host "Failed to push $($service.Name)" -ForegroundColor Red
    }
}

# Clean up temporary Key Vault
Write-Host "`nCleaning up temporary Key Vault..." -ForegroundColor Yellow
az keyvault delete --name $tempKvName --resource-group $resourceGroupName
az keyvault purge --name $tempKvName

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Deployment Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nAccess your application at:" -ForegroundColor Cyan
Write-Host "  Frontend: https://$frontendUrl" -ForegroundColor White
Write-Host "  Agent API: https://$agentServiceUrl" -ForegroundColor White
Write-Host "`nNext steps:" -ForegroundColor Cyan
Write-Host "  1. Test the services using the URLs above" -ForegroundColor White
Write-Host "  2. Monitor Application Insights for telemetry" -ForegroundColor White
Write-Host "  3. Check Container Apps logs in Azure Portal" -ForegroundColor White
Write-Host "  4. Review resource costs in Cost Management" -ForegroundColor White
