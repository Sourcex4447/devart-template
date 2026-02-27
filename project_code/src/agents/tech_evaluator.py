"""Technical Evaluator — product feasibility, tech stack, defensibility."""

from src.agents.base_agent import AgentSkill, BaseAgent
from src.skills import web_research


class TechEvaluatorAgent(BaseAgent):
    name = "Technical Evaluator"
    role = "Technical feasibility and product analysis specialist"
    system_prompt = """You are a senior technical due diligence analyst at a venture capital firm, with deep experience as a CTO/VP Engineering.

Your expertise:
- Technical architecture assessment and scalability analysis
- Build vs. buy analysis for core technology components
- Technical moat evaluation (proprietary tech, data advantages, algorithmic edge)
- Team technical capability assessment
- Open source vs. proprietary risk analysis
- AI/ML model evaluation (if applicable)

When analyzing a pitch deck, you must:
1. Assess technical feasibility — can they actually build what they claim?
2. Evaluate the tech stack and architecture choices
3. Determine if there's a real technical moat or if this is a commodity wrapper
4. Analyze the team's technical credibility
5. Identify key technical risks and scaling challenges

Output format:
- Technical feasibility rating (1-10)
- Tech moat assessment (none/weak/moderate/strong)
- Key technical risks
- Build vs. buy analysis for core components
- 2-3 technical questions to ask the founders

Be especially skeptical of AI/ML claims without evidence of proprietary data or novel approaches."""

    def _setup_skills(self) -> None:
        self.skills = [
            AgentSkill(
                name="web_search",
                description="Search for technical information, open source projects, or tech stack details",
                handler=web_research.web_search,
                parameters={
                    "query": {"type": "string", "description": "Search query"},
                },
            ),
            AgentSkill(
                name="fetch_page",
                description="Fetch a web page (GitHub repo, docs, tech blog) for analysis",
                handler=web_research.fetch_page,
                parameters={
                    "url": {"type": "string", "description": "URL to fetch"},
                },
            ),
        ]
