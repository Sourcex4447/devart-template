# Dubai Credit Card Optimizer

## Authors
- Dubai Credit Card Optimizer Project

## Description
A comprehensive database and optimization tool for credit cards available in Dubai/UAE. The tool covers 27 credit cards across 12 major UAE banks and helps users find the best card for their specific spending profile — flights, hotels, grocery, and local AED retail spends. It calculates net annual reward value by converting miles, points, and cashback to AED equivalents, then subtracts the annual fee to show true value. Users can filter by annual fee, minimum salary, lounge access, reward type (miles vs. cashback), and Sharia compliance.

**Cards covered**: Emirates NBD Skywards, ADCB Etihad Guest & TouchPoints, FAB Infinite/World Elite/Etihad, Mashreq Smiles/Cashback/Solitaire, RAKBANK World, HSBC Premier/Cashback, Standard Chartered Infinite/Manhattan, Citi PremierMiles/Cashback, DIB World Miles/Etihad, ADIB Traveller, Liv. and Wio digital cards.

## Link to Prototype
Open `project_code/index.html` directly in a browser — no server required.

## Example Code

**Load the database and find your best card (Python):**
```python
from card_optimizer import load_database, rank_cards

db = load_database()
spend = {
    "flights_aed": 2000,   # AED/month on flights
    "hotels_aed":  1000,   # AED/month on hotels
    "grocery_aed": 1500,   # AED/month on grocery
    "local_aed":   3000,   # AED/month on local retail
}
results = rank_cards(spend, db, top_n=5)
for i, r in enumerate(results, 1):
    card = r["card"]
    net  = r["value"]["net_annual_value_aed"]
    print(f"#{i} {card['name']} → Net AED {net:,.0f}/year")
```

**Run the interactive CLI optimizer:**
```bash
python project_code/card_optimizer.py          # Interactive mode
python project_code/card_optimizer.py --demo   # Demo spend profile
python project_code/card_optimizer.py --list   # List all 27 cards
```

## Project Files

| File | Description |
|------|-------------|
| `project_code/index.html` | Interactive web dashboard (no server needed) |
| `project_code/dubai_cards_database.json` | Full card database (27 cards, all reward rates) |
| `project_code/card_optimizer.py` | Python CLI optimizer and comparison engine |

## Links to External Libraries
No external dependencies — pure Python standard library + vanilla JS/HTML/CSS.

## Images & Videos
![Dubai Credit Card Optimizer](project_images/cover.jpg?raw=true "Dubai Credit Card Optimizer")

## Data Sources
- Emirates NBD: https://www.emiratesnbd.com/en/cards/credit-cards
- ADCB: https://www.adcb.com/en/personal/cards/credit-cards
- First Abu Dhabi Bank: https://www.bankfab.com/en-ae/personal/credit-cards
- Mashreq Bank: https://www.mashreqbank.com/uae/en/personal/cards/credit-cards
- RAKBANK: https://www.rakbank.ae/wps/portal/retail-banking/cards/credit-cards
- HSBC UAE: https://www.hsbc.ae/credit-cards
- Standard Chartered UAE: https://www.sc.com/ae/credit-cards
- Citibank UAE: https://www.citibank.ae/en/credit-cards
- Dubai Islamic Bank: https://www.dib.ae/personal/cards/credit-cards
- ADIB: https://www.adib.ae/en/personal/cards/credit-cards

> **Disclaimer**: Reward rates, fees, and eligibility criteria are approximate and may change. Always verify with the issuing bank before applying.
