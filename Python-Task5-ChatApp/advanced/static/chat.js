// chat.js - browser side of PyChat.
// All user text is inserted with textContent (never innerHTML), so
// nobody can inject HTML or scripts into other people's screens (XSS).

const app = document.getElementById("app");
const me = app.dataset.username;
const socket = io();

const messagesEl = document.getElementById("messages");
const roomsEl = document.getElementById("rooms");
const onlineEl = document.getElementById("online");
const titleEl = document.getElementById("room-title");
const textEl = document.getElementById("text");
const notifyEl = document.getElementById("notify-status");

let currentRoom = "general";
let unread = 0;
const baseTitle = document.title;

// ---------------------------------------------------------- notifications
if ("Notification" in window && Notification.permission === "default") {
  Notification.requestPermission().then(updateNotifyStatus);
}
function updateNotifyStatus() {
  if (!("Notification" in window)) return;
  notifyEl.textContent = Notification.permission === "granted" ? "🔔 notifications on" : "🔕 notifications off";
}
updateNotifyStatus();

function notify(msg) {
  if (!document.hidden && document.hasFocus()) return; // only when the window isn't focused
  unread += 1;
  document.title = `(${unread}) ${baseTitle}`;  // in-app notification: title badge
  if ("Notification" in window && Notification.permission === "granted") {
    new Notification(`${msg.username} in #${msg.room}`, { body: msg.body.slice(0, 120) });
  }
}
window.addEventListener("focus", () => { unread = 0; document.title = baseTitle; });

// ---------------------------------------------------------------- render
function time(sentAt) {
  return sentAt.slice(11, 16); // "YYYY-MM-DD HH:MM:SS" -> "HH:MM"
}

function addMessage(msg) {
  const row = document.createElement("div");
  row.className = "msg" + (msg.username === me ? " mine" : "");
  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent = `[${time(msg.sent_at)}] ${msg.username}`;
  const body = document.createElement("div");
  body.className = "body";
  body.textContent = msg.body;
  row.append(meta, body);
  messagesEl.append(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function addSystem(text, cls = "system") {
  const row = document.createElement("div");
  row.className = cls;
  row.textContent = text;
  messagesEl.append(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderRooms(rooms) {
  roomsEl.replaceChildren();
  rooms.forEach((room) => {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.className = "room-btn" + (room === currentRoom ? " active" : "");
    btn.dataset.room = room;
    btn.textContent = "# " + room;
    li.append(btn);
    roomsEl.append(li);
  });
}

function highlightRoom() {
  document.querySelectorAll(".room-btn").forEach((b) =>
    b.classList.toggle("active", b.dataset.room === currentRoom));
}

// --------------------------------------------------------------- actions
function join(room) {
  currentRoom = room;
  titleEl.textContent = "# " + room;
  highlightRoom();
  socket.emit("join", { room });
}

roomsEl.addEventListener("click", (e) => {
  const btn = e.target.closest(".room-btn");
  if (btn && btn.dataset.room !== currentRoom) join(btn.dataset.room);
});

document.getElementById("new-room").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = document.getElementById("new-room-name");
  const name = input.value.trim().toLowerCase().replace(/\s+/g, "-");
  if (name) { join(name); input.value = ""; }
});

document.getElementById("send").addEventListener("submit", (e) => {
  e.preventDefault();
  const text = textEl.value.trim();
  if (!text) return;
  socket.emit("message", { text });
  textEl.value = "";
  textEl.focus();
});

document.querySelectorAll(".emoji-btn").forEach((btn) =>
  btn.addEventListener("click", () => {
    textEl.value += (textEl.value && !textEl.value.endsWith(" ") ? " " : "") + btn.dataset.code + " ";
    textEl.focus();
  }));

// ---------------------------------------------------------- socket events
socket.on("connect", () => join(currentRoom));
socket.on("disconnect", () => addSystem("⚠ Connection lost. Reconnecting…", "error"));

socket.on("history", (data) => {
  messagesEl.replaceChildren();
  if (data.messages.length === 0) addSystem(`No messages in #${data.room} yet. Say hi! 👋`);
  else addSystem(`— last ${data.messages.length} messages —`);
  data.messages.forEach(addMessage);
});

socket.on("message", (msg) => {
  addMessage(msg);
  if (msg.username !== me) notify(msg);
});

socket.on("system", (data) => addSystem(data.text));
socket.on("chat_error", (data) => addSystem("⚠ " + data.text, "error"));
socket.on("rooms", (rooms) => renderRooms(rooms));
socket.on("online", (users) => {
  onlineEl.replaceChildren();
  users.forEach((u) => {
    const li = document.createElement("li");
    li.textContent = "● " + u;
    onlineEl.append(li);
  });
});
