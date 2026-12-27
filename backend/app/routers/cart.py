"""Cart management endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.guardrails import GuardrailViolationError
from app.models import User
from app.routers.auth import get_current_user
from app.schemas import CartAddRequest, CartOut, CartUpdateRequest, OrderPreviewOut, OrderPreviewRequest
from app.services.commerce import (
    add_to_cart_service,
    clear_cart_service,
    preview_order_service,
    update_cart_item_service,
    view_cart_service,
)


router = APIRouter(prefix="/api/cart", tags=["Cart"])


@router.get("", response_model=CartOut)
def view_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CartOut(**view_cart_service(db, current_user))


@router.post("/items", response_model=CartOut)
def add_item(
    body: CartAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = add_to_cart_service(
            db=db,
            user=current_user,
            dish_id=body.dish_id,
            quantity=body.quantity,
            replace_cart=body.replace_cart,
        )
        return CartOut(**data)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.put("/items/{dish_id}", response_model=CartOut)
def update_item(
    dish_id: str,
    body: CartUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = update_cart_item_service(db, current_user, dish_id, body.quantity)
        return CartOut(**data)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.delete("/items/{dish_id}", response_model=CartOut)
def remove_item(
    dish_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        data = update_cart_item_service(db, current_user, dish_id, 0)
        return CartOut(**data)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.delete("", response_model=CartOut)
def clear_cart(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CartOut(**clear_cart_service(db, current_user))


@router.post("/preview", response_model=OrderPreviewOut)
def preview_order(
    body: OrderPreviewRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        addr_id = body.address_id if body else None
        return OrderPreviewOut(**preview_order_service(db, current_user, address_id=addr_id))
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})

