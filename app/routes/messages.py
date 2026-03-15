from flask import Blueprint, request, jsonify, current_app

messages_bp = Blueprint("messages", __name__, url_prefix="/api/messages")

@messages_bp.route("/history/<room_id>", methods=["GET"])
def get_history(room_id):
    messages = list(current_app.db.messages.find(
        {"room_id": room_id},
        sort=[("timestamp", -1)],
        limit=50
    ))
    for m in messages:
        m["_id"] = str(m["_id"])
    return jsonify(messages[::-1])  # oldest first