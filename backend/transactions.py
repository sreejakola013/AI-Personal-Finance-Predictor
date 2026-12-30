import csv
import io
import math
from datetime import date

from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, g, jsonify, request

from auth import read_json, token_required
from constants import EXPENSE_CATEGORIES, INCOME_CATEGORIES
from db import get_db

transactions_bp = Blueprint("transactions", __name__)


def validate(data):
    """Return (clean transaction, None) or (None, error message)."""
    kind = str(data.get("type") or "").strip().lower()
    if kind not in ("income", "expense"):
        return None, "Type must be income or expense"

    try:
        amount = round(float(data.get("amount")), 2)
    except (TypeError, ValueError):
        return None, "Amount must be a number"
    if not math.isfinite(amount) or amount <= 0:
        return None, "Amount must be greater than 0"

    allowed = INCOME_CATEGORIES if kind == "income" else EXPENSE_CATEGORIES
    category = str(data.get("category") or "").strip()
    if category not in allowed:
        return None, f"Category must be one of: {', '.join(allowed)}"

    try:
        day = date.fromisoformat(str(data.get("date") or "").strip())
    except ValueError:
        return None, "Date must look like 2026-01-31"
    if day > date.today():
        return None, "Date cannot be in the future"

    return {
        "type": kind,
        "amount": amount,
        "category": category,
        "description": str(data.get("description") or "").strip()[:200],
        "date": day.isoformat(),
    }, None


def to_json(doc):
    return {
        "id": str(doc["_id"]),
        "type": doc["type"],
        "amount": doc["amount"],
        "category": doc["category"],
        "description": doc["description"],
        "date": doc["date"],
    }


def owned(transaction_id):
    """Filter that matches this transaction only if the logged-in user owns it."""
    try:
        return {"_id": ObjectId(transaction_id), "user_id": g.user_id}
    except InvalidId:
        return None


@transactions_bp.get("")
@token_required
def list_transactions():
    query = {"user_id": g.user_id}
    if request.args.get("type") in ("income", "expense"):
        query["type"] = request.args["type"]
    if request.args.get("category"):
        query["category"] = request.args["category"]
    month = request.args.get("month")  # YYYY-MM
    if month:
        query["date"] = {"$gte": f"{month}-01", "$lte": f"{month}-31"}
    docs = get_db().transactions.find(query).sort([("date", -1), ("_id", -1)])
    return jsonify({"transactions": [to_json(d) for d in docs.limit(500)]})


@transactions_bp.post("")
@token_required
def add_transaction():
    clean, error = validate(read_json())
    if error:
        return jsonify({"error": error}), 400
    clean["user_id"] = g.user_id
    clean["_id"] = get_db().transactions.insert_one(clean).inserted_id
    return jsonify({"transaction": to_json(clean)}), 201


@transactions_bp.put("/<transaction_id>")
@token_required
def update_transaction(transaction_id):
    query = owned(transaction_id)
    clean, error = validate(read_json())
    if error:
        return jsonify({"error": error}), 400
    if query is None or not get_db().transactions.find_one(query):
        return jsonify({"error": "Transaction not found"}), 404
    get_db().transactions.update_one(query, {"$set": clean})
    return jsonify({"transaction": to_json({**clean, "_id": query["_id"]})})


@transactions_bp.delete("/<transaction_id>")
@token_required
def delete_transaction(transaction_id):
    query = owned(transaction_id)
    if query is None or not get_db().transactions.delete_one(query).deleted_count:
        return jsonify({"error": "Transaction not found"}), 404
    return jsonify({"success": True})


@transactions_bp.post("/import")
@token_required
def import_csv():
    """Add many transactions from a CSV: date,type,category,description,amount"""
    file = request.files.get("file")
    if file is None:
        return jsonify({"error": "Choose a CSV file"}), 400
    try:
        text = file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        return jsonify({"error": "The file is not a UTF-8 CSV"}), 400

    good, errors = [], []
    for line, row in enumerate(csv.DictReader(io.StringIO(text)), start=2):
        clean, error = validate(row)
        if error:
            errors.append(f"Line {line}: {error}")
        else:
            good.append({**clean, "user_id": g.user_id})
    if good:
        get_db().transactions.insert_many(good)
    status = 201 if good else 400
    body = {"imported": len(good), "skipped": len(errors), "errors": errors[:5]}
    if not good:
        body["error"] = errors[0] if errors else "The file has no transactions"
    return jsonify(body), status