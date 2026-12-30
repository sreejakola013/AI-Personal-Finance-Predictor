import math
from datetime import date

from flask import Blueprint, g, jsonify

from auth import read_json, token_required
from constants import EXPENSE_CATEGORIES
from db import get_db

budgets_bp = Blueprint("budgets", __name__)


def budget_status(user_id, month):
    """Compare every budget with what was spent in that month."""
    spent = {}
    for doc in get_db().transactions.find({
        "user_id": user_id,
        "type": "expense",
        "date": {"$gte": f"{month}-01", "$lte": f"{month}-31"},
    }):
        spent[doc["category"]] = spent.get(doc["category"], 0) + doc["amount"]

    result = []
    for budget in get_db().budgets.find({"user_id": user_id}).sort("category", 1):
        used = round(spent.get(budget["category"], 0), 2)
        percent = round(used / budget["limit"] * 100, 1)
        result.append({
            "category": budget["category"],
            "limit": budget["limit"],
            "spent": used,
            "percent": percent,
            "status": "over" if percent > 100 else "near" if percent >= 80 else "ok",
        })
    return result


@budgets_bp.get("")
@token_required
def list_budgets():
    month = date.today().strftime("%Y-%m")
    return jsonify({"month": month, "budgets": budget_status(g.user_id, month)})


@budgets_bp.put("/<category>")
@token_required
def set_budget(category):
    if category not in EXPENSE_CATEGORIES:
        return jsonify({"error": "Unknown category"}), 400
    try:
        limit = round(float(read_json().get("limit")), 2)
    except (TypeError, ValueError):
        return jsonify({"error": "Limit must be a number"}), 400
    if not math.isfinite(limit) or limit <= 0:
        return jsonify({"error": "Limit must be greater than 0"}), 400
    get_db().budgets.update_one(
        {"user_id": g.user_id, "category": category},
        {"$set": {"limit": limit}},
        upsert=True,
    )
    return jsonify({"category": category, "limit": limit})


@budgets_bp.delete("/<category>")
@token_required
def delete_budget(category):
    get_db().budgets.delete_one({"user_id": g.user_id, "category": category})
    return jsonify({"success": True})