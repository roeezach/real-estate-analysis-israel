# Setup Azure Secrets for GitHub Actions
# This script configures GitHub repository secrets and Azure service principal for CI/CD

param(
    [Parameter(Mandatory=$true)]
    [string]$GitHubRepo,  # Format: owner/repo
    
    [Parameter(Mandatory=$true)]
    [string]$SubscriptionId,
    
    [Parameter(Mandatory=$true)]
    [string]$OpenAiApiKey,
    
    [Parameter(Mandatory=$true)]
    [string]$PostgresAdminPassword
)

$ErrorActionPreference = 'Stop'

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "GitHub Actions Setup for Azure" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Check if GitHub CLI is installed
$ghInstalled = Get-Command gh -ErrorAction SilentlyContinue
if (-not $ghInstalled) {
    throw "GitHub CLI (gh) is not installed. Install from: https://cli.github.com/"
}

# Check if logged in to GitHub
Write-Host "`nChecking GitHub authentication..." -ForegroundColor Yellow
$ghAuth = gh auth status 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Not authenticated with GitHub. Logging in..." -ForegroundColor Yellow
    gh auth login
}

# Login to Azure
Write-Host "`nLogging in to Azure..." -ForegroundColor Yellow
az login --subscription $SubscriptionId

# Create Azure Service Principal for GitHub Actions
Write-Host "`nCreating Azure Service Principal for GitHub Actions..." -ForegroundColor Yellow
$appName = "sp-github-realestateintel-$(Get-Random -Maximum 9999)"

$sp = az ad sp create-for-rbac `
    --name $appName `
    --role Contributor `
    --scopes "/subscriptions/$SubscriptionId" `
    --sdk-auth | ConvertFrom-Json

Write-Host "Service Principal created: $appName" -ForegroundColor Green

# Get subscription details
$subscription = az account show --subscription $SubscriptionId | ConvertFrom-Json
$tenantId = $subscription.tenantId

# Create ACR credentials for test and prod
Write-Host "`nSetting up ACR credentials..." -ForegroundColor Yellow

foreach ($env in @('test', 'prod')) {
    $rgName = "rg-realestateintel-$env"
    
    # Check if resource group exists
    $rgExists = az group exists --name $rgName
    if ($rgExists -eq 'true') {
        $acrName = az acr list --resource-group $rgName --query "[0].name" -o tsv
        if ($acrName) {
            $acrCredentials = az acr credential show --name $acrName | ConvertFrom-Json
            $acrLoginServer = "$acrName.azurecr.io"
            
            gh secret set "ACR_LOGIN_SERVER_$($env.ToUpper())" -b $acrLoginServer --repo $GitHubRepo
            gh secret set "ACR_USERNAME_$($env.ToUpper())" -b $acrCredentials.username --repo $GitHubRepo
            gh secret set "ACR_PASSWORD_$($env.ToUpper())" -b $acrCredentials.passwords[0].value --repo $GitHubRepo
            
            Write-Host "ACR secrets set for $env environment" -ForegroundColor Green
        }
    }
}

# Set GitHub secrets
Write-Host "`nSetting GitHub repository secrets..." -ForegroundColor Yellow

# Azure credentials
gh secret set AZURE_CLIENT_ID -b $sp.clientId --repo $GitHubRepo
gh secret set AZURE_CLIENT_SECRET -b $sp.clientSecret --repo $GitHubRepo
gh secret set AZURE_TENANT_ID -b $tenantId --repo $GitHubRepo
gh secret set AZURE_SUBSCRIPTION_ID -b $SubscriptionId --repo $GitHubRepo

# Application secrets
gh secret set OPENAI_API_KEY -b $OpenAiApiKey --repo $GitHubRepo
gh secret set POSTGRES_ADMIN_PASSWORD -b $PostgresAdminPassword --repo $GitHubRepo

Write-Host "`nGitHub secrets configured successfully:" -ForegroundColor Green
Write-Host "  - AZURE_CLIENT_ID" -ForegroundColor White
Write-Host "  - AZURE_CLIENT_SECRET" -ForegroundColor White
Write-Host "  - AZURE_TENANT_ID" -ForegroundColor White
Write-Host "  - AZURE_SUBSCRIPTION_ID" -ForegroundColor White
Write-Host "  - OPENAI_API_KEY" -ForegroundColor White
Write-Host "  - POSTGRES_ADMIN_PASSWORD" -ForegroundColor White

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "`nYou can now use GitHub Actions to:" -ForegroundColor Cyan
Write-Host "  1. Build and push Docker images" -ForegroundColor White
Write-Host "  2. Deploy infrastructure with Bicep" -ForegroundColor White
Write-Host "  3. Update Container Apps" -ForegroundColor White
