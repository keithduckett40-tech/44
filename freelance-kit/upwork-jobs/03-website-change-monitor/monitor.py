#!/usr/bin/env python3
"""Website change monitor.

Checks one or more pages on an interval, extracts the part you care about
(a CSS selector or a regex), and alerts you the moment it changes.
Alerts: console, Telegram, email (SMTP), or any webhook (Slack/Discord).

Usage:
    python monitor.py --config config.json
    python monitor.py --url https://example.com --selector "#status" --interval 60

It respects the site: default interval is 60 seconds, adds random jitter,
backs off automatically on errors or HTTP 429, and sends a normal browser
User-Agent. Check the site's terms before monitoring it.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import random
import re
import smtplib
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


@dataclass
class Target:
    name: str
    url: str
    selector: str | None = None  # CSS selector to watch
    regex: str | None = None  # or a regex; first group (or whole match) is watched
    alert_when_contains: str | None = None  # optional: only alert when text contains this
    alert_when_missing: str | None = None  # optional: only alert when this text disappears


@dataclass
class Config:
    targets: list[Target]
    interval: int = 60
    jitter: int = 10
    state_file: str = "monitor_state.json"
    telegram_token: str | None = None
    telegram_chat_id: str | None = None
    webhook_url: str | None = None
    smtp: dict = field(default_factory=dict)  # host, port, user, password, to


def load_config(path: str) -> Config:
    raw = json.loads(Path(path).read_text())
    raw["targets"] = [Target(**t) for t in raw["targets"]]
    return Config(**raw)


def extract(html: str, t: Target) -> str:
    if t.selector:
        soup = BeautifulSoup(html, "html.parser")
        nodes = soup.select(t.selector)
        text = "\n".join(n.get_text(" ", strip=True) for n in nodes)
    else:
        text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    if t.regex:
        m = re.search(t.regex, text, re.S)
        text = (m.group(1) if m and m.groups() else m.group(0)) if m else ""
    return re.sub(r"\s+", " ", text).strip()


def should_alert(old: str | None, new: str, t: Target) -> bool:
    if old is None:
        return False  # first run just records a baseline
    if new == old:
        return False
    if t.alert_when_contains and t.alert_when_contains.lower() not in new.lower():
        return False
    if t.alert_when_missing and t.alert_when_missing.lower() in new.lower():
        return False
    return True


def notify(cfg: Config, subject: str, body: str) -> None:
    print(f"\n=== ALERT {datetime.now():%Y-%m-%d %H:%M:%S} ===\n{subject}\n{body}\n", flush=True)
    if cfg.telegram_token and cfg.telegram_chat_id:
        try:
            requests.post(
                f"https://api.telegram.org/bot{cfg.telegram_token}/sendMessage",
                json={"chat_id": cfg.telegram_chat_id, "text": f"{subject}\n\n{body}"[:4000]},
                timeout=15,
            )
        except requests.RequestException as e:
            print("telegram failed:", e)
    if cfg.webhook_url:
        try:
            requests.post(cfg.webhook_url, json={"text": f"{subject}\n{body}", "content": f"{subject}\n{body}"[:1900]}, timeout=15)
        except requests.RequestException as e:
            print("webhook failed:", e)
    if cfg.smtp.get("host"):
        try:
            msg = EmailMessage()
            msg["Subject"], msg["From"], msg["To"] = subject, cfg.smtp["user"], cfg.smtp["to"]
            msg.set_content(body)
            with smtplib.SMTP_SSL(cfg.smtp["host"], int(cfg.smtp.get("port", 465))) as s:
                s.login(cfg.smtp["user"], cfg.smtp["password"])
                s.send_message(msg)
        except Exception as e:  # noqa: BLE001
            print("email failed:", e)


def check_once(cfg: Config, state: dict, session: requests.Session) -> int:
    """Check every target once. Returns suggested extra wait (backoff) in seconds."""
    backoff = 0
    for t in cfg.targets:
        try:
            r = session.get(t.url, timeout=30)
            if r.status_code == 429:
                backoff = max(backoff, int(r.headers.get("Retry-After", "300")))
                print(f"[{t.name}] rate limited, backing off {backoff}s")
                continue
            r.raise_for_status()
        except requests.RequestException as e:
            print(f"[{t.name}] fetch failed: {e}")
            backoff = max(backoff, 120)
            continue
        new = extract(r.text, t)
        old = state.get(t.name, {}).get("text")
        if should_alert(old, new, t):
            diff = "\n".join(difflib.unified_diff((old or "").split(". "), new.split(". "), "before", "after", lineterm=""))
            notify(cfg, f"Change detected: {t.name}", f"{t.url}\n\n{diff[:3000]}")
        state[t.name] = {"text": new, "hash": hashlib.sha256(new.encode()).hexdigest(), "checked": datetime.now().isoformat(timespec="seconds")}
        print(f"[{datetime.now():%H:%M:%S}] {t.name}: {'changed' if old is not None and old != new else 'no change'}", flush=True)
    return backoff


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config")
    ap.add_argument("--url")
    ap.add_argument("--selector")
    ap.add_argument("--regex")
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--once", action="store_true", help="check once and exit (for cron / Task Scheduler)")
    a = ap.parse_args(argv)
    if a.config:
        cfg = load_config(a.config)
    elif a.url:
        cfg = Config(targets=[Target(name=a.url, url=a.url, selector=a.selector, regex=a.regex)], interval=a.interval)
    else:
        ap.error("give --config or --url")
    state_path = Path(cfg.state_file)
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    session = requests.Session()
    session.headers["User-Agent"] = UA
    while True:
        backoff = check_once(cfg, state, session)
        state_path.write_text(json.dumps(state, indent=2))
        if a.once:
            return
        wait = max(30, cfg.interval) + random.randint(0, cfg.jitter) + backoff
        time.sleep(wait)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
