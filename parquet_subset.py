import argparse
import pandas as pd

p = argparse.ArgumentParser()
p.add_argument("file")
p.add_argument("--country", default="United Kingdom")
p.add_argument("--month", default="2010-11")
args = p.parse_args()
subset = pd.read_parquet(args.file, engine="pyarrow", columns=["invoice","quantity","value_4dp"],
                         filters=[("kind","==","sale"),("country","==",args.country),("month","==",args.month)])
print(f"{len(subset):,} lines across {subset.invoice.nunique():,} invoices; gross £{subset.value_4dp.sum()/10000:,.2f}")
