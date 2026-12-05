"""Integration test against a real PostgreSQL (DATABASE_URL)."""
import os

import app as sms

sms.init_db()
with sms.db() as c:
    c.execute("TRUNCATE messages, orders, customers")
    c.execute("INSERT INTO customers (phone, name) VALUES ('+15551234567', 'Ana')")
    c.execute("INSERT INTO orders VALUES (1042, '+15551234567', 'Out for delivery', '2026-12-08')")

client = sms.app.test_client()

r = client.post("/sms", data={"From": "(555) 123-4567", "Body": "status 1042"})
assert b"Order #1042: Out for delivery. Estimated: Dec 08." in r.data, r.data

r = client.post("/sms", json={"from": "+1 555 999 0000", "body": "STATUS 1042"})
assert "couldn't find" in r.get_json()["reply"]  # someone else's order is not revealed

r = client.post("/sms", json={"from": "5551234567", "body": "HOURS"})
assert "Mon-Fri" in r.get_json()["reply"]

r = client.post("/sms", json={"from": "5551234567", "body": "STOP"})
assert r.get_json()["reply"] is None
r = client.post("/sms", json={"from": "5551234567", "body": "STATUS 1042"})
assert r.get_json()["reply"] is None  # opted out: no replies
r = client.post("/sms", json={"from": "5551234567", "body": "START"})
assert "subscribed again" in r.get_json()["reply"]

with sms.db() as c:
    n = c.execute("SELECT count(*) FROM messages").fetchone()[0]
assert n == 6, n
print("all SMS webhook tests passed against PostgreSQL")
