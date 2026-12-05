#!/usr/bin/env python3
"""Preforeclosure lead pipeline.

Takes raw lis pendens / foreclosure filing exports (CSV or Excel, any column
names), and produces one clean, deduplicated, scored lead list ready for a CRM
or skip-tracing upload.

Steps:
 1. Load every file in ./input (CSV/XLSX), map messy column names to a standard set.
 2. Clean: proper-case names, split owner names, normalize addresses and ZIPs,
    parse filing dates and amounts.
 3. Dedupe by case number, then by normalized property address (keep newest filing).
 4. Score each lead 0-100 (newer filing, higher equity estimate, absentee owner, etc.).
 5. Write leads_clean.csv (CRM import) and leads_report.xlsx (sorted, with a summary tab).
 6. Remember what was already processed so the next run only flags NEW leads.

Usage: python pipeline.py --input input --out output
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime
from pathlib import Path

import pandas as pd

COLUMN_MAP = {
    "case_number": ["case", "case number", "case no", "case #", "docket", "file number"],
    "filing_date": ["filing date", "filed", "date filed", "recorded", "record date", "lis pendens date"],
    "owner": ["owner", "defendant", "borrower", "owner name", "grantor", "respondent"],
    "property_address": ["property address", "address", "site address", "situs", "prop address"],
    "city": ["city", "property city", "site city"],
    "zip": ["zip", "zip code", "postal", "property zip"],
    "mailing_address": ["mailing address", "mail address", "owner address"],
    "plaintiff": ["plaintiff", "lender", "petitioner", "bank"],
    "amount": ["amount", "judgment", "loan amount", "original amount", "debt"],
    "est_value": ["value", "assessed value", "market value", "est value", "estimated value"],
    "county": ["county"],
}
STREET_ABBR = {"STREET": "ST", "AVENUE": "AVE", "ROAD": "RD", "DRIVE": "DR", "LANE": "LN", "COURT": "CT",
               "BOULEVARD": "BLVD", "PLACE": "PL", "TERRACE": "TER", "CIRCLE": "CIR", "PARKWAY": "PKWY",
               "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W", "APARTMENT": "APT", "SUITE": "STE"}


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    lookup = {}
    for std, aliases in COLUMN_MAP.items():
        for col in df.columns:
            c = re.sub(r"[^a-z# ]", " ", str(col).lower()).strip()
            c = re.sub(r"\s+", " ", c)
            if c == std.replace("_", " ") or c in aliases:
                lookup.setdefault(col, std)
    out = df.rename(columns=lookup)
    for std in COLUMN_MAP:
        if std not in out.columns:
            out[std] = None
    return out[list(COLUMN_MAP)]


def norm_address(a) -> str:
    if not isinstance(a, str) or not a.strip():
        return ""
    s = re.sub(r"[.,#]", " ", a.upper())
    words = [STREET_ABBR.get(w, w) for w in s.split()]
    return " ".join(words)


def proper(s) -> str:
    if not isinstance(s, str):
        return ""
    s = re.sub(r"\s+", " ", s).strip()
    return " ".join(w.capitalize() if not re.fullmatch(r"(LLC|LP|INC|II|III|IV|USA|NA)", w.upper()) else w.upper() for w in s.split())


def split_owner(owner: str) -> tuple[str, str, bool]:
    """Returns (first, last, is_entity). Handles 'LAST, FIRST' and 'FIRST LAST'."""
    if not owner:
        return "", "", False
    first_owner = re.split(r"\s+(?:AND|&)\s+|;", owner, flags=re.I)[0].strip()
    if re.search(r"\b(LLC|INC|TRUST|BANK|CORP|LP|ESTATE|COMPANY|ASSOC)\b", first_owner, re.I):
        return "", proper(first_owner), True
    if "," in first_owner:
        last, first = [p.strip() for p in first_owner.split(",", 1)]
    else:
        parts = first_owner.split()
        first, last = (" ".join(parts[:-1]), parts[-1]) if len(parts) > 1 else ("", parts[0])
    return proper(first.split()[0] if first else ""), proper(last), False


def to_money(v) -> float | None:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = re.sub(r"[^\d.]", "", str(v))
    return float(s) if s else None


def score(row, today: date) -> int:
    s = 40
    if pd.notna(row["filing_date"]):
        age = (today - row["filing_date"].date()).days
        s += 30 if age <= 30 else 20 if age <= 90 else 10 if age <= 180 else 0
    if row["equity_pct"] is not None and not pd.isna(row["equity_pct"]):
        s += 20 if row["equity_pct"] >= 40 else 10 if row["equity_pct"] >= 20 else -10 if row["equity_pct"] < 0 else 0
    if row["absentee_owner"]:
        s += 10
    if row["owner_is_entity"]:
        s -= 10
    return max(0, min(100, s))


def run(input_dir: Path, out_dir: Path, today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    frames = []
    for f in sorted(input_dir.iterdir()):
        if f.suffix.lower() == ".csv":
            raw = pd.read_csv(f, dtype=str)
        elif f.suffix.lower() in {".xlsx", ".xls"}:
            raw = pd.read_excel(f, dtype=str)
        else:
            continue
        df = map_columns(raw)
        df["source_file"] = f.name
        frames.append(df)
    if not frames:
        raise SystemExit(f"No CSV/XLSX files in {input_dir}")
    df = pd.concat(frames, ignore_index=True)

    df["filing_date"] = pd.to_datetime(df["filing_date"], errors="coerce", format="mixed")
    df["owner"] = df["owner"].fillna("").str.strip()
    names = df["owner"].apply(split_owner)
    df["owner_first"], df["owner_last"], df["owner_is_entity"] = zip(*names)
    df["property_address_norm"] = df["property_address"].apply(norm_address)
    df["mailing_address_norm"] = df["mailing_address"].apply(norm_address)
    df["absentee_owner"] = (df["mailing_address_norm"] != "") & (df["mailing_address_norm"] != df["property_address_norm"])
    df["zip"] = df["zip"].fillna("").astype(str).str.extract(r"(\d{5})", expand=False).fillna("")
    df["city"] = df["city"].apply(proper)
    df["amount"] = df["amount"].apply(to_money)
    df["est_value"] = df["est_value"].apply(to_money)
    df["equity_pct"] = df.apply(
        lambda r: round((r["est_value"] - r["amount"]) / r["est_value"] * 100, 1) if r["est_value"] and r["amount"] is not None else None, axis=1)
    df["case_number"] = df["case_number"].fillna("").str.upper().str.replace(r"\s+", "", regex=True)

    before = len(df)
    df = df.sort_values("filing_date", ascending=False, na_position="last")
    has_case = df["case_number"] != ""
    df = pd.concat([df[has_case].drop_duplicates("case_number"), df[~has_case]])
    has_addr = df["property_address_norm"] != ""
    df = pd.concat([df[has_addr].drop_duplicates("property_address_norm"), df[~has_addr]])
    dupes = before - len(df)

    df["score"] = df.apply(lambda r: score(r, today), axis=1)
    out_dir.mkdir(parents=True, exist_ok=True)
    seen_file = out_dir / "seen_cases.json"
    seen = set(json.loads(seen_file.read_text())) if seen_file.exists() else set()
    key = df["case_number"].where(df["case_number"] != "", df["property_address_norm"])
    df["is_new"] = ~key.isin(seen)
    seen_file.write_text(json.dumps(sorted(seen | set(key))))

    df = df.sort_values(["is_new", "score"], ascending=[False, False])
    cols = ["is_new", "score", "case_number", "filing_date", "owner_first", "owner_last", "owner", "owner_is_entity",
            "property_address", "city", "zip", "county", "mailing_address", "absentee_owner", "plaintiff",
            "amount", "est_value", "equity_pct", "source_file"]
    clean = df[cols].copy()
    clean["filing_date"] = clean["filing_date"].dt.strftime("%Y-%m-%d")
    clean.to_csv(out_dir / "leads_clean.csv", index=False)
    with pd.ExcelWriter(out_dir / "leads_report.xlsx") as xw:
        clean.to_excel(xw, sheet_name="Leads", index=False)
        pd.DataFrame({
            "Metric": ["Rows loaded", "Duplicates removed", "Unique leads", "New this run", "Absentee owners", "Score 70+"],
            "Value": [before, dupes, len(clean), int(clean["is_new"].sum()), int(clean["absentee_owner"].sum()), int((clean["score"] >= 70).sum())],
        }).to_excel(xw, sheet_name="Summary", index=False)
    print(f"{before} rows -> {len(clean)} unique leads ({dupes} duplicates removed, {int(clean['is_new'].sum())} new)")
    return clean


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="input")
    ap.add_argument("--out", default="output")
    a = ap.parse_args()
    run(Path(a.input), Path(a.out))
