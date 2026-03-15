from flask import Blueprint, request, jsonify, current_app
from app.utils.jwt_helper import create_token
from app import limiter
import bcrypt

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()

    if not data.get("username") or not data.get("email") or not data.get("password"):
        return jsonify({"error": "username, email and password required"}), 400

    if current_app.db.users.find_one({"email": data["email"]}):
        return jsonify({"error": "Email already registered"}), 409

    pw_hash = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt())
    user = {
        "username":      data["username"],
        "email":         data["email"],
        "password_hash": pw_hash,
        "is_online":     False
    }
    result = current_app.db.users.insert_one(user)
    return jsonify({"id": str(result.inserted_id), "message": "Registered!"}), 201


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login():
    data = request.get_json()
    user = current_app.db.users.find_one({"email": data.get("email")})

    if not user or not bcrypt.checkpw(
            data.get("password", "").encode(), user["password_hash"]):
        return jsonify({"error": "Invalid credentials"}), 401

    token = create_token({
        "id":       str(user["_id"]),
        "username": user["username"]
    })
    return jsonify({"token": token, "username": user["username"]})