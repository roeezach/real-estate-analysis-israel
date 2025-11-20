# Local Environment Setup Script for RealEstateIntel
# This script helps set up the local development environment

param(
    [Parameter(Mandatory=$false)]
    [switch]$SkipDocker,
    
    [Parameter(Mandatory=$false)]
    [switch]$SkipDependencies
)

$ErrorActionPreference = 'Stop'

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "RealEstateIntel Local Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Check prerequisites
Write-Host "`n[1/6] Checking prerequisites..." -ForegroundColor Yellow

# Check Docker
if (-not $SkipDocker) {
    Write-Host "Checking Docker Desktop..." -ForegroundColor Gray
    try {
        docker --version | Out-Null
        Write-Host "✓ Docker is installed" -ForegroundColor Green
        
        # Check if Docker is running
        docker ps 2>&1 | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Host "✗ Docker is not running. Please start Docker Desktop." -ForegroundColor Red
            exit 1
        }
        Write-Host "✓ Docker is running" -ForegroundColor Green
    }
    catch {
        Write-Host "✗ Docker is not installed. Please install Docker Desktop." -ForegroundColor Red
        Write-Host "Download from: https://www.docker.com/products/docker-desktop" -ForegroundColor Yellow
        exit 1
    }
}

# Check Python
Write-Host "Checking Python..." -ForegroundColor Gray
try {
    $pythonVersion = python --version 2>&1
    if ($pythonVersion -match "Python 3\.(\d+)") {
        $minorVersion = [int]$matches[1]
        if ($minorVersion -ge 11) {
            Write-Host "✓ Python $pythonVersion is installed" -ForegroundColor Green
        }
        else {
            Write-Host "✗ Python 3.11+ is required. Found: $pythonVersion" -ForegroundColor Red
            exit 1
        }
    }
}
catch {
    Write-Host "✗ Python is not installed. Please install Python 3.11+" -ForegroundColor Red
    Write-Host "Download from: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# Check Node.js
Write-Host "Checking Node.js..." -ForegroundColor Gray
try {
    $nodeVersion = node --version 2>&1
    Write-Host "✓ Node.js $nodeVersion is installed" -ForegroundColor Green
}
catch {
    Write-Host "✗ Node.js is not installed. Please install Node.js 18+" -ForegroundColor Red
    Write-Host "Download from: https://nodejs.org/" -ForegroundColor Yellow
    exit 1
}

# Check .NET SDK
Write-Host "Checking .NET SDK..." -ForegroundColor Gray
try {
    $dotnetVersion = dotnet --version 2>&1
    Write-Host "✓ .NET SDK $dotnetVersion is installed" -ForegroundColor Green
}
catch {
    Write-Host "✗ .NET SDK is not installed. Please install .NET 8 SDK" -ForegroundColor Red
    Write-Host "Download from: https://dotnet.microsoft.com/download" -ForegroundColor Yellow
    exit 1
}

# Create .env file
Write-Host "`n[2/6] Setting up environment variables..." -ForegroundColor Yellow

if (-not (Test-Path ".env")) {
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "✓ Created .env file from template" -ForegroundColor Green
        Write-Host "⚠ Please edit .env and fill in your actual values" -ForegroundColor Yellow
    }
    else {
        Write-Host "✗ .env.example not found" -ForegroundColor Red
        exit 1
    }
}
else {
    Write-Host "✓ .env file already exists" -ForegroundColor Green
}

# Install Python dependencies
if (-not $SkipDependencies) {
    Write-Host "`n[3/6] Installing Python dependencies..." -ForegroundColor Yellow
    
    # Install test dependencies
    Write-Host "Installing test dependencies..." -ForegroundColor Gray
    pip install -r requirements-test.txt --quiet
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Python dependencies installed" -ForegroundColor Green
    }
    else {
        Write-Host "✗ Failed to install Python dependencies" -ForegroundColor Red
        exit 1
    }
    
    # Install Playwright browsers
    Write-Host "Installing Playwright browsers..." -ForegroundColor Gray
    playwright install chromium --quiet
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Playwright browsers installed" -ForegroundColor Green
    }
    else {
        Write-Host "⚠ Failed to install Playwright browsers (optional)" -ForegroundColor Yellow
    }
}

# Start Docker Compose services
if (-not $SkipDocker) {
    Write-Host "`n[4/6] Starting Docker Compose services..." -ForegroundColor Yellow
    
    docker-compose -f docker-compose.test.yml up -d
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Docker Compose services started" -ForegroundColor Green
    }
    else {
        Write-Host "✗ Failed to start Docker Compose services" -ForegroundColor Red
        exit 1
    }
    
    # Wait for services to be healthy
    Write-Host "Waiting for services to be healthy..." -ForegroundColor Gray
    Start-Sleep -Seconds 10
    
    # Check service health
    $services = @("kafka", "redis", "postgres", "chromadb")
    foreach ($service in $services) {
        $health = docker inspect --format='{{.State.Health.Status}}' "conversations-$service-1" 2>&1
        if ($health -eq "healthy" -or $health -eq "") {
            Write-Host "✓ $service is ready" -ForegroundColor Green
        }
        else {
            Write-Host "⚠ $service health: $health" -ForegroundColor Yellow
        }
    }
}

# Create SQLite database directory
Write-Host "`n[5/6] Setting up local database..." -ForegroundColor Yellow

$dbDir = "data"
if (-not (Test-Path $dbDir)) {
    New-Item -ItemType Directory -Path $dbDir | Out-Null
    Write-Host "✓ Created data directory for SQLite" -ForegroundColor Green
}
else {
    Write-Host "✓ Data directory already exists" -ForegroundColor Green
}

# Run initial tests
Write-Host "`n[6/6] Running initial tests..." -ForegroundColor Yellow

Write-Host "Running unit tests..." -ForegroundColor Gray
pytest tests/ -m unit --tb=short -q

if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Unit tests passed" -ForegroundColor Green
}
else {
    Write-Host "⚠ Some unit tests failed (this is OK for initial setup)" -ForegroundColor Yellow
}

# Summary
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nNext steps:" -ForegroundColor Cyan
Write-Host "1. Edit .env file and add your API keys" -ForegroundColor White
Write-Host "2. Run integration tests: pytest tests/integration/ -v" -ForegroundColor White
Write-Host "3. Run browser tests: pytest tests/browser/ -v --headed" -ForegroundColor White
Write-Host "4. Start services locally:" -ForegroundColor White
Write-Host "   - Valuation: cd src/services/valuation-service && uvicorn main:app --port 8000" -ForegroundColor Gray
Write-Host "   - Agent: cd src/services/agent-orchestrator-service && uvicorn main:app --port 8001" -ForegroundColor Gray
Write-Host "   - Frontend: cd src/frontend && npm run dev" -ForegroundColor Gray

Write-Host "`nDocker Compose services:" -ForegroundColor Cyan
Write-Host "- Kafka: localhost:9092" -ForegroundColor White
Write-Host "- Redis: localhost:6379" -ForegroundColor White
Write-Host "- PostgreSQL: localhost:5432" -ForegroundColor White
Write-Host "- ChromaDB: localhost:8000" -ForegroundColor White

Write-Host "`nTo stop Docker services:" -ForegroundColor Cyan
Write-Host "docker-compose -f docker-compose.test.yml down" -ForegroundColor White

Write-Host "`nFor cost-optimized deployment to Azure:" -ForegroundColor Cyan
Write-Host ".\scripts\deploy-to-azure-student.ps1 -OpenAiApiKey 'sk-...' -PostgresAdminPassword 'pass'" -ForegroundColor White
