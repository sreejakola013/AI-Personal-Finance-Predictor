"""Features shared by training and prediction, so both always match."""
import numpy as np
import pandas as pd

from constants import EXPENSE_CATEGORIES

FEATURES = (
    ["lag_1", "lag_2", "lag_3", "spread", "month_sin", "month_cos"]
    + [f"cat_{c}" for c in EXPENSE_CATEGORIES]
)


def make_features(category, last_three, target_month):
    """Describe one category's last three months (oldest first).

    Amounts are divided by their average, so the model works for a student who
    spends 5,000 a month and for a family that spends 100,000.
    Returns (features, average).
    """
    values = np.asarray(last_three, dtype=float)
    average = values.mean()
    scaled = values / average
    angle = 2 * np.pi * target_month / 12
    row = {
        "lag_1": scaled[2],
        "lag_2": scaled[1],
        "lag_3": scaled[0],
        "spread": scaled.std(),
        "month_sin": np.sin(angle),
        "month_cos": np.cos(angle),
    }
    for name in EXPENSE_CATEGORIES:
        row[f"cat_{name}"] = 1.0 if name == category else 0.0
    return row, average


def build_training_table(history):
    """Turn monthly history into one row per prediction the model must learn."""
    rows = []
    for (user, category), group in history.groupby(["user", "category"]):
        group = group.sort_values("month")
        amounts = group["amount"].to_numpy()
        months = pd.PeriodIndex(group["month"], freq="M").month
        for i in range(3, len(amounts)):
            row, average = make_features(category, amounts[i - 3:i], months[i])
            row.update(user=user, average=average, actual=amounts[i],
                       target=amounts[i] / average)
            rows.append(row)
    return pd.DataFrame(rows)