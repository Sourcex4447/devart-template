"""Configuration and settings for the investment analyst agent system."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    anthropic_api_key: str = field(
        default_factory=lambda: os.environ.get("ANTHROPIC_API_KEY", "")
    )
    tavily_api_key: str = field(
        default_factory=lambda: os.environ.get("TAVILY_API_KEY", "")
    )
    model_name: str = field(
        default_factory=lambda: os.environ.get("MODEL_NAME", "claude-sonnet-4-6")
    )
    max_budget_per_run: float = field(
        default_factory=lambda: float(os.environ.get("MAX_BUDGET_PER_RUN", "1.00"))
    )
    max_agent_turns: int = 3
    max_tokens_per_response: int = 4096

    def validate(self) -> None:
        if not self.anthropic_api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY is required. Set it in .env or as an environment variable."
            )


def get_settings() -> Settings:
    settings = Settings()
    settings.validate()
    return settings
