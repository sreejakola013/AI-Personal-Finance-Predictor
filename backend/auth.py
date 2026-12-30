import re
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from bson import ObjectId
from flask import Blueprint, current_app, g, jsonify, request
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db

auth_bp = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def read_json():
    """Return the JSON body as a dictionary, or {} if it is missing or invalid."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def make_token(user_id):
    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(days=1),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def public_user(user):
    return {"id": str(user["_id"]), "name": user["name"], "email": user["email"]}


def token_required(route):
    """Allow the request only if it carries a valid login token."""

    @wraps(route)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return jsonify({"error": "Please log in"}), 401
        try:
            payload = jwt.decode(
                header[7:], current_app.config["SECRET_KEY"], algorithms=["HS256"]
            )
        except jwt.InvalidTokenError:
            return jsonify({"error": "Session expired. Please log in again"}), 401
        user = get_db().users.find_one({"_id": ObjectId(payload["sub"])})
        if user is None:
            return jsonify({"error": "Account not found"}), 401
        g.user = user
        g.user_id = str(user["_id"])
        return route(*args, **kwargs)

    return wrapper


@auth_bp.post("/register")
def register():
    data = read_json()
    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = str(data.get("password") or "")

    if not name:
        return jsonify({"error": "Name is required"}), 400
    if not EMAIL_PATTERN.match(email):
        return jsonify({"error": "Enter a valid email"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must have at least 8 characters"}), 400

    user = {
        "name": name,
        "email": email,
        "password": generate_password_hash(password),
        "created_at": datetime.now(timezone.utc),
    }
    try:
        user["_id"] = get_db().users.insert_one(user).inserted_id
    except DuplicateKeyError:
        return jsonify({"error": "This email is already registered"}), 409
    return jsonify({"token": make_token(user["_id"]), "user": public_user(user)}), 201


@auth_bp.post("/login")
def login():
    data = read_json()
    email = str(data.get("email") or "").strip().lower()
    password = str(data.get("password") or "")
    user = get_db().users.find_one({"email": email})
    if user is None or not check_password_hash(user["password"], password):
        return jsonify({"error": "Wrong email or password"}), 401
    return jsonify({"token": make_token(user["_id"]), "user": public_user(user)})


@auth_bp.get("/me")
@token_required
def me():
    return jsonify({"user": public_user(g.user)})