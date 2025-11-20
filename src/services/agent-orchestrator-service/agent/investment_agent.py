"""
Investment Agent
Orchestrates property analysis using RAG + MCP tools
LLM used ONLY for synthesis, NOT for numeric predictions
"""
import logging
import os
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)


class InvestmentAgent:
    def __init__(self, rag_service, valuation_tool):
        """Initialize investment agent"""
        self.rag_service = rag_service
        self.valuation_tool = valuation_tool
        
        # Initialize LLM (OpenAI)
        api_key = os.getenv("OPENAI_API_KEY")
        self.llm = ChatOpenAI(
            model="gpt-4",
            temperature=0.2,  # Low temperature for factual analysis
            api_key=api_key
        )
        
        self.system_prompt = """You are an expert real estate investment analyst for the Israeli market.

Your role:
1. Analyze property valuations provided by ML models (DO NOT make your own numeric predictions)
2. Synthesize local context from knowledge base
3. Provide clear investment recommendations with reasoning

Decision criteria:
- "Buy": Strong fundamentals, good valuation, positive local context
- "Hold": Mixed signals, moderate potential, requires monitoring
- "Pass": Poor valuation, negative local context, or high risks

Always provide:
- Clear reasoning based on facts
- Identified risks and opportunities
- Confidence level (0.0-1.0)

Be concise and actionable."""
    
    async def analyze_property(self, property_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze property for investment potential
        
        Workflow:
        1. Call Valuation Service (ML - deterministic)
        2. Query RAG for local context
        3. Synthesize decision with LLM
        """
        logger.info("Starting property analysis workflow...")
        
        # Step 1: Get ML valuation (NO LLM)
        valuation = await self.valuation_tool.get_valuation(property_data)
        
        # Step 2: Query RAG for local context
        city = property_data.get("city", "")
        address = property_data.get("address", "")
        
        context_queries = [
            f"What are the development plans for {city}?",
            f"Public transport infrastructure near {address}, {city}",
            f"School zones and education quality in {city}",
            f"Property tax and municipal rates in {city}"
        ]
        
        local_context = []
        for query in context_queries:
            results = self.rag_service.query(query, top_k=2)
            local_context.extend(results)
        
        # Step 3: Synthesize decision using LLM
        decision = await self._synthesize_decision(
            property_data=property_data,
            valuation=valuation,
            local_context=local_context
        )
        
        return decision
    
    async def _synthesize_decision(
        self,
        property_data: Dict[str, Any],
        valuation: Dict[str, Any],
        local_context: List[str]
    ) -> Dict[str, Any]:
        """
        Use LLM to synthesize investment decision
        LLM does NOT make numeric predictions - it only explains the ML results
        """
        
        # Prepare context for LLM
        context_text = "\n".join([f"- {ctx}" for ctx in local_context])
        
        prompt = f"""Analyze this property investment opportunity:

**Property Details:**
- Address: {property_data.get('address')}
- City: {property_data.get('city')}
- Listing Price: {property_data.get('price_ils'):,.0f} ILS
- Size: {property_data.get('size_sqm')} sqm
- Rooms: {property_data.get('rooms')}

**ML Valuation Results (from deterministic model):**
- Fair Market Value: {valuation.get('current_value_ils', 0):,.0f} ILS
- 10-Year Predicted Value: {valuation.get('predicted_10y_value_ils', 0):,.0f} ILS
- Predicted Growth: {valuation.get('predicted_10y_increase_percent', 0):.1f}%
- Estimated Monthly Rent: {valuation.get('estimated_monthly_rent_ils', 0):,.0f} ILS
- Annual Rental Yield: {valuation.get('annual_rental_yield_percent', 0):.2f}%
- Investment Score: {valuation.get('investment_score')}

**Local Context (from knowledge base):**
{context_text}

Provide your investment recommendation in the following JSON format:
{{
    "decision": "Buy|Hold|Pass",
    "confidence": 0.0-1.0,
    "reasoning": "2-3 sentence explanation",
    "risks": ["risk1", "risk2"],
    "opportunities": ["opp1", "opp2"]
}}"""

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]
        
        response = self.llm.invoke(messages)
        
        # Parse LLM response
        import json
        try:
            decision_data = json.loads(response.content)
        except json.JSONDecodeError:
            # Fallback if LLM doesn't return valid JSON
            decision_data = {
                "decision": "Hold",
                "confidence": 0.5,
                "reasoning": response.content[:200],
                "risks": ["Unable to parse detailed analysis"],
                "opportunities": []
            }
        
        # Combine with valuation data
        return {
            **decision_data,
            "valuation_summary": valuation,
            "local_context": local_context[:5]  # Top 5 context items
        }
    
    async def compare_cities(self, cities: List[str]) -> Dict[str, Any]:
        """
        Compare multiple cities for investment
        Queries RAG for each city and synthesizes comparison
        """
        logger.info(f"Comparing cities: {cities}")
        
        city_contexts = {}
        for city in cities:
            results = self.rag_service.query(
                f"Investment outlook and market trends in {city}",
                top_k=3
            )
            city_contexts[city] = results
        
        # Synthesize comparison with LLM
        context_summary = "\n\n".join([
            f"**{city}:**\n" + "\n".join([f"- {r}" for r in ctx])
            for city, ctx in city_contexts.items()
        ])
        
        prompt = f"""Compare these Israeli cities for real estate investment:

{context_summary}

Provide a comparative analysis ranking the cities and explaining the key differentiators."""

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt)
        ]
        
        response = self.llm.invoke(messages)
        
        return {
            "cities": cities,
            "analysis": response.content,
            "context": city_contexts
        }
