# Report Service

## Overview
.NET 8 service for generating professional PDF investment reports using QuestPDF.

## Features
- **PDF Generation**: Professional investment report templates
- **QuestPDF**: High-quality PDF rendering
- **Color-coded Decisions**: Buy (Green), Hold (Orange), Pass (Red)
- **Comprehensive Reports**: Valuation, decision, risks, opportunities, local context
- **REST API**: Simple HTTP endpoint

## Technology Stack
- **.NET 8.0**
- **ASP.NET Core**: Web API
- **QuestPDF**: PDF generation library

## Configuration
No environment variables required for basic operation.

## Running Locally

### Build
```bash
dotnet build
```

### Run
```bash
dotnet run
```

Service runs on `http://localhost:8080`

### Run Tests
```bash
dotnet test
```

## Docker

### Build Image
```bash
docker build -t report-service .
```

### Run Container
```bash
docker run -p 8080:8080 report-service
```

## API Endpoints

### Generate Report
```bash
POST /api/report/generate
Content-Type: application/json

{
  "address": "Rothschild 45",
  "city": "Tel Aviv",
  "priceIls": 2500000,
  "valuation": {
    "currentValueIls": 2600000,
    "predicted10YValueIls": 3800000,
    "predicted10YIncreasePercent": 46.2,
    "estimatedMonthlyRentIls": 9500,
    "annualRentalYieldPercent": 4.38,
    "investmentScore": "Good",
    "confidenceScore": 0.85
  },
  "decision": {
    "decision": "Buy",
    "confidence": 0.85,
    "reasoning": "Strong fundamentals...",
    "risks": ["High property tax"],
    "opportunities": ["Metro proximity"]
  },
  "localContext": [
    "Metro construction planned",
    "Property tax: 10000 ILS/year"
  ]
}
```

**Response**: PDF file download

## Report Sections

### 1. Property Details
- Address, City, Listing Price

### 2. Valuation Analysis
- Fair Market Value
- 10-Year Projected Value
- Expected Growth %
- Annual Rental Yield
- Investment Score
- Estimated Monthly Rent

### 3. Investment Recommendation
- **Decision**: Buy/Hold/Pass (color-coded)
- **Confidence**: Percentage
- **Reasoning**: 2-3 sentence explanation
- **Opportunities**: Bulleted list
- **Risks**: Bulleted list

### 4. Local Market Context
- Infrastructure developments
- Tax information
- Transport access
- Education facilities

## PDF Styling
- **Colors**: Blue headers, Green/Orange/Red decisions
- **Layout**: Professional A4 format
- **Typography**: Clean, readable fonts
- **Branding**: RealEstateIntel header

## Code Quality
- **Async/await**: Consistent async patterns
- **Dependency Injection**: Proper DI usage
- **XML Documentation**: All public APIs documented
- **Error Handling**: Graceful error responses

## Health Endpoints

### Health Check
```bash
GET /health
```

### Readiness Check
```bash
GET /ready
```

## Development

### Adding New Sections
1. Update `InvestmentReportRequest` model
2. Modify `PdfGenerator.GenerateInvestmentReportAsync()`
3. Add new section method
4. Update tests

### Customizing Design
Edit `PdfGenerator.cs`:
- Modify color schemes
- Adjust layouts
- Add charts/graphs
- Include logos
