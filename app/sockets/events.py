# sockets/events.py
from flask import request, current_app
from flask_socketio import emit, join_room, leave_room
from app import socketio
from app.utils.jwt_helper import decode_token
from app.utils.validators import validate_message, sanitise_text
from app.models.message import MessageModel
from datetime import datetime, timezone
from bson import ObjectId

# In-memory registry: socket sid → user info
# { "abc123sid": {"id": "...", "username": "..."} }
connected_users = {}


# ── Connect ────────────────────────────────────────────────────────
@socketio.on("connect")
def on_connect():
    token = request.args.get("token")
    user  = decode_token(token)

    if not user:
        print("Rejected — bad token")
        return False  # False = reject the connection

    connected_users[request.sid] = user

    current_app.db.users.update_one(
        {"_id": ObjectId(user["id"])},
        {"$set": {"is_online": True, "socket_id": request.sid}}
    )
    emit("user_online", {"username": user["username"]}, broadcast=True)
    print(f"Connected: {user['username']} ({request.sid})")


# ── Disconnect ─────────────────────────────────────────────────────
@socketio.on("disconnect")
def on_disconnect():
    user = connected_users.pop(request.sid, None)
    if user:
        current_app.db.users.update_one(
            {"_id": ObjectId(user["id"])},
            {"$set": {"is_online": False, "socket_id": None}}
        )
        emit("user_offline", {"username": user["username"]}, broadcast=True)
        print(f"Disconnected: {user['username']}")


# ── Join room ──────────────────────────────────────────────────────
@socketio.on("join_room")
def on_join(data):
    room_id = data.get("room_id")
    user    = connected_users.get(request.sid, {})
    user_id = user.get("id")

    if not room_id or not user_id:
        return

    # Check user is a member of this room
    room = current_app.db.rooms.find_one({
        "room_id": room_id,
        "members": user_id
    })
    if not room:
        emit("error", {"message": "Not a member of this room"})
        return

    join_room(room_id)
    emit("system_message",
         {"text": f"{user.get('username')} joined"},
         to=room_id)


# ── Send message ───────────────────────────────────────────────────
@socketio.on("send_message")
def on_message(data):
    # 1. Validate
    valid, error = validate_message(data)
    if not valid:
        emit("error", {"message": error})
        return

    # 2. Sanitise
    data["text"] = sanitise_text(data["text"])

    # 3. Get sender from registry
    user = connected_users.get(request.sid, {})

    # 4. Save to MongoDB
    mm  = MessageModel(current_app.db)
    msg = mm.save(
        room_id=data["room_id"],
        sender_id=user.get("id", "unknown"),
        sender_name=user.get("username", "unknown"),
        text=data["text"]
    )

    # 5. Broadcast to everyone in the room
    emit("new_message", msg, to=data["room_id"])


# ── Typing indicators ──────────────────────────────────────────────
@socketio.on("typing")
def on_typing(data):
    user = connected_users.get(request.sid, {})
    emit("user_typing",
         {"username": user.get("username")},
         to=data.get("room_id"),
         include_self=False)


@socketio.on("stop_typing")
def on_stop_typing(data):
    user = connected_users.get(request.sid, {})
    emit("user_stop_typing",
         {"username": user.get("username")},
         to=data.get("room_id"),
         include_self=False)


# ── Mark messages as read ──────────────────────────────────────────
@socketio.on("mark_read")
def on_mark_read(data):
    user    = connected_users.get(request.sid, {})
    user_id = user.get("id")

    if not user_id or not data.get("message_ids"):
        return

    ids = [ObjectId(i) for i in data["message_ids"]]

    current_app.db.messages.update_many(
        {"_id": {"$in": ids}},
        {"$addToSet": {"read_by": user_id}}
    )

    emit("messages_read",
         {"message_ids": data["message_ids"], "by": user.get("username")},
         to=data["room_id"])