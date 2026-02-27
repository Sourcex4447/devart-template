# Plan: Multi-Agent Investment Analyst System

## What We're Building

A team of specialized AI investment analyst agents that collaborate to:
- Ingest pitch decks (URL or PDF) and automatically run **pitch meeting prep**
- Surface **critical signals** — competitive intel, financial red flags, market risks
- Suggest **probing questions** for the meeting
- Run **investment simulations** (macro event modeling)
- Cross-pollinate skills between agents over time

Inspired by [@doveywan's setup](https://x.com/doveywan/status/2027010939267211580) using OpenClaw — we'll build an equivalent system using Python + Claude API with a multi-agent orchestration layer.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                   CLI / Chat Interface               │
│            (drop a deck URL → agents run)            │
└──────────────────────┬──────────────────────────────┘
                       │
              ┌────────▼────────┐
              │  Orchestrator   │
              │  (Group Chat)   │
              └────────┬────────┘
                       │
        ┌──────────────┼──────────────────┐
        │              │                  │
   ┌────▼────┐   ┌────▼────┐       ┌─────▼─────┐
   │ Phase 1 │   │ Phase 2 │       │  Phase 3  │
   │ Ingest  │   │ Analysis│       │ Synthesis │
   │ & Parse │   │ (parallel)      │ & Report  │
   └────┬────┘   └────┬────┘       └─────┬─────┘
        │              │                  │
        │     ┌────────┼────────┐         │
        │     │        │        │         │
        │  ┌──▼──┐ ┌───▼──┐ ┌──▼──┐      │
        │  │Mkt  │ │Comp  │ │Fin  │      │
        │  │Rsrch│ │Intel │ │Anlst│      │
        │  └─────┘ └──────┘ └─────┘      │
        │     │        │        │         │
        │  ┌──▼──┐ ┌───▼──┐              │
        │  │Tech │ │Risk &│              │
        │  │Eval │ │DD    │              │
        │  └─────┘ └──────┘              │
        │              │                  │
        └──────────────┼──────────────────┘
                       │
              ┌────────▼────────┐
              │  Meeting Prep   │
              │  Report Output  │
              └─────────────────┘
```

---

## Step-by-Step Implementation Plan

### Step 1: Project Scaffolding & Dependencies

Create the Python project structure:

```
project_code/
├── pyproject.toml              # Project config + dependencies
├── .env.example                # API key template
├── README.md                   # Usage instructions
├── src/
│   ├── __init__.py
│   ├── main.py                 # CLI entrypoint
│   ├── config.py               # Settings & API keys
│   ├── orchestrator/
│   │   ├── __init__.py
│   │   ├── group_chat.py       # Multi-agent orchestration loop
│   │   └── message_bus.py      # Inter-agent communication
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py       # Base agent class (shared interface)
│   │   ├── market_research.py  # Market Research Analyst
│   │   ├── competitive_intel.py# Competitive Intelligence Analyst
│   │   ├── financial_analyst.py# Financial Analyst
│   │   ├── tech_evaluator.py   # Technical/Product Evaluator
│   │   ├── risk_dd.py          # Risk & Due Diligence Analyst
│   │   └── meeting_prep.py     # Meeting Prep Coordinator (synthesizer)
│   ├── skills/
│   │   ├── __init__.py
│   │   ├── deck_parser.py      # PDF/URL pitch deck ingestion
│   │   ├── web_research.py     # Web search & scraping tools
│   │   ├── financial_data.py   # Financial data APIs (SEC, Yahoo, etc.)
│   │   ├── market_data.py      # Market/macro data tools
│   │   └── simulator.py        # Macro event / investment simulator
│   └── output/
│       ├── __init__.py
│       └── report_generator.py # Structured report output (Markdown/PDF)
└── tests/
    ├── test_agents.py
    ├── test_orchestrator.py
    └── test_skills.py
```

**Key dependencies:**
- `anthropic` — Claude API (primary LLM backbone)
- `pypdf` / `pdfplumber` — PDF pitch deck parsing
- `beautifulsoup4` + `httpx` — Web scraping & URL fetching
- `yfinance` — Financial data
- `tavily-python` or `serpapi` — Web search for research agents
- `rich` — Terminal UI for the group chat display
- `pydantic` — Structured data models for agent outputs

### Step 2: Base Agent Framework

Build the core agent abstraction:

- **`BaseAgent`** class with: name, role, system prompt, skill set, memory
- Each agent gets a **dedicated system prompt** defining its personality and expertise
- Each agent has access to a **skill bundle** (subset of tools)
- Agents communicate via a **shared message bus** (list of messages all agents can see)
- Each agent call uses Claude API with tool use for its specific skills

Key design decisions:
- Agents use **Claude claude-sonnet-4-6** for cost efficiency (~$3/1M input tokens) — keeps monthly cost low
- The orchestrator determines **turn order** and **which agents to activate** per phase
- Agents can **reference other agents' findings** (cross-pollination)

### Step 3: Implement the 6 Specialist Agents

Each agent has a unique role and skill bundle:

| Agent | Role | Skills | Key Output |
|-------|------|--------|------------|
| **Market Research** | Macro trends, TAM/SAM, market timing | Web search, market data APIs | Market sizing, trend analysis, timing assessment |
| **Competitive Intel** | Competitor landscape, moat analysis | Web search, SEC filings, news | Competitor matrix, moat threats, "who else is building this" |
| **Financial Analyst** | Unit economics, projections, valuation | Financial data APIs, modeling | Revenue model critique, burn analysis, valuation sanity check |
| **Tech Evaluator** | Product feasibility, tech stack, defensibility | Web search, GitHub analysis | Tech risk assessment, build vs. buy analysis |
| **Risk & DD** | Regulatory, legal, team, red flags | Web search, SEC/legal databases | Risk matrix, deal-breaker flags, regulatory landscape |
| **Meeting Prep Coordinator** | Synthesize all findings into actionable brief | All agent outputs | Final meeting prep doc with questions to ask |

### Step 4: Pitch Deck Ingestion Pipeline

When a user drops a deck URL or file path:

1. **Parse** the deck (PDF → text + images, URL → fetch + parse)
2. **Extract** key sections: problem, solution, market, team, financials, traction, ask
3. **Create structured summary** that gets passed to all agents as shared context
4. **Trigger** the orchestrator to begin the analysis pipeline

### Step 5: Group Chat Orchestrator

The orchestrator runs a **3-phase pipeline**:

**Phase 1 — Ingest (sequential)**
- Deck parser extracts and structures the pitch deck
- Shared context distributed to all agents

**Phase 2 — Analysis (parallel)**
- All 5 analyst agents run simultaneously
- Each produces structured findings with confidence scores
- Agents can do multiple rounds (read each other's findings and add insights)
- This is where **cross-pollination** happens — Competitive Intel might flag something that triggers Risk & DD to dig deeper

**Phase 3 — Synthesis (sequential)**
- Meeting Prep Coordinator reads all agent outputs
- Generates the final **pitch meeting prep report** including:
  - Executive summary
  - Key signals (bullish / bearish)
  - Competitive landscape threats
  - Critical questions to ask in the meeting
  - Red flags & deal breakers
  - Investment simulation scenarios (bull/base/bear)
  - **BONUS section**: new intel surfaced that wasn't in the deck

### Step 6: Investment Simulator (Macro Event Modeling)

A shared skill any agent can invoke:

- Define **scenarios** (bull / base / bear) with macro variables
- Run **Monte Carlo-style simulation** on investment outcomes
- Factor in: market conditions, competitive dynamics, regulatory risk
- Output: probability-weighted return expectations

### Step 7: CLI Interface & Report Output

- Simple CLI: `python -m src.main "https://docsend.com/view/deck123"`
- Rich terminal output showing agent activity in real-time (like a group chat)
- Final output as **structured Markdown** report
- Optional: export to PDF

---

## Cost Estimate

Using Claude Sonnet as the backbone:
- ~5 agent calls per analysis, each ~4K input / 2K output tokens
- Plus orchestrator overhead
- **Estimated cost per deck analysis: $0.15–$0.50**
- At ~15 decks/month: **~$5–$8/month in API costs**
- Add web search API (Tavily): ~$5/month
- **Total: well under $200/month** even at heavy usage

---

## Implementation Order

1. **Project scaffolding** — pyproject.toml, directory structure, config
2. **Base agent framework** — BaseAgent, message bus, orchestrator skeleton
3. **Deck parser skill** — PDF/URL ingestion
4. **First agent (Competitive Intel)** — most impressive demo value
5. **Remaining 4 analyst agents** — parallel implementation
6. **Meeting Prep Coordinator** — synthesis agent
7. **Investment simulator** — macro event modeling skill
8. **CLI interface** — rich terminal UI
9. **Report generator** — structured Markdown output
10. **Testing & iteration** — end-to-end testing with real decks
