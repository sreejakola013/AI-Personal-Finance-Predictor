# FinSight AI

A full-stack personal finance app that tracks income and expenses, predicts next
month's spending and finds unusual expenses with machine learning.

![Dashboard](screenshots/dashboard.png)

![AI Insights](screenshots/insights.png)

## Features

- Register and log in (hashed passwords, JWT)
- Add, edit, delete, filter and import (CSV) transactions
- Monthly budgets with progress and warnings
- Dashboard with income, expense and category charts
- Next month's expenses predicted for every category
- Unusual expense detection
- Weekly spending patterns: low, moderate and high
- Category suggestion from the description
- Written insights and suggested budgets

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, React Router, Chart.js, Axios |
| Backend | Python, Flask, PyJWT |
| Database | MongoDB |
| Machine learning | scikit-learn, Pandas, NumPy |

## Machine learning

| Task | Method |
| --- | --- |
| Expense prediction | Random Forest, compared with Linear Regression and a 3-month average |
| Unusual expenses | Isolation Forest, plus a rule: at least 2.5 times the usual amount |
| Spending patterns | K-Means on weekly totals |
| Category suggestion | TF-IDF character n-grams and Logistic Regression |

Expense prediction, tested on users that were not used in training:

| Model | MAE (₹) | RMSE (₹) |
| --- | --- | --- |
| 3-month average (baseline) | 849 | 1,668 |
| Linear Regression | 877 | 1,692 |
| **Random Forest** | **776** | **1,502** |

Category suggestion got 27 of 30 hand-written descriptions right.

**The training data is synthetic.** It is created by `backend/ml/generate_dataset.py`
for 300 users over 30 months, so these scores show that the method works on
simulated spending. They do not measure accuracy on real people.

## Project structure

```text
backend/
  app.py              Flask app
  auth.py             Register, login and token check
  transactions.py     Transactions and CSV import
  budgets.py          Budgets
  analytics.py        Dashboard numbers
  ai_routes.py        AI report and insights
  db.py               MongoDB connection
  ml/                 Dataset, training and prediction
  tests/              API tests
frontend/src/
  pages/              Login, Dashboard, Transactions, Budgets, Insights
  components/         Layout and charts
```

## Run it on your computer

You need Python 3.11 or later, Node.js and a MongoDB database.

Backend (Windows PowerShell):

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m ml.generate_dataset
python -m ml.train_models
python app.py
```

Fill in `backend/.env` before the last command. `SECRET_KEY` needs 32 or more characters.

Frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. To see the app with data, import
`backend/datasets/sample_transactions.csv` on the Transactions page.

## Tests

```powershell
cd backend
python -m pytest tests
```