# Python Task 5 – Chat Application

A real-time messaging app in Python, in two versions:

- `beginner/`: command-line chat over raw sockets and threads
- `advanced/`: web chat app (Flask-SocketIO) with accounts, rooms, history, notifications and emoji

## Beginner tier – socket chat

| Requirement | How it's done |
|---|---|
| Server listens for connections | `server.py` binds to `127.0.0.1:5555` and starts one thread per client |
| Client connects to server | `client.py` connects and sends your name first |
| Real-time, two-way messages | The client has a receive thread plus the input loop, so you can type and receive at the same time |
| Timestamp prefix | Every line looks like `[14:35] Alice: Hello` |
| Disconnection handling | When a client types `/quit`, presses Ctrl+C or crashes, the others see `*** Alice has left the chat ***` |
| Runs on one machine | Everything uses localhost |

```bash
cd beginner
python server.py      # terminal 1
python client.py      # terminal 2 – e.g. Alice
python client.py      # terminal 3 – e.g. Bob
```

## Advanced tier – web chat

| Requirement | How it's done |
|---|---|
| GUI | Web app served by Flask, open in any browser |
| Registration and login | Username + password; the password is hashed (werkzeug scrypt) and stored in SQLite |
| Several rooms | `#general` exists by default; type a name in the sidebar to create or join a room |
| History | The last 50 messages of a room load when you join it |
| Notifications | Browser desktop notification plus an unread count in the tab title when the window isn't focused |
| Emoji | `:smile:`, `:rocket:`, `:thumbsup:` and 40+ others become 😄 🚀 👍; quick-insert buttons above the message box |
| Also included | Who's online in each room, join/leave notices, timestamps, mobile-friendly layout |

```bash
cd advanced
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 in two different browsers (or one normal + one private window). Register two users and chat between them.

## Security transparency: how messages are stored, and what is NOT encrypted

Please read this before using the app for anything real.

**Stored (in `advanced/chat.db`, a plain SQLite file):**
- `users`: username and a **salted password hash**. Plain-text passwords are never saved, and a hash can't be turned back into the password.
- `rooms`: room name, who created it, when.
- `messages`: room, sender, text and time, **all in plain text**. Anyone who can open `chat.db` can read every message.

**Not encrypted:**
- **This is NOT end-to-end encrypted.** The server receives and stores every message in readable form, so whoever runs the server can read them.
- **In transit:** `app.py` runs on plain `http://` and `ws://`. On a real network you'd put it behind HTTPS (e.g. nginx with a TLS certificate) and set `CHAT_HTTPS=1` so the session cookie is marked Secure.
- **The beginner socket chat** sends everything as plain text over TCP with no login at all. Anyone on the same network could read it with Wireshark. It's meant for localhost only.

**Protections that are in place:**
- Passwords hashed with a salt; logins that fail don't say whether the username or the password was wrong
- 10 failed logins per 5 minutes per IP, then a temporary block
- CSRF token on every form; session cookie is HttpOnly + SameSite=Lax
- Sockets from people who aren't logged in are refused
- Every SQL query is parameterised (no SQL injection)
- Messages are shown with `textContent`, so HTML or scripts typed into the chat show as text (no XSS)
- Content-Security-Policy, X-Frame-Options and nosniff headers
- Message limit of 500 characters, and at most 5 messages per 3 seconds per user
- `CHAT_SECRET_KEY` is read from an environment variable; a random key is generated if it isn't set (logins then reset whenever the server restarts)

**What true end-to-end encryption would need:** key pairs generated in each browser (Web Crypto API), with messages encrypted before sending so the server only ever stores ciphertext. That's beyond this task.

## Project files

```
Python-Task5-ChatApp/
├── beginner/
│   ├── server.py
│   └── client.py
└── advanced/
    ├── app.py            # Flask routes + Socket.IO events
    ├── database.py       # SQLite: users, rooms, messages
    ├── emoji_map.py      # :shortcode: → emoji
    ├── requirements.txt
    ├── templates/        # login, register, chat pages
    └── static/           # chat.js, style.css
```

## Demo video checklist

1. Title card (2 s): full name, Python Programming, Task 5 – Chat Application
2. Beginner: start the server and two clients, swap messages, close one client, show the "left the chat" notice
3. Advanced: register two users (also show the "username taken" and weak-password errors), log in from two browsers
4. Chat in `#general` using `:smile:` and `:rocket:`; create a `#robotics` room and switch between rooms
5. Leave and rejoin a room to show the history loading
6. Minimise one window, send a message, show the desktop notification
