"""Clean and summarize the public Istanbul shopping CSV."""
import argparse
import csv
from collections import Counter
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ("invoice_no", "category", "quantity", "price", "invoice_date", "shopping_mall")


def clean(path):
    """Return valid transactions and an audit count by rejected row type."""
    rows, seen_records, audit = [], {}, Counter()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(FIELDS) - set(reader.fieldnames or ())
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
        for raw in reader:
            audit["input_rows"] += 1
            item = {key: (raw.get(key) or "").strip() for key in FIELDS}
            if not all(item.values()):
                audit["missing_value"] += 1
                continue
            try:
                purchased = datetime.strptime(item["invoice_date"], "%d/%m/%Y").date()
                units = int(item["quantity"])
                amount = Decimal(item["price"])
                if units <= 0 or not amount.is_finite() or amount < 0:
                    raise ValueError
            except (ValueError, InvalidOperation):
                audit["invalid_value"] += 1
                continue
            record = (purchased.isoformat(), item["category"], units, item["shopping_mall"], amount)
            key = item["invoice_no"]
            if key in seen_records:
                old = seen_records[key]
                if old != record:
                    raise ValueError(f"Conflicting data for invoice {key}")
                audit["duplicate_invoice"] += 1
                continue
            seen_records[key] = record
            rows.append(record)
    audit["accepted_rows"] = len(rows)
    return rows, audit


def summarize(rows):
    category_count, category_units, month_count, mall_count = (Counter() for _ in range(4))
    for date, category, units, mall, _ in rows:
        category_count[category] += 1
        category_units[category] += units
        month_count[date[:7]] += 1
        mall_count[mall] += 1
    return category_count, category_units, month_count, mall_count


def write_outputs(rows, audit, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import StrMethodFormatter

    out.mkdir(parents=True, exist_ok=True)

    def write(name, header, data):
        with (out / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(data)

    categories, units, months, malls = summarize(rows)
    write("audit.csv", ("metric", "count"), ((key, audit[key]) for key in
          ("input_rows", "accepted_rows", "missing_value", "invalid_value", "duplicate_invoice")))
    write("categories.csv", ("category", "transactions", "items"), (
        (key, count, units[key]) for key, count in categories.most_common()))
    write("months.csv", ("month", "transactions"), sorted(months.items()))
    write("malls.csv", ("mall", "transactions"), malls.most_common())

    fig, axes = plt.subplots(2, 1, figsize=(10, 8), layout="constrained")
    ordered = sorted(categories, key=categories.get)
    axes[0].barh(ordered, [categories[x] for x in ordered], color="#126C70")
    axes[0].set(title="Transactions by product category", xlabel="Transactions")
    axes[0].xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    times = sorted(months)
    axes[1].plot(times, [months[x] for x in times], color="#1F5586", marker="o", markersize=3)
    # End months mark the observed boundaries; neither is guaranteed to be complete.
    axes[1].scatter([times[0], times[-1]], [months[times[0]], months[times[-1]]],
                    color="#BA5100", zorder=3, label="Coverage boundary")
    axes[1].legend(frameon=False)
    tick_indices = sorted(set(range(0, len(times), 3)) | {len(times) - 1})
    axes[1].set_xticks(tick_indices, [times[i] for i in tick_indices], rotation=35, ha="right")
    axes[1].set(title="Transactions by observed month", ylabel="Transactions")
    axes[1].yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    fig.savefig(out / "transactions.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to source CSV")
    parser.add_argument("--out", default=Path("output"), type=Path, help="Report folder")
    args = parser.parse_args()
    try:
        rows, audit = clean(args.input)
        if not rows:
            raise ValueError("No valid transactions found")
        write_outputs(rows, audit, args.out)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"Analysis failed: {error}\n")
    print(f"{len(rows):,} accepted of {audit['input_rows']:,} input rows → {args.out}")


if __name__ == "__main__":
    main()
