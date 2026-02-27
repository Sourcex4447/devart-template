"""Report generator — formats analysis results into structured Markdown."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.orchestrator.group_chat import AnalysisResult


def generate_markdown_report(result: AnalysisResult) -> str:
    """Generate the full Markdown meeting prep report."""
    lines: list[str] = []

    # Header
    lines.extend([
        "---",
        f"generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"agents: {len(result.agent_outputs)}",
        "---",
        "",
    ])

    # Meeting prep (primary output)
    if result.meeting_prep:
        lines.append(result.meeting_prep.raw_response)
        lines.append("")

    # Detailed agent findings (appendix)
    lines.extend([
        "",
        "---",
        "",
        "# APPENDIX: Detailed Agent Findings",
        "",
    ])

    for name, output in result.agent_outputs.items():
        lines.extend([
            f"## {name}",
            "",
            output.raw_response,
            "",
            "---",
            "",
        ])

    return "\n".join(lines)


def save_report(result: AnalysisResult, output_path: str) -> str:
    """Save the report to a file and return the path."""
    report = generate_markdown_report(result)
    with open(output_path, "w") as f:
        f.write(report)
    return output_path
