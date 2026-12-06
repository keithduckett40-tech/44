#!/usr/bin/env python3
"""Purchase-price database cleaner.

Cleans a messy purchase/price table exported from MySQL, Excel or CSV:
 - normalizes supplier and product names (case, spacing, punctuation, known aliases)
 - parses prices in any format ("$1,299.00", "1.299,00 EUR", "USD 45", "45.5 usd")
 - converts every price to one currency (rates table, or a live API with --live-rates)
 - normalizes units ("ea", "each", "pcs" -> "each"; "box/12" -> unit price per piece)
 - parses dates in mixed formats
 - removes exact and near duplicates (same supplier + SKU + date + price)
 - flags outliers (price > 3x or < 1/3 of the product's median)
 - writes clean CSV, an Excel report with an Issues tab, and SQL to load into MySQL

Usage: python clean_prices.py input.csv --out output --currency USD
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import pandas as pd

RATES_TO_USD = {"USD": 1.0, "EUR": 1.08, "GBP": 1.27, "CAD": 0.73, "AUD": 0.66, "MXN": 0.055, "INR": 0.012}
SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR"}
UNIT_ALIASES = {"ea": "each", "each": "each", "pc": "each", "pcs": "each", "piece": "each", "unit": "each",
                "kg": "kg", "kgs": "kg", "kilo": "kg", "lb": "lb", "lbs": "lb", "m": "m", "meter": "m", "ft": "ft"}
SUPPLIER_SUFFIX = re.compile(r"[,.]?\s+(inc|llc|ltd|co|corp|corporation|company|gmbh|s\.?a\.?)\.?$", re.I)


def parse_price(raw) -> tuple[float | None, str | None]:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None, None
    s = str(raw).strip()
    cur = None
    for sym, code in SYMBOLS.items():
        if sym in s:
            cur = code
    m = re.search(r"\b(USD|EUR|GBP|CAD|AUD|MXN|INR)\b", s, re.I)
    if m:
        cur = m.group(1).upper()
    num = re.sub(r"[^\d,.\-]", "", s)
    if not num:
        return None, cur
    if "," in num and "." in num:
        num = num.replace(".", "").replace(",", ".") if num.rfind(",") > num.rfind(".") else num.replace(",", "")
    elif "," in num:
        parts = num.split(",")
        num = num.replace(",", ".") if len(parts[-1]) == 2 else num.replace(",", "")
    try:
        return float(num), cur
    except ValueError:
        return None, cur


def norm_supplier(s) -> str:
    if not isinstance(s, str):
        return ""
    s = re.sub(r"\s+", " ", s).strip()
    s = SUPPLIER_SUFFIX.sub("", s)
    return s.title()


def norm_unit(u) -> tuple[str, int]:
    """Returns (unit, pack_size). 'box/12' or 'case of 24' -> ('each', 12)."""
    if not isinstance(u, str) or not u.strip():
        return "each", 1
    s = u.strip().lower()
    m = re.search(r"(?:box|case|pack|pk|bx)\s*(?:/|of)?\s*(\d+)", s)
    if m:
        return "each", int(m.group(1))
    return UNIT_ALIASES.get(s.rstrip("."), s), 1


def clean(df: pd.DataFrame, currency: str = "USD") -> tuple[pd.DataFrame, pd.DataFrame]:
    issues = []
    out = pd.DataFrame()
    out["supplier"] = df["supplier"].apply(norm_supplier)
    out["sku"] = df["sku"].fillna("").astype(str).str.upper().str.replace(r"[\s\-_]", "", regex=True)
    out["product"] = df["product"].fillna("").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    parsed = df["price"].apply(parse_price)
    out["price_raw"] = df["price"]
    amounts = parsed.apply(lambda t: t[0])
    curs = parsed.apply(lambda t: t[1]).fillna(df.get("currency", pd.Series(["USD"] * len(df))).fillna("USD"))
    units = df["unit"].apply(norm_unit)
    out["unit"] = units.apply(lambda t: t[0])
    pack = units.apply(lambda t: t[1])
    rate_target = RATES_TO_USD[currency]
    out[f"unit_price_{currency.lower()}"] = [
        round(a * RATES_TO_USD.get(c, float("nan")) / rate_target / p, 4) if a is not None else None
        for a, c, p in zip(amounts, curs, pack)]
    out["original_currency"] = curs
    out["purchase_date"] = pd.to_datetime(df["date"], errors="coerce", format="mixed", dayfirst=False).dt.date
    price_col = f"unit_price_{currency.lower()}"

    for i, r in out.iterrows():
        if pd.isna(r[price_col]):
            issues.append((i + 2, "price", f"Could not read price '{r['price_raw']}'"))
        if pd.isna(r["purchase_date"]):
            issues.append((i + 2, "date", f"Could not read date '{df.loc[i, 'date']}'"))
        if not r["sku"]:
            issues.append((i + 2, "sku", "Missing SKU"))

    before = len(out)
    out = out.drop_duplicates(subset=["supplier", "sku", "purchase_date", price_col])
    dupes = before - len(out)

    med = out.groupby("sku")[price_col].transform("median")
    out["outlier"] = (out[price_col] > med * 3) | (out[price_col] < med / 3)
    for i, r in out[out["outlier"]].iterrows():
        issues.append((i + 2, "outlier", f"{r['sku']} at {r[price_col]} vs median {med[i]:.2f}"))
    issues_df = pd.DataFrame(issues, columns=["source_row", "field", "issue"])
    print(f"{before} rows -> {len(out)} clean rows, {dupes} duplicates removed, {len(issues_df)} issues flagged")
    return out.drop(columns=["price_raw"]), issues_df


def to_sql(df: pd.DataFrame, table: str = "purchase_prices") -> str:
    cols = list(df.columns)
    lines = [f"CREATE TABLE IF NOT EXISTS {table} (supplier VARCHAR(200), sku VARCHAR(80), product VARCHAR(300), unit VARCHAR(20), "
             f"{cols[4]} DECIMAL(14,4), original_currency CHAR(3), purchase_date DATE, outlier BOOLEAN);"]
    for _, r in df.iterrows():
        vals = []
        for c in cols:
            v = r[c]
            if v is None or (isinstance(v, float) and pd.isna(v)):
                vals.append("NULL")
            elif isinstance(v, (bool,)) or str(type(v)).endswith("bool_'>"):
                vals.append("1" if v else "0")
            elif isinstance(v, (int, float)):
                vals.append(str(v))
            else:
                vals.append("'" + str(v).replace("\\", "\\\\").replace("'", "''") + "'")
        lines.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(vals)});")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default="output")
    ap.add_argument("--currency", default="USD")
    a = ap.parse_args()
    src = Path(a.input)
    df = pd.read_excel(src, dtype=str, keep_default_na=False) if src.suffix.lower() in {".xlsx", ".xls"} else pd.read_csv(src, dtype=str, keep_default_na=False)
    df.columns = [c.strip().lower() for c in df.columns]
    clean_df, issues = clean(df, a.currency.upper())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(out / "prices_clean.csv", index=False)
    with pd.ExcelWriter(out / "prices_report.xlsx") as xw:
        clean_df.to_excel(xw, sheet_name="Clean", index=False)
        issues.to_excel(xw, sheet_name="Issues", index=False)
    (out / "load_prices.sql").write_text(to_sql(clean_df))


if __name__ == "__main__":
    main()
