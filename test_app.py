"""Offline web tests with a fake LLM: python test_app.py"""
import os
from argon2 import PasswordHasher
os.environ.update(AGENT_DB=":memory:", SESSION_SECRET="t" * 40,
                  APP_PASSWORD_HASH=PasswordHasher().hash("test-only"))
import agent, app as web

agent.run_agent.__defaults__ = (lambda m: {"role": "assistant", "content": "hi"}, print)
c = web.create_app().test_client()
token = c.get("/api/session").json["csrf"]
h = lambda: {"X-CSRF-Token": token}
assert c.post("/api/chat", json={"message": "x"}, headers=h()).status_code == 401
assert c.post("/api/login", json={"password": "test-only"}).status_code == 403
assert c.post("/api/login", json={"password": "bad"}, headers=h()).status_code == 401
token = c.post("/api/login", json={"password": "test-only"}, headers=h()).json["csrf"]
r = c.post("/api/chat", json={"message": "hello"}, headers=h())
assert r.json == {"reply": "hi", "tools": []}, r.json
assert c.post("/api/chat", json={"message": ""}, headers=h()).status_code == 400
for p in ("/", "/static/app.js", "/static/style.css"): assert c.get(p).status_code == 200
assert c.get("/.env").status_code == 404
print("All web tests passed")
