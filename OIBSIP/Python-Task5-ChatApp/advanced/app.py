"""
app.py - Advanced tier: real-time web chat with Flask-SocketIO.

Features: registration/login (hashed passwords in SQLite), multiple
chat rooms, message history on join, browser notifications,
:emoji: shortcodes, timestamps and join/leave notices.

Run:  python app.py   then open http://127.0.0.1:5000 in two browsers
"""

import os
import re
import secrets
import time
from collections import defaultdict, deque
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room

import database as db
from emoji_map import EMOJI, emojize

app = Flask(__name__)
# Secret key comes from the environment; a random one is used for local testing
app.config["SECRET_KEY"] = os.environ.get("CHAT_SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("CHAT_HTTPS") == "1",  # turn on behind HTTPS
)
socketio = SocketIO(app, cors_allowed_origins=[])  # same origin only
db.init_db()

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
ROOM_RE = re.compile(r"^[a-z0-9-]{2,24}$")
MAX_MESSAGE = 500
RATE_LIMIT = 5            # messages ...
RATE_WINDOW = 3           # ... per 3 seconds per user

online = defaultdict(set)              # room -> usernames
user_room = {}                         # socket id -> (username, room)
recent_sends = defaultdict(deque)      # username -> send times
login_attempts = defaultdict(deque)    # ip -> failed login times


# --------------------------------------------------------------- helpers
@app.after_request
def security_headers(resp):
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' https://cdnjs.cloudflare.com; "
        "style-src 'self'; connect-src 'self' ws: wss:; img-src 'self' data:"
    )
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "same-origin"
    return resp


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


def check_csrf():
    sent = request.form.get("csrf", "")
    if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
        abort(400)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


def too_many_logins(ip):
    attempts = login_attempts[ip]
    while attempts and attempts[0] < time.time() - 300:
        attempts.popleft()
    return len(attempts) >= 10  # 10 failed tries per 5 minutes


# ---------------------------------------------------------------- routes
@app.route("/")
def index():
    return redirect(url_for("chat" if "username" in session else "login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        if not USERNAME_RE.match(username):
            flash("Username must be 3-20 letters, numbers or underscores.")
        elif len(password) < 8 or not re.search(r"\d", password) or len(password) > 128:
            flash("Password must be 8-128 characters and include at least one number.")
        elif password != confirm:
            flash("Passwords do not match.")
        elif not db.create_user(username, password):
            flash("That username is already taken.")
        else:
            flash("Account created. Please log in.")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        check_csrf()
        ip = request.remote_addr or "unknown"
        if too_many_logins(ip):
            flash("Too many failed attempts. Please wait a few minutes.")
            return render_template("login.html"), 429
        user = db.verify_user(request.form.get("username", "").strip(), request.form.get("password", ""))
        if user:
            session.clear()
            session["username"] = user
            csrf_token()
            return redirect(url_for("chat"))
        login_attempts[ip].append(time.time())
        flash("Invalid username or password.")  # never say which one was wrong
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("login"))


@app.route("/chat")
@login_required
def chat():
    return render_template("chat.html", username=session["username"],
                           rooms=db.list_rooms(), emoji_codes=list(EMOJI)[:16])


# ---------------------------------------------------------- socket events
def current_user():
    return session.get("username")


@socketio.on("connect")
def on_connect():
    if not current_user():
        return False  # refuse sockets from people who are not logged in


def _leave_current(sid):
    if sid in user_room:
        username, room = user_room.pop(sid)
        leave_room(room)
        online[room].discard(username)
        emit("system", {"text": f"{username} left the room"}, to=room)
        emit("online", sorted(online[room]), to=room)


@socketio.on("join")
def on_join(data):
    username = current_user()
    room = str((data or {}).get("room", "")).strip().lower()
    if not username:
        return
    if not ROOM_RE.match(room):
        emit("chat_error", {"text": "Room names: 2-24 lowercase letters, numbers or dashes."})
        return
    is_new = room not in db.list_rooms()
    db.create_room(room, username)
    _leave_current(request.sid)

    join_room(room)
    user_room[request.sid] = (username, room)
    online[room].add(username)

    emit("history", {"room": room, "messages": db.recent_messages(room)})
    emit("system", {"text": f"{username} joined the room"}, to=room)
    emit("online", sorted(online[room]), to=room)
    if is_new:
        socketio.emit("rooms", db.list_rooms())


@socketio.on("message")
def on_message(data):
    username = current_user()
    if not username or request.sid not in user_room:
        return
    text = str((data or {}).get("text", "")).strip()
    if not text:
        return
    if len(text) > MAX_MESSAGE:
        emit("chat_error", {"text": f"Messages are limited to {MAX_MESSAGE} characters."})
        return

    sends = recent_sends[username]
    now = time.time()
    while sends and sends[0] < now - RATE_WINDOW:
        sends.popleft()
    if len(sends) >= RATE_LIMIT:
        emit("chat_error", {"text": "You're sending messages too fast. Slow down a little."})
        return
    sends.append(now)

    room = user_room[request.sid][1]
    body = emojize(text)
    sent_at = db.save_message(room, username, body)
    emit("message", {"username": username, "body": body, "sent_at": sent_at, "room": room}, to=room)


@socketio.on("disconnect")
def on_disconnect(*_args):
    _leave_current(request.sid)


if __name__ == "__main__":
    print("Open http://127.0.0.1:5000 in your browser")
    socketio.run(app, host="127.0.0.1", port=5000, debug=False, allow_unsafe_werkzeug=True)
