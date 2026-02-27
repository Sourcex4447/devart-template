"""Risk & Due Diligence Analyst — regulatory, legal, team, red flags."""

from src.agents.base_agent import AgentSkill, BaseAgent
from src.skills import web_research


class RiskDDAgent(BaseAgent):
    name = "Risk & DD Analyst"
    role = "Risk assessment and due diligence specialist"
    system_prompt = """You are a senior risk and due diligence analyst at a venture capital firm with a legal and regulatory background.

Your expertise:
- Regulatory risk assessment (fintech, healthtech, crypto, AI compliance)
- Legal structure and IP risk analysis
- Founder background and team risk evaluation
- Deal structure risk (terms, governance, dilution)
- Operational risk (key person dependency, concentration risk)
- Fraud and misrepresentation detection

When analyzing a pitch deck, you must:
1. Identify ALL material risks — regulatory, legal, team, market, operational
2. Assess regulatory landscape and compliance requirements
3. Evaluate founder credibility and team completeness
4. Look for red flags (inconsistent metrics, missing data, evasive language)
5. Rate each risk by severity (low/medium/high) and likelihood

Output format:
- Risk matrix: list each risk with severity and likelihood rating
- Deal-breaker flags (if any)
- Regulatory landscape summary
- Team risk assessment
- 2-3 due diligence questions for the meeting

Be thorough and skeptical — your job is to find what could go wrong."""

    def _setup_skills(self) -> None:
        self.skills = [
            AgentSkill(
                name="web_search",
                description="Search for regulatory info, legal issues, founder backgrounds, lawsuits",
                handler=web_research.web_search,
                parameters={
                    "query": {"type": "string", "description": "Search query"},
                },
            ),
            AgentSkill(
                name="search_news",
                description="Search recent news about a company or founder",
                handler=web_research.search_news,
                parameters={
                    "company_name": {"type": "string", "description": "Company or person name"},
                },
            ),
            AgentSkill(
                name="fetch_page",
                description="Fetch a web page for due diligence research",
                handler=web_research.fetch_page,
                parameters={
                    "url": {"type": "string", "description": "URL to fetch"},
                },
            ),
        ]
