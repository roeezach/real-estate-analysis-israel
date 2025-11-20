using Microsoft.AspNetCore.Mvc;
using RealEstateIntel.ReportService.Models;
using RealEstateIntel.ReportService.Services;

namespace RealEstateIntel.ReportService.Controllers;

[ApiController]
[Route("api/[controller]")]
public class ReportController : ControllerBase
{
    private readonly IPdfGenerator _pdfGenerator;
    private readonly ILogger<ReportController> _logger;

    public ReportController(IPdfGenerator pdfGenerator, ILogger<ReportController> logger)
    {
        _pdfGenerator = pdfGenerator;
        _logger = logger;
    }

    [HttpPost("generate")]
    public async Task<IActionResult> GenerateReport([FromBody] InvestmentReportRequest request)
    {
        try
        {
            _logger.LogInformation("Generating report for {Address}, {City}", request.Address, request.City);

            var pdfBytes = await _pdfGenerator.GenerateInvestmentReportAsync(request);

            var fileName = $"Investment_Report_{request.City}_{DateTime.UtcNow:yyyyMMdd_HHmmss}.pdf";

            return File(pdfBytes, "application/pdf", fileName);
        }
        catch (Exception ex)
        {
            _logger.LogError(ex, "Error generating report");
            return StatusCode(500, new { error = "Failed to generate report", details = ex.Message });
        }
    }
}
