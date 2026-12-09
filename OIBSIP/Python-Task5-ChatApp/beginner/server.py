"""
server.py - Beginner tier chat server (sockets + threading).

Listens for clients, relays every message to the other connected
clients with a [HH:MM] timestamp, and announces joins and leaves.

Run first:  python server.py
"""

import socket
import threading
from datetime import datetime

HOST = "127.0.0.1"   # localhost: both clients run on the same machine
PORT = 5555
MAX_CLIENTS = 10

clients = {}          # socket -> username
lock = threading.Lock()


def stamp():
    return datetime.now().strftime("%H:%M")


def broadcast(text, sender=None):
    """Send a line to every client except the sender."""
    data = (text + "\n").encode("utf-8")
    with lock:
        targets = [c for c in clients if c is not sender]
    for client in targets:
        try:
            client.sendall(data)
        except OSError:
            remove(client)


def remove(client):
    with lock:
        name = clients.pop(client, None)
    try:
        client.close()
    except OSError:
        pass
    return name


def handle(client, address):
    try:
        reader = client.makefile("r", encoding="utf-8")
        # first line from the client is its username
        name = reader.readline().strip()[:20] or f"User{address[1]}"
        with lock:
            clients[client] = name
        print(f"[{stamp()}] {name} connected from {address[0]}:{address[1]}")
        client.sendall(f"[{stamp()}] Welcome {name}! Type /quit to leave.\n".encode("utf-8"))
        broadcast(f"[{stamp()}] *** {name} joined the chat ***", sender=client)

        for line in reader:
            message = line.rstrip("\n")
            if message == "/quit":
                break
            if message.strip():
                broadcast(f"[{stamp()}] {name}: {message}", sender=client)
    except (ConnectionResetError, UnicodeDecodeError, OSError):
        pass  # client vanished without saying goodbye
    finally:
        name = remove(client)
        if name:
            print(f"[{stamp()}] {name} disconnected")
            broadcast(f"[{stamp()}] *** {name} has left the chat ***")


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(MAX_CLIENTS)
    print(f"Chat server running on {HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        while True:
            client, address = server.accept()
            threading.Thread(target=handle, args=(client, address), daemon=True).start()
    except KeyboardInterrupt:
        print("\nShutting down.")
        broadcast(f"[{stamp()}] *** Server is shutting down ***")
    finally:
        server.close()


if __name__ == "__main__":
    main()
