#!/usr/bin/env python3
"""Zoho CRM -> monday.com CRM migration.

1. Exports every record from the Zoho CRM modules you choose (Leads, Contacts,
   Accounts, Deals...) with the REST API, following pagination, into JSON backups.
2. Maps Zoho fields to monday board columns with a simple mapping file.
3. Creates the items on monday boards (GraphQL API), in batches, with retries.
4. Links Contacts to their Accounts and Deals to Contacts (board-relation columns).
5. Writes a reconciliation report: Zoho count vs monday count per module, and every
   record that failed with the reason. It's safe to re-run: already-migrated IDs are skipped.

Config (mapping.json):
{
  "zoho": {"dc": "com", "client_id": "...", "client_secret": "...", "refresh_token": "..."},
  "monday": {"token": "..."},
  "modules": [
    {"zoho_module": "Accounts", "board_id": 123, "name_field": "Account_Name",
     "columns": {"Phone": ["phone", "phone"], "Website": ["link", "website"], "Industry": ["text", "text0"]}},
    {"zoho_module": "Contacts", "board_id": 456, "name_field": ["First_Name", "Last_Name"],
     "columns": {"Email": ["email", "email"], "Phone": ["phone", "phone"], "Lead_Source": ["status", "status"]},
     "relations": {"Account_Name": ["Accounts", "connect_boards"]}}
  ]
}
Column spec = [monday column type, monday column id].

Usage:
    python migrate.py --config mapping.json --dry-run     # export + show what would be created
    python migrate.py --config mapping.json               # do it
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import requests

STATE = Path("migration_state.json")  # zoho_id -> monday item id


class Zoho:
    def __init__(self, cfg: dict, session=None):
        self.cfg, self.s = cfg, session or requests.Session()
        self.base = f"https://www.zohoapis.{cfg.get('dc', 'com')}/crm/v8"
        self.token = None

    def _auth(self):
        r = self.s.post(f"https://accounts.zoho.{self.cfg.get('dc', 'com')}/oauth/v2/token", params={
            "refresh_token": self.cfg["refresh_token"], "client_id": self.cfg["client_id"],
            "client_secret": self.cfg["client_secret"], "grant_type": "refresh_token"}, timeout=30)
        r.raise_for_status()
        self.token = r.json()["access_token"]

    def records(self, module: str, fields: list[str]):
        if not self.token:
            self._auth()
        page_token = None
        while True:
            params = {"fields": ",".join(sorted(set(fields))), "per_page": 200}
            if page_token:
                params["page_token"] = page_token
            r = self.s.get(f"{self.base}/{module}", params=params, headers={"Authorization": f"Zoho-oauthtoken {self.token}"}, timeout=60)
            if r.status_code == 401:
                self._auth()
                continue
            if r.status_code == 204:
                return
            r.raise_for_status()
            body = r.json()
            yield from body.get("data", [])
            info = body.get("info", {})
            if not info.get("more_records"):
                return
            page_token = info.get("next_page_token")


class Monday:
    URL = "https://api.monday.com/v2"

    def __init__(self, token: str, session=None):
        self.s = session or requests.Session()
        self.s.headers.update({"Authorization": token, "API-Version": "2025-04", "Content-Type": "application/json"})

    def create_item(self, board_id: int, name: str, values: dict) -> str:
        q = "mutation ($b: ID!, $n: String!, $v: JSON!) { create_item (board_id: $b, item_name: $n, column_values: $v) { id } }"
        for attempt in range(5):
            r = self.s.post(self.URL, json={"query": q, "variables": {"b": str(board_id), "n": name[:255], "v": json.dumps(values)}}, timeout=60)
            if r.status_code == 429 or "ComplexityException" in r.text:
                time.sleep(2 ** attempt * 5)
                continue
            r.raise_for_status()
            data = r.json()
            if data.get("errors"):
                raise RuntimeError(data["errors"][0].get("message", "monday error"))
            return data["data"]["create_item"]["id"]
        raise RuntimeError("monday rate limit: gave up after 5 retries")


def to_monday(col_type: str, value):
    """Convert a Zoho value to monday's column_values format."""
    if value in (None, "", []):
        return None
    if isinstance(value, dict):  # lookup fields like {"name": "...", "id": "..."}
        value = value.get("name") or value.get("id")
    if col_type == "email":
        return {"email": value, "text": value}
    if col_type == "phone":
        return {"phone": "".join(ch for ch in str(value) if ch.isdigit() or ch == "+"), "countryShortName": "US"}
    if col_type == "status":
        return {"label": str(value)}
    if col_type == "date":
        return {"date": str(value)[:10]}
    if col_type == "numbers":
        return str(value)
    if col_type == "link":
        v = str(value)
        return {"url": v if v.startswith("http") else "https://" + v, "text": v}
    if col_type == "long_text":
        return {"text": str(value)}
    return str(value)  # text and anything else


def item_name(rec: dict, name_field) -> str:
    if isinstance(name_field, list):
        return " ".join(str(rec.get(f) or "") for f in name_field).strip() or rec["id"]
    v = rec.get(name_field)
    return (v.get("name") if isinstance(v, dict) else v) or rec["id"]


def run(cfg: dict, dry_run: bool, zoho: Zoho | None = None, monday: Monday | None = None, out=Path("export")) -> dict:
    zoho = zoho or Zoho(cfg["zoho"])
    monday = monday or Monday(cfg["monday"]["token"])
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    out.mkdir(exist_ok=True)
    report = {}
    for m in cfg["modules"]:
        mod = m["zoho_module"]
        fields = list(m["columns"]) + list(m.get("relations", {}))
        fields += m["name_field"] if isinstance(m["name_field"], list) else [m["name_field"]]
        recs = list(zoho.records(mod, fields))
        (out / f"{mod}.json").write_text(json.dumps(recs, indent=1))
        created = skipped = 0
        failures = []
        for rec in recs:
            if rec["id"] in state:
                skipped += 1
                continue
            values = {}
            for zf, (ctype, cid) in m["columns"].items():
                v = to_monday(ctype, rec.get(zf))
                if v is not None:
                    values[cid] = v
            for zf, (target_mod, cid) in m.get("relations", {}).items():
                ref = rec.get(zf)
                ref_id = ref.get("id") if isinstance(ref, dict) else None
                if ref_id and ref_id in state:
                    values[cid] = {"item_ids": [int(state[ref_id])]}
            name = item_name(rec, m["name_field"])
            if dry_run:
                print(f"[dry-run] {mod} -> board {m['board_id']}: {name} {json.dumps(values)[:120]}")
                created += 1
                continue
            try:
                state[rec["id"]] = monday.create_item(m["board_id"], name, values)
                created += 1
                STATE.write_text(json.dumps(state))
            except Exception as e:  # noqa: BLE001
                failures.append({"zoho_id": rec["id"], "name": name, "error": str(e)})
        report[mod] = {"zoho_records": len(recs), "created": created, "already_migrated": skipped, "failed": failures}
    Path("migration_report.json").write_text(json.dumps(report, indent=2))
    for mod, r in report.items():
        print(f"{mod}: {r['zoho_records']} in Zoho, {r['created']} created, {r['already_migrated']} skipped, {len(r['failed'])} failed")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    run(json.loads(Path(a.config).read_text()), a.dry_run)
