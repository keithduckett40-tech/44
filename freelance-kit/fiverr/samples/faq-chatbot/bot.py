"""Website FAQ chatbot: answers visitors from the business's own FAQ / docs.

- Drop the business's FAQs, policies or docs into knowledge/ as .md or .txt files.
- The bot finds the best-matching passage (TF-IDF retrieval, runs anywhere, no API cost).
- Optional: set OPENAI_API_KEY or ANTHROPIC_API_KEY and it rewrites the matched passages
  into a natural answer, grounded only in those passages.
- If it isn't confident, it says so and offers to collect the visitor's email for a human.
- /widget.js is a one-line embed for any website (WordPress, Shopify, Wix, plain HTML).

Run:  pip install flask scikit-learn && python bot.py
Embed: <script src="https://YOUR-BOT-HOST/widget.js"></script>
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

from flask import Flask, Response, jsonify, request
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE = Path(__file__).parent
KNOWLEDGE = BASE / "knowledge"
LEADS = BASE / "leads.jsonl"
BUSINESS = os.environ.get("BUSINESS_NAME", "Our team")
THRESHOLD = 0.18

app = Flask(__name__)


def load_passages() -> list[dict]:
    passages = []
    for f in sorted(KNOWLEDGE.glob("*.*")):
        text = f.read_text(encoding="utf-8")
        # Split on markdown headings / Q: lines so each answer is its own passage
        chunks = re.split(r"\n(?=#+ |Q: )", text)
        for c in chunks:
            c = c.strip()
            if len(c) > 20:
                title = c.splitlines()[0].lstrip("#Q: ").strip()
                body = "\n".join(c.splitlines()[1:]).strip() or c
                passages.append({"title": title, "body": body, "source": f.name})
    return passages


PASSAGES = load_passages()
VEC = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
MATRIX = VEC.fit_transform([p["title"] + " " + p["title"] + " " + p["body"] for p in PASSAGES]) if PASSAGES else None


def retrieve(q: str, k: int = 2) -> list[tuple[float, dict]]:
    if MATRIX is None:
        return []
    sims = cosine_similarity(VEC.transform([q]), MATRIX)[0]
    order = sims.argsort()[::-1][:k]
    return [(float(sims[i]), PASSAGES[i]) for i in order]


def llm_answer(question: str, passages: list[dict]) -> str | None:
    """Optional natural-language answer, grounded only in the retrieved passages."""
    context = "\n\n".join(f"{p['title']}\n{p['body']}" for p in passages)
    prompt = (f"Answer the customer's question using ONLY the information below. If it isn't there, say you're not sure.\n\n"
              f"{context}\n\nQuestion: {question}\nAnswer in 1-3 friendly sentences:")
    try:
        import requests
        if os.environ.get("ANTHROPIC_API_KEY"):
            r = requests.post("https://api.anthropic.com/v1/messages", timeout=20, headers={
                "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"},
                json={"model": os.environ.get("BOT_MODEL", "claude-haiku-5-5"), "max_tokens": 200, "messages": [{"role": "user", "content": prompt}]})
            return r.json()["content"][0]["text"].strip()
        if os.environ.get("OPENAI_API_KEY"):
            r = requests.post("https://api.openai.com/v1/chat/completions", timeout=20, headers={
                "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                json={"model": os.environ.get("BOT_MODEL", "gpt-4o-mini"), "messages": [{"role": "user", "content": prompt}]})
            return r.json()["choices"][0]["message"]["content"].strip()
    except Exception:  # noqa: BLE001  fall back to the plain passage
        return None
    return None


def answer(question: str) -> dict:
    q = question.strip()
    if not q:
        return {"reply": "Hi! Ask me anything about us.", "confident": True}
    if re.search(r"\b(hi|hello|hey)\b", q.lower()) and len(q.split()) <= 3:
        return {"reply": f"Hi! I'm the {BUSINESS} assistant. What can I help you with?", "confident": True}
    hits = retrieve(q)
    if not hits or hits[0][0] < THRESHOLD:
        return {"reply": "I'm not sure about that one. Leave your email and someone from the team will get back to you.",
                "confident": False, "ask_email": True}
    top = [p for s, p in hits if s >= THRESHOLD]
    reply = llm_answer(q, top) or top[0]["body"]
    return {"reply": reply, "confident": True, "source": top[0]["title"]}


@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    if data.get("email"):
        with LEADS.open("a") as f:
            f.write(json.dumps({"email": data["email"], "question": data.get("question", ""), "at": datetime.now().isoformat()}) + "\n")
        return jsonify({"reply": "Thanks! We'll email you soon.", "confident": True})
    resp = jsonify(answer(str(data.get("message", ""))[:500]))
    return resp


@app.after_request
def cors(r):
    r.headers["Access-Control-Allow-Origin"] = "*"
    r.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return r


@app.get("/widget.js")
def widget():
    return Response((BASE / "widget.js").read_text().replace("__HOST__", request.host_url.rstrip("/")), mimetype="application/javascript")


@app.get("/")
def demo():
    return (BASE / "demo.html").read_text()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
