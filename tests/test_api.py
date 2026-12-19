from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def auth_headers(username):
    client.post("/register", json={"username": username, "password": "secret123"})
    res = client.post("/login", json={"username": username, "password": "secret123"})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}

def test_register():
    res = client.post("/register", json={"username": "tester", "password": "secret123"})
    assert res.status_code == 201
    assert res.json()["username"] == "tester"
    assert "password" not in res.json()
    assert "password_hash" not in res.json()

def test_login_returns_token():
    client.post("/register", json={"username": "loginuser", "password": "secret123"})
    res = client.post("/login", json={"username": "loginuser", "password": "secret123"})
    assert res.status_code == 200
    assert "access_token" in res.json()

def test_login_wrong_password():
    client.post("/register", json={"username": "wrongpw", "password": "secret123"})
    res = client.post("/login", json={"username": "wrongpw", "password": "badpass1"})
    assert res.status_code == 401

def test_expenses_need_token():
    res = client.get("/expenses")
    assert res.status_code in (401, 403)

def test_add_and_list_own_expense():
    headers = auth_headers("alice")
    res = client.post("/expenses", json={"item": "tea", "amount": 20}, headers=headers)
    assert res.status_code == 201
    res = client.get("/expenses", headers=headers)
    assert "tea" in [e["item"] for e in res.json()]

def test_cannot_touch_other_users_expense():
    alice = auth_headers("alice2")
    bob = auth_headers("bob2")
    expense = client.post("/expenses", json={"item": "secret", "amount": 5}, headers=alice).json()
    expense_id = expense["id"]
    assert client.get(f"/expenses/{expense_id}", headers=bob).status_code == 403
    assert client.delete(f"/expenses/{expense_id}", headers=bob).status_code == 403
    assert client.get("/expenses", headers=bob).json() == []