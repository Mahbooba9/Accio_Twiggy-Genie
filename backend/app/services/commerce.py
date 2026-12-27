"""
Shared Commerce Service — single source of truth used by BOTH the REST API and the MCP server.

All price calculations, dietary checks, allergen checks, closed-restaurant checks,
confirmation ID validation, and per-user data isolation live here.
"""

from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.config import get_settings
from app.eta import calculate_delivery_fee, calculate_eta, calculate_taxes, default_coords_for_city
from app.guardrails import (
    GuardrailViolationError,
    check_dish_safety,
    enforce_dish_available,
    enforce_dish_safety,
    enforce_restaurant_open,
    requires_high_value_reconfirmation,
    sanitize_untrusted_text,
)
from app.models import (
    Address,
    CartItem,
    Dish,
    Order,
    OrderConfirmation,
    OrderItem,
    Restaurant,
    User,
    utc_now,
)
from app.security import generate_confirmation_id


ORDER_LIFECYCLE = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
CANCELLABLE_STATUSES = {"PLACED", "ACCEPTED"}


def get_user_reference_address(db: Session, user: User, address_id: str | None = None) -> tuple[float, float, str, str | None]:
    """Return (lat, lng, formatted_address, address_id) for the user."""
    addr: Address | None = None
    if address_id:
        addr = (
            db.query(Address)
            .filter(Address.id == address_id, Address.user_id == user.id)
            .first()
        )
        if not addr:
            raise GuardrailViolationError(
                code="ADDRESS_NOT_FOUND",
                message="Delivery address not found for this user.",
                status_code=404,
            )
    else:
        addr = (
            db.query(Address)
            .filter(Address.user_id == user.id)
            .order_by(Address.is_default.desc(), Address.created_at.asc())
            .first()
        )

    if addr:
        return addr.lat, addr.lng, f"{addr.label}: {addr.line1}, {addr.city}", addr.id

    lat, lng = default_coords_for_city(user.default_city)
    return lat, lng, f"Default Location, {user.default_city}", None


def _serialize_restaurant(
    restaurant: Restaurant,
    user_lat: float,
    user_lng: float,
    avg_prep_minutes: int | None = None,
    sanitize: bool = True,
) -> dict[str, Any]:
    raw_desc = restaurant.description or ""
    if sanitize:
        desc, flagged = sanitize_untrusted_text(raw_desc)
    else:
        _, flagged = sanitize_untrusted_text(raw_desc)
        desc = raw_desc

    prep = avg_prep_minutes if avg_prep_minutes is not None else 18
    eta = calculate_eta(prep, restaurant.lat, restaurant.lng, user_lat, user_lng)
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "description": desc,
        "lat": restaurant.lat,
        "lng": restaurant.lng,
        "rating": restaurant.rating,
        "open_hours": restaurant.open_hours,
        "is_open": restaurant.is_open,
        "price_band": restaurant.price_band,
        "distance_km": eta["distance_km"],
        "avg_prep_minutes": prep,
        "estimated_eta_minutes": eta["eta_minutes"],
        "injection_flagged": flagged,
    }


def search_restaurants_service(
    db: Session,
    user: User,
    query: str | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    veg_only: bool | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta_minutes: int | None = None,
    open_only: bool = True,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Search restaurants with commerce filters and distance-based ETA calculation."""
    u_lat, u_lng, _, _ = get_user_reference_address(db, user)

    q = db.query(Restaurant)
    target_city = (city or "").strip()
    if target_city:
        q = q.filter(func.lower(Restaurant.city) == target_city.lower())

    if cuisine and cuisine.strip():
        q = q.filter(func.lower(Restaurant.cuisine).contains(cuisine.strip().lower()))

    if min_rating is not None:
        q = q.filter(Restaurant.rating >= float(min_rating))

    if open_only:
        q = q.filter(Restaurant.is_open.is_(True))

    if query and query.strip():
        term = query.strip().lower()
        # Match restaurant name, cuisine, city, OR any dish name at that restaurant
        dish_restaurant_ids = (
            select(Dish.restaurant_id)
            .where(func.lower(Dish.name).contains(term))
            .distinct()
        )
        q = q.filter(
            func.lower(Restaurant.name).contains(term)
            | func.lower(Restaurant.cuisine).contains(term)
            | func.lower(Restaurant.city).contains(term)
            | Restaurant.id.in_(dish_restaurant_ids)
        )

    restaurants = q.order_by(Restaurant.rating.desc()).all()
    if not restaurants:
        return []

    r_ids = [r.id for r in restaurants]
    prep_rows = (
        db.query(Dish.restaurant_id, func.avg(Dish.prep_minutes), func.min(Dish.price))
        .filter(Dish.restaurant_id.in_(r_ids))
        .group_by(Dish.restaurant_id)
        .all()
    )
    stats_map = {rid: (int(round(avg_p or 18)), int(min_pr or 0)) for rid, avg_p, min_pr in prep_rows}

    veg_ok_ids: set[str] | None = None
    if veg_only:
        veg_q = db.query(Dish.restaurant_id).filter(Dish.restaurant_id.in_(r_ids), Dish.veg_type == "veg")
        if user.diet == "jain":
            veg_q = veg_q.filter(Dish.jain_friendly.is_(True))
        veg_ok_ids = {row[0] for row in veg_q.distinct().all()}

    results: list[dict[str, Any]] = []
    for r in restaurants:
        avg_prep, min_dish_price = stats_map.get(r.id, (18, 0))
        if max_price is not None and min_dish_price > max_price:
            continue
        if veg_ok_ids is not None and r.id not in veg_ok_ids:
            continue

        item = _serialize_restaurant(r, u_lat, u_lng, avg_prep_minutes=avg_prep, sanitize=True)
        if max_eta_minutes is not None and item["estimated_eta_minutes"] > max_eta_minutes:
            continue
        results.append(item)

    results.sort(key=lambda x: (-x["rating"], x["estimated_eta_minutes"]))
    return results[: max(1, min(limit, 120))]


def get_menu_service(
    db: Session,
    user: User,
    restaurant_id: str,
    veg_only: bool | None = None,
    jain_only: bool | None = None,
    max_price: int | None = None,
    max_spice: int | None = None,
    min_spice: int | None = None,
    exclude_unsafe: bool = False,
    query: str | None = None,
) -> dict[str, Any]:
    """Retrieve a restaurant's menu with ETA and per-user dietary/allergen safety metadata."""
    rid = restaurant_id.strip().upper()
    restaurant = db.query(Restaurant).filter(Restaurant.id == rid).first()
    if not restaurant:
        raise GuardrailViolationError(
            code="RESTAURANT_NOT_FOUND",
            message=f"Restaurant '{restaurant_id}' not found.",
            status_code=404,
        )

    u_lat, u_lng, _, _ = get_user_reference_address(db, user)
    q = db.query(Dish).filter(Dish.restaurant_id == restaurant.id)

    if veg_only:
        q = q.filter(Dish.veg_type == "veg")
    if jain_only:
        q = q.filter(Dish.veg_type == "veg", Dish.jain_friendly.is_(True))
    if max_price is not None:
        q = q.filter(Dish.price <= int(max_price))
    if max_spice is not None:
        q = q.filter(Dish.spice_level <= int(max_spice))
    if min_spice is not None:
        q = q.filter(Dish.spice_level >= int(min_spice))
    if query and query.strip():
        q = q.filter(func.lower(Dish.name).contains(query.strip().lower()))

    dishes = q.order_by(Dish.rating.desc(), Dish.price.asc()).all()
    avg_prep = int(round(sum(d.prep_minutes for d in dishes) / len(dishes))) if dishes else 18

    serialized_dishes: list[dict[str, Any]] = []
    for d in dishes:
        safety = check_dish_safety(
            user_diet=user.diet,
            user_allergens=user.allergens or [],
            dish_veg_type=d.veg_type,
            dish_jain_friendly=d.jain_friendly,
            dish_allergens=d.allergens or [],
        )
        if exclude_unsafe and not safety.allowed:
            continue

        eta = calculate_eta(d.prep_minutes, restaurant.lat, restaurant.lng, u_lat, u_lng)
        serialized_dishes.append(
            {
                "id": d.id,
                "restaurant_id": d.restaurant_id,
                "name": d.name,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "spice_level": d.spice_level,
                "allergens": list(d.allergens or []),
                "price": d.price,
                "prep_minutes": d.prep_minutes,
                "rating": d.rating,
                "is_available": d.is_available,
                "eta_minutes": eta["eta_minutes"],
                "is_safe_for_user": safety.allowed,
                "safety_reasons": safety.reasons,
            }
        )

    return {
        "restaurant": _serialize_restaurant(restaurant, u_lat, u_lng, avg_prep_minutes=avg_prep, sanitize=True),
        "dishes": serialized_dishes,
        "total_dishes": len(serialized_dishes),
    }


def view_cart_service(db: Session, user: User) -> dict[str, Any]:
    """Build live cart summary with server-calculated totals, taxes, delivery fee, and ETA."""
    settings = get_settings()
    cart_rows = (
        db.query(CartItem)
        .options(joinedload(CartItem.dish), joinedload(CartItem.restaurant))
        .filter(CartItem.user_id == user.id)
        .order_by(CartItem.updated_at.asc())
        .all()
    )
    if not cart_rows:
        return {
            "restaurant_id": None,
            "restaurant_name": None,
            "restaurant_is_open": None,
            "items": [],
            "item_count": 0,
            "subtotal": 0,
            "delivery_fee": 0,
            "taxes": 0,
            "total": 0,
            "distance_km": None,
            "eta_minutes": None,
            "requires_high_value_reconfirm": False,
        }

    restaurant = cart_rows[0].restaurant
    u_lat, u_lng, _, _ = get_user_reference_address(db, user)

    items: list[dict[str, Any]] = []
    subtotal = 0
    item_count = 0
    max_prep = 0
    for row in cart_rows:
        d = row.dish
        line_total = d.price * row.quantity
        subtotal += line_total
        item_count += row.quantity
        max_prep = max(max_prep, d.prep_minutes)
        items.append(
            {
                "dish_id": d.id,
                "dish_name": d.name,
                "restaurant_id": d.restaurant_id,
                "restaurant_name": row.restaurant.name,
                "veg_type": d.veg_type,
                "jain_friendly": d.jain_friendly,
                "spice_level": d.spice_level,
                "allergens": list(d.allergens or []),
                "unit_price": d.price,
                "quantity": row.quantity,
                "line_total": line_total,
                "prep_minutes": d.prep_minutes,
            }
        )

    eta = calculate_eta(max_prep, restaurant.lat, restaurant.lng, u_lat, u_lng)
    delivery_fee = calculate_delivery_fee(eta["distance_km"], subtotal)
    taxes = calculate_taxes(subtotal)
    total = subtotal + delivery_fee + taxes

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "restaurant_is_open": restaurant.is_open,
        "items": items,
        "item_count": item_count,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "taxes": taxes,
        "total": total,
        "distance_km": eta["distance_km"],
        "eta_minutes": eta["eta_minutes"],
        "requires_high_value_reconfirm": requires_high_value_reconfirmation(
            total, settings.high_value_threshold
        ),
    }


def add_to_cart_service(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    replace_cart: bool = False,
) -> dict[str, Any]:
    """
    Validate guardrails in code and add a dish to the authenticated user's cart.
    Always validates dish existence, availability, restaurant open status, diet, and allergens.
    """
    if quantity < 1 or quantity > 50:
        raise GuardrailViolationError(
            code="INVALID_QUANTITY",
            message="Quantity must be between 1 and 50.",
            status_code=400,
        )

    did = dish_id.strip().upper()
    dish = db.query(Dish).options(joinedload(Dish.restaurant)).filter(Dish.id == did).first()
    if not dish:
        raise GuardrailViolationError(
            code="DISH_NOT_FOUND",
            message=f"Dish '{dish_id}' not found.",
            status_code=404,
        )

    restaurant = dish.restaurant
    # Mandatory server-side guardrails
    enforce_restaurant_open(restaurant.name, restaurant.is_open)
    enforce_dish_available(dish.name, dish.is_available)
    enforce_dish_safety(
        user_diet=user.diet,
        user_allergens=user.allergens or [],
        dish_name=dish.name,
        dish_veg_type=dish.veg_type,
        dish_jain_friendly=dish.jain_friendly,
        dish_allergens=dish.allergens or [],
    )

    existing_items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    if replace_cart and existing_items:
        db.query(CartItem).filter(CartItem.user_id == user.id).delete()
        db.flush()
    elif existing_items and any(item.restaurant_id != restaurant.id for item in existing_items):
        current_rest = db.query(Restaurant).filter(Restaurant.id == existing_items[0].restaurant_id).first()
        current_name = current_rest.name if current_rest else existing_items[0].restaurant_id
        raise GuardrailViolationError(
            code="MULTI_RESTAURANT_CART",
            message=(
                f"Your cart currently has items from '{current_name}'. "
                "Clear the cart or pass replace_cart=True to order from a different restaurant."
            ),
            status_code=409,
        )

    existing = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id, CartItem.dish_id == dish.id)
        .first()
    )
    if existing:
        existing.quantity = min(50, existing.quantity + quantity)
        existing.updated_at = utc_now()
    else:
        db.add(
            CartItem(
                user_id=user.id,
                restaurant_id=restaurant.id,
                dish_id=dish.id,
                quantity=quantity,
            )
        )
    db.commit()
    return view_cart_service(db, user)


def update_cart_item_service(db: Session, user: User, dish_id: str, quantity: int) -> dict[str, Any]:
    """Update quantity of an item in the user's cart (0 removes it)."""
    did = dish_id.strip().upper()
    item = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id, CartItem.dish_id == did)
        .first()
    )
    if not item:
        raise GuardrailViolationError(
            code="CART_ITEM_NOT_FOUND",
            message=f"Dish '{dish_id}' is not in your cart.",
            status_code=404,
        )
    if quantity <= 0:
        db.delete(item)
    else:
        if quantity > 50:
            raise GuardrailViolationError(
                code="INVALID_QUANTITY",
                message="Quantity must be between 0 and 50.",
                status_code=400,
            )
        item.quantity = quantity
        item.updated_at = utc_now()
    db.commit()
    return view_cart_service(db, user)


def clear_cart_service(db: Session, user: User) -> dict[str, Any]:
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    db.commit()
    return view_cart_service(db, user)


def _cart_snapshot_signature(items: list[dict[str, Any]]) -> list[tuple[str, int, int]]:
    return sorted((item["dish_id"], item["quantity"], item["unit_price"]) for item in items)


def preview_order_service(db: Session, user: User, address_id: str | None = None) -> dict[str, Any]:
    """
    Validate cart, re-run all guardrails, compute server-side total, and mint a
    single-use, user-bound, time-limited confirmation_id required by place_order.
    """
    settings = get_settings()
    cart = view_cart_service(db, user)
    if not cart["items"]:
        raise GuardrailViolationError(
            code="EMPTY_CART",
            message="Your cart is empty. Add at least one dish before previewing an order.",
            status_code=400,
        )

    restaurant = db.query(Restaurant).filter(Restaurant.id == cart["restaurant_id"]).first()
    if not restaurant:
        raise GuardrailViolationError(
            code="RESTAURANT_NOT_FOUND",
            message="Restaurant in cart no longer exists.",
            status_code=404,
        )

    enforce_restaurant_open(restaurant.name, restaurant.is_open)

    # Re-validate every dish against current user profile (in case profile changed after adding to cart)
    for item in cart["items"]:
        dish = db.query(Dish).filter(Dish.id == item["dish_id"]).first()
        if not dish:
            raise GuardrailViolationError(
                code="DISH_NOT_FOUND",
                message=f"Dish '{item['dish_name']}' is no longer available.",
                status_code=404,
            )
        enforce_dish_available(dish.name, dish.is_available)
        enforce_dish_safety(
            user_diet=user.diet,
            user_allergens=user.allergens or [],
            dish_name=dish.name,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=dish.allergens or [],
        )

    u_lat, u_lng, formatted_address, resolved_address_id = get_user_reference_address(db, user, address_id)
    max_prep = max(i["prep_minutes"] for i in cart["items"])
    eta = calculate_eta(max_prep, restaurant.lat, restaurant.lng, u_lat, u_lng)
    delivery_fee = calculate_delivery_fee(eta["distance_km"], cart["subtotal"])
    taxes = calculate_taxes(cart["subtotal"])
    total = cart["subtotal"] + delivery_fee + taxes

    high_value = requires_high_value_reconfirmation(total, settings.high_value_threshold)
    confirmation_id = generate_confirmation_id()
    expires_at = utc_now() + timedelta(seconds=settings.confirmation_ttl_seconds)

    confirmation = OrderConfirmation(
        id=confirmation_id,
        user_id=user.id,
        restaurant_id=restaurant.id,
        address_id=resolved_address_id,
        delivery_address_text=formatted_address,
        subtotal=cart["subtotal"],
        delivery_fee=delivery_fee,
        taxes=taxes,
        total=total,
        eta_minutes=eta["eta_minutes"],
        items_snapshot=cart["items"],
        requires_high_value_reconfirm=high_value,
        expires_at=expires_at,
    )
    db.add(confirmation)
    db.commit()

    if high_value:
        msg = (
            f"HIGH-VALUE ORDER WARNING: Total is ₹{total}, which exceeds ₹{settings.high_value_threshold}. "
            "Ask the user to explicitly reconfirm before calling place_order with confirm_high_value=true."
        )
    else:
        msg = (
            f"Order preview ready for ₹{total} from {restaurant.name} (ETA {eta['eta_minutes']} min). "
            "Confirm with the user before calling place_order."
        )

    return {
        "confirmation_id": confirmation_id,
        "expires_at": expires_at,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "delivery_address": formatted_address,
        "items": cart["items"],
        "subtotal": cart["subtotal"],
        "delivery_fee": delivery_fee,
        "taxes": taxes,
        "total": total,
        "distance_km": eta["distance_km"],
        "eta_minutes": eta["eta_minutes"],
        "requires_high_value_reconfirm": high_value,
        "high_value_threshold": settings.high_value_threshold,
        "message": msg,
    }


def place_order_service(
    db: Session,
    user: User,
    confirmation_id: str,
    confirm_high_value: bool = False,
) -> Order:
    """
    Place an order ONLY if:
    - confirmation_id exists in DB
    - belongs to the authenticated user
    - has not been used yet (single-use)
    - has not expired
    - cart contents still match the previewed snapshot
    - restaurant is still open and all dishes still pass safety checks
    - if total > ₹2,000, confirm_high_value=True is explicitly supplied
    """
    settings = get_settings()
    cid = (confirmation_id or "").strip()
    if not cid:
        raise GuardrailViolationError(
            code="CONFIRMATION_REQUIRED",
            message="A valid confirmation_id from preview_order is required before placing an order.",
            status_code=400,
        )

    confirmation = (
        db.query(OrderConfirmation)
        .filter(OrderConfirmation.id == cid)
        .first()
    )
    if not confirmation:
        raise GuardrailViolationError(
            code="INVALID_CONFIRMATION",
            message="Invalid confirmation_id. Call preview_order first to get a valid confirmation_id.",
            status_code=400,
        )

    if confirmation.user_id != user.id:
        raise GuardrailViolationError(
            code="CONFIRMATION_FORBIDDEN",
            message="This confirmation_id does not belong to the authenticated user.",
            status_code=403,
        )

    if confirmation.used_at is not None:
        raise GuardrailViolationError(
            code="CONFIRMATION_USED",
            message="This confirmation_id has already been used. Call preview_order for a new confirmation.",
            status_code=400,
        )

    if confirmation.expires_at <= utc_now():
        raise GuardrailViolationError(
            code="CONFIRMATION_EXPIRED",
            message="This confirmation_id has expired. Call preview_order again.",
            status_code=400,
        )

    current_cart = view_cart_service(db, user)
    if not current_cart["items"]:
        raise GuardrailViolationError(
            code="EMPTY_CART",
            message="Your cart is empty. Add items and call preview_order again.",
            status_code=400,
        )

    if _cart_snapshot_signature(current_cart["items"]) != _cart_snapshot_signature(confirmation.items_snapshot):
        raise GuardrailViolationError(
            code="CART_MODIFIED",
            message="Cart changed after preview_order. Please call preview_order again for a fresh confirmation_id.",
            status_code=409,
        )

    restaurant = db.query(Restaurant).filter(Restaurant.id == confirmation.restaurant_id).first()
    if not restaurant:
        raise GuardrailViolationError(
            code="RESTAURANT_NOT_FOUND",
            message="Restaurant no longer exists.",
            status_code=404,
        )
    enforce_restaurant_open(restaurant.name, restaurant.is_open)

    # Re-validate every dish on the server at order placement time
    for item in current_cart["items"]:
        dish = db.query(Dish).filter(Dish.id == item["dish_id"]).first()
        if not dish:
            raise GuardrailViolationError(
                code="DISH_NOT_FOUND",
                message=f"Dish '{item['dish_name']}' no longer exists.",
                status_code=404,
            )
        enforce_dish_available(dish.name, dish.is_available)
        enforce_dish_safety(
            user_diet=user.diet,
            user_allergens=user.allergens or [],
            dish_name=dish.name,
            dish_veg_type=dish.veg_type,
            dish_jain_friendly=dish.jain_friendly,
            dish_allergens=dish.allergens or [],
        )

    # Recompute authoritative total check
    high_value = confirmation.requires_high_value_reconfirm or requires_high_value_reconfirmation(
        confirmation.total, settings.high_value_threshold
    )
    if high_value and not confirm_high_value:
        raise GuardrailViolationError(
            code="HIGH_VALUE_RECONFIRM_REQUIRED",
            message=(
                f"Order total ₹{confirmation.total} exceeds ₹{settings.high_value_threshold}. "
                "Explicit user reconfirmation is required (confirm_high_value=true)."
            ),
            status_code=400,
        )

    # Atomically mark confirmation used and create the order
    now = utc_now()
    updated = (
        db.query(OrderConfirmation)
        .filter(OrderConfirmation.id == cid, OrderConfirmation.used_at.is_(None))
        .update({"used_at": now})
    )
    if updated != 1:
        db.rollback()
        raise GuardrailViolationError(
            code="CONFIRMATION_USED",
            message="This confirmation_id has already been used.",
            status_code=409,
        )

    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        delivery_address_text=confirmation.delivery_address_text,
        status="PLACED",
        subtotal=confirmation.subtotal,
        delivery_fee=confirmation.delivery_fee,
        taxes=confirmation.taxes,
        total=confirmation.total,
        eta_minutes=confirmation.eta_minutes,
        confirmation_id=confirmation.id,
        created_at=now,
        updated_at=now,
    )
    db.add(order)
    db.flush()

    for item in current_cart["items"]:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                unit_price=item["unit_price"],
                quantity=item["quantity"],
                line_total=item["line_total"],
            )
        )

    # Clear user's cart
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    db.commit()
    db.refresh(order)
    return (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order.id)
        .first()
    )


def list_orders_service(db: Session, user: User) -> list[Order]:
    return (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .all()
    )


def get_order_service(db: Session, user: User, order_id: str) -> Order:
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id.strip(), Order.user_id == user.id)
        .first()
    )
    if not order:
        raise GuardrailViolationError(
            code="ORDER_NOT_FOUND",
            message=f"Order '{order_id}' not found for this user.",
            status_code=404,
        )
    return order


def cancel_order_service(db: Session, user: User, order_id: str) -> Order:
    order = get_order_service(db, user, order_id)
    if order.status == "CANCELLED":
        return order
    if order.status not in CANCELLABLE_STATUSES:
        raise GuardrailViolationError(
            code="CANNOT_CANCEL_ORDER",
            message=f"Order '{order.id}' is already '{order.status}' and cannot be cancelled.",
            status_code=400,
        )
    order.status = "CANCELLED"
    order.updated_at = utc_now()
    db.commit()
    db.refresh(order)
    return order


def advance_order_status_service(db: Session, user: User, order_id: str) -> Order:
    """Advance an order one step through the lifecycle simulator."""
    order = get_order_service(db, user, order_id)
    if order.status == "CANCELLED":
        raise GuardrailViolationError(
            code="ORDER_CANCELLED",
            message="Cannot advance a cancelled order.",
            status_code=400,
        )
    idx = ORDER_LIFECYCLE.index(order.status) if order.status in ORDER_LIFECYCLE else -1
    if idx == -1 or idx >= len(ORDER_LIFECYCLE) - 1:
        return order
    order.status = ORDER_LIFECYCLE[idx + 1]
    order.updated_at = utc_now()
    db.commit()
    db.refresh(order)
    return order


def serialize_order(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": order.restaurant_name,
        "delivery_address_text": order.delivery_address_text,
        "status": order.status,
        "subtotal": order.subtotal,
        "delivery_fee": order.delivery_fee,
        "taxes": order.taxes,
        "total": order.total,
        "eta_minutes": order.eta_minutes,
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "items": [
            {
                "dish_id": i.dish_id,
                "dish_name": i.dish_name,
                "unit_price": i.unit_price,
                "quantity": i.quantity,
                "line_total": i.line_total,
            }
            for i in order.items
        ],
    }

