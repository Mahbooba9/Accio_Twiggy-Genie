"""Order placement, tracking, cancellation, simulator advance, and live SSE status stream."""

import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.guardrails import GuardrailViolationError
from app.models import Order, User
from app.routers.auth import get_current_user
from app.schemas import OrderOut, PlaceOrderRequest
from app.services.commerce import (
    advance_order_status_service,
    cancel_order_service,
    get_order_service,
    list_orders_service,
    place_order_service,
    serialize_order,
)


router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.get("", response_model=list[OrderOut])
def list_orders(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    orders = list_orders_service(db, current_user)
    return [OrderOut.model_validate(o) for o in orders]


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def place_order(
    body: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        order = place_order_service(
            db=db,
            user=current_user,
            confirmation_id=body.confirmation_id,
            confirm_high_value=body.confirm_high_value,
        )
        return OrderOut.model_validate(order)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        order = get_order_service(db, current_user, order_id)
        return OrderOut.model_validate(order)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.post("/{order_id}/cancel", response_model=OrderOut)
def cancel_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        order = cancel_order_service(db, current_user, order_id)
        return OrderOut.model_validate(order)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.post("/{order_id}/advance", response_model=OrderOut)
def advance_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Advance an order one lifecycle stage (for demos/testing)."""
    try:
        order = advance_order_status_service(db, current_user, order_id)
        return OrderOut.model_validate(order)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.get("/{order_id}/events")
async def stream_order_events(
    order_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Server-Sent Events (SSE) stream pushing live order status changes."""
    try:
        get_order_service(db, current_user, order_id)
    except GuardrailViolationError as exc:
        raise HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})

    user_id = current_user.id

    async def event_generator():
        last_status = None
        for _ in range(120):
            if await request.is_disconnected():
                break
            with SessionLocal() as poll_db:
                order = (
                    poll_db.query(Order)
                    .filter(Order.id == order_id, Order.user_id == user_id)
                    .first()
                )
                if not order:
                    yield f"event: error\ndata: {json.dumps({'message': 'Order not found'})}\n\n"
                    break
                if order.status != last_status:
                    last_status = order.status
                    payload = serialize_order(order)
                    yield f"event: status\ndata: {json.dumps(payload)}\n\n"
                if order.status in ("DELIVERED", "CANCELLED"):
                    break
            await asyncio.sleep(2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

