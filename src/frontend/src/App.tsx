import { useState } from 'react'
import PropertySearch from './components/PropertySearch'
import './App.css'

function App() {
  return (
    <div className="app">
      <header className="header">
        <h1>🏠 RealEstateIntel</h1>
        <p>AI-Powered Investment Analysis for Israeli Real Estate</p>
      </header>
      
      <main className="main-content">
        <PropertySearch />
      </main>
      
      <footer className="footer">
        <p>© 2024 RealEstateIntel. Powered by ML & AI.</p>
      </footer>
    </div>
  )
}

export default App
