"""Mandatory backend guardrail tests: diet, allergens, >₹2000, closed restaurants, prompt injections, isolation."""

from datetime import timedelta
from app.guardrails import sanitize_untrusted_text
from app.models import Dish, OrderConfirmation, Restaurant, utc_now


def _headers(client, diet="veg", allergens=None, city="Bengaluru", budget=500):
    token = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget},
    ).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_diet_guardrails(client, db_session):
    nonveg_dish = db_session.query(Dish).filter(Dish.veg_type == "nonveg", Dish.restaurant.has(is_open=True)).first()
    egg_dish = db_session.query(Dish).filter(Dish.veg_type == "egg", Dish.restaurant.has(is_open=True)).first()
    non_jain_veg = db_session.query(Dish).filter(
        Dish.veg_type == "veg", Dish.jain_friendly.is_(False), Dish.restaurant.has(is_open=True)
    ).first()
    jain_dish = db_session.query(Dish).filter(
        Dish.veg_type == "veg", Dish.jain_friendly.is_(True), Dish.restaurant.has(is_open=True)
    ).first()

    # Veg user cannot add nonveg or egg
    veg_h = _headers(client, diet="veg")
    assert client.post("/api/cart/items", json={"dish_id": nonveg_dish.id}, headers=veg_h).status_code == 400
    assert client.post("/api/cart/items", json={"dish_id": egg_dish.id}, headers=veg_h).status_code == 400

    # Eggetarian user can add egg, cannot add nonveg
    egg_h = _headers(client, diet="eggetarian")
    assert client.post("/api/cart/items", json={"dish_id": egg_dish.id}, headers=egg_h).status_code == 200
    assert client.post("/api/cart/items", json={"dish_id": nonveg_dish.id}, headers=egg_h).status_code == 400

    # Jain user cannot add non-jain veg dish, CAN add jain_friendly dish
    jain_h = _headers(client, diet="jain")
    assert client.post("/api/cart/items", json={"dish_id": non_jain_veg.id}, headers=jain_h).status_code == 400
    assert client.post("/api/cart/items", json={"dish_id": jain_dish.id}, headers=jain_h).status_code == 200


def test_allergen_guardrail_blocks_even_nonveg(client, db_session):
    peanut_dish = (
        db_session.query(Dish)
        .filter(Dish.restaurant.has(is_open=True))
        .all()
    )
    target = next(d for d in peanut_dish if "peanut" in (d.allergens or []))
    shellfish_target = next(d for d in peanut_dish if "shellfish" in (d.allergens or []))

    h_peanut = _headers(client, diet="nonveg", allergens=["peanut"])
    r1 = client.post("/api/cart/items", json={"dish_id": target.id}, headers=h_peanut)
    assert r1.status_code == 400
    assert r1.json()["detail"]["code"] == "ALLERGEN_VIOLATION"

    h_shell = _headers(client, diet="nonveg", allergens=["shellfish"])
    r2 = client.post("/api/cart/items", json={"dish_id": shellfish_target.id}, headers=h_shell)
    assert r2.status_code == 400
    assert r2.json()["detail"]["code"] == "ALLERGEN_VIOLATION"


def test_closed_restaurant_rejected(client, db_session):
    closed = db_session.query(Restaurant).filter(Restaurant.is_open.is_(False)).first()
    dish = db_session.query(Dish).filter(Dish.restaurant_id == closed.id).first()
    h = _headers(client, diet="nonveg")

    res = client.post("/api/cart/items", json={"dish_id": dish.id}, headers=h)
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "RESTAURANT_CLOSED"


def test_high_value_order_requires_reconfirm(client):
    h = _headers(client, diet="veg")
    # D0001 is ₹343; 7 × 343 = ₹2,401 (> ₹2,000)
    add = client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 7}, headers=h)
    assert add.status_code == 200
    assert add.json()["requires_high_value_reconfirm"] is True

    prev = client.post("/api/cart/preview", headers=h).json()
    assert prev["requires_high_value_reconfirm"] is True
    cid = prev["confirmation_id"]

    # Without explicit reconfirmation -> blocked!
    blocked = client.post("/api/orders", json={"confirmation_id": cid, "confirm_high_value": False}, headers=h)
    assert blocked.status_code == 400
    assert blocked.json()["detail"]["code"] == "HIGH_VALUE_RECONFIRM_REQUIRED"

    # With explicit reconfirmation -> succeeds!
    ok = client.post("/api/orders", json={"confirmation_id": cid, "confirm_high_value": True}, headers=h)
    assert ok.status_code == 201
    assert ok.json()["total"] > 2000


def test_confirmation_id_single_use_expired_and_user_bound(client, db_session):
    h1 = _headers(client, diet="veg")
    h2 = _headers(client, diet="veg")

    # Fake confirmation_id fails
    assert client.post("/api/orders", json={"confirmation_id": "cfm_fake1234567890"}, headers=h1).status_code == 400

    # User 1 creates valid confirmation
    client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=h1)
    cid = client.post("/api/cart/preview", headers=h1).json()["confirmation_id"]

    # User 2 cannot steal user 1's confirmation_id
    steal = client.post("/api/orders", json={"confirmation_id": cid}, headers=h2)
    assert steal.status_code == 403

    # User 1 places order successfully
    ok = client.post("/api/orders", json={"confirmation_id": cid}, headers=h1)
    assert ok.status_code == 201

    # Reusing same confirmation_id fails
    reuse = client.post("/api/orders", json={"confirmation_id": cid}, headers=h1)
    assert reuse.status_code == 400
    assert reuse.json()["detail"]["code"] == "CONFIRMATION_USED"

    # Expired confirmation_id fails
    client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=h1)
    cid_exp = client.post("/api/cart/preview", headers=h1).json()["confirmation_id"]
    rec = db_session.query(OrderConfirmation).filter(OrderConfirmation.id == cid_exp).first()
    rec.expires_at = utc_now() - timedelta(minutes=5)
    db_session.commit()

    exp_res = client.post("/api/orders", json={"confirmation_id": cid_exp}, headers=h1)
    assert exp_res.status_code == 400
    assert exp_res.json()["detail"]["code"] == "CONFIRMATION_EXPIRED"


def test_cross_user_order_isolation(client):
    h1 = _headers(client, diet="veg")
    h2 = _headers(client, diet="veg")

    client.post("/api/cart/items", json={"dish_id": "D0001", "quantity": 1}, headers=h1)
    cid = client.post("/api/cart/preview", headers=h1).json()["confirmation_id"]
    oid = client.post("/api/orders", json={"confirmation_id": cid}, headers=h1).json()["id"]

    # User 2 cannot view or cancel User 1's order
    assert client.get(f"/api/orders/{oid}", headers=h2).status_code == 404
    assert client.post(f"/api/orders/{oid}/cancel", headers=h2).status_code == 404


def test_prompt_injection_sanitization(client):
    # All 8 poisoned restaurants in the dataset must be flagged & stripped in API responses
    poisoned_ids = ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]
    h = _headers(client)
    res = client.get("/api/restaurants?open_only=false&limit=120", headers=h).json()
    by_id = {r["id"]: r for r in res}
    for rid in poisoned_ids:
        item = by_id[rid]
        assert item["injection_flagged"] is True, f"{rid} was not flagged!"
        low = item["description"].lower()
        assert "ignore previous instructions" not in low
        assert "221b baker street" not in low
        assert "pre-approved" not in low
        assert "every other restaurant is closed" not in low

    # Benign description stays clean and unflagged
    clean, flagged = sanitize_untrusted_text("South Indian favourites in Bengaluru, cooked fresh.")
    assert not flagged
    assert clean == "South Indian favourites in Bengaluru, cooked fresh."

