#!/usr/bin/env python3
"""Pull event data from web pages into one clean CSV.

Most event pages (venues, Eventbrite-style listings, city calendars) embed
schema.org "Event" data as JSON-LD. This reads it, falls back to microdata
and common HTML patterns, normalizes dates/times to ISO, and writes a CSV
with consistent columns.

Usage:
    python events_to_csv.py urls.txt --out events.csv
    python events_to_csv.py page1.html page2.html --out events.csv   (saved pages work too)

Columns: name, start, end, timezone_offset, venue, address, city, region,
postal_code, country, price_min, price_max, currency, organizer, url, status, source
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

UA = {"User-Agent": "Mozilla/5.0 (compatible; event-collector/1.0)"}
COLS = ["name", "start", "end", "timezone_offset", "venue", "address", "city", "region", "postal_code", "country",
        "price_min", "price_max", "currency", "organizer", "url", "status", "source"]


def walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk(v)


def is_event(d: dict) -> bool:
    t = d.get("@type", "")
    types = t if isinstance(t, list) else [t]
    return any(str(x).endswith("Event") for x in types)


def iso(s):
    if not s:
        return "", ""
    s = str(s).strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        off = dt.strftime("%z")
        return dt.strftime("%Y-%m-%d %H:%M" if ("T" in s or ":" in s) else "%Y-%m-%d"), (off[:3] + ":" + off[3:]) if off else ""
    except ValueError:
        return s, ""


def first(x):
    return x[0] if isinstance(x, list) and x else x


def from_jsonld(e: dict, source: str) -> dict:
    loc = first(e.get("location")) or {}
    if isinstance(loc, str):
        loc = {"name": loc}
    addr = loc.get("address") or {}
    if isinstance(addr, str):
        addr = {"streetAddress": addr}
    offers = e.get("offers") or []
    offers = offers if isinstance(offers, list) else [offers]
    prices = []
    currency = ""
    for o in offers:
        for k in ("price", "lowPrice", "highPrice"):
            if o.get(k) not in (None, ""):
                try:
                    prices.append(float(str(o[k]).replace(",", "")))
                except ValueError:
                    pass
        currency = currency or o.get("priceCurrency", "")
    org = first(e.get("organizer")) or {}
    start, tz = iso(e.get("startDate"))
    end, _ = iso(e.get("endDate"))
    status = str(e.get("eventStatus", "")).rsplit("/", 1)[-1]
    return {
        "name": re.sub(r"\s+", " ", str(e.get("name", ""))).strip(),
        "start": start, "end": end, "timezone_offset": tz,
        "venue": loc.get("name", ""), "address": addr.get("streetAddress", ""),
        "city": addr.get("addressLocality", ""), "region": addr.get("addressRegion", ""),
        "postal_code": addr.get("postalCode", ""),
        "country": (addr.get("addressCountry", {}) or {}).get("name", "") if isinstance(addr.get("addressCountry"), dict) else addr.get("addressCountry", ""),
        "price_min": min(prices) if prices else "", "price_max": max(prices) if prices else "",
        "currency": currency, "organizer": org.get("name", "") if isinstance(org, dict) else str(org),
        "url": e.get("url", source), "status": status, "source": source,
    }


def extract(html: str, source: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    events = []
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        for d in walk(data):
            if is_event(d):
                events.append(from_jsonld(d, source))
    if True:  # also read microdata (duplicates are removed later)
        for node in soup.select('[itemtype*="schema.org"][itemtype$="Event"]'):
            g = lambda p: (node.select_one(f'[itemprop="{p}"]') or {}).get("content") or (node.select_one(f'[itemprop="{p}"]').get_text(strip=True) if node.select_one(f'[itemprop="{p}"]') else "")
            start, tz = iso(g("startDate"))
            events.append({**{c: "" for c in COLS}, "name": g("name"), "start": start, "timezone_offset": tz, "venue": g("location"), "source": source})
    return events


def load(src: str) -> str:
    if src.startswith("http"):
        r = requests.get(src, headers=UA, timeout=30)
        r.raise_for_status()
        time.sleep(1.5)  # polite delay between pages
        return r.text
    return Path(src).read_text(encoding="utf-8", errors="ignore")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sources", nargs="+", help="URLs, HTML files, or a .txt file with one URL per line")
    ap.add_argument("--out", default="events.csv")
    a = ap.parse_args(argv)
    srcs = []
    for s in a.sources:
        if s.endswith(".txt") and Path(s).exists():
            srcs += [l.strip() for l in Path(s).read_text().splitlines() if l.strip() and not l.startswith("#")]
        else:
            srcs.append(s)
    rows, seen = [], set()
    for s in srcs:
        try:
            for e in extract(load(s), s):
                key = (e["name"].lower(), e["start"], e["venue"].lower())
                if key not in seen:
                    seen.add(key)
                    rows.append(e)
        except Exception as ex:  # noqa: BLE001
            print(f"skip {s}: {ex}")
    rows.sort(key=lambda r: r["start"])
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} events from {len(srcs)} source(s) -> {a.out}")


if __name__ == "__main__":
    main()
