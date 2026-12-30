"""Train and compare the models.

Run from the backend folder:  python -m ml.train_models
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.pipeline import make_pipeline

from ml.features import FEATURES, build_training_table
from ml.generate_dataset import DATASETS
from ml.predictor import MODELS

# Written by hand and never used in training
UNSEEN_DESCRIPTIONS = [
    ("dinner at a restaurant", "Food"), ("chicken biryani", "Food"),
    ("weekly vegetables", "Groceries"), ("milk packets", "Groceries"),
    ("rent for march", "Rent"), ("hostel rent", "Rent"),
    ("wifi bill", "Utilities"), ("recharge for mobile", "Utilities"),
    ("uber to office", "Transport"), ("petrol for bike", "Transport"),
    ("amazon sale order", "Shopping"), ("formal shoes", "Shopping"),
    ("movie night", "Entertainment"), ("netflix monthly", "Entertainment"),
    ("medicines", "Health"), ("doctor visit", "Health"),
    ("semester exam fee", "Education"), ("python course", "Education"),
    ("flight to delhi", "Travel"), ("hotel in ooty", "Travel"),
    ("uber to college", "Transport"), ("auto to railway station", "Transport"),
    ("snacks with friends", "Food"), ("dosa and coffee", "Food"),
    ("onions and tomatoes", "Groceries"), ("current bill", "Utilities"),
    ("birthday gift for mom", "Shopping"), ("cricket match tickets", "Entertainment"),
    ("eye checkup", "Health"), ("bus tickets to chennai", "Travel"),
]


def train_expense_model():
    table = build_training_table(pd.read_csv(DATASETS / "monthly_expenses.csv"))
    # Test on users the model has never seen
    split = int(table["user"].max() * 0.8)
    train, test = table[table["user"] <= split], table[table["user"] > split]

    models = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=150, max_depth=12, min_samples_leaf=10,
            random_state=42, n_jobs=-1,
        ),
    }
    predictions = {"3-month average (baseline)": test["average"].to_numpy()}
    for name, model in models.items():
        model.fit(train[FEATURES], train["target"])
        predictions[name] = model.predict(test[FEATURES]) * test["average"].to_numpy()

    scores = {
        name: {
            "MAE": round(float(mean_absolute_error(test["actual"], p)), 2),
            "RMSE": round(float(root_mean_squared_error(test["actual"], p)), 2),
        }
        for name, p in predictions.items()
    }
    best = min(models, key=lambda name: scores[name]["RMSE"])
    models[best].n_jobs = 1  # single predictions are faster on one core
    joblib.dump(models[best], MODELS / "expense_model.joblib", compress=3)
    return {"best_model": best, "test_rows": len(test), "scores": scores}


def train_category_model():
    data = pd.read_csv(DATASETS / "descriptions.csv")
    model = make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=True),
        LogisticRegression(alpha=0.05, max_iter=1000),
    )
    model.fit(data["description"], data["category"])
    texts, answers = zip(*UNSEEN_DESCRIPTIONS)
    guesses = model.predict(texts)
    for text, guess, answer in zip(texts, guesses, answers):
        if guess != answer:
            print(f"Wrong category: '{text}' -> {guess}, should be {answer}")
    accuracy = float(np.mean(guesses == np.array(answers)))
    joblib.dump(model, MODELS / "category_model.joblib", compress=3)
    return {"accuracy": round(accuracy, 2), "test_rows": len(texts)}


def main():
    MODELS.mkdir(exist_ok=True)
    metrics = {
        "data": "synthetic",
        "expense_prediction": train_expense_model(),
        "auto_category": train_category_model(),
    }
    (MODELS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()