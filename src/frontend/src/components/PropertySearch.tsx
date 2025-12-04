import { useState } from 'react'
import axios from 'axios'
import './PropertySearch.css'

interface AnalysisResult {
  decision: string
  confidence: number
  reasoning: string
  valuation_summary: {
    current_value_ils: number
    predicted_10y_value_ils: number
    predicted_10y_increase_percent: number
    estimated_monthly_rent_ils: number
    annual_rental_yield_percent: number
    investment_score: string
  }
  risks: string[]
  opportunities: string[]
}

function PropertySearch() {
  const [address, setAddress] = useState('')
  const [city, setCity] = useState('')
  const [price, setPrice] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [error, setError] = useState('')

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    setResult(null)

    try {
      // Use environment variable for API URL or default to localhost proxy (dev)
      const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || '/api';

      const response = await axios.post(`${apiBaseUrl}/agent/analyze`, {
        address,
        city,
        price_ils: parseFloat(price),
        size_sqm: 90, // Default values
        rooms: 3,
        floor: 2,
        year_built: 2015
      })

      setResult(response.data)
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Analysis failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleDownloadReport = async () => {
    if (!result) return

    try {
      // Use environment variable for Report Service URL
      // Fallback to localhost:8080 for local development if not set
      const reportServiceUrl = import.meta.env.VITE_REPORT_SERVICE_URL || 'http://localhost:8080';

      const response = await axios.post(
        `${reportServiceUrl}/api/report/generate`,
        {
          address,
          city,
          priceIls: parseFloat(price),
          valuation: {
            currentValueIls: result.valuation_summary.current_value_ils,
            predicted10YValueIls: result.valuation_summary.predicted_10y_value_ils,
            predicted10YIncreasePercent: result.valuation_summary.predicted_10y_increase_percent,
            estimatedMonthlyRentIls: result.valuation_summary.estimated_monthly_rent_ils,
            annualRentalYieldPercent: result.valuation_summary.annual_rental_yield_percent,
            investmentScore: result.valuation_summary.investment_score,
            confidenceScore: result.confidence
          },
          decision: {
            decision: result.decision,
            confidence: result.confidence,
            reasoning: result.reasoning,
            risks: result.risks,
            opportunities: result.opportunities
          }
        },
        { responseType: 'blob' }
      )

      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `Investment_Report_${city}.pdf`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (err) {
      alert('Failed to download report')
    }
  }

  const getDecisionColor = (decision: string) => {
    const colors = {
      Buy: '#10b981',
      Hold: '#f59e0b',
      Pass: '#ef4444'
    }
    return colors[decision as keyof typeof colors] || '#6b7280'
  }

  return (
    <div className="property-search">
      <div className="search-card">
        <h2>Analyze Property Investment</h2>
        
        <form onSubmit={handleAnalyze}>
          <div className="form-group">
            <label>City</label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="Tel Aviv, Haifa, Jerusalem..."
              required
            />
          </div>

          <div className="form-group">
            <label>Address</label>
            <input
              type="text"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="Full address"
              required
            />
          </div>

          <div className="form-group">
            <label>Listing Price (ILS)</label>
            <input
              type="number"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder="2500000"
              required
            />
          </div>

          <button type="submit" disabled={loading} className="btn-primary">
            {loading ? 'Analyzing...' : 'Analyze Investment'}
          </button>
        </form>

        {error && (
          <div className="alert alert-error">
            {error}
          </div>
        )}
      </div>

      {result && (
        <div className="results-card">
          <div className="decision-header" style={{ borderColor: getDecisionColor(result.decision) }}>
            <h2>Investment Decision: <span style={{ color: getDecisionColor(result.decision) }}>{result.decision}</span></h2>
            <p className="confidence">Confidence: {(result.confidence * 100).toFixed(0)}%</p>
          </div>

          <div className="section">
            <h3>Reasoning</h3>
            <p>{result.reasoning}</p>
          </div>

          <div className="section">
            <h3>Valuation Summary</h3>
            <div className="metrics-grid">
              <div className="metric">
                <span className="metric-label">Fair Value</span>
                <span className="metric-value">{result.valuation_summary.current_value_ils.toLocaleString()} ILS</span>
              </div>
              <div className="metric">
                <span className="metric-label">10Y Projected</span>
                <span className="metric-value">{result.valuation_summary.predicted_10y_value_ils.toLocaleString()} ILS</span>
              </div>
              <div className="metric">
                <span className="metric-label">Growth</span>
                <span className="metric-value">{result.valuation_summary.predicted_10y_increase_percent.toFixed(1)}%</span>
              </div>
              <div className="metric">
                <span className="metric-label">Rental Yield</span>
                <span className="metric-value">{result.valuation_summary.annual_rental_yield_percent.toFixed(2)}%</span>
              </div>
            </div>
          </div>

          {result.opportunities.length > 0 && (
            <div className="section">
              <h3 style={{ color: '#10b981' }}>Opportunities</h3>
              <ul>
                {result.opportunities.map((opp, idx) => (
                  <li key={idx}>{opp}</li>
                ))}
              </ul>
            </div>
          )}

          {result.risks.length > 0 && (
            <div className="section">
              <h3 style={{ color: '#ef4444' }}>Risks</h3>
              <ul>
                {result.risks.map((risk, idx) => (
                  <li key={idx}>{risk}</li>
                ))}
              </ul>
            </div>
          )}

          <button onClick={handleDownloadReport} className="btn-secondary">
            📥 Download PDF Report
          </button>
        </div>
      )}
    </div>
  )
}

export default PropertySearch
