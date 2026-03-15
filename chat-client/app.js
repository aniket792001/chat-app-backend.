const SERVER = "http://localhost:5000";
let socket      = null;
let currentRoom = "general";
let currentUser = null;
let typingTimer = null;

// ── AUTH ──────────────────────────────────────────────

async function register() {
  const email    = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value.trim();
  const username = email.split("@")[0];

  const res = await fetch(`${SERVER}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, email, password })
  });
  const data = await res.json();

  if (res.ok) {
    showError("Registered successfully! Now login.");
  } else {
    showError(data.error || "Registration failed");
  }
}

async function login() {
  const email    = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value.trim();

  const res = await fetch(`${SERVER}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password })
  });
  const data = await res.json();

  if (res.ok) {
    localStorage.setItem("token",    data.token);
    localStorage.setItem("username", data.username);
    enterChat(data.username, data.token);
  } else {
    showError(data.error || "Login failed");
  }
}

function logout() {
  localStorage.clear();
  if (socket) socket.disconnect();
  document.getElementById("login-screen").classList.remove("hidden");
  document.getElementById("chat-screen").classList.add("hidden");
}

function showError(msg) {
  document.getElementById("auth-error").textContent = msg;
}

// ── CHAT SETUP ────────────────────────────────────────

function enterChat(username, token) {
  currentUser = username;
  document.getElementById("username-display").textContent = username;
  document.getElementById("login-screen").classList.add("hidden");
  document.getElementById("chat-screen").classList.remove("hidden");
  connectSocket(token);
  joinRoom("general");
}

function connectSocket(token) {
  socket = io(SERVER, { query: { token } });

  socket.on("connect", () => {
    console.log("Socket connected:", socket.id);
  });

  socket.on("new_message", (msg) => {
    appendMessage(msg);
  });

  socket.on("user_typing", ({ username }) => {
    if (username !== currentUser) {
      document.getElementById("typing-indicator").textContent = `${username} is typing...`;
      clearTimeout(typingTimer);
      typingTimer = setTimeout(() => {
        document.getElementById("typing-indicator").textContent = "";
      }, 2000);
    }
  });
  socket.on("user_stop_typing", ({ username }) => {
    document.getElementById("typing-indicator").textContent = "";
  });

  socket.on("system", (data) => {
    appendSystem(data.msg);
  });

  socket.on("connect_error", (err) => {
    console.error("Socket error:", err.message);
  });

  socket.on("user_online", ({ username }) => {
    updateOnlineStatus(username, true);
  });

  socket.on("user_offline", ({ username }) => {
    updateOnlineStatus(username, false);
  });

  socket.on("user_typing", ({ username }) => {
  if (username !== currentUser) {
    document.getElementById("typing-indicator").textContent = `${username} is typing...`;
    clearTimeout(typingTimer);
    typingTimer = setTimeout(() => {
      document.getElementById("typing-indicator").textContent = "";
    }, 2000);
  }
});
}

// ── ROOMS ─────────────────────────────────────────────

async function joinRoom(roomId) {
  currentRoom = roomId;
  document.getElementById("room-name").textContent = `# ${roomId}`;
  document.getElementById("messages").innerHTML = "";

  document.querySelectorAll(".room-item").forEach(el => {
    el.classList.toggle("active", el.textContent.trim() === `# ${roomId}`);
  });

  if (socket) socket.emit("join_room", { room_id: roomId });

  await loadHistory(roomId);
}

async function loadHistory(roomId) {
  const res  = await fetch(`${SERVER}/api/messages/history/${roomId}`);
  const msgs = await res.json();
  msgs.forEach(appendMessage);
}

// ── MESSAGES ──────────────────────────────────────────

function sendMessage() {
  const input = document.getElementById("msg-input");
  const text  = input.value.trim();
  if (!text || !socket) return;

  socket.emit("send_message", {
    room_id:   currentRoom,
    sender_id: currentUser,
    text:      text
  });
  input.value = "";
}

function appendMessage(msg) {
  const box  = document.getElementById("messages");
  const div  = document.createElement("div");
  const isMe = msg.sender_id === currentUser;

  // format timestamp — if no timestamp just show empty
  let timeStr = "";
  if (msg.timestamp) {
    const d = new Date(msg.timestamp);
    timeStr = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  div.className = `message ${isMe ? "me" : "other"}`;
  div.innerHTML = `
    <span class="sender">${isMe ? "You" : msg.sender_id}</span>
    <span class="bubble">${msg.text}</span>
    <span class="timestamp">${timeStr}</span>
  `;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function appendSystem(text) {
  const box = document.getElementById("messages");
  const div = document.createElement("div");
  div.className   = "system-msg";
  div.textContent = text;
  box.appendChild(div);
}

// ── TYPING ────────────────────────────────────────────

let typingTimeout = null;

function onTyping() {
  if (!socket) return;

  // send typing event to server
  socket.emit("typing", { room_id: currentRoom, username: currentUser });

  // stop typing indicator after 2 seconds of no typing
  clearTimeout(typingTimeout);
  typingTimeout = setTimeout(() => {
    socket.emit("stop_typing", { room_id: currentRoom, username: currentUser });
  }, 2000);
}

// ── AUTO LOGIN if token saved ─────────────────────────

window.onload = () => {
  const token    = localStorage.getItem("token");
  const username = localStorage.getItem("username");
  if (token && username) {
    enterChat(username, token);
  }
};
function updateOnlineStatus(username, isOnline) {
  // find sidebar username display and add dot
  const display = document.getElementById("username-display");
  if (display && display.textContent === username) {
    display.className = isOnline ? "online" : "offline";
  }
}

// When a message arrives, mark it read after 1 second
socket.on("new_message", (msg) => {
    addMessage(msg);
    setTimeout(() => {
        socket.emit("mark_read", {
            message_ids: [msg._id],
            room_id: ROOM_ID
        });
    }, 1000);
});

// When server confirms read, update the tick in UI
socket.on("messages_read", ({ message_ids, by }) => {
    message_ids.forEach(id => {
        const el = document.getElementById(`msg-${id}`);
        if (el) el.querySelector(".tick").textContent = " ✓✓";
    });
});


// Update addMessage() to include id + tick span
function addMessage(msg) {
    const box = document.getElementById("messages");
    box.innerHTML += `<div class="msg" id="msg-${msg._id}">
        <span class="who">${msg.sender_name}</span>
        ${msg.text}
        <span class="tick" style="color:#aaa;font-size:11px"> ✓</span>
    </div>`;
    box.scrollTop = box.scrollHeight;
}