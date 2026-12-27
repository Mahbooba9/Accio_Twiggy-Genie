"""Background order lifecycle simulator: PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED."""

import asyncio
import logging

from app.config import get_settings
from app.database import SessionLocal
from app.models import Order, utc_now
from app.services.commerce import ORDER_LIFECYCLE

logger = logging.getLogger("twiggy.simulator")


def tick_orders_once(min_age_seconds: int = 20) -> int:
    """Advance eligible active orders by one step. Returns number of updated orders."""
    now = utc_now()
    updated = 0
    with SessionLocal() as db:
        active = (
            db.query(Order)
            .filter(Order.status.in_(ORDER_LIFECYCLE[:-1]))
            .all()
        )
        for order in active:
            age = (now - order.updated_at).total_seconds()
            if age >= min_age_seconds:
                idx = ORDER_LIFECYCLE.index(order.status)
                order.status = ORDER_LIFECYCLE[idx + 1]
                order.updated_at = now
                updated += 1
        if updated:
            db.commit()
    return updated


async def run_order_simulator_loop(stop_event: asyncio.Event) -> None:
    """Periodic asyncio loop advancing order statuses during app runtime."""
    settings = get_settings()
    interval = max(5, settings.order_simulator_interval_seconds)
    while not stop_event.is_set():
        try:
            count = tick_orders_once(min_age_seconds=interval)
            if count:
                logger.info("Order simulator advanced %d order(s).", count)
        except Exception as exc:
            logger.exception("Order simulator error: %s", exc)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue

