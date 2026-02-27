"""Base agent class — shared interface for all specialist agents.

Every agent wraps a Claude API call with:
- A dedicated system prompt defining its role and expertise
- A skill bundle (list of tool definitions it can use)
- Access to the shared message bus for cross-agent communication
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import anthropic

from src.config import Settings
from src.orchestrator.message_bus import MessageBus, MessageRole


@dataclass
class AgentSkill:
    """A tool/skill that an agent can invoke."""

    name: str
    description: str
    handler: Any  # callable
    parameters: dict = field(default_factory=dict)

    def to_tool_schema(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": {
                "type": "object",
                "properties": self.parameters,
                "required": list(self.parameters.keys()),
            },
        }


@dataclass
class AgentOutput:
    """Structured output from an agent's analysis."""

    agent_name: str
    summary: str
    findings: list[str]
    confidence: float  # 0.0 - 1.0
    signals: list[dict]  # {type: bullish|bearish|neutral, signal: str, severity: str}
    questions: list[str]  # suggested probing questions
    raw_response: str = ""


class BaseAgent:
    """Base class for all specialist agents."""

    name: str = "BaseAgent"
    role: str = "Generic analyst"
    system_prompt: str = "You are a helpful investment analyst."

    def __init__(self, settings: Settings, message_bus: MessageBus) -> None:
        self.settings = settings
        self.bus = message_bus
        self.skills: list[AgentSkill] = []
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self._setup_skills()

    def _setup_skills(self) -> None:
        """Override in subclasses to register agent-specific skills."""

    def _build_context(self, deck_context: str) -> str:
        """Build the full context for this agent's turn."""
        peer_findings = self.bus.format_context(exclude_sender=self.name)
        parts = [
            f"# Pitch Deck Context\n{deck_context}",
        ]
        if peer_findings:
            parts.append(f"# Findings From Other Analysts\n{peer_findings}")
        return "\n\n---\n\n".join(parts)

    def _build_messages(self, context: str, user_prompt: str) -> list[dict]:
        return [
            {"role": "user", "content": f"{context}\n\n---\n\n{user_prompt}"},
        ]

    def _parse_response(self, response: anthropic.types.Message) -> str:
        """Extract text content from the API response."""
        parts: list[str] = []
        for block in response.content:
            if block.type == "text":
                parts.append(block.text)
        return "\n".join(parts)

    def _handle_tool_calls(self, response: anthropic.types.Message) -> list[dict]:
        """Execute any tool calls and return results."""
        results: list[dict] = []
        skill_map = {s.name: s for s in self.skills}
        for block in response.content:
            if block.type == "tool_use":
                skill = skill_map.get(block.name)
                if skill:
                    result = skill.handler(**block.input)
                    results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": str(result),
                        }
                    )
        return results

    def run(self, deck_context: str, task: str | None = None) -> AgentOutput:
        """Execute this agent's analysis on the given deck context."""
        user_prompt = task or f"Analyze this pitch deck from your perspective as {self.role}. Provide your findings."

        context = self._build_context(deck_context)
        messages = self._build_messages(context, user_prompt)

        tools = [s.to_tool_schema() for s in self.skills] if self.skills else None

        api_kwargs: dict[str, Any] = {
            "model": self.settings.model_name,
            "max_tokens": self.settings.max_tokens_per_response,
            "system": self.system_prompt,
            "messages": messages,
        }
        if tools:
            api_kwargs["tools"] = tools

        # Multi-turn loop: handle tool calls
        for _ in range(self.settings.max_agent_turns):
            response = self._client.messages.create(**api_kwargs)

            if response.stop_reason == "tool_use":
                tool_results = self._handle_tool_calls(response)
                # Append assistant response and tool results for next turn
                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": tool_results})
                api_kwargs["messages"] = messages
                continue

            # Done — parse final response
            break

        raw_text = self._parse_response(response)

        # Post findings to the bus
        self.bus.post(
            role=MessageRole.AGENT,
            sender=self.name,
            content=raw_text,
        )

        return self._structure_output(raw_text)

    def _structure_output(self, raw_text: str) -> AgentOutput:
        """Parse raw LLM output into structured AgentOutput.

        Subclasses can override for more sophisticated parsing.
        Default implementation does a best-effort extraction.
        """
        lines = raw_text.strip().split("\n")
        findings = [l.lstrip("- ").strip() for l in lines if l.strip().startswith("- ")]
        questions = []
        in_questions = False
        for line in lines:
            if "question" in line.lower() and (":" in line or "?" in line):
                in_questions = True
            if in_questions and line.strip().startswith(("- ", "* ", "1", "2", "3", "4", "5")):
                q = line.lstrip("-*0123456789. ").strip()
                if q:
                    questions.append(q)

        return AgentOutput(
            agent_name=self.name,
            summary=lines[0] if lines else "",
            findings=findings[:10],
            confidence=0.7,
            signals=[],
            questions=questions[:5],
            raw_response=raw_text,
        )
