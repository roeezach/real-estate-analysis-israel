namespace RealEstateIntel.ReportService.Models;

public class InvestmentReportRequest
{
    public string Address { get; set; } = string.Empty;
    public string City { get; set; } = string.Empty;
    public decimal PriceIls { get; set; }
    public ValuationData? Valuation { get; set; }
    public AgentDecision? Decision { get; set; }
    public List<string> LocalContext { get; set; } = new();
}

public class ValuationData
{
    public decimal CurrentValueIls { get; set; }
    public decimal Predicted10YValueIls { get; set; }
    public double Predicted10YIncreasePercent { get; set; }
    public decimal EstimatedMonthlyRentIls { get; set; }
    public double AnnualRentalYieldPercent { get; set; }
    public string InvestmentScore { get; set; } = string.Empty;
    public double ConfidenceScore { get; set; }
}

public class AgentDecision
{
    public string Decision { get; set; } = string.Empty; // Buy, Hold, Pass
    public double Confidence { get; set; }
    public string Reasoning { get; set; } = string.Empty;
    public List<string> Risks { get; set; } = new();
    public List<string> Opportunities { get; set; } = new();
}
