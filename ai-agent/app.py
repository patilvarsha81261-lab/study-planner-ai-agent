"""Web interface. `python app.py hash` creates a password hash; `python app.py` starts the server."""
import getpass, hmac, os, secrets, sys, threading
import httpx
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error, InvalidHashError
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, redirect, request, send_from_directory, session
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from pydantic import BaseModel, ConfigDict, Field, ValidationError

load_dotenv()
import agent

ph = PasswordHasher()
lock = threading.Lock()  # one SQLite connection, so one agent run at a time

class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: str = Field(min_length=1, max_length=128)

class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=2000)
    allow_complete: bool = False

def create_app():
    secret, pw_hash = os.getenv("SESSION_SECRET", ""), os.getenv("APP_PASSWORD_HASH", "")
    if len(secret) < 32 or not pw_hash:
        raise SystemExit("Set SESSION_SECRET (32+ characters) and APP_PASSWORD_HASH in .env")
    app = Flask(__name__)
    app.config.update(SECRET_KEY=secret, MAX_CONTENT_LENGTH=16_000, SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Strict", PERMANENT_SESSION_LIFETIME=3600,
                      SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE") == "1")
    limiter = Limiter(get_remote_address, app=app, default_limits=["120/minute"], storage_uri="memory://")

    def body(model):
        token = request.headers.get("X-CSRF-Token", "")
        if not hmac.compare_digest(token.encode(), session.get("csrf", "").encode()) or not token:
            abort(403)
        try: return model.model_validate(request.get_json(silent=True))
        except ValidationError: abort(400)

    @app.after_request
    def headers(r):
        r.headers.update({
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            "Strict-Transport-Security": "max-age=31536000", "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})
        return r

    @app.get("/")
    def index(): return send_from_directory("static", "index.html")

    @app.get("/api/session")
    def state():
        session.setdefault("csrf", secrets.token_urlsafe(32))
        return jsonify(csrf=session["csrf"], logged_in=session.get("user") is True)

    @app.post("/api/login")
    @limiter.limit("5/minute")
    def login():
        data = body(Login)
        try: ph.verify(pw_hash, data.password)
        except (Argon2Error, InvalidHashError): return jsonify(error="Wrong password."), 401
        session.clear()
        session.permanent = True
        session.update(user=True, csrf=secrets.token_urlsafe(32))
        return jsonify(csrf=session["csrf"])

    @app.post("/api/logout")
    def logout():
        body(BaseModel)
        session.clear()
        return jsonify(ok=True)

    @app.post("/api/chat")
    @limiter.limit("10/minute")
    def chat():
        if session.get("user") is not True: abort(401)
        data, tools = body(Chat), []
        try:
            with lock:
                reply = agent.run_agent(data.message, lambda *a: data.allow_complete,
                                        log=lambda line: tools.append(line.strip()[7:].split("(")[0]))
        except httpx.HTTPStatusError as e:
            code = e.response.status_code
            app.logger.error("LLM provider returned HTTP %s", code)
            hint = "Check LLM_API_KEY, LLM_MODEL and LLM_BASE_URL in .env." if code < 429 else "Wait a minute and try again."
            return jsonify(error="The AI provider refused the request. " + hint), 502
        except Exception as e:
            app.logger.error("Agent failed: %s", type(e).__name__)
            return jsonify(error="The agent could not finish. Check your connection and .env, then try again."), 502
        return jsonify(reply=reply, tools=tools)

    return app

if __name__ == "__main__":
    if sys.argv[1:] == ["hash"]:
        print(f"APP_PASSWORD_HASH='{ph.hash(getpass.getpass('New password: '))}'")
        print(f"SESSION_SECRET={secrets.token_hex(32)}")
    else:
        from waitress import serve
        app = create_app()
        print("Open http://127.0.0.1:5000")
        serve(app, host="127.0.0.1", port=5000)
