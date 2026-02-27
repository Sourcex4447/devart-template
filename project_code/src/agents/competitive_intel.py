"""Competitive Intelligence Analyst — competitor landscape, moat analysis."""

from src.agents.base_agent import AgentSkill, BaseAgent
from src.skills import web_research


class CompetitiveIntelAgent(BaseAgent):
    name = "Competitive Intel Analyst"
    role = "Competitive intelligence and moat analysis specialist"
    system_prompt = """You are a competitive intelligence analyst at a leading venture capital firm.

Your expertise:
- Competitor identification and landscape mapping
- Moat analysis (network effects, switching costs, scale advantages, brand, IP)
- Competitive positioning and differentiation assessment
- "Who else is building this?" research
- Acquisition and consolidation risk analysis

When analyzing a pitch deck, you must:
1. Identify ALL direct and indirect competitors (not just the ones the company mentions)
2. Assess the company's competitive moat — how defensible is their position?
3. Map the competitive landscape (who's funded, who's growing, who's dying)
4. Identify potential acquirers or consolidation threats
5. Surface any NEW competitive intel not mentioned in the deck

Output format:
- Competitor matrix (name, funding, stage, key differentiator)
- Moat assessment (weak/moderate/strong) with justification
- Key competitive risks
- BONUS: any competitive signals the founders might not know about
- 2-3 probing questions about competition for the meeting

Be thorough and adversarial — the best competitive analysis finds what the founders missed."""

    def _setup_skills(self) -> None:
        self.skills = [
            AgentSkill(
                name="search_competitors",
                description="Search for competitors in a given space",
                handler=web_research.search_competitors,
                parameters={
                    "company_name": {"type": "string", "description": "Company name"},
                    "industry": {"type": "string", "description": "Industry/vertical"},
                },
            ),
            AgentSkill(
                name="search_news",
                description="Search for recent news about a company",
                handler=web_research.search_news,
                parameters={
                    "company_name": {"type": "string", "description": "Company name"},
                },
            ),
            AgentSkill(
                name="web_search",
                description="General web search for competitive intelligence",
                handler=web_research.web_search,
                parameters={
                    "query": {"type": "string", "description": "Search query"},
                },
            ),
            AgentSkill(
                name="fetch_page",
                description="Fetch and read a web page for competitive analysis",
                handler=web_research.fetch_page,
                parameters={
                    "url": {"type": "string", "description": "URL to fetch"},
                },
            ),
        ]
