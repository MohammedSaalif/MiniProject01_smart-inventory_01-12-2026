"""Business logic for payments and pending dues."""

import dao
from config import AppError


def pay_order(order_id: int, data: dict) -> dict:
    """Pay an order atomically via RPC."""
    method = str(data.get("method", "")).strip().upper()
    if method not in ("CASH", "CARD", "UPI"):
        raise AppError("VALIDATION_ERROR", "'method' must be CASH, CARD, or UPI.", 400)
    try:
        dao.pay_order_rpc(order_id, method)
    except Exception as e:
        msg = str(e)
        if "ORDER_NOT_FOUND" in msg:
            raise AppError("NOT_FOUND", f"Order {order_id} not found.", 404)
        if "ORDER_CANCELLED" in msg:
            raise AppError("CONFLICT", f"Order {order_id} is cancelled.", 409)
        if "ORDER_ALREADY_PAID" in msg:
            raise AppError("CONFLICT", f"Order {order_id} is already paid.", 409)
        raise
    return dao.get_order_full(order_id)


def list_dues(branch_id: int | None = None) -> list[dict]:
    """Return orders with payment_status PENDING and status PLACED."""
    return dao.list_pending_dues(branch_id)
