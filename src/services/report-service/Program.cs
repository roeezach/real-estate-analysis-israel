using RealEstateIntel.ReportService.Models;
using RealEstateIntel.ReportService.Services;

var builder = WebApplication.CreateBuilder(args);

// Add services
builder.Services.AddControllers();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

builder.Services.AddScoped<IPdfGenerator, PdfGenerator>();

var app = builder.Build();

// Configure the HTTP request pipeline
if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.UseHttpsRedirection();
app.UseAuthorization();
app.MapControllers();

// Health endpoints
app.MapGet("/health", () => Results.Ok(new { status = "healthy", service = "report-service" }));
app.MapGet("/ready", () => Results.Ok(new { status = "ready" }));

app.Run();
