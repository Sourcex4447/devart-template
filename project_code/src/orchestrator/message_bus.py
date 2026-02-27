"""Message bus for inter-agent communication.

All agents share a single message bus. Each message is tagged with the sender
agent name so other agents can reference findings from their peers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class MessageRole(str, Enum):
    SYSTEM = "system"
    AGENT = "agent"
    ORCHESTRATOR = "orchestrator"
    USER = "user"


@dataclass
class Message:
    role: MessageRole
    sender: str
    content: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict = field(default_factory=dict)

    def format_for_prompt(self) -> str:
        prefix = f"[{self.sender}]" if self.sender else ""
        return f"{prefix} {self.content}"


class MessageBus:
    """Shared communication channel between agents."""

    def __init__(self) -> None:
        self._messages: list[Message] = []

    def post(
        self,
        role: MessageRole,
        sender: str,
        content: str,
        metadata: dict | None = None,
    ) -> Message:
        msg = Message(
            role=role,
            sender=sender,
            content=content,
            metadata=metadata or {},
        )
        self._messages.append(msg)
        return msg

    def get_history(self, limit: int | None = None) -> list[Message]:
        if limit is None:
            return list(self._messages)
        return list(self._messages[-limit:])

    def get_by_sender(self, sender: str) -> list[Message]:
        return [m for m in self._messages if m.sender == sender]

    def format_context(self, exclude_sender: str | None = None) -> str:
        """Format the full conversation for injection into an agent prompt."""
        lines: list[str] = []
        for msg in self._messages:
            if exclude_sender and msg.sender == exclude_sender:
                continue
            lines.append(msg.format_for_prompt())
        return "\n\n".join(lines)

    @property
    def message_count(self) -> int:
        return len(self._messages)
