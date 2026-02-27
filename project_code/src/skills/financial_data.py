"""Financial data skill — fetch market data, company financials, and SEC filings."""

from __future__ import annotations


def get_stock_info(ticker: str) -> str:
    """Get current stock/market info for a public company."""
    try:
        import yfinance as yf
    except ImportError:
        return f"[yfinance not installed — cannot fetch data for {ticker}]"

    try:
        stock = yf.Ticker(ticker)
        info = stock.info
    except Exception as e:
        return f"[Failed to fetch data for {ticker}: {e}]"

    fields = [
        ("Company", info.get("longName", "N/A")),
        ("Sector", info.get("sector", "N/A")),
        ("Market Cap", _format_number(info.get("marketCap"))),
        ("Revenue (TTM)", _format_number(info.get("totalRevenue"))),
        ("Net Income (TTM)", _format_number(info.get("netIncomeToCommon"))),
        ("P/E Ratio", info.get("trailingPE", "N/A")),
        ("P/S Ratio", info.get("priceToSalesTrailing12Months", "N/A")),
        ("52W High", info.get("fiftyTwoWeekHigh", "N/A")),
        ("52W Low", info.get("fiftyTwoWeekLow", "N/A")),
        ("Employees", info.get("fullTimeEmployees", "N/A")),
    ]

    lines = [f"**{label}**: {value}" for label, value in fields]
    return "\n".join(lines)


def get_market_overview(sector: str) -> str:
    """Get a high-level overview of a market sector using sector ETFs."""
    sector_etfs = {
        "technology": "XLK",
        "healthcare": "XLV",
        "financial": "XLF",
        "energy": "XLE",
        "consumer": "XLY",
        "industrial": "XLI",
        "materials": "XLB",
        "utilities": "XLU",
        "real estate": "XLRE",
        "communication": "XLC",
    }

    etf_ticker = sector_etfs.get(sector.lower(), "SPY")

    try:
        import yfinance as yf

        etf = yf.Ticker(etf_ticker)
        hist = etf.history(period="6mo")
    except Exception as e:
        return f"[Failed to fetch market data: {e}]"

    if hist.empty:
        return f"No data available for sector ETF {etf_ticker}"

    start_price = hist["Close"].iloc[0]
    end_price = hist["Close"].iloc[-1]
    change_pct = ((end_price - start_price) / start_price) * 100

    return (
        f"**Sector ETF ({etf_ticker})**: 6-month change: {change_pct:+.1f}%\n"
        f"Current: ${end_price:.2f} | 6mo ago: ${start_price:.2f}"
    )


def analyze_unit_economics(
    revenue: float,
    cogs: float,
    customers: int,
    cac: float,
    monthly_churn: float,
) -> str:
    """Analyze unit economics from provided inputs."""
    arpu = revenue / max(customers, 1)
    gross_margin = (revenue - cogs) / max(revenue, 1)
    ltv = arpu / max(monthly_churn, 0.001)
    ltv_cac_ratio = ltv / max(cac, 1)

    lines = [
        "## Unit Economics Analysis",
        f"- **ARPU**: ${arpu:,.2f}/month",
        f"- **Gross Margin**: {gross_margin:.1%}",
        f"- **Customer LTV**: ${ltv:,.0f}",
        f"- **CAC**: ${cac:,.0f}",
        f"- **LTV/CAC Ratio**: {ltv_cac_ratio:.1f}x",
        "",
    ]

    if ltv_cac_ratio >= 3:
        lines.append("Assessment: Strong unit economics (LTV/CAC >= 3x)")
    elif ltv_cac_ratio >= 1:
        lines.append("Assessment: Marginal unit economics (1-3x) — needs improvement")
    else:
        lines.append("Assessment: Negative unit economics (LTV < CAC) — RED FLAG")

    return "\n".join(lines)


def _format_number(value) -> str:
    if value is None:
        return "N/A"
    if abs(value) >= 1_000_000_000:
        return f"${value / 1_000_000_000:.1f}B"
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:,.0f}"
