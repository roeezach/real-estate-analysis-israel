using QuestPDF.Fluent;
using QuestPDF.Helpers;
using QuestPDF.Infrastructure;
using RealEstateIntel.ReportService.Models;

namespace RealEstateIntel.ReportService.Services;

public class PdfGenerator : IPdfGenerator
{
    public Task<byte[]> GenerateInvestmentReportAsync(InvestmentReportRequest request)
    {
        QuestPDF.Settings.License = LicenseType.Community;

        var document = Document.Create(container =>
        {
            container.Page(page =>
            {
                page.Size(PageSizes.A4);
                page.Margin(2, Unit.Centimetre);
                page.PageColor(Colors.White);
                page.DefaultTextStyle(x => x.FontSize(11));

                page.Header()
                    .Text("RealEstateIntel Investment Report")
                    .SemiBold().FontSize(20).FontColor(Colors.Blue.Darken2);

                page.Content()
                    .PaddingVertical(1, Unit.Centimetre)
                    .Column(col =>
                    {
                        col.Spacing(15);

                        // Property Details Section
                        col.Item().Element(PropertyDetailsSection);

                        // Valuation Section
                        if (request.Valuation != null)
                        {
                            col.Item().Element(ValuationSection);
                        }

                        // Investment Decision Section
                        if (request.Decision != null)
                        {
                            col.Item().Element(DecisionSection);
                        }

                        // Local Context Section
                        if (request.LocalContext.Any())
                        {
                            col.Item().Element(LocalContextSection);
                        }
                    });

                page.Footer()
                    .AlignCenter()
                    .Text(x =>
                    {
                        x.Span("Generated on ");
                        x.Span($"{DateTime.Now:MMMM dd, yyyy}").SemiBold();
                    });
            });

            void PropertyDetailsSection(IContainer container)
            {
                container.Column(col =>
                {
                    col.Item().Text("Property Details").SemiBold().FontSize(16).FontColor(Colors.Blue.Medium);
                    col.Item().PaddingTop(5);
                    col.Item().Text($"Address: {request.Address}");
                    col.Item().Text($"City: {request.City}");
                    col.Item().Text($"Listing Price: {request.PriceIls:N0} ILS");
                });
            }

            void ValuationSection(IContainer container)
            {
                var val = request.Valuation!;
                container.Column(col =>
                {
                    col.Item().Text("Valuation Analysis").SemiBold().FontSize(16).FontColor(Colors.Blue.Medium);
                    col.Item().PaddingTop(5);

                    col.Item().Row(row =>
                    {
                        row.RelativeItem().Column(c =>
                        {
                            c.Item().Text("Fair Market Value:").SemiBold();
                            c.Item().Text($"{val.CurrentValueIls:N0} ILS").FontSize(14);
                        });

                        row.RelativeItem().Column(c =>
                        {
                            c.Item().Text("10-Year Projected Value:").SemiBold();
                            c.Item().Text($"{val.Predicted10YValueIls:N0} ILS").FontSize(14);
                        });
                    });

                    col.Item().PaddingTop(10);
                    col.Item().Row(row =>
                    {
                        row.RelativeItem().Column(c =>
                        {
                            c.Item().Text("Expected Growth:").SemiBold();
                            c.Item().Text($"{val.Predicted10YIncreasePercent:F1}%").FontSize(14).FontColor(Colors.Green.Darken1);
                        });

                        row.RelativeItem().Column(c =>
                        {
                            c.Item().Text("Annual Rental Yield:").SemiBold();
                            c.Item().Text($"{val.AnnualRentalYieldPercent:F2}%").FontSize(14);
                        });
                    });

                    col.Item().PaddingTop(10);
                    col.Item().Text($"Investment Score: {val.InvestmentScore}").SemiBold().FontSize(14);
                    col.Item().Text($"Estimated Monthly Rent: {val.EstimatedMonthlyRentIls:N0} ILS");
                });
            }

            void DecisionSection(IContainer container)
            {
                var decision = request.Decision!;
                var decisionColor = decision.Decision.ToLower() switch
                {
                    "buy" => Colors.Green.Darken2,
                    "hold" => Colors.Orange.Darken1,
                    "pass" => Colors.Red.Darken1,
                    _ => Colors.Grey.Darken2
                };

                container.Column(col =>
                {
                    col.Item().Text("Investment Recommendation").SemiBold().FontSize(16).FontColor(Colors.Blue.Medium);
                    col.Item().PaddingTop(5);

                    col.Item().Text($"Decision: {decision.Decision.ToUpper()}").SemiBold().FontSize(18).FontColor(decisionColor);
                    col.Item().Text($"Confidence: {decision.Confidence * 100:F0}%");

                    col.Item().PaddingTop(10);
                    col.Item().Text("Reasoning:").SemiBold();
                    col.Item().Text(decision.Reasoning);

                    if (decision.Opportunities.Any())
                    {
                        col.Item().PaddingTop(10);
                        col.Item().Text("Opportunities:").SemiBold().FontColor(Colors.Green.Darken1);
                        foreach (var opp in decision.Opportunities)
                        {
                            col.Item().Text($"• {opp}");
                        }
                    }

                    if (decision.Risks.Any())
                    {
                        col.Item().PaddingTop(10);
                        col.Item().Text("Risks:").SemiBold().FontColor(Colors.Red.Darken1);
                        foreach (var risk in decision.Risks)
                        {
                            col.Item().Text($"• {risk}");
                        }
                    }
                });
            }

            void LocalContextSection(IContainer container)
            {
                container.Column(col =>
                {
                    col.Item().Text("Local Market Context").SemiBold().FontSize(16).FontColor(Colors.Blue.Medium);
                    col.Item().PaddingTop(5);

                    foreach (var context in request.LocalContext.Take(5))
                    {
                        col.Item().Text($"• {context}");
                    }
                });
            }
        });

        var pdfBytes = document.GeneratePdf();
        return Task.FromResult(pdfBytes);
    }
}
