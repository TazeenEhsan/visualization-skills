#!/usr/bin/env python
"""Generate loans_sample.csv: a SYNTHETIC microfinance-style loan table for testing.

No real people or institutions: names are random combinations, every number is random.
It deliberately contains messy things dashboards must survive: missing branch / balance /
date values, repeated borrowers, a skewed amount distribution.

Usage:  python make_sample_loans.py            (writes loans_sample.csv next to this file)
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(628)
FIRST = ["Rahim", "Karim", "Nusrat", "Sumaiya", "Tanvir", "Farhana", "Imran", "Mitu", "Arif", "Shapla",
         "Jamal", "Rina", "Sohel", "Tania", "Habib", "Lipi", "Masud", "Nargis", "Shakil", "Popy"]
LAST = ["Ahmed", "Hossain", "Begum", "Khan", "Akter", "Islam", "Chowdhury", "Sarker", "Mia", "Das",
        "Rahman", "Uddin", "Khatun", "Roy", "Sheikh"]
BRANCHES = ["Dhaka", "Chattogram", "Rajshahi", "Khulna", "Sylhet", "Barishal", "Rangpur", "Mymensingh", "Comilla", "Bogura"]
PRODUCTS = {"Agriculture": (20000, 150000), "Small Business": (50000, 400000), "Education": (15000, 100000),
            "Housing": (100000, 600000), "Women Entrepreneur": (30000, 250000)}
BRANCH_RISK = {b: random.uniform(0.02, 0.14) for b in BRANCHES}

borrowers = [f"{random.choice(FIRST)} {random.choice(LAST)}" for _ in range(650)]
weights = [1 / (i + 3) for i in range(len(borrowers))]       # a few borrowers have many loans

rows = []
start = date(2022, 1, 1)
for i in range(1, 3201):
    product = random.choice(list(PRODUCTS))
    lo, hi = PRODUCTS[product]
    amount = round(random.triangular(lo, hi, lo * 1.4), -3)
    branch = random.choice(BRANCHES)
    d = start + timedelta(days=int(random.random() ** 0.9 * 1095))
    npl = random.random() < BRANCH_RISK[branch]
    status = "NPL" if npl else random.choices(["Regular", "Watchlist", "Closed"], [0.72, 0.1, 0.18])[0]
    dpd = random.randint(91, 400) if status == "NPL" else (random.randint(1, 60) if status == "Watchlist" else 0)
    term = random.choice([6, 12, 18, 24, 36])
    balance = 0 if status == "Closed" else round(amount * random.uniform(0.2, 1.0), -2)
    rows.append({
        "loan_id": f"LN-{i:05d}",
        "borrower_name": random.choices(borrowers, weights)[0],
        "branch": "" if random.random() < 0.02 else branch,
        "product_type": product,
        "disbursement_date": "" if random.random() < 0.01 else d.isoformat(),
        "disbursed_amount": int(amount),
        "outstanding_balance": "" if random.random() < 0.03 else int(balance),
        "interest_rate": round(random.uniform(9, 24), 1),
        "term_months": term,
        "status": status,
        "days_past_due": dpd,
    })

out = Path(__file__).with_name("loans_sample.csv")
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"wrote {out} ({len(rows)} rows)")
