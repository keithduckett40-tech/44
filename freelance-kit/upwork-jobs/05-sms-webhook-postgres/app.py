"""SMS webhook backend: receives inbound text messages, looks things up in PostgreSQL, replies.

Works with Twilio's inbound SMS webhook (form-encoded From/Body) and with any
provider that POSTs JSON {"from": "...", "body": "..."} (Telnyx, Plivo, custom).

Example commands a texter can send:
    STATUS 1042      -> order status for order #1042 (only if it belongs to their phone)
    HOURS            -> business hours
    STOP / START     -> opt out / back in (stored in DB, honored on every message)
    anything else    -> help text; message is logged for staff

Env:
    DATABASE_URL=postgresql://user:pass@host:5432/db
    TWILIO_AUTH_TOKEN=...   (optional: verifies X-Twilio-Signature)

Run:
    pip install flask "psycopg[binary]"
    python app.py            # or: gunicorn app:app
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
from xml.sax.saxutils import escape

import psycopg
from flask import Flask, Response, abort, jsonify, request

app = Flask(__name__)
DB_URL = os.environ.get("DATABASE_URL", "postgresql://localhost/sms")
TWILIO_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (phone TEXT PRIMARY KEY, name TEXT, opted_out BOOLEAN NOT NULL DEFAULT FALSE);
CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, phone TEXT REFERENCES customers(phone), status TEXT NOT NULL, eta DATE);
CREATE TABLE IF NOT EXISTS messages (id BIGSERIAL PRIMARY KEY, phone TEXT NOT NULL, body TEXT NOT NULL,
    reply TEXT, received_at TIMESTAMPTZ NOT NULL DEFAULT now());
"""
HELP = "Reply STATUS <order #> for an order update, HOURS for opening hours, or STOP to opt out."


def db():
    return psycopg.connect(DB_URL, autocommit=True)


def init_db() -> None:
    with db() as conn:
        conn.execute(SCHEMA)


def normalize_phone(p: str) -> str:
    digits = re.sub(r"\D", "", p or "")
    if len(digits) == 10:
        digits = "1" + digits
    return "+" + digits if digits else ""


def handle(phone: str, body: str) -> str | None:
    text = (body or "").strip()
    word = text.split()[0].upper() if text else ""
    with db() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO customers (phone) VALUES (%s) ON CONFLICT DO NOTHING", (phone,))
        if word in {"STOP", "UNSUBSCRIBE", "CANCEL", "END", "QUIT"}:
            cur.execute("UPDATE customers SET opted_out = TRUE WHERE phone = %s", (phone,))
            reply = None  # carriers/Twilio send the opt-out confirmation themselves
        elif word in {"START", "UNSTOP"}:
            cur.execute("UPDATE customers SET opted_out = FALSE WHERE phone = %s", (phone,))
            reply = "You're subscribed again. " + HELP
        else:
            cur.execute("SELECT opted_out FROM customers WHERE phone = %s", (phone,))
            if cur.fetchone()[0]:
                reply = None
            elif word == "STATUS":
                m = re.search(r"\d+", text)
                if not m:
                    reply = "Send STATUS followed by your order number, e.g. STATUS 1042."
                else:
                    cur.execute("SELECT status, eta FROM orders WHERE id = %s AND phone = %s", (int(m.group()), phone))
                    row = cur.fetchone()
                    if row:
                        eta = f" Estimated: {row[1]:%b %d}." if row[1] else ""
                        reply = f"Order #{m.group()}: {row[0]}.{eta}"
                    else:
                        reply = f"We couldn't find order #{m.group()} for this number."
            elif word == "HOURS":
                reply = "We're open Mon-Fri 9am-6pm, Sat 10am-2pm."
            else:
                reply = "Thanks, we got your message. " + HELP
        cur.execute("INSERT INTO messages (phone, body, reply) VALUES (%s, %s, %s)", (phone, text, reply))
    return reply


def valid_twilio_signature() -> bool:
    if not TWILIO_TOKEN:
        return True
    sig = request.headers.get("X-Twilio-Signature", "")
    data = request.url + "".join(k + v for k, v in sorted(request.form.items()))
    expected = base64.b64encode(hmac.new(TWILIO_TOKEN.encode(), data.encode(), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(sig, expected)


@app.post("/sms")
def sms():
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        phone, body = payload.get("from", ""), payload.get("body", "")
        reply = handle(normalize_phone(phone), body)
        return jsonify({"reply": reply})
    if not valid_twilio_signature():
        abort(403)
    reply = handle(normalize_phone(request.form.get("From", "")), request.form.get("Body", ""))
    twiml = "<Response>" + (f"<Message>{escape(reply)}</Message>" if reply else "") + "</Response>"
    return Response('<?xml version="1.0" encoding="UTF-8"?>' + twiml, mimetype="application/xml")


@app.get("/health")
def health():
    with db() as conn:
        conn.execute("SELECT 1")
    return {"ok": True}


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
