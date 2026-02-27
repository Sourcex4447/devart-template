"""Market data skill — macro indicators and market sizing tools."""

from __future__ import annotations

from src.skills.web_research import web_search


def estimate_tam(industry: str, description: str) -> str:
    """Search for TAM/SAM/SOM estimates for a given industry."""
    result = web_search(
        f"{industry} total addressable market TAM market size 2025 2026",
        max_results=3,
    )
    return f"## Market Size Research: {industry}\n\n{result}"


def get_funding_landscape(industry: str) -> str:
    """Search for recent funding activity in an industry."""
    result = web_search(
        f"{industry} venture capital funding rounds 2025 2026 startups",
        max_results=5,
    )
    return f"## Funding Landscape: {industry}\n\n{result}"


def get_macro_indicators() -> str:
    """Fetch key macro economic indicators."""
    try:
        import yfinance as yf

        indicators = {
            "S&P 500": "^GSPC",
            "10Y Treasury": "^TNX",
            "VIX (Volatility)": "^VIX",
            "USD Index": "DX-Y.NYB",
        }

        lines = ["## Key Macro Indicators", ""]
        for name, ticker in indicators.items():
            try:
                data = yf.Ticker(ticker)
                hist = data.history(period="5d")
                if not hist.empty:
                    current = hist["Close"].iloc[-1]
                    prev = hist["Close"].iloc[0]
                    change = ((current - prev) / prev) * 100
                    lines.append(f"- **{name}**: {current:.2f} ({change:+.1f}% 5d)")
            except Exception:
                lines.append(f"- **{name}**: data unavailable")

        return "\n".join(lines)
    except ImportError:
        return "[yfinance not installed — macro indicators unavailable]"


def assess_market_timing(industry: str) -> str:
    """Assess whether market timing is favorable for an investment."""
    macro = get_macro_indicators()
    funding = get_funding_landscape(industry)
    return f"{macro}\n\n{funding}"
