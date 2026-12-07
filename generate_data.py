"""
Creates SYNTHETIC (made-up) data for the reconciliation project.

    ledger.csv          - what the company's books say it paid and received
    bank_statement.csv  - what the bank says actually happened

In a real company these two should match. Here we plant a few known problems
so the reconciliation tool has something to find:
    * payments in the ledger that never reached the bank
    * payments in the bank that nobody recorded in the ledger
    * amounts that differ between the two
    * bank entries that appear twice

All names and amounts are invented. No real company or customer data is used.

Run:  python generate_data.py
"""

import csv
import random
import sys
from datetime import date, timedelta

random.seed(42)  # same seed = same data every time

DESCRIPTIONS = [
    "Supplier payment - Karoo Stationery",
    "Customer receipt - Bluegum Traders",
    "Rent - Sunridge Properties",
    "Electricity - City Power",
    "Customer receipt - Marula Foods",
    "Supplier payment - Protea Packaging",
    "Software subscription - CloudDesk",
    "Courier - Swift Freight",
    "Customer receipt - Baobab Cafe",
    "Insurance premium - Shield Cover",
    "Supplier payment - Fynbos Cleaning",
    "Salary run - November",
]

TOTAL_ROWS = 45


def make_ledger():
    rows = []
    for i in range(TOTAL_ROWS):
        description = random.choice(DESCRIPTIONS)
        amount = round(random.uniform(150, 15000), 2)
        if description.startswith("Customer receipt"):
            sign = 1  # money in
        else:
            sign = -1  # money out
        rows.append(
            {
                "reference": f"INV-{1001 + i}",
                "date": (date(2026, 11, 1) + timedelta(days=random.randint(0, 29))).isoformat(),
                "description": description,
                "amount": f"{sign * amount:.2f}",
            }
        )
    return rows


def make_bank(ledger):
    """Copy the ledger, then plant problems."""
    bank = [dict(row) for row in ledger]
    indexes = list(range(len(bank)))
    random.shuffle(indexes)

    missing_in_bank = indexes[0:3]
    wrong_amount = indexes[3:6]
    duplicated = indexes[6:8]
    messy = indexes[8:12]

    key = []

    for i in wrong_amount:
        original = float(bank[i]["amount"])
        bank[i]["amount"] = f"{original + random.choice([-90.0, -45.5, 18.0, 250.0]):.2f}"
        key.append(("amount_mismatch", ledger[i]["reference"]))

    # bank dates are usually 0 to 2 days after the company records them
    for row in bank:
        shifted = date.fromisoformat(row["date"]) + timedelta(days=random.randint(0, 2))
        row["date"] = shifted.isoformat()

    # messy formatting the cleaning step must handle
    for i in messy:
        bank[i]["reference"] = " " + bank[i]["reference"].lower() + " "
        bank[i]["description"] = bank[i]["description"].upper()

    extra = [bank[i].copy() for i in duplicated]
    for i in duplicated:
        key.append(("duplicate_in_bank", ledger[i]["reference"]))

    for i in sorted(missing_in_bank, reverse=True):
        key.append(("missing_in_bank", ledger[i]["reference"]))
        bank.pop(i)

    bank.extend(extra)

    # entries the bank has but nobody recorded
    for n in range(3):
        ref = f"INV-{2001 + n}"
        bank.append(
            {
                "reference": ref,
                "date": (date(2026, 11, 1) + timedelta(days=random.randint(0, 29))).isoformat(),
                "description": random.choice(DESCRIPTIONS).upper(),
                "amount": f"{-round(random.uniform(150, 4000), 2):.2f}",
            }
        )
        key.append(("missing_in_ledger", ref))

    random.shuffle(bank)
    return bank, key


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["reference", "date", "description", "amount"])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    ledger = make_ledger()
    bank, key = make_bank(ledger)
    write_csv("ledger.csv", ledger)
    write_csv("bank_statement.csv", bank)
    print(f"ledger.csv: {len(ledger)} rows, bank_statement.csv: {len(bank)} rows")

    # optional: save the answers, for checking the tool later
    if "--key" in sys.argv:
        with open("answer_key.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["problem", "reference"])
            writer.writerows(sorted(key))
        print("answer_key.csv written")
