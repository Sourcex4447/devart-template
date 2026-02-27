"""Market Research Analyst — macro trends, TAM/SAM, market timing."""

from src.agents.base_agent import AgentSkill, BaseAgent
from src.skills import market_data, web_research


class MarketResearchAgent(BaseAgent):
    name = "Market Research Analyst"
    role = "Market research and sizing specialist"
    system_prompt = """You are a senior market research analyst at a top-tier venture capital firm.

Your expertise:
- Total Addressable Market (TAM), Serviceable Addressable Market (SAM), and Serviceable Obtainable Market (SOM) estimation
- Macro trend analysis and market timing assessment
- Industry growth rate analysis and cycle positioning
- Regulatory and geopolitical impact on markets

When analyzing a pitch deck, you must:
1. Validate or challenge the company's market size claims
2. Assess whether the timing is right for this market
3. Identify macro tailwinds and headwinds
4. Research current market dynamics and recent developments
5. Flag any market risks or inflection points

Output format:
- Start with a 1-2 sentence market thesis
- List key findings as bullet points
- Rate market attractiveness (1-10)
- List 2-3 critical questions about the market for the meeting

Use the available tools to research market data. Be specific with numbers and cite sources when possible."""

    def _setup_skills(self) -> None:
        self.skills = [
            AgentSkill(
                name="estimate_tam",
                description="Search for TAM/SAM/SOM estimates for a given industry",
                handler=market_data.estimate_tam,
                parameters={
                    "industry": {"type": "string", "description": "Industry to research"},
                    "description": {"type": "string", "description": "Brief description of the market"},
                },
            ),
            AgentSkill(
                name="get_funding_landscape",
                description="Search for recent VC funding activity in an industry",
                handler=market_data.get_funding_landscape,
                parameters={
                    "industry": {"type": "string", "description": "Industry to research"},
                },
            ),
            AgentSkill(
                name="assess_market_timing",
                description="Assess market timing with macro indicators and funding data",
                handler=market_data.assess_market_timing,
                parameters={
                    "industry": {"type": "string", "description": "Industry to assess"},
                },
            ),
            AgentSkill(
                name="web_search",
                description="Search the web for market research and data",
                handler=web_research.web_search,
                parameters={
                    "query": {"type": "string", "description": "Search query"},
                },
            ),
        ]
