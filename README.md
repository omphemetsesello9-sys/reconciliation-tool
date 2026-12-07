# Reconciliation Tool

A Python and SQL program that compares a company's **ledger** with its **bank statement** and reports every difference between them.

## The problem
A company's own records of payments should match what the bank says happened, but they often don't. Payments get recorded twice, go missing, or have the wrong amount. Finding these differences by hand is slow and error-prone, and finance and audit teams do it all the time. This tool automates the check.

## What it finds
1. **Duplicates:** the same payment listed twice in the bank statement
2. **Missing from the bank:** recorded in the ledger but not in the bank
3. **Missing from the ledger:** in the bank but never recorded
4. **Amount mismatches:** in both, but with different amounts

It prints a summary report and saves every problem to `issues.csv`, which can be opened in Excel.

## How it works
```
ledger.csv + bank_statement.csv
   -> Extract (read the files)
   -> Transform (clean: trim spaces, fix capitals in references, reject bad rows)
   -> Load (two SQLite tables)
   -> Check (SQL: GROUP BY / HAVING, NOT IN, JOIN)
   -> Report (console summary + issues.csv)
```

## About the data
All data is **synthetic** (made up). `generate_data.py` creates both files and plants a known set of problems so the tool's results can be checked. No real company, bank or customer data is used.

## How to run
You need Python 3. There is nothing else to install.

```
python generate_data.py     # optional: recreate the sample data
python recon_tool.py        # run the reconciliation
python -m unittest -v       # run the tests
```

## Example output
```
Matched exactly: 39
1. Duplicates in the bank statement (2)
2. In the ledger but missing from the bank (3)
3. In the bank but missing from the ledger (3)
4. Amounts that do not match (3)
Total problems found: 11
```

On the sample data it finds all 11 planted problems.

## What I learned
- Cleaning data so two sources can be compared (`INV-1011` vs ` inv-1011 `)
- SQL: `SELECT`, `WHERE`, `GROUP BY`, `HAVING`, subqueries with `NOT IN`, and `JOIN`
- Why a reconciliation run starts from fresh tables, and why `reference` must not be unique
- Structuring a program into small functions and testing each one with `unittest`

## Limitations and next steps
- Matching uses the reference only. Real bank references are often different from ledger references, so a fuzzy match on amount and date would be needed
- Dates can differ by a day or two between systems, so a date tolerance could be added
- A simple web page to upload two files and see the report
