"""Everything the API needs from the ML side. Input is always a DataFrame of
one user's transactions (see load_transactions in analytics.py)."""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from ml.features import FEATURES, make_features

MODELS = Path(__file__).resolve().parent / "models"


@lru_cache
def load_model(name):
    return joblib.load(MODELS / f"{name}.joblib")


def load_metrics():
    return json.loads((MODELS / "metrics.json").read_text())


# ---------- 1. Expense prediction ----------

def predict_expenses(df, today):
    """Predict this month in full, then use it to predict next month."""
    this_month = pd.Period(today, "M")
    expenses = df[(df["type"] == "expense") & (df["month"] <= this_month)]
    if expenses.empty or expenses["month"].min() > this_month - 3:
        return None  # three full months are needed

    # A one-off purchase such as a laptop should not raise next month's estimate
    one_off = [a["id"] for a in find_anomalies(df) or [] if a["times"] >= 5]
    regular = expenses[~expenses["_id"].astype(str).isin(one_off)]
    actual = expenses[expenses["month"] == this_month].groupby("category")["amount"].sum()

    table = (
        regular.pivot_table(index="month", columns="category", values="amount",
                             aggfunc="sum")
        .reindex(pd.period_range(this_month - 3, this_month, freq="M"))
        .fillna(0.0)
    )
    categories = []
    for category in table.columns:
        history = table[category].tolist()
        regular_so_far = history.pop()
        # Spending already made this month can only go up
        current = max(predict_one(category, history, this_month.month), regular_so_far)
        following = predict_one(category, history[1:] + [current],
                                (this_month + 1).month)
        extra = actual.get(category, 0) - regular_so_far  # one-off purchases
        if current or following:
            categories.append({"category": category,
                               "this_month": round(current + extra, 2),
                               "next_month": round(following, 2)})
    categories.sort(key=lambda c: -c["next_month"])
    return {
        "this_month": this_month.strftime("%B %Y"),
        "next_month": (this_month + 1).strftime("%B %Y"),
        "spent_so_far": round(float(actual.sum()), 2),
        "this_month_total": round(sum(c["this_month"] for c in categories), 2),
        "next_month_total": round(sum(c["next_month"] for c in categories), 2),
        "categories": categories,
    }


def predict_one(category, last_three, target_month):
    if sum(last_three) == 0:
        return 0.0
    row, average = make_features(category, last_three, target_month)
    ratio = load_model("expense_model").predict(pd.DataFrame([row])[FEATURES])[0]
    return float(max(ratio, 0) * average)


# ---------- 2. Unusual spending ----------

def find_anomalies(df):
    """Isolation Forest finds the odd ones out; the 2.5x rule keeps only
    expenses that are clearly larger than usual for their category."""
    expenses = df[df["type"] == "expense"].copy()
    if len(expenses) < 20:
        return None
    usual = expenses.groupby("category")["amount"].transform("median")
    expenses["usual"] = usual
    expenses["times"] = expenses["amount"] / usual
    features = np.log(expenses[["amount", "times"]].to_numpy())
    model = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
    flagged = model.fit_predict(features) == -1
    result = expenses[flagged & (expenses["times"] >= 2.5)]
    return [
        {
            "id": str(row["_id"]),
            "date": row["date"].strftime("%Y-%m-%d"),
            "category": row["category"],
            "description": row["description"],
            "amount": round(row["amount"], 2),
            "usual": round(row["usual"], 2),
            "times": round(row["times"], 1),
        }
        for _, row in result.sort_values("date", ascending=False).iterrows()
    ]


# ---------- 3. Spending patterns ----------

def spending_patterns(df, today):
    """Group finished weeks into low, moderate and high spending with K-Means."""
    expenses = df[df["type"] == "expense"].set_index("date")
    weekly = expenses["amount"].resample("W-SUN").agg(["sum", "count"])
    # Leave out the first and current weeks, which may be incomplete
    weekly = weekly[weekly.index < pd.Timestamp(today)].iloc[1:]
    if len(weekly) < 6 or weekly["sum"].nunique() < 3:
        return None
    # Pull in extreme weeks, so one of them does not become a group of its own
    low, high = weekly["sum"].quantile([0.1, 0.9])
    features = StandardScaler().fit_transform(weekly[["sum"]].clip(low, high))
    groups = KMeans(n_clusters=3, n_init=10, random_state=42).fit_predict(features)
    order = weekly["sum"].groupby(groups).mean().sort_values().index
    names = dict(zip(order, ["Low", "Moderate", "High"]))
    weekly["level"] = [names[g] for g in groups]
    return [
        {
            "level": level,
            "weeks": len(rows),
            "average": round(float(rows["sum"].mean()), 2),
            "purchases": round(float(rows["count"].mean()), 1),
        }
        for level in ["Low", "Moderate", "High"]
        for rows in [weekly[weekly["level"] == level]]
    ]


# ---------- 4. Category from description ----------

def suggest_category(description):
    model = load_model("category_model")
    chances = model.predict_proba([description])[0]
    best = int(chances.argmax())
    return {"category": str(model.classes_[best]),
            "confidence": round(float(chances[best]), 2)}