"""Web research skill — search and scrape for competitive intel, news, and data."""

from __future__ import annotations

import os

import httpx
from bs4 import BeautifulSoup


def web_search(query: str, max_results: int = 5) -> str:
    """Search the web using Tavily API. Falls back to a notice if no key."""
    api_key = os.environ.get("TAVILY_API_KEY", "")
    if not api_key:
        return (
            f"[Web search unavailable — no TAVILY_API_KEY set]\n"
            f"Query was: {query}\n"
            f"To enable, set TAVILY_API_KEY in your .env file."
        )

    try:
        resp = httpx.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": max_results,
                "include_answer": True,
            },
            timeout=30.0,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        return f"[Web search failed: {e}]"

    parts: list[str] = []
    if data.get("answer"):
        parts.append(f"Summary: {data['answer']}")
        parts.append("")

    for result in data.get("results", []):
        parts.append(f"- **{result['title']}**")
        parts.append(f"  {result.get('url', '')}")
        parts.append(f"  {result.get('content', '')[:300]}")
        parts.append("")

    return "\n".join(parts) if parts else "No results found."


def fetch_page(url: str) -> str:
    """Fetch a web page and extract its text content."""
    try:
        resp = httpx.get(url, follow_redirects=True, timeout=20.0)
        resp.raise_for_status()
    except Exception as e:
        return f"[Failed to fetch {url}: {e}]"

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    text = soup.get_text(separator="\n", strip=True)
    return text[:20000]  # cap at 20k chars


def search_news(company_name: str) -> str:
    """Search for recent news about a company."""
    return web_search(f"{company_name} latest news funding 2025 2026", max_results=5)


def search_competitors(company_name: str, industry: str) -> str:
    """Search for competitors in the same space."""
    return web_search(
        f"{company_name} competitors alternatives {industry}", max_results=5
    )
