from datetime import date

import pandas as pd
from flask import Blueprint, g, jsonify

from auth import token_required
from db import get_db

analytics_bp = Blueprint("analytics", __name__)


def load_transactions(user_id):
    """All transactions of a user as a DataFrame with a monthly period column."""
    docs = list(get_db().transactions.find({"user_id": user_id}))
    columns = ["_id", "type", "amount", "category", "description", "date"]
    df = pd.DataFrame(docs, columns=columns)
    df["date"] = pd.to_datetime(df["date"])
    df["amount"] = df["amount"].astype(float)
    df["month"] = df["date"].dt.to_period("M")
    return df


@analytics_bp.get("/summary")
@token_required
def summary():
    df = load_transactions(g.user_id)
    this_month = pd.Period(date.today(), "M")
    current = df[df["month"] == this_month]
    income = current.loc[current["type"] == "income", "amount"].sum()
    expenses = current.loc[current["type"] == "expense", "amount"].sum()
    all_income = df.loc[df["type"] == "income", "amount"].sum()
    all_expenses = df.loc[df["type"] == "expense", "amount"].sum()

    by_category = (
        current[current["type"] == "expense"]
        .groupby("category")["amount"].sum().sort_values(ascending=False)
    )

    trend = []
    for month in pd.period_range(end=this_month, periods=6, freq="M"):
        rows = df[df["month"] == month]
        trend.append({
            "month": month.strftime("%b %Y"),
            "income": round(float(rows.loc[rows["type"] == "income", "amount"].sum()), 2),
            "expenses": round(float(rows.loc[rows["type"] == "expense", "amount"].sum()), 2),
        })

    return jsonify({
        "month": this_month.strftime("%B %Y"),
        "balance": round(float(all_income - all_expenses), 2),
        "income": round(float(income), 2),
        "expenses": round(float(expenses), 2),
        "savings": round(float(income - expenses), 2),
        "by_category": [
            {"category": c, "amount": round(float(a), 2)} for c, a in by_category.items()
        ],
        "trend": trend,
    })