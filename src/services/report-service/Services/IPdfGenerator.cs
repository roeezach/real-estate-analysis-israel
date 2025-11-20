using RealEstateIntel.ReportService.Models;

namespace RealEstateIntel.ReportService.Services;

public interface IPdfGenerator
{
    Task<byte[]> GenerateInvestmentReportAsync(InvestmentReportRequest request);
}
