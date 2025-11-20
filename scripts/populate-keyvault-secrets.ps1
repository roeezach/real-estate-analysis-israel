<#
.SYNOPSIS
    Populates Azure Key Vault with connection strings after infrastructure deployment
    
.DESCRIPTION
    This script retrieves connection strings for Event Hubs, Redis, PostgreSQL, and Storage
    and stores them securely in Azure Key Vault. Container Apps use managed identity to access these secrets.
    
.PARAMETER ResourceGroupName
    Name of the resource group containing the resources
    
.PARAMETER Environment
    Environment name (test or prod)
    
.EXAMPLE
    .\populate-keyvault-secrets.ps1 -ResourceGroupName "rg-realestateintel-test" -Environment "test"
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$ResourceGroupName,
    
    [Parameter(Mandatory=$true)]
    [ValidateSet('test', 'prod')]
    [string]$Environment
)

$ErrorActionPreference = "Stop"

Write-Host "🔐 Populating Key Vault secrets for environment: $Environment" -ForegroundColor Cyan

# Get unique suffix from resource group
$uniqueSuffix = (Get-AzResourceGroup -Name $ResourceGroupName).Tags['uniqueSuffix']
if (-not $uniqueSuffix) {
    # Calculate it the same way Bicep does
    $rgId = (Get-AzResourceGroup -Name $ResourceGroupName).ResourceId
    $uniqueSuffix = (Get-FileHash -InputStream ([System.IO.MemoryStream]::new([System.Text.Encoding]::UTF8.GetBytes($rgId))) -Algorithm MD5).Hash.Substring(0, 13).ToLower()
}

$prefix = "realestateintel-$Environment"
$keyVaultName = "kv-$uniqueSuffix"

Write-Host "Using Key Vault: $keyVaultName" -ForegroundColor Yellow

# Get Event Hubs connection string
Write-Host "📡 Retrieving Event Hubs connection string..." -ForegroundColor Gray
$eventHubsNamespace = "ehns-$prefix"
$eventHubsKeys = Get-AzEventHubKey -ResourceGroupName $ResourceGroupName -NamespaceName $eventHubsNamespace -AuthorizationRuleName "RootManageSharedAccessKey"
$eventHubsConnectionString = $eventHubsKeys.PrimaryConnectionString

# Get Redis connection string
Write-Host "📦 Retrieving Redis connection string..." -ForegroundColor Gray
$redisName = "redis-$prefix-$uniqueSuffix"
$redisKeys = Get-AzRedisCacheKey -ResourceGroupName $ResourceGroupName -Name $redisName
$redis = Get-AzRedisCache -ResourceGroupName $ResourceGroupName -Name $redisName
$redisConnectionString = "$($redis.HostName):$($redis.SslPort),password=$($redisKeys.PrimaryKey),ssl=True,abortConnect=False"

# Get PostgreSQL connection string
Write-Host "🐘 Retrieving PostgreSQL connection string..." -ForegroundColor Gray
$postgresServerName = "psql-$prefix-$uniqueSuffix"
$postgresFqdn = "$postgresServerName.postgres.database.azure.com"
$postgresDatabase = "realestate_$Environment"
# Note: Password should be retrieved from secure parameter or Azure CLI secret
Write-Host "⚠️  WARNING: PostgreSQL password needs to be set manually or passed securely" -ForegroundColor Yellow
Write-Host "   Use: az keyvault secret set --vault-name $keyVaultName --name postgres-connection-string --value 'postgresql://realestate_admin:PASSWORD@${postgresFqdn}:5432/${postgresDatabase}?sslmode=require'" -ForegroundColor Yellow

# Get Storage connection string
Write-Host "💾 Retrieving Storage connection string..." -ForegroundColor Gray
$storageName = "st$($prefix.Replace('-', ''))$uniqueSuffix"
$storageKeys = Get-AzStorageAccountKey -ResourceGroupName $ResourceGroupName -Name $storageName
$storageConnectionString = "DefaultEndpointsProtocol=https;AccountName=$storageName;AccountKey=$($storageKeys[0].Value);EndpointSuffix=core.windows.net"

# Get Container Registry credentials
Write-Host "🐳 Retrieving Container Registry credentials..." -ForegroundColor Gray
$acrName = "acr$($prefix.Replace('-', ''))$uniqueSuffix"
$acrCredentials = Get-AzContainerRegistryCredential -ResourceGroupName $ResourceGroupName -Name $acrName
$acrPassword = $acrCredentials.Password

# Store secrets in Key Vault
Write-Host "`n🔒 Storing secrets in Key Vault..." -ForegroundColor Cyan

$secrets = @{
    'eventhub-connection-string' = $eventHubsConnectionString
    'redis-connection-string' = $redisConnectionString
    'storage-connection-string' = $storageConnectionString
    'acr-password' = $acrPassword
}

foreach ($secretName in $secrets.Keys) {
    Write-Host "  Setting secret: $secretName" -ForegroundColor Gray
    $secretValue = ConvertTo-SecureString -String $secrets[$secretName] -AsPlainText -Force
    Set-AzKeyVaultSecret -VaultName $keyVaultName -Name $secretName -SecretValue $secretValue | Out-Null
}

Write-Host "`n✅ Key Vault secrets populated successfully!" -ForegroundColor Green
Write-Host "`n⚠️  Don't forget to manually set the PostgreSQL connection string:" -ForegroundColor Yellow
Write-Host "az keyvault secret set --vault-name $keyVaultName --name postgres-connection-string --value 'postgresql://realestate_admin:YOUR_PASSWORD@${postgresFqdn}:5432/${postgresDatabase}?sslmode=require'" -ForegroundColor White

# Output ACR login command
Write-Host "`n🐳 To login to Container Registry:" -ForegroundColor Cyan
Write-Host "az acr login --name $acrName" -ForegroundColor White
Write-Host "or use:" -ForegroundColor Cyan
Write-Host "docker login $acrName.azurecr.io --username $acrName --password '$(ConvertFrom-SecureString -SecureString $secretValue -AsPlainText)'" -ForegroundColor White
