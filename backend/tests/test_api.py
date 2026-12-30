"""Run from the backend folder:  python -m pytest"""
import io
import os
from datetime import date, timedelta

import mongomock
import pytest

os.environ["SECRET_KEY"] = "test-only-secret-key-with-32-characters"

import db
from app import app
from ml.generate_dataset import DATASETS


@pytest.fixture
def client(monkeypatch):
    """A test client with an empty in-memory database. Atlas is never touched."""
    fake = mongomock.MongoClient().finsight_test
    db.create_indexes(fake)
    monkeypatch.setattr(db, "_db", fake)
    return app.test_client()


def register(client, email="asha@example.com"):
    response = client.post("/api/auth/register", json={
        "name": "Asha", "email": email, "password": "password123"})
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json['token']}"}


def expense(**changes):
    return {"type": "expense", "amount": 250, "category": "Food",
            "description": "Lunch", "date": date.today().isoformat(), **changes}


def import_sample(client, headers):
    content = (DATASETS / "sample_transactions.csv").read_bytes()
    return client.post("/api/transactions/import", headers=headers,
                       data={"file": (io.BytesIO(content), "sample.csv")})


def test_login(client):
    register(client)
    good = client.post("/api/auth/login",
                       json={"email": "ASHA@example.com", "password": "password123"})
    bad = client.post("/api/auth/login",
                      json={"email": "asha@example.com", "password": "wrong-pass"})
    assert good.status_code == 200
    assert "password" not in good.json["user"]
    assert bad.status_code == 401


def test_register_rejects_bad_input(client):
    register(client)
    for body, status in [
        ({"name": "A", "email": "asha@example.com", "password": "password123"}, 409),
        ({"name": "A", "email": "not-an-email", "password": "password123"}, 400),
        ({"name": "A", "email": "b@example.com", "password": "short"}, 400),
        ({}, 400),
    ]:
        assert client.post("/api/auth/register", json=body).status_code == status


def test_routes_need_a_token(client):
    for url in ["/api/transactions", "/api/budgets", "/api/analytics/summary",
                "/api/ai/report", "/api/auth/me"]:
        assert client.get(url).status_code == 401


def test_add_edit_delete_transaction(client):
    headers = register(client)
    created = client.post("/api/transactions", json=expense(), headers=headers)
    assert created.status_code == 201
    url = f"/api/transactions/{created.json['transaction']['id']}"
    assert client.put(url, json=expense(amount=300), headers=headers).status_code == 200
    items = client.get("/api/transactions", headers=headers).json["transactions"]
    assert [t["amount"] for t in items] == [300]
    assert client.delete(url, headers=headers).status_code == 200
    assert client.delete(url, headers=headers).status_code == 404


@pytest.mark.parametrize("changes", [
    {"amount": -5}, {"amount": "abc"}, {"amount": "nan"}, {"category": "Salary"},
    {"type": "other"}, {"date": "31-01-2026"},
    {"date": (date.today() + timedelta(days=2)).isoformat()},
])
def test_bad_transactions_are_rejected(client, changes):
    headers = register(client)
    response = client.post("/api/transactions", json=expense(**changes), headers=headers)
    assert response.status_code == 400


def test_users_cannot_touch_each_others_data(client):
    first = register(client)
    second = register(client, "ravi@example.com")
    created = client.post("/api/transactions", json=expense(), headers=first)
    url = f"/api/transactions/{created.json['transaction']['id']}"
    assert client.get("/api/transactions", headers=second).json["transactions"] == []
    assert client.put(url, json=expense(), headers=second).status_code == 404
    assert client.delete(url, headers=second).status_code == 404


def test_budget_status(client):
    headers = register(client)
    client.put("/api/budgets/Food", json={"limit": 200}, headers=headers)
    client.post("/api/transactions", json=expense(), headers=headers)
    budget = client.get("/api/budgets", headers=headers).json["budgets"][0]
    assert (budget["spent"], budget["percent"], budget["status"]) == (250, 125.0, "over")


def test_summary(client):
    headers = register(client)
    client.post("/api/transactions", json=expense(), headers=headers)
    client.post("/api/transactions", headers=headers,
                json=expense(type="income", category="Salary", amount=1000))
    summary = client.get("/api/analytics/summary", headers=headers).json
    assert summary["balance"] == 750
    assert summary["by_category"] == [{"category": "Food", "amount": 250}]
    assert len(summary["trend"]) == 6


def test_import_skips_bad_lines(client):
    headers = register(client)
    text = ("date,type,category,description,amount\n"
            "2026-01-05,expense,Food,Lunch,120\n"
            "2026-01-06,expense,Nonsense,Lunch,120\n")
    response = client.post("/api/transactions/import", headers=headers,
                           data={"file": (io.BytesIO(text.encode()), "a.csv")})
    assert response.json["imported"] == 1
    assert response.json["skipped"] == 1


def test_ai_report_for_a_new_user(client):
    headers = register(client)
    report = client.get("/api/ai/report", headers=headers).json
    assert report["prediction"] is None
    assert report["anomalies"] is None
    assert report["patterns"] is None


def test_ai_report_with_sample_data(client):
    headers = register(client)
    assert import_sample(client, headers).json["skipped"] == 0
    report = client.get("/api/ai/report", headers=headers).json
    prediction = report["prediction"]
    total = sum(c["next_month"] for c in prediction["categories"])
    assert prediction["next_month_total"] == pytest.approx(total, abs=0.1)
    assert 15000 < total < 80000
    assert "New laptop" in [a["description"] for a in report["anomalies"]]
    levels = [p["average"] for p in report["patterns"]]
    assert levels == sorted(levels) and len(levels) == 3
    assert report["insights"]


def test_one_off_purchase_does_not_raise_the_prediction(client):
    headers = register(client)
    import_sample(client, headers)
    before = client.get("/api/ai/report", headers=headers).json["prediction"]
    client.post("/api/transactions", headers=headers,
                json=expense(category="Shopping", description="Phone", amount=60000))
    after = client.get("/api/ai/report", headers=headers).json["prediction"]
    assert after["spent_so_far"] == pytest.approx(before["spent_so_far"] + 60000)
    assert after["this_month_total"] >= after["spent_so_far"]
    assert after["next_month_total"] == pytest.approx(before["next_month_total"], rel=0.1)


def test_categorize(client):
    headers = register(client)
    response = client.post("/api/ai/categorize", headers=headers,
                           json={"description": "uber ride to college"})