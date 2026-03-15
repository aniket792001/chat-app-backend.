
from flask import Blueprint, request, jsonify, current_app
from app.utils.jwt_helper import decode_token
import uuid

rooms_bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")

def get_user_from_request():
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    return decode_token(token)

@rooms_bp.route("/create", methods=["POST"])
def create_room():
    user = get_user_from_request()
    if not user:
        return jsonify({"error": "Unauthorised"}), 401
    

    data    = request.get_json()
    room_id = str(uuid.uuid4())[:8]  # short unique id like "a3f9bc12"
    room    = {
        "room_id":    room_id,
        "name":       data.get("name", "New Room"),
        "members":    [user["id"]],   # creator is first member
        "created_by": user["id"]
    }


    current_app.db.rooms.insert_one(room)
    room["_id"] = str(room["_id"])
    return jsonify(room), 201

@rooms_bp.route("/my-rooms")
def my_rooms():
    user = get_user_from_request()
    if not user:
        return jsonify({"error": "Unauthorised"}), 401

    rooms = list(current_app.db.rooms.find({"members": user["id"]}))
    for r in rooms:
        r["_id"] = str(r["_id"])
    return jsonify(rooms)