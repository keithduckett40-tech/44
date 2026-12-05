"""Stand-in for the client's existing code: any function that takes inputs and returns a result."""
import csv


def run(input_path: str, multiplier: float) -> str:
    total = 0.0
    rows = 0
    with open(input_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            total += float(row.get("amount") or 0) * multiplier
            rows += 1
    return f"Processed {rows} rows. Total: {total:,.2f}"
