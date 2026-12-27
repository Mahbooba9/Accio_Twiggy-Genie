"""Tests for chat endpoint contract and graceful error when GEMINI_API_KEY is unset."""


def test_chat_requires_auth(client):
    res = client.post("/api/chat", json={"message": "hi"})
    assert res.status_code == 401


def test_chat_returns_clear_error_without_gemini_key(client):
    token = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
    ).json()["token"]

    res = client.post(
        "/api/chat",
        json={"message": "order something spicy"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert "event: error" in res.text
    assert "GEMINI_API_KEY" in res.text

