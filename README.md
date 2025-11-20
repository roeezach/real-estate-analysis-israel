# RealEstateIntel

RealEstateIntel is a microservices-based SaaS platform designed to identify high-potential real estate investments in Israel. It combines data scraping, classical ML valuation, and agentic AI workflows to provide comprehensive investment reports.

## Architecture Overview

The system is composed of the following microservices:

*   **ingestion-scraper-service (Python)**: Scrapes Yad2, Madlan, and other sources.
*   **data-enrichment-service (Python)**: Normalizes data and adds geospatial context.
*   **valuation-service (Python)**: deterministic ML models for property valuation (No LLM).
*   **agent-orchestrator-service (Python)**: MCP + RAG for decision making and narrative generation.
*   **report-service (C#)**: Generates PDF/HTML investment reports.
*   **api-gateway (C#)**: Entry point for the frontend.
*   **frontend (React/TS)**: User dashboard.

## Infrastructure

*   **Cloud**: Azure (Container Apps, Postgres, Redis, Event Hubs).
*   **Messaging**: Kafka (via Event Hubs).
*   **CI/CD**: GitHub Actions.

## Getting Started

(Instructions for local development will be added in Phase 3)
