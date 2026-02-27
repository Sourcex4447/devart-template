"""Investment simulator — macro event modeling and scenario analysis.

Runs bull/base/bear scenarios to project investment outcomes
with probability-weighted expected returns.
"""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass
class Scenario:
    name: str
    probability: float  # 0.0 - 1.0
    revenue_multiple: float  # applied to base revenue
    market_growth: float  # annualized market growth rate
    exit_multiple: float  # revenue multiple at exit
    risk_factor: float  # 0.0 (no risk) - 1.0 (total loss)
    description: str = ""


@dataclass
class SimulationResult:
    scenario_name: str
    entry_valuation: float
    projected_revenue_y3: float
    projected_valuation_y3: float
    roi: float  # return on investment as multiple
    irr_approx: float  # rough internal rate of return


DEFAULT_SCENARIOS = [
    Scenario(
        name="Bull Case",
        probability=0.25,
        revenue_multiple=2.5,
        market_growth=0.30,
        exit_multiple=15.0,
        risk_factor=0.1,
        description="Market tailwinds, strong execution, category leadership",
    ),
    Scenario(
        name="Base Case",
        probability=0.50,
        revenue_multiple=1.5,
        market_growth=0.15,
        exit_multiple=10.0,
        risk_factor=0.25,
        description="Moderate growth, competitive market, steady execution",
    ),
    Scenario(
        name="Bear Case",
        probability=0.25,
        revenue_multiple=0.7,
        market_growth=0.05,
        exit_multiple=5.0,
        risk_factor=0.50,
        description="Market downturn, execution challenges, strong competition",
    ),
]


def run_simulation(
    current_revenue: float,
    entry_valuation: float,
    investment_amount: float,
    scenarios: list[Scenario] | None = None,
    years: int = 3,
    monte_carlo_runs: int = 1000,
) -> str:
    """Run investment simulation across bull/base/bear scenarios.

    Args:
        current_revenue: Current annual revenue
        entry_valuation: Pre-money valuation at entry
        investment_amount: Amount being invested
        scenarios: Custom scenarios (defaults to bull/base/bear)
        years: Projection horizon
        monte_carlo_runs: Number of Monte Carlo iterations per scenario
    """
    if scenarios is None:
        scenarios = DEFAULT_SCENARIOS

    results: list[SimulationResult] = []
    monte_carlo_outcomes: list[float] = []

    for scenario in scenarios:
        # Project revenue growth
        projected_revenue = current_revenue
        for _ in range(years):
            growth = scenario.market_growth * scenario.revenue_multiple
            projected_revenue *= 1 + growth

        # Apply risk factor
        projected_revenue *= 1 - scenario.risk_factor

        # Calculate exit valuation
        projected_valuation = projected_revenue * scenario.exit_multiple

        # Calculate ROI
        ownership = investment_amount / (entry_valuation + investment_amount)
        exit_value = projected_valuation * ownership
        roi = exit_value / investment_amount

        # Approximate IRR
        irr = (roi ** (1 / years)) - 1

        results.append(
            SimulationResult(
                scenario_name=scenario.name,
                entry_valuation=entry_valuation,
                projected_revenue_y3=projected_revenue,
                projected_valuation_y3=projected_valuation,
                roi=roi,
                irr_approx=irr,
            )
        )

        # Monte Carlo for this scenario
        for _ in range(monte_carlo_runs):
            mc_revenue = current_revenue
            for _ in range(years):
                noise = random.gauss(1.0, 0.15)
                growth = scenario.market_growth * scenario.revenue_multiple * noise
                mc_revenue *= 1 + growth
            risk_noise = random.gauss(scenario.risk_factor, 0.05)
            mc_revenue *= max(0, 1 - risk_noise)
            mc_valuation = mc_revenue * scenario.exit_multiple * random.gauss(1.0, 0.1)
            mc_exit = mc_valuation * ownership
            mc_roi = mc_exit / investment_amount
            monte_carlo_outcomes.append(mc_roi)

    # Format output
    lines = [
        "# Investment Simulation Results",
        f"Entry: ${entry_valuation:,.0f} valuation | ${investment_amount:,.0f} check | {years}yr horizon",
        "",
    ]

    for scenario, result in zip(scenarios, results):
        lines.extend([
            f"## {scenario.name} ({scenario.probability:.0%} probability)",
            f"  {scenario.description}",
            f"  - Projected Revenue (Y{years}): ${result.projected_revenue_y3:,.0f}",
            f"  - Projected Valuation (Y{years}): ${result.projected_valuation_y3:,.0f}",
            f"  - ROI: {result.roi:.1f}x",
            f"  - IRR: {result.irr_approx:.0%}",
            "",
        ])

    # Expected value (probability-weighted)
    ev_roi = sum(
        s.probability * r.roi for s, r in zip(scenarios, results)
    )
    lines.extend([
        "## Expected Value (Probability-Weighted)",
        f"  - **E[ROI]: {ev_roi:.1f}x**",
        f"  - **E[Return on ${investment_amount:,.0f}]: ${ev_roi * investment_amount:,.0f}**",
        "",
    ])

    # Monte Carlo summary
    monte_carlo_outcomes.sort()
    p10 = monte_carlo_outcomes[int(len(monte_carlo_outcomes) * 0.10)]
    p50 = monte_carlo_outcomes[int(len(monte_carlo_outcomes) * 0.50)]
    p90 = monte_carlo_outcomes[int(len(monte_carlo_outcomes) * 0.90)]
    avg = sum(monte_carlo_outcomes) / len(monte_carlo_outcomes)

    lines.extend([
        f"## Monte Carlo Analysis ({monte_carlo_runs * len(scenarios)} runs)",
        f"  - P10 (downside): {p10:.1f}x",
        f"  - P50 (median): {p50:.1f}x",
        f"  - P90 (upside): {p90:.1f}x",
        f"  - Mean: {avg:.1f}x",
        f"  - Probability of loss (< 1x): {sum(1 for x in monte_carlo_outcomes if x < 1) / len(monte_carlo_outcomes):.0%}",
    ])

    return "\n".join(lines)
