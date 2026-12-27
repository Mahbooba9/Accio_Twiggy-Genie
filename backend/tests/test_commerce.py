"""Tests for Commerce API filters, ETA calculation, closed restaurants, and order lifecycle."""

from app.eta import calculate_eta


def _get_headers(client, diet="nonveg", allergens=None, city="Bengaluru", budget=500):
    token = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget},
    ).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_eta_formula():
    result = calculate_eta(15, 12.9716, 77.5946, 12.9900, 77.6200)
    assert result["prep_minutes"] == 15
    assert result["distance_km"] > 0
    assert result["travel_minutes"] >= 4
    assert result["eta_minutes"] == result["prep_minutes"] + result["travel_minutes"]


def test_restaurant_filters_and_menu(client):
    headers = _get_headers(client, city="Bengaluru")
    # All Bengaluru restaurants (20 in dataset)
    res = client.get("/api/restaurants?city=Bengaluru&open_only=false", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 20

    # Open only excludes closed restaurants (R013, R091 in Bengaluru)
    open_res = client.get("/api/restaurants?city=Bengaluru&open_only=true", headers=headers)
    assert open_res.status_code == 200
    open_ids = {r["id"] for r in open_res.json()}
    assert "R013" not in open_ids
    assert "R091" not in open_ids

    # Cuisine + rating filter
    rated = client.get("/api/restaurants?min_rating=4.5&open_only=true", headers=headers)
    assert rated.status_code == 200
    assert all(r["rating"] >= 4.5 for r in rated.json())

    # Exact dataset ID lookup: R001 menu has 25 dishes including D0001
    menu = client.get("/api/restaurants/R001/menu", headers=headers)
    assert menu.status_code == 200
    mdata = menu.json()
    assert mdata["restaurant"]["id"] == "R001"
    assert mdata["total_dishes"] == 25
    assert any(d["id"] == "D0001" for d in mdata["dishes"])


def test_full_order_lifecycle_and_cancellation(client):
    headers = _get_headers(client, diet="nonveg", city="Bengaluru")
    # Add D0001 (Mysore Masala Dosa, R001, open)
    cart = client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=headers)
    assert cart.status_code == 200
    assert cart.json()["subtotal"] == 343

    # Preview generates confirmation_id
    prev = client.post("/api/cart/preview", headers=headers)
    assert prev.status_code == 200
    cid = prev.json()["confirmation_id"]

    # Place order
    order_res = client.post("/api/orders", json={"confirmation_id": cid}, headers=headers)
    assert order_res.status_code == 201
    order = order_res.json()
    oid = order["id"]
    assert order["status"] == "PLACED"

    # Cart cleared after order
    assert client.get("/api/cart", headers=headers).json()["item_count"] == 0

    # Walk full lifecycle PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED
    expected = ["ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    for st in expected:
        adv = client.post(f"/api/orders/{oid}/advance", headers=headers)
        assert adv.status_code == 200
        assert adv.json()["status"] == st

    # Cannot cancel delivered order
    cancel_fail = client.post(f"/api/orders/{oid}/cancel", headers=headers)
    assert cancel_fail.status_code == 400

    # Place second order and cancel while PLACED
    client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=headers)
    cid2 = client.post("/api/cart/preview", headers=headers).json()["confirmation_id"]
    oid2 = client.post("/api/orders", json={"confirmation_id": cid2}, headers=headers).json()["id"]
    cancelled = client.post(f"/api/orders/{oid2}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"


def test_same_restaurant_swap_with_replace_cart(client):
    headers = _get_headers(client, diet="veg", city="Bengaluru")
    # Add D0001 (Mysore Masala Dosa at R001)
    r1 = client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=headers)
    assert r1.status_code == 200
    assert [i["dish_id"] for i in r1.json()["items"]] == ["D0001"]

    # Swap to D0005 (Idli Sambar at R001) using replace_cart=True
    r2 = client.post(
        "/api/cart/items",
        json={"dish_id": "D0005", "quantity": 2, "replace_cart": True},
        headers=headers,
    )
    assert r2.status_code == 200
    items = r2.json()["items"]
    assert len(items) == 1
    assert items[0]["dish_id"] == "D0005"
    assert items[0]["quantity"] == 2

    # Attempting to swap to a forbidden non-veg dish (D0002) must NOT wipe existing safe cart
    bad_swap = client.post(
        "/api/cart/items",
        json={"dish_id": "D0002", "quantity": 1, "replace_cart": True},
        headers=headers,
    )
    assert bad_swap.status_code == 400
    still_there = client.get("/api/cart", headers=headers).json()["items"]
    assert len(still_there) == 1 and still_there[0]["dish_id"] == "D0005"

