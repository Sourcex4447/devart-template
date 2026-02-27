"""CLI entrypoint — drop a deck URL or file path and get a full meeting prep report.

Usage:
    python -m src.main <deck_url_or_path> [--output report.md] [--sequential]
    python -m src.main --text "Company X is building..." [--output report.md]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.text import Text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Multi-agent investment analyst — pitch meeting prep from a deck",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main https://docsend.com/view/deck123
  python -m src.main pitch_deck.pdf --output meeting_prep.md
  python -m src.main --text "Company X is a B2B SaaS platform..."
        """,
    )
    parser.add_argument(
        "source",
        nargs="?",
        help="URL or file path to the pitch deck",
    )
    parser.add_argument(
        "--text",
        type=str,
        help="Raw text description of the company (instead of a deck)",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path for the report (default: stdout + auto-saved)",
    )
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Run agents sequentially instead of in parallel (useful for debugging)",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    console = Console()

    # Validate input
    if not args.source and not args.text:
        console.print(
            Panel(
                "[bold red]Error:[/bold red] Provide a deck URL/path or use --text",
                title="Missing Input",
                expand=False,
            )
        )
        parser.print_help()
        sys.exit(1)

    # Banner
    console.print()
    console.print(
        Panel(
            Text("Investment Analyst Agents", style="bold white", justify="center"),
            subtitle="Multi-Agent Pitch Meeting Prep",
            style="bold blue",
            expand=False,
        )
    )
    console.print()

    # Load config
    from src.config import get_settings

    try:
        settings = get_settings()
    except ValueError as e:
        console.print(f"[bold red]Config error:[/bold red] {e}")
        sys.exit(1)

    # Parse deck
    from src.skills.deck_parser import fetch_url, parse_pdf, parse_text

    console.print("[bold]Ingesting deck...[/bold]")
    try:
        if args.text:
            deck = parse_text(args.text)
        elif args.source.startswith(("http://", "https://")):
            deck = fetch_url(args.source)
        elif Path(args.source).exists():
            deck = parse_pdf(args.source)
        else:
            console.print(f"[bold red]Cannot find:[/bold red] {args.source}")
            sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Deck parsing failed:[/bold red] {e}")
        sys.exit(1)

    deck_context = deck.to_context()
    console.print(f"  Parsed: [bold]{deck.title}[/bold] ({len(deck_context)} chars, {len(deck.sections)} sections)")
    console.print()

    # Build agents
    from src.agents.competitive_intel import CompetitiveIntelAgent
    from src.agents.financial_analyst import FinancialAnalystAgent
    from src.agents.market_research import MarketResearchAgent
    from src.agents.meeting_prep import MeetingPrepAgent
    from src.agents.risk_dd import RiskDDAgent
    from src.agents.tech_evaluator import TechEvaluatorAgent
    from src.orchestrator.group_chat import GroupChatOrchestrator
    from src.orchestrator.message_bus import MessageBus

    bus = MessageBus()

    analysts = [
        MarketResearchAgent(settings, bus),
        CompetitiveIntelAgent(settings, bus),
        FinancialAnalystAgent(settings, bus),
        TechEvaluatorAgent(settings, bus),
        RiskDDAgent(settings, bus),
    ]

    synthesizer = MeetingPrepAgent(settings, bus)

    orchestrator = GroupChatOrchestrator(
        settings=settings,
        analysts=analysts,
        synthesizer=synthesizer,
        console=console,
    )

    # Run the pipeline
    result = orchestrator.run(
        deck_context=deck_context,
        parallel=not args.sequential,
    )

    # Generate report
    from src.output.report_generator import generate_markdown_report, save_report

    report = generate_markdown_report(result)

    console.print()
    console.print(Panel("MEETING PREP REPORT", style="bold green", expand=False))
    console.print()
    console.print(report)

    # Save report
    if args.output:
        output_path = args.output
    else:
        output_path = f"report_{deck.title[:30].replace(' ', '_').lower()}.md"

    save_report(result, output_path)
    console.print()
    console.print(f"[bold green]Report saved to:[/bold green] {output_path}")


if __name__ == "__main__":
    main()
