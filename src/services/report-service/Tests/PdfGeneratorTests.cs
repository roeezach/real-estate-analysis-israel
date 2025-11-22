using Xunit;
using Moq;
using FluentAssertions;
using RealEstateIntel.ReportService.Services;
using RealEstateIntel.ReportService.Models;
using System.Collections.Generic;
using System.Threading.Tasks;

namespace RealEstateIntel.ReportService.Tests
{
    public class PdfGeneratorTests
    {
        private readonly PdfGenerator _pdfGenerator;

        public PdfGeneratorTests()
        {
            _pdfGenerator = new PdfGenerator();
        }

        [Fact]
        public async Task GenerateInvestmentReportAsync_ReturnsValidPdf()
        {
            // Arrange
            var request = new InvestmentReportRequest
            {
                Address = "Rothschild 45",
                City = "Tel Aviv",
                PriceIls = 2500000,
                Valuation = new ValuationData
                {
                    CurrentValueIls = 2600000,
                    Predicted10YValueIls = 3800000,
                    Predicted10YIncreasePercent = 46.2,
                    EstimatedMonthlyRentIls = 9500,
                    AnnualRentalYieldPercent = 4.38,
                    InvestmentScore = "Good",
                    ConfidenceScore = 0.85
                },
                Decision = new AgentDecision
                {
                    Decision = "Buy",
                    Confidence = 0.85,
                    Reasoning = "Strong fundamentals with metro construction",
                    Risks = new List<string> { "High property tax" },
                    Opportunities = new List<string> { "Metro proximity", "Tech hub growth" }
                },
                LocalContext = new List<string>
                {
                    "Metro construction planned for 2025-2030",
                    "Property tax averages 10000 ILS annually"
                }
            };

            // Act
            var pdfBytes = await _pdfGenerator.GenerateInvestmentReportAsync(request);

            // Assert
            pdfBytes.Should().NotBeNull();
            pdfBytes.Length.Should().BeGreaterThan(0);
            
            // PDF magic number check (%PDF)
            pdfBytes[0].Should().Be(0x25); // %
            pdfBytes[1].Should().Be(0x50); // P
            pdfBytes[2].Should().Be(0x44); // D
            pdfBytes[3].Should().Be(0x46); // F
        }

        [Fact]
        public async Task GenerateInvestmentReportAsync_WithMinimalData_ReturnsValidPdf()
        {
            // Arrange
            var request = new InvestmentReportRequest
            {
                Address = "Test Address",
                City = "Test City",
                PriceIls = 1000000
            };

            // Act
            var pdfBytes = await _pdfGenerator.GenerateInvestmentReportAsync(request);

            // Assert
            pdfBytes.Should().NotBeNull();
            pdfBytes.Length.Should().BeGreaterThan(0);
        }

        [Theory]
        [InlineData("Buy")]
        [InlineData("Hold")]
        [InlineData("Pass")]
        public async Task GenerateInvestmentReportAsync_WithDifferentDecisions_ReturnsValidPdf(string decision)
        {
            // Arrange
            var request = new InvestmentReportRequest
            {
                Address = "Test",
                City = "Test",
                PriceIls = 1000000,
                Decision = new AgentDecision
                {
                    Decision = decision,
                    Confidence = 0.8,
                    Reasoning = "Test reasoning"
                }
            };

            // Act
            var pdfBytes = await _pdfGenerator.GenerateInvestmentReportAsync(request);

            // Assert
            pdfBytes.Should().NotBeNull();
            pdfBytes.Length.Should().BeGreaterThan(0);
        }
    }
}
