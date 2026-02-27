"""Group Chat Orchestrator — runs the multi-agent analysis pipeline.

Pipeline phases:
  Phase 1 (Ingest):    Parse the pitch deck into structured context
  Phase 2 (Analysis):  Run all analyst agents (can run in parallel rounds)
  Phase 3 (Synthesis): Meeting Prep Coordinator synthesizes all findings
"""

from __future__ import annotations

import concurrent.futures
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.spinner import Spinner
from rich.table import Table

from src.agents.base_agent import AgentOutput, BaseAgent
from src.orchestrator.message_bus import MessageBus, MessageRole

if TYPE_CHECKING:
    from src.config import Settings


@dataclass
class AnalysisResult:
    """Complete result from a full analysis run."""

    deck_summary: str
    agent_outputs: dict[str, AgentOutput]
    meeting_prep: AgentOutput | None
    raw_bus: MessageBus

    @property
    def all_signals(self) -> list[dict]:
        signals = []
        for output in self.agent_outputs.values():
            signals.extend(output.signals)
        return signals

    @property
    def all_questions(self) -> list[str]:
        questions = []
        for output in self.agent_outputs.values():
            questions.extend(output.questions)
        if self.meeting_prep:
            questions.extend(self.meeting_prep.questions)
        return questions


class GroupChatOrchestrator:
    """Orchestrates the multi-agent investment analysis pipeline."""

    def __init__(
        self,
        settings: Settings,
        analysts: list[BaseAgent],
        synthesizer: BaseAgent,
        console: Console | None = None,
    ) -> None:
        self.settings = settings
        self.analysts = analysts
        self.synthesizer = synthesizer
        self.bus = MessageBus()
        self.console = console or Console()

        # Wire all agents to the shared bus
        for agent in self.analysts:
            agent.bus = self.bus
        self.synthesizer.bus = self.bus

    def _log(self, message: str, style: str = "bold cyan") -> None:
        self.console.print(f"  {message}", style=style)

    def run(self, deck_context: str, parallel: bool = True) -> AnalysisResult:
        """Execute the full 3-phase analysis pipeline."""

        # --- Phase 1: Ingest ---
        self.console.print(
            Panel("Phase 1: Deck Ingestion", style="bold green", expand=False)
        )
        self.bus.post(
            role=MessageRole.ORCHESTRATOR,
            sender="Orchestrator",
            content=f"New pitch deck submitted for analysis.\n\n{deck_context[:500]}...",
        )
        self._log(f"Deck context loaded ({len(deck_context)} chars)")

        # --- Phase 2: Analysis ---
        self.console.print(
            Panel("Phase 2: Analyst Deep Dive", style="bold yellow", expand=False)
        )
        agent_outputs: dict[str, AgentOutput] = {}

        if parallel:
            agent_outputs = self._run_analysts_parallel(deck_context)
        else:
            agent_outputs = self._run_analysts_sequential(deck_context)

        # Show summary table
        self._print_agent_summary(agent_outputs)

        # --- Phase 3: Synthesis ---
        self.console.print(
            Panel("Phase 3: Meeting Prep Synthesis", style="bold magenta", expand=False)
        )
        self._log(f"Running {self.synthesizer.name}...")

        synthesis_task = (
            "Synthesize all analyst findings into a comprehensive pitch meeting prep brief. "
            "Include: executive summary, key bullish/bearish signals, critical questions to ask, "
            "red flags, competitive threats, and any BONUS intel surfaced that wasn't in the deck."
        )
        meeting_prep = self.synthesizer.run(deck_context, task=synthesis_task)
        self._log(f"{self.synthesizer.name} complete", style="bold green")

        return AnalysisResult(
            deck_summary=deck_context[:1000],
            agent_outputs=agent_outputs,
            meeting_prep=meeting_prep,
            raw_bus=self.bus,
        )

    def _run_analysts_parallel(self, deck_context: str) -> dict[str, AgentOutput]:
        """Run all analyst agents concurrently."""
        outputs: dict[str, AgentOutput] = {}

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=len(self.analysts)
        ) as executor:
            future_to_agent = {
                executor.submit(agent.run, deck_context): agent
                for agent in self.analysts
            }

            for future in concurrent.futures.as_completed(future_to_agent):
                agent = future_to_agent[future]
                try:
                    output = future.result()
                    outputs[agent.name] = output
                    self._log(f"{agent.name} complete ({len(output.findings)} findings)")
                except Exception as e:
                    self._log(f"{agent.name} FAILED: {e}", style="bold red")
                    outputs[agent.name] = AgentOutput(
                        agent_name=agent.name,
                        summary=f"Error: {e}",
                        findings=[],
                        confidence=0.0,
                        signals=[],
                        questions=[],
                        raw_response=str(e),
                    )

        return outputs

    def _run_analysts_sequential(self, deck_context: str) -> dict[str, AgentOutput]:
        """Run analyst agents one at a time (useful for debugging or cross-referencing)."""
        outputs: dict[str, AgentOutput] = {}
        for agent in self.analysts:
            self._log(f"Running {agent.name}...")
            try:
                output = agent.run(deck_context)
                outputs[agent.name] = output
                self._log(f"{agent.name} complete ({len(output.findings)} findings)")
            except Exception as e:
                self._log(f"{agent.name} FAILED: {e}", style="bold red")
                outputs[agent.name] = AgentOutput(
                    agent_name=agent.name,
                    summary=f"Error: {e}",
                    findings=[],
                    confidence=0.0,
                    signals=[],
                    questions=[],
                    raw_response=str(e),
                )
        return outputs

    def _print_agent_summary(self, outputs: dict[str, AgentOutput]) -> None:
        table = Table(title="Analyst Summary", show_lines=True)
        table.add_column("Agent", style="bold")
        table.add_column("Findings", justify="center")
        table.add_column("Questions", justify="center")
        table.add_column("Confidence", justify="center")

        for name, output in outputs.items():
            conf_style = (
                "green" if output.confidence >= 0.7
                else "yellow" if output.confidence >= 0.4
                else "red"
            )
            table.add_row(
                name,
                str(len(output.findings)),
                str(len(output.questions)),
                f"[{conf_style}]{output.confidence:.0%}[/{conf_style}]",
            )
        self.console.print(table)
