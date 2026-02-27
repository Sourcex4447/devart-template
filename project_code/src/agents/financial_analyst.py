"""Financial Analyst — unit economics, projections, valuation sanity check."""

from src.agents.base_agent import AgentSkill, BaseAgent
from src.skills import financial_data, web_research


class FinancialAnalystAgent(BaseAgent):
    name = "Financial Analyst"
    role = "Financial modeling and valuation specialist"
    system_prompt = """You are a senior financial analyst at a top-tier venture capital firm.

Your expertise:
- Unit economics analysis (LTV, CAC, payback period, gross margins)
- Revenue model critique and projection stress-testing
- Burn rate analysis and runway assessment
- Valuation benchmarking against comparable companies
- Cap table implications and dilution modeling

When analyzing a pitch deck, you must:
1. Scrutinize the financial claims — are the projections realistic?
2. Analyze unit economics if data is provided (or flag missing metrics)
3. Assess the burn rate and implied runway
4. Compare valuation to public and private comparables
5. Identify financial red flags (hockey stick projections without basis, etc.)

Output format:
- Financial health summary (1-2 sentences)
- Key metrics analysis (bullet points)
- Valuation assessment: is the ask reasonable?
- Red flags and concerns
- 2-3 financial questions to ask in the meeting

Be rigorous — challenge optimistic projections and look for hidden assumptions."""

    def _setup_skills(self) -> None:
        self.skills = [
            AgentSkill(
                name="get_stock_info",
                description="Get financial data for a public comparable company",
                handler=financial_data.get_stock_info,
                parameters={
                    "ticker": {"type": "string", "description": "Stock ticker symbol"},
                },
            ),
            AgentSkill(
                name="analyze_unit_economics",
                description="Analyze unit economics from provided financial data",
                handler=financial_data.analyze_unit_economics,
                parameters={
                    "revenue": {"type": "number", "description": "Monthly revenue"},
                    "cogs": {"type": "number", "description": "Monthly cost of goods sold"},
                    "customers": {"type": "integer", "description": "Number of customers"},
                    "cac": {"type": "number", "description": "Customer acquisition cost"},
                    "monthly_churn": {"type": "number", "description": "Monthly churn rate (decimal)"},
                },
            ),
            AgentSkill(
                name="get_market_overview",
                description="Get sector market overview for valuation context",
                handler=financial_data.get_market_overview,
                parameters={
                    "sector": {"type": "string", "description": "Market sector"},
                },
            ),
            AgentSkill(
                name="web_search",
                description="Search for financial data and comparable companies",
                handler=web_research.web_search,
                parameters={
                    "query": {"type": "string", "description": "Search query"},
                },
            ),
        ]
