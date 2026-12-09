"""
client.py - Beginner tier chat client.

One thread receives messages from the server while the main
thread reads what you type, so both happen at the same time.

Run (in two separate terminals, after starting server.py):
    python client.py
"""

import socket
import sys
import threading
from datetime import datetime

HOST = "127.0.0.1"
PORT = 5555


def receive(sock):
    reader = sock.makefile("r", encoding="utf-8")
    try:
        for line in reader:
            # clear the current "You: " prompt, print the message, show prompt again
            print("\r" + line.rstrip("\n") + "\nYou: ", end="", flush=True)
    except OSError:
        pass
    print("\r*** Disconnected from server ***")
    sock.close()
    sys.exit(0)


def main():
    name = input("Enter your name: ").strip() or "Guest"
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((HOST, PORT))
    except ConnectionRefusedError:
        print("Could not connect. Is server.py running?")
        return
    sock.sendall((name + "\n").encode("utf-8"))
    threading.Thread(target=receive, args=(sock,), daemon=True).start()

    try:
        while True:
            message = input("You: ")
            if message.strip() and message != "/quit":
                print(f"\033[A\r[{datetime.now():%H:%M}] You: {message}")  # rewrite own line with time
            sock.sendall((message + "\n").encode("utf-8"))
            if message == "/quit":
                break
    except (KeyboardInterrupt, EOFError):
        try:
            sock.sendall(b"/quit\n")
        except OSError:
            pass
    except OSError:
        print("Connection lost.")
    finally:
        sock.close()
        print("Goodbye!")


if __name__ == "__main__":
    main()
