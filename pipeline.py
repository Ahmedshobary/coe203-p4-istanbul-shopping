import argparse
import json
import sqlite3
from pathlib import Path

import pandas as pd

SHEET = "Year 2009-2010"
SOURCE = "https://doi.org/10.24432/C5CG6D"
SCALE = 10_000
COLUMNS = {"Invoice":"invoice", "StockCode":"stock_code", "Description":"description",
           "Quantity":"quantity", "InvoiceDate":"occurred_at", "Price":"price",
           "Customer ID":"customer_id", "Country":"country"}

def clean(raw):
    audit = []
    def record(problem, mask, treatment):
        audit.append({"problem":problem, "rows":int(mask.sum()), "treatment":treatment})

    df = raw.loc[:, list(COLUMNS)].rename(columns=COLUMNS).copy()
    repeated = df.duplicated(keep="first")
    record("Exact repeats after the first occurrence (raw fields)", repeated,
           "Flag and retain by default: lines lack unique IDs. Compare sales with repeats excluded.")
    for col in ("invoice", "stock_code", "description", "country"):
        original = df[col].astype("string")
        normalized = original.str.strip().replace("", pd.NA)
        if col in ("invoice", "stock_code"):
            normalized = normalized.str.upper()
        record(f"{col}: changed text", (original.notna() & normalized.isna()) |
               (original.ne(normalized).fillna(False)), "Trim whitespace and uppercase identifiers." if col in ("invoice","stock_code") else "Trim whitespace and preserve case.")
        df[col] = normalized
    desc_missing = df.description.isna()
    record("Missing descriptions", desc_missing, "Keep missing; identify items by stock code.")
    country_missing = df.country.isna()
    record("Missing country", country_missing, "Use Unknown only for report grouping.")
    df["country"] = df.country.fillna("Unknown")
    customer = pd.to_numeric(df.customer_id, errors="coerce")
    valid_customer = customer.notna() & customer.gt(0) & customer.mod(1).eq(0)
    record("Missing or unusable customer ID", ~valid_customer,
           "Keep anonymous sales in totals; exclude unknown IDs from distinct-customer counts.")
    df["customer_id"] = customer.where(valid_customer).astype("Int64")
    df["occurred_at"] = pd.to_datetime(df.occurred_at, errors="coerce")
    df["quantity"] = pd.to_numeric(df.quantity, errors="coerce")
    df["price"] = pd.to_numeric(df.price, errors="coerce")
    core_ok = (df.occurred_at.notna() & df.quantity.notna() & df.quantity.mod(1).eq(0)
               & df.price.notna() & df.price.abs().lt(1e9) & df.quantity.abs().lt(1e8)
               & df.invoice.notna() & df.stock_code.notna())
    record("Missing keys, invalid dates or invalid numeric fields", ~core_ok,
           "Exclude from metrics; store separately in rejected_lines using the original row.")
    cancel = df.invoice.str.startswith("C", na=False)
    negative = df.quantity.lt(0) & ~cancel
    nonpositive_price = df.price.le(0)
    record("Cancellation prefix C", cancel, "Keep as cancellations; never count as sales.")
    record("Negative quantity without C", negative, "Keep separately; do not assume all are returns.")
    record("Nonpositive unit price", nonpositive_price, "Exclude from gross sales; keep for audit.")
    record("Zero quantity", df.quantity.eq(0), "Exclude from gross sales; keep for audit.")
    # Keep invoice-line grain. Exclude clearly non-merchandise codes from gross item sales.
    non_item = df.stock_code.isin(["POST", "DOT", "BANK CHARGES", "AMAZONFEE", "M", "D",
                                "C2", "CRUK", "S", "B", "ADJUST", "ADJUST2"])
    record("Known non-merchandise codes", non_item,
           "Separate postage, fees and other listed service/adjustment codes; not a complete product taxonomy.")
    df["kind"] = "sale"
    df.loc[non_item, "kind"] = "non_item"
    df.loc[nonpositive_price | df.quantity.eq(0), "kind"] = "nonpositive"
    df.loc[negative, "kind"] = "negative"
    df.loc[cancel, "kind"] = "cancellation"
    df["exact_repeat"] = repeated
    df = df.loc[core_ok].copy()
    df["quantity"] = df.quantity.astype("int64")
    scaled_price = df.price.mul(SCALE)
    if (scaled_price.sub(scaled_price.round()).abs() > 0.0001).any():
        raise ValueError("Source contains prices with more than four decimal places; review precision.")
    df["price_4dp"] = scaled_price.round().astype("int64")
    if (df.quantity.abs().astype(float) * df.price_4dp.abs() > 9e18).any():
        raise ValueError("Line value exceeds safe integer range.")
    df["value_4dp"] = df.quantity.mul(df.price_4dp)
    df["month"] = df.occurred_at.dt.strftime("%Y-%m")
    rejected = raw.loc[~core_ok, list(COLUMNS)].rename(columns=COLUMNS).copy()
    rejected.insert(0, "sheet_row", rejected.index + 2)
    return df.drop(columns="price"), rejected, pd.DataFrame(audit)

def build(workbook, db_path, parquet=None):
    raw = pd.read_excel(workbook, sheet_name=SHEET, dtype={"Invoice":"string","StockCode":"string"})
    df, rejected, audit = clean(raw)
    sales = df.loc[df.kind.eq("sale")]
    kinds = df.groupby("kind").size().to_dict()
    stats = {"raw_rows": len(raw), "stored_rows":len(df), "rejected_rows":len(rejected),
             "sales_rows":len(sales), "gross_4dp":int(sales.value_4dp.sum()),
             "gross_without_repeats_4dp":int(sales.loc[~sales.exact_repeat,"value_4dp"].sum()),
             "anonymous_sale_rows":int(sales.customer_id.isna().sum()),
             "sale_invoices":int(sales.invoice.nunique()),
             "known_buyers":int(sales.customer_id.nunique()),
             "date_start":df.occurred_at.min().strftime("%Y-%m-%d"),
             "date_end":df.occurred_at.max().strftime("%Y-%m-%d"),
             "kinds":{k:int(v) for k,v in kinds.items()}}
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".building")
    temp.unlink(missing_ok=True)
    try:
        with sqlite3.connect(temp) as db:
            df.to_sql("lines", db, index=False, if_exists="replace")
            rejected.to_sql("rejected_lines", db, index=False, if_exists="replace")
            audit.to_sql("audit", db, index=False, if_exists="replace")
            pd.DataFrame({"metadata":[json.dumps(stats)]}).to_sql("run",db,index=False,if_exists="replace")
            db.execute("CREATE INDEX lines_summary ON lines(kind, country, month)")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    if parquet:
        df.to_parquet(parquet, index=False)
    return stats

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("workbook", type=Path)
    p.add_argument("--db", type=Path, default=Path("retail.sqlite"))
    p.add_argument("--parquet", type=Path)
    args = p.parse_args()
    print(json.dumps(build(args.workbook,args.db,args.parquet),indent=2))

