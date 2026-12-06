import bot
c = bot.app.test_client()
def ask(m): return c.post("/chat", json={"message": m}).get_json()
r = ask("when are you open on saturday?"); assert "Saturday 9am-1pm" in r["reply"], r
r = ask("is the estimate free?"); assert "free" in r["reply"].lower() and r["source"].startswith("Do you offer free"), r
r = ask("can I pay by card"); assert "card" in r["reply"], r
r = ask("do you sell pizza delivery to mars"); assert r.get("ask_email"), r
r = c.post("/chat", json={"email": "ana@example.com", "question": "pizza?"}).get_json(); assert "Thanks" in r["reply"]
assert "ana@example.com" in bot.LEADS.read_text()
assert c.get("/widget.js").status_code == 200
print("chatbot tests passed")
