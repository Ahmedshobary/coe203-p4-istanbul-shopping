# COE203 P4 prototype · Istanbul shopping transaction analysis

This is a working draft built around the published course topic (data cleaning,
analysis and visualization), **not yet matched to the Blackboard assignment**.
Confirm that the topic, input format, required analyses and permitted assistance
match the brief before adapting or submitting it.

## Run it
Python 3.10+ recommended. In Terminal, open this folder and run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze.py --input example/demo.csv --out demo-output
python -m unittest discover -s tests -v
```

For the real dataset, download and extract `customer_shopping_data.csv` from
[Mehmet Tahir Aslan, Customer Shopping Dataset – Retail Sales Data](https://www.kaggle.com/datasets/mehmettahiraslan/customer-shopping-dataset).
The raw file is not redistributed in this package. Run:

```sh
python analyze.py --input /path/to/customer_shopping_data.csv --out full-output
```

The checked-in `results/` folder is from the real dataset. The small
`example/demo.csv` fixture is fictional and intentionally contains mistakes.

## What the code does
1. Reads and checks the required headers; trims surrounding spaces and parses
   day-first dates into ISO YYYY-MM-DD. Counts missing values and invalid rows.
2. Uses invoice number to drop repeated equivalent records. Stops on conflicting
   records for the same invoice instead of silently picking one. This assumes
   one transaction per invoice for this source; it is not a universal rule for retail data.
3. Writes four CSV files (quality audit, category counts and units, monthly counts,
   mall counts) and a PNG with the category ranking and monthly comparison.
   The chart marks the first and last observed months as coverage boundaries.
4. Validates the price field, but does not estimate revenue. The dataset does
   not establish a pricing convention well enough for this prototype to use it.
   The program also ignores names, customer IDs, age and gender.

## Verified observations
- 99,457 of 99,457 rows passed these checks, across ten malls.
- Clothing was the largest category by transactions: 34,487, or 34.7%.
- March 2023 has 970 transactions, but data ends on March 8. That is not evidence
  of a sharp drop in full-month sales.
- These are results from this dataset, not a representative estimate of all malls
  or a causal explanation of what drives shopping.

## Next step
Compare the Blackboard brief against this draft, adjust any required analyses,
and check course rules for AI help and disclosure. Complete the contribution
statement truthfully after doing your own work; do not claim sole authorship of
this starter. This prototype was developed with AI assistance.
