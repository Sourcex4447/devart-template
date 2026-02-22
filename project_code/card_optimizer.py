#!/usr/bin/env python3
"""
Dubai Credit Card Optimizer
Finds the best credit cards based on your monthly spending profile.
Compares cards across flights, hotels, grocery, and local AED spends.
"""

import json
import os
import sys
from typing import Optional


# ── Helpers ────────────────────────────────────────────────────────────────────

def load_database(path: str = None) -> dict:
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "dubai_cards_database.json")
    with open(path) as f:
        return json.load(f)


def aed_per_mile_value(program: str, db: dict) -> float:
    """Return estimated AED value of 1 reward unit (mile / point)."""
    usd_values = db.get("redemption_values_usd_per_mile_or_point", {})
    usd_val = usd_values.get(program, 0.008)
    # 1 USD ≈ 3.67 AED
    return usd_val * 3.67


def monthly_rewards_value(card: dict, spend: dict, db: dict) -> dict:
    """
    Calculate the monthly AED value of rewards for a given spend profile.

    spend keys:  flights_aed, hotels_aed, grocery_aed, local_aed
    Returns a dict with per-category and total AED values.
    """
    r = card["rewards"]
    reward_type = r["type"]
    program = r.get("program", "")

    categories = {
        "flights": (spend.get("flights_aed", 0), r.get("flights_per_aed", 0)),
        "hotels":  (spend.get("hotels_aed",  0), r.get("hotels_per_aed",  0)),
        "grocery": (spend.get("grocery_aed", 0), r.get("grocery_per_aed", 0)),
        "local":   (spend.get("local_aed",   0), r.get("local_retail_per_aed", 0)),
    }

    breakdown = {}
    total_aed = 0.0

    for cat, (monthly_spend, rate) in categories.items():
        earned = monthly_spend * rate
        if reward_type == "cashback":
            # rate already IS the AED value (fraction of spend)
            aed_val = earned
        else:
            # miles / points → convert to AED
            val_per_unit = aed_per_mile_value(program, db)
            aed_val = earned * val_per_unit
        breakdown[cat] = round(aed_val, 2)
        total_aed += aed_val

    breakdown["total_monthly_aed"] = round(total_aed, 2)
    breakdown["annual_rewards_aed"] = round(total_aed * 12, 2)
    breakdown["annual_fee_aed"] = card["annual_fee_aed"]
    breakdown["net_annual_value_aed"] = round(total_aed * 12 - card["annual_fee_aed"], 2)
    return breakdown


def score_card(card: dict, spend: dict, db: dict) -> float:
    return monthly_rewards_value(card, spend, db)["net_annual_value_aed"]


def rank_cards(spend: dict, db: dict, top_n: int = 10,
               filters: Optional[dict] = None) -> list:
    """
    Rank all cards by net annual value for the given spend profile.
    Optional filters: max_annual_fee, min_salary, must_have_lounge,
                      cashback_only, miles_only, sharia_only, network
    """
    results = []
    for card in db["cards"]:
        if filters:
            if "max_annual_fee" in filters and card["annual_fee_aed"] > filters["max_annual_fee"]:
                continue
            if "min_salary" in filters and card.get("min_salary_aed", 0) > filters["min_salary"]:
                continue
            if filters.get("must_have_lounge") and not card["lounge_access"]["provided"]:
                continue
            if filters.get("cashback_only") and not card.get("cashback"):
                continue
            if filters.get("miles_only") and card.get("cashback"):
                continue
            if filters.get("sharia_only") and not card.get("sharia_compliant"):
                continue
            if "network" in filters and card["network"].lower() not in filters["network"].lower():
                continue

        val = monthly_rewards_value(card, spend, db)
        results.append({
            "card": card,
            "value": val,
            "score": val["net_annual_value_aed"],
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_n]


# ── Display Helpers ─────────────────────────────────────────────────────────────

def bar(value: float, max_val: float, width: int = 20) -> str:
    if max_val == 0:
        return " " * width
    filled = int(round(value / max_val * width))
    filled = max(0, min(filled, width))
    return "█" * filled + "░" * (width - filled)


def fmt_aed(v: float) -> str:
    return f"AED {v:,.0f}"


def print_separator(char: str = "─", width: int = 72) -> None:
    print(char * width)


def print_card_summary(rank: int, entry: dict) -> None:
    card = entry["card"]
    val = entry["value"]

    lounge = (card["lounge_access"].get("type", "None") if card["lounge_access"]["provided"]
              else "No lounge")
    reward_type = card["rewards"]["type"].capitalize()

    print(f"\n{'═'*72}")
    print(f"  #{rank}  {card['name']}")
    print(f"       {card['bank']}  |  {card['network']}  |  {reward_type}")
    print(f"{'─'*72}")
    print(f"  Annual fee       : {fmt_aed(card['annual_fee_aed']):<12}  Min salary: {fmt_aed(card['min_salary_aed'])}")
    print(f"  Lounge access    : {lounge}")

    print(f"\n  Monthly rewards breakdown:")
    max_v = max(val["flights"], val["hotels"], val["grocery"], val["local"], 0.01)
    for cat, label in [("flights", "Flights  "), ("hotels", "Hotels   "),
                       ("grocery", "Grocery  "), ("local", "Local AED")]:
        v = val[cat]
        print(f"    {label}  {bar(v, max_v)} {fmt_aed(v):>10}/month")

    print(f"\n  Monthly rewards value  : {fmt_aed(val['total_monthly_aed'])}")
    print(f"  Annual rewards value   : {fmt_aed(val['annual_rewards_aed'])}")
    print(f"  Annual fee             : {fmt_aed(val['annual_fee_aed'])}")
    print(f"  Net annual value       : {fmt_aed(val['net_annual_value_aed'])}")

    if card.get("signup_bonus"):
        sb = card["signup_bonus"]
        if "miles" in sb:
            print(f"\n  Sign-up bonus  : {sb['miles']:,} miles  ({sb['condition']})")
        elif "points" in sb:
            print(f"\n  Sign-up bonus  : {sb['points']:,} points  ({sb['condition']})")
        elif "cashback_aed" in sb:
            print(f"\n  Sign-up bonus  : AED {sb['cashback_aed']}  ({sb['condition']})")


def print_comparison_table(results: list, spend: dict) -> None:
    """Print a compact comparison table."""
    print(f"\n{'═'*72}")
    print("  COMPARISON TABLE")
    print(f"{'─'*72}")
    print(f"  {'Card':<35} {'Fee':>6}  {'Ann.Rwds':>9}  {'Net Value':>10}")
    print(f"{'─'*72}")
    for i, entry in enumerate(results, 1):
        c = entry["card"]
        v = entry["value"]
        name = c["name"][:34]
        print(f"  {i:>2}. {name:<34} {fmt_aed(c['annual_fee_aed']):>7}  "
              f"{fmt_aed(v['annual_rewards_aed']):>9}  {fmt_aed(v['net_annual_value_aed']):>10}")
    print(f"{'═'*72}")


def print_best_per_category(db: dict, spend: dict) -> None:
    """Show the single best card for each spending category."""
    categories = {
        "Flights":  "flights_aed",
        "Hotels":   "hotels_aed",
        "Grocery":  "grocery_aed",
        "Local AED": "local_aed",
    }
    cat_rate_key = {
        "Flights":  "flights_per_aed",
        "Hotels":   "hotels_per_aed",
        "Grocery":  "grocery_per_aed",
        "Local AED": "local_retail_per_aed",
    }

    print(f"\n{'═'*72}")
    print("  BEST CARD PER CATEGORY")
    print(f"{'─'*72}")

    for cat_name, spend_key in categories.items():
        monthly_spend = spend.get(spend_key, 0)
        if monthly_spend == 0:
            continue
        best = None
        best_val = -1
        for card in db["cards"]:
            r = card["rewards"]
            rate = r.get(cat_rate_key[cat_name], 0)
            if r["type"] == "cashback":
                aed_val = monthly_spend * rate
            else:
                aed_val = monthly_spend * rate * aed_per_mile_value(r.get("program", ""), db)
            if aed_val > best_val:
                best_val = aed_val
                best = card
        if best:
            print(f"  {cat_name:<12}: {best['name']:<40} → {fmt_aed(best_val)}/month")

    print(f"{'═'*72}")


# ── Interactive CLI ─────────────────────────────────────────────────────────────

def prompt_float(label: str, default: float = 0) -> float:
    raw = input(f"  {label} [default {default}]: ").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        print("  Invalid input, using 0.")
        return 0.0


def prompt_int(label: str, default: int = 0) -> int:
    raw = input(f"  {label} [default {default}]: ").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def prompt_yes(label: str, default: bool = False) -> bool:
    suffix = " [Y/n]" if default else " [y/N]"
    raw = input(f"  {label}{suffix}: ").strip().lower()
    if not raw:
        return default
    return raw.startswith("y")


def run_interactive(db: dict) -> None:
    print("\n" + "═" * 72)
    print("  DUBAI CREDIT CARD OPTIMIZER")
    print("  Find the best card for your spending profile")
    print("═" * 72)

    print("\n  Enter your MONTHLY spending (in AED):")
    spend = {
        "flights_aed": prompt_float("Flights & airline tickets (AED/month)", 0),
        "hotels_aed":  prompt_float("Hotels & accommodation (AED/month)", 0),
        "grocery_aed": prompt_float("Grocery & supermarkets (AED/month)", 0),
        "local_aed":   prompt_float("Local retail & everyday AED spends (AED/month)", 0),
    }

    print("\n  Filters (press Enter to skip):")
    filters = {}

    max_fee_raw = input("  Max annual fee (AED) [Enter to skip]: ").strip()
    if max_fee_raw:
        try:
            filters["max_annual_fee"] = float(max_fee_raw)
        except ValueError:
            pass

    salary_raw = input("  Your monthly salary (AED) [Enter to skip]: ").strip()
    if salary_raw:
        try:
            filters["min_salary"] = float(salary_raw)
        except ValueError:
            pass

    if prompt_yes("Must have lounge access", False):
        filters["must_have_lounge"] = True

    reward_pref = input("  Reward type preference? [miles/cashback/Enter for all]: ").strip().lower()
    if reward_pref == "miles":
        filters["miles_only"] = True
    elif reward_pref == "cashback":
        filters["cashback_only"] = True

    if prompt_yes("Show only Sharia-compliant cards", False):
        filters["sharia_only"] = True

    top_n = prompt_int("  How many top cards to show", 5)

    print("\n  Calculating...")
    results = rank_cards(spend, db, top_n=top_n, filters=filters)

    if not results:
        print("\n  No cards match your filters. Try relaxing the criteria.")
        return

    total_monthly = sum(spend.values())
    print(f"\n  Total monthly spend: {fmt_aed(total_monthly)}")
    print(f"  Annual spend:        {fmt_aed(total_monthly * 12)}")

    for i, entry in enumerate(results, 1):
        print_card_summary(i, entry)

    print_comparison_table(results, spend)
    print_best_per_category(db, spend)

    print("\n  Tip: Rewards values are estimates based on typical redemption rates.")
    print("  Always verify current rates with the issuing bank before applying.\n")


# ── Preset Demo ─────────────────────────────────────────────────────────────────

def run_demo(db: dict) -> None:
    """Run with a sample Dubai expat spending profile."""
    spend = {
        "flights_aed": 2000,   # ~AED 24k/year on flights
        "hotels_aed":  1000,   # ~AED 12k/year on hotels
        "grocery_aed": 1500,   # ~AED 18k/year on grocery
        "local_aed":   3000,   # ~AED 36k/year local retail/dining
    }

    print("\n" + "═" * 72)
    print("  DUBAI CREDIT CARD OPTIMIZER  –  Demo Profile")
    print("  Sample expat spending: Flights AED 2k | Hotels AED 1k |")
    print("  Grocery AED 1.5k | Local AED 3k  (all per month)")
    print("═" * 72)

    total_monthly = sum(spend.values())
    print(f"\n  Total monthly spend: {fmt_aed(total_monthly)}")
    print(f"  Annual spend:        {fmt_aed(total_monthly * 12)}")

    results = rank_cards(spend, db, top_n=8)
    for i, entry in enumerate(results, 1):
        print_card_summary(i, entry)

    print_comparison_table(results, spend)
    print_best_per_category(db, spend)

    # Show best cashback vs best miles
    print(f"\n{'═'*72}")
    print("  BEST CASHBACK CARD")
    cash_results = rank_cards(spend, db, top_n=1, filters={"cashback_only": True})
    if cash_results:
        print_card_summary(1, cash_results[0])

    print(f"\n{'═'*72}")
    print("  BEST MILES CARD")
    miles_results = rank_cards(spend, db, top_n=1, filters={"miles_only": True})
    if miles_results:
        print_card_summary(1, miles_results[0])

    print("\n  Tip: These are estimates. Verify current rates with your bank.\n")


# ── Entry Point ─────────────────────────────────────────────────────────────────

def main() -> None:
    db = load_database()

    if "--demo" in sys.argv or "-d" in sys.argv:
        run_demo(db)
    elif "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        print("\nUsage:")
        print("  python card_optimizer.py          # Interactive mode")
        print("  python card_optimizer.py --demo   # Demo with sample profile")
        print("  python card_optimizer.py --list   # List all cards")
    elif "--list" in sys.argv or "-l" in sys.argv:
        print(f"\n{'─'*72}")
        print(f"  {'#':<3} {'Card Name':<42} {'Bank':<22} {'Fee':>6}")
        print(f"{'─'*72}")
        for i, card in enumerate(db["cards"], 1):
            name = card["name"][:41]
            bank = card["bank"][:21]
            print(f"  {i:<3} {name:<42} {bank:<22} {fmt_aed(card['annual_fee_aed']):>7}")
        print(f"{'─'*72}")
        print(f"  Total: {len(db['cards'])} cards\n")
    else:
        run_interactive(db)


if __name__ == "__main__":
    main()
