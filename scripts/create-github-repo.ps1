# Create GitHub Repository Script
# This script creates a private GitHub repository using the GitHub API

param(
    [Parameter(Mandatory=$false)]
    [string]$RepoName = "real-estate-analysis-israel",
    
    [Parameter(Mandatory=$true)]
    [string]$GitHubToken,
    
    [Parameter(Mandatory=$false)]
    [string]$Description = "AI-powered real estate investment analysis platform for Israel - Microservices architecture with cost-optimized Azure deployment"
)

$ErrorActionPreference = 'Stop'

Write-Host "Creating GitHub repository: $RepoName" -ForegroundColor Cyan

# GitHub API endpoint
$uri = "https://api.github.com/user/repos"

# Request body
$body = @{
    name = $RepoName
    description = $Description
    private = $true
    auto_init = $false
} | ConvertTo-Json

# Headers
$headers = @{
    "Authorization" = "token $GitHubToken"
    "Accept" = "application/vnd.github.v3+json"
}

try {
    # Create repository
    $response = Invoke-RestMethod -Uri $uri -Method Post -Headers $headers -Body $body -ContentType "application/json"
    
    Write-Host "✓ Repository created successfully!" -ForegroundColor Green
    Write-Host "Repository URL: $($response.html_url)" -ForegroundColor White
    Write-Host "Clone URL: $($response.clone_url)" -ForegroundColor White
    
    # Set git remote
    Write-Host "`nConfiguring git remote..." -ForegroundColor Yellow
    
    # Remove existing origin if it exists
    git remote remove origin 2>$null
    
    # Add new origin
    git remote add origin $response.clone_url
    
    Write-Host "✓ Git remote configured" -ForegroundColor Green
    
    # Output the clone URL for git commands
    return $response.clone_url
    
} catch {
    Write-Host "✗ Failed to create repository" -ForegroundColor Red
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
}
