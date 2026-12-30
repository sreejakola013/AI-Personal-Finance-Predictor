from datetime import date

import pandas as pd
from flask import Blueprint, g, jsonify

from analytics import load_transactions
from auth import read_json, token_required
from budgets import budget_status
from constants import FLEXIBLE_CATEGORIES
from ml import predictor

ai_bp = Blueprint("ai", __name__)


@ai_bp.errorhandler(FileNotFoundError)
def models_missing(_):
    return jsonify({
        "error": "Models are not trained yet. Run: python -m ml.train_models"
    }), 503


@ai_bp.post("/categorize")
@token_required
def categorize():
    text = str(read_json().get("description") or "").strip()
    if len(text) < 3:
        return jsonify({"error": "Description is too short"}), 400
    return jsonify(predictor.suggest_category(text))


@ai_bp.get("/report")
@token_required
def report():
    """Prediction, anomalies, patterns and insights in one response."""
    today = date.today()
    df = load_transactions(g.user_id)
    prediction = predictor.predict_expenses(df, today)
    budgets = budget_status(g.user_id, today.strftime("%Y-%m"))
    return jsonify({
        "prediction": prediction,
        "anomalies": predictor.find_anomalies(df),
        "patterns": predictor.spending_patterns(df, today),
        "insights": make_insights(df, prediction, budgets, today),
        "suggested_budgets": suggest_budgets(df, today),
        "model": predictor.load_metrics()["expense_prediction"],
    })


def last_full_months(df, today, count):
    """Average monthly spending per category over the last full months."""
    this_month = pd.Period(today, "M")
    rows = df[(df["type"] == "expense") & (df["month"] < this_month)
              & (df["month"] >= this_month - count)]
    return rows.pivot_table(index="category", columns="month", values="amount",
                            aggfunc="sum", fill_value=0)


def suggest_budgets(df, today):
    """Typical monthly spending, with 10% cut from flexible categories."""
    table = last_full_months(df, today, 3)
    result = []
    for category, row in table.iterrows():
        cut = 0.9 if category in FLEXIBLE_CATEGORIES else 1.0
        limit = round(float(row.median()) * cut, -2)
        if limit > 0:
            result.append({"category": category, "limit": limit})
    return result


def make_insights(df, prediction, budgets, today):
    insights = []

    def add(kind, text):
        insights.append({"kind": kind, "text": text})

    for b in budgets:
        if b["status"] == "over":
            add("warning", f"You are over your {b['category']} budget by "
                           f"₹{b['spent'] - b['limit']:,.0f}.")
        elif b["status"] == "near":
            add("warning", f"You have used {b['percent']:.0f}% of your "
                           f"{b['category']} budget.")

    table = last_full_months(df, today, 2)
    if table.shape[1] == 2:
        before, last = table.iloc[:, 0], table.iloc[:, 1]
        change = (last - before).sort_values()
        name = last.name.strftime("%B")
        if change.iloc[-1] > 0:
            add("warning", f"{change.index[-1]} rose the most in {name}: "
                           f"₹{change.iloc[-1]:,.0f} more than the month before.")
        if change.iloc[0] < 0:
            add("good", f"You spent ₹{-change.iloc[0]:,.0f} less on "
                        f"{change.index[0]} in {name} than the month before.")

    last_month = df[df["month"] == pd.Period(today, "M") - 1]
    income = last_month.loc[last_month["type"] == "income", "amount"].sum()
    spent = last_month.loc[last_month["type"] == "expense", "amount"].sum()
    if income > 0:
        rate = (income - spent) / income * 100
        if rate < 0:
            add("warning", f"Last month you spent ₹{spent - income:,.0f} more than you earned.")
        elif rate < 20:
            add("warning", f"You saved {rate:.0f}% of last month's income. "
                           "A common target is 20%.")
        else:
            add("good", f"You saved {rate:.0f}% of last month's income.")

    if prediction and prediction["categories"]:
        top = prediction["categories"][0]
        add("info", f"{top['category']} is expected to be your largest expense in "
                    f"{prediction['next_month']}: about ₹{top['next_month']:,.0f}.")
    return insights