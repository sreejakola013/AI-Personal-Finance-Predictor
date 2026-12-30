"""Create the synthetic datasets used to train and demo FinSight AI.

Run from the backend folder:  python -m ml.generate_dataset
"""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from constants import EXPENSE_CATEGORIES

DATASETS = Path(__file__).resolve().parent.parent / "datasets"
USERS = 300
MONTHS = 30

# category: (share of income, month-to-month noise, {busy month: multiplier})
PROFILE = {
    "Food": (0.10, 0.15, {12: 1.2}),
    "Groceries": (0.12, 0.10, {10: 1.15, 11: 1.15}),
    "Rent": (0.25, 0.01, {}),
    "Utilities": (0.05, 0.12, {4: 1.3, 5: 1.5, 6: 1.4}),
    "Transport": (0.06, 0.15, {}),
    "Shopping": (0.08, 0.35, {10: 1.7, 11: 1.6, 1: 1.2}),
    "Entertainment": (0.04, 0.30, {12: 1.4}),
    "Health": (0.03, 0.45, {7: 1.3, 8: 1.3}),
    "Education": (0.05, 0.20, {6: 2.0, 7: 1.5}),
    "Travel": (0.05, 0.50, {5: 1.8, 12: 1.8}),
}

DESCRIPTIONS = {
    "Food": ["Swiggy order", "Zomato dinner", "Cafe coffee", "Lunch at restaurant", "Pizza", "Biryani takeaway", "Canteen lunch", "Breakfast tiffin", "Burger meal", "Tea and snacks"],
    "Groceries": ["BigBasket order", "DMart shopping", "Vegetables market", "Milk and bread", "Supermarket groceries", "Rice and dal", "Fruits and vegetables", "Blinkit groceries", "Kirana store", "Eggs and milk"],
    "Rent": ["House rent", "Hostel fee", "PG rent payment", "Flat rent", "Room rent", "Monthly rent", "Apartment rent and maintenance"],
    "Utilities": ["Electricity bill", "Water bill", "Mobile recharge", "Wifi broadband bill", "Gas cylinder", "Jio recharge", "Airtel bill", "Internet bill", "Power bill"],
    "Transport": ["Uber ride", "Ola cab", "Metro card recharge", "Petrol", "Bus pass", "Auto fare", "Diesel refill", "Rapido bike ride", "Parking fee"],
    "Shopping": ["Amazon purchase", "Flipkart order", "Myntra clothes", "New shoes", "Headphones", "T-shirt and jeans", "Phone cover", "Watch", "Gift items"],
    "Entertainment": ["Netflix subscription", "Movie tickets", "Spotify premium", "Concert ticket", "BookMyShow", "Video game", "Hotstar subscription", "Bowling"],
    "Health": ["Pharmacy medicines", "Doctor consultation", "Gym membership", "Dental checkup", "Blood test", "Hospital bill", "Apollo pharmacy", "Vitamins and tablets"],
    "Education": ["Udemy course", "Textbooks", "Exam fee", "College tuition fee", "Stationery and notebooks", "Coaching class fee", "Coursera certificate", "Printing notes"],
    "Travel": ["Flight ticket", "Train ticket IRCTC", "Hotel booking", "MakeMyTrip package", "Trip to Goa", "Luggage bag for trip", "Resort stay", "Airbnb booking"],
}
MORE_DESCRIPTIONS = {
    "Food": ["Food", "Food order", "Food delivery", "Online food", "Dinner", "Lunch", "Breakfast", "Snacks", "Ice cream", "Chicken and rice meal", "Juice", "Restaurant bill"],
    "Groceries": ["Groceries", "Grocery shopping", "Vegetables", "Fruits", "Milk", "Atta and oil", "Zepto order", "Instamart groceries"],
    "Rent": ["Rent", "Hostel rent payment", "PG fee", "Room deposit"],
    "Utilities": ["Electricity", "Phone bill", "Mobile bill", "Wifi recharge", "DTH recharge", "Gas bill"],
    "Transport": ["Cab", "Taxi", "Bus ticket", "Metro ticket", "Auto ride", "Fuel", "Bike service", "Car repair"],
    "Shopping": ["Shopping", "Clothes", "Dress", "Laptop", "Mobile phone", "Meesho order", "Online shopping", "Furniture"],
    "Entertainment": ["Movie", "Cinema", "Games", "Amazon Prime subscription", "Music concert", "Party"],
    "Health": ["Medicine", "Doctor fee", "Health checkup", "Hospital", "Gym fee", "Clinic visit"],
    "Education": ["College fee", "School fee", "Books", "Online course", "Tuition", "Exam registration", "Pens and notebooks"],
    "Travel": ["Travel", "Trip", "Vacation", "Hotel stay", "Flight booking", "Train ticket", "Tour package"],
}
for name, texts in MORE_DESCRIPTIONS.items():
    DESCRIPTIONS[name] += texts

# The same extra words appear with every category, so the text model learns to
# ignore them and look at words like "uber" or "pharmacy"
EXTRA_WORDS = ["", "to college", "with friends", "for office", "for home",
               "this month", "online payment", "in Hyderabad"]


def monthly_history(rng):
    """One row for every user, month and category."""
    months = pd.period_range("2023-07", periods=MONTHS, freq="M")
    rows = []
    for user in range(USERS):
        income = rng.lognormal(mean=10.6, sigma=0.5)
        growth = rng.normal(0.004, 0.006)
        for category, (share, noise, season) in PROFILE.items():
            base = income * share * rng.lognormal(0, 0.35)
            for i, month in enumerate(months):
                amount = base * (1 + growth) ** i * season.get(month.month, 1.0)
                amount *= rng.lognormal(0, noise)
                rows.append((user, str(month), category, round(amount, 2)))
    return pd.DataFrame(rows, columns=["user", "month", "category", "amount"])


def sample_transactions(rng, months=12):
    """A realistic personal account, ending today, to import through the app."""
    today = date.today()
    income = 45000
    visits = {"Food": 9, "Groceries": 5, "Rent": 1, "Utilities": 3, "Transport": 8,
              "Shopping": 3, "Entertainment": 2, "Health": 1, "Education": 1, "Travel": 1}
    rows = []
    for month in pd.period_range(end=pd.Period(today, "M"), periods=months, freq="M"):
        rows.append((f"{month}-01", "income", "Salary", "Monthly salary", income))
        for category, (share, noise, season) in PROFILE.items():
            total = income * share * season.get(month.month, 1.0) * rng.lognormal(0, noise)
            for part in rng.dirichlet(np.full(visits[category], 6.0)):
                day = 2 if category == "Rent" else int(rng.integers(1, month.days_in_month + 1))
                text = "House rent" if category == "Rent" else rng.choice(DESCRIPTIONS[category])
                rows.append((f"{month}-{day:02d}", "expense", category, text,
                             round(total * part, 2)))
    # Two unusual expenses for the anomaly detector to find
    last_month = pd.Period(today, "M") - 1
    rows.append((f"{last_month}-14", "expense", "Shopping", "New laptop", 38000))
    rows.append((f"{last_month}-21", "expense", "Food", "Party catering", 9500))
    df = pd.DataFrame(rows, columns=["date", "type", "category", "description", "amount"])
    return df[df["date"] <= today.isoformat()].sort_values("date")


def main():
    assert list(PROFILE) == EXPENSE_CATEGORIES
    DATASETS.mkdir(exist_ok=True)
    rng = np.random.default_rng(42)

    history = monthly_history(rng)
    history.to_csv(DATASETS / "monthly_expenses.csv", index=False)
    descriptions = pd.DataFrame(
        [(f"{text} {extra}".strip(), c) for c, texts in DESCRIPTIONS.items()
         for text in texts for extra in EXTRA_WORDS],
        columns=["description", "category"],
    )
    descriptions.to_csv(DATASETS / "descriptions.csv", index=False)
    sample = sample_transactions(rng)
    sample.to_csv(DATASETS / "sample_transactions.csv", index=False)
    print(f"monthly_expenses.csv     {len(history)} rows")
    print(f"descriptions.csv         {len(descriptions)} rows")
    print(f"sample_transactions.csv  {len(sample)} rows")


if __name__ == "__main__":
    main()