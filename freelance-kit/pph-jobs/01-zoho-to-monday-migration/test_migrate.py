"""Tests the migration end to end with fake Zoho and monday APIs (no network)."""
import json
import os
import tempfile
from pathlib import Path

os.chdir(tempfile.mkdtemp())
import sys
sys.path.insert(0, str(Path(__file__).parent))
import migrate


class FakeResp:
    def __init__(self, status, body):
        self.status_code, self._body, self.text = status, body, json.dumps(body)

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


ZOHO_DATA = {
    "Accounts": [[{"id": "a1", "Account_Name": "Acme Ltd", "Phone": "+44 20 7946 0000", "Website": "acme.co.uk"}],
                 [{"id": "a2", "Account_Name": "Globex", "Phone": None, "Website": ""}]],
    "Contacts": [[{"id": "c1", "First_Name": "Ana", "Last_Name": "Silva", "Email": "ana@acme.co.uk", "Lead_Source": "Web",
                   "Account_Name": {"name": "Acme Ltd", "id": "a1"}}]],
}


class FakeZohoSession:
    def __init__(self):
        self.pages = {k: list(v) for k, v in ZOHO_DATA.items()}

    def post(self, url, params=None, timeout=None):
        return FakeResp(200, {"access_token": "tok"})

    def get(self, url, params=None, headers=None, timeout=None):
        mod = url.rsplit("/", 1)[-1]
        page = self.pages[mod].pop(0)
        return FakeResp(200, {"data": page, "info": {"more_records": bool(self.pages[mod]), "next_page_token": "x"}})


class FakeMondaySession:
    def __init__(self):
        self.headers, self.created, self.n = {}, [], 100

    def post(self, url, json=None, timeout=None):
        self.n += 1
        v = json["variables"]
        self.created.append((v["b"], v["n"], __import__("json").loads(v["v"])))
        if self.n == 102:
            return FakeResp(429, {})  # one rate limit, should retry
        return FakeResp(200, {"data": {"create_item": {"id": str(self.n)}}})


migrate.time.sleep = lambda s: None
cfg = {"modules": [
    {"zoho_module": "Accounts", "board_id": 1, "name_field": "Account_Name",
     "columns": {"Phone": ["phone", "phone"], "Website": ["link", "website"]}},
    {"zoho_module": "Contacts", "board_id": 2, "name_field": ["First_Name", "Last_Name"],
     "columns": {"Email": ["email", "email"], "Lead_Source": ["status", "status"]},
     "relations": {"Account_Name": ["Accounts", "account"]}},
]}
ms = FakeMondaySession()
z = migrate.Zoho({"refresh_token": "r", "client_id": "c", "client_secret": "s"}, FakeZohoSession())
rep = migrate.run(cfg, False, zoho=z, monday=migrate.Monday("t", ms))
assert rep["Accounts"]["created"] == 2 and rep["Contacts"]["created"] == 1, rep
acme = [c for c in ms.created if c[1] == "Acme Ltd"][0]
assert acme[2]["phone"]["phone"] == "+442079460000" and acme[2]["website"]["url"] == "https://acme.co.uk"
ana = ms.created[-1]
assert ana[1] == "Ana Silva" and ana[2]["email"]["email"] == "ana@acme.co.uk" and ana[2]["status"] == {"label": "Web"}
acme_item = json.loads(Path("migration_state.json").read_text())["a1"]
assert ana[2]["account"] == {"item_ids": [int(acme_item)]}, ana  # contact linked to its account

# Re-run: nothing duplicated
z2 = migrate.Zoho({"refresh_token": "r", "client_id": "c", "client_secret": "s"}, FakeZohoSession())
rep2 = migrate.run(cfg, False, zoho=z2, monday=migrate.Monday("t", FakeMondaySession()))
assert rep2["Accounts"]["created"] == 0 and rep2["Accounts"]["already_migrated"] == 2
print("all migration tests passed")
