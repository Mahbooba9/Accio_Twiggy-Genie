"""Tests for registration, login, profile, addresses, user isolation, and POST /api/eval/token."""

import uuid


def _unique_email():
    return f"user-{uuid.uuid4().hex[:8]}@example.com"


def test_register_login_and_me(client):
    email = _unique_email()
    reg = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "name": "Priya Nair",
            "password": "securepassword123",
            "diet": "veg",
            "allergens": ["peanuts", "Dairy"],
            "default_budget": 450,
            "default_city": "Bengaluru",
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert "token" in data
    assert data["user"]["allergens"] == ["dairy", "peanut"]
    assert len(data["user"]["addresses"]) == 1

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"email": email, "name": "Dup", "password": "securepassword123"},
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post("/api/auth/login", json={"email": email, "password": "wrong"})
    assert bad_login.status_code == 401

    # Valid login
    ok_login = client.post("/api/auth/login", json={"email": email, "password": "securepassword123"})
    assert ok_login.status_code == 200
    token = ok_login.json()["token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_profile_and_addresses_isolation(client):
    t1 = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
    ).json()["token"]
    t2 = client.post(
        "/api/eval/token",
        json={"diet": "nonveg", "allergens": [], "city": "Mumbai", "budget": 800},
    ).json()["token"]

    h1 = {"Authorization": f"Bearer {t1}"}
    h2 = {"Authorization": f"Bearer {t2}"}

    # Update profile 1
    up = client.put("/api/profile", json={"diet": "jain", "allergens": ["gluten"], "default_budget": 350}, headers=h1)
    assert up.status_code == 200
    assert up.json()["diet"] == "jain"
    assert up.json()["allergens"] == ["gluten"]

    # Add address for user 1
    addr = client.post(
        "/api/addresses",
        json={"label": "Office", "line1": "MG Road", "city": "Bengaluru", "is_default": True},
        headers=h1,
    )
    assert addr.status_code == 201
    addr_id = addr.json()["id"]

    # User 2 cannot delete user 1's address
    del_attempt = client.delete(f"/api/addresses/{addr_id}", headers=h2)
    assert del_attempt.status_code == 404


def test_eval_token_exact_contract(client):
    # Test exact contract example including non-dataset city (Vijayawada)
    res = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Vijayawada", "budget": 500},
    )
    assert res.status_code == 200
    body = res.json()
    assert list(body.keys()) == ["token"]
    assert len(body["token"]) > 20

    # Verify fresh user profile
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {body['token']}"})
    assert me.status_code == 200
    user = me.json()
    assert user["diet"] == "veg"
    assert user["default_city"] == "Vijayawada"
    assert user["default_budget"] == 500
    assert user["is_eval_user"] is True

    # Invalid diet rejected
    bad = client.post(
        "/api/eval/token",
        json={"diet": "carnivore", "allergens": [], "city": "Bengaluru", "budget": 500},
    )
    assert bad.status_code == 422

    # Negative budget rejected
    bad_b = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": -100},
    )
    assert bad_b.status_code == 422

