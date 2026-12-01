"""Orders, payments, dues, returns, and purchase orders API routes."""

from flask import Blueprint, jsonify, request
from config import AppError
from services import order_service as ord_svc
from services import payment_service as pay_svc

sales_bp = Blueprint("sales", __name__, url_prefix="/api")


def _body() -> dict:
    """Return parsed JSON dict or empty dict."""
    return request.get_json(silent=True) or {}


# --- Orders & Payments ---
@sales_bp.post("/orders/preview")
def preview_order():
    """Calculate order subtotal, discount, tax, and total without saving."""
    return jsonify(ord_svc.preview_order(_body()))


@sales_bp.post("/orders")
def place_order():
    """Place a new order atomically."""
    return jsonify(ord_svc.place_order(_body())), 201


@sales_bp.get("/orders")
def list_orders():
    """List orders with optional status, payment_status, and branch_id filters."""
    return jsonify(ord_svc.list_orders(
        status=request.args.get("status"),
        payment_status=request.args.get("payment_status"),
        branch_id=request.args.get("branch_id", type=int),
    ))


@sales_bp.get("/orders/<int:order_id>")
def get_order(order_id: int):
    """Get a single order with items and payment."""
    return jsonify(ord_svc.get_order(order_id))


@sales_bp.post("/orders/<int:order_id>/cancel")
def cancel_order(order_id: int):
    """Cancel an order and restock (plus refund if paid)."""
    return jsonify(ord_svc.cancel_order(order_id))


@sales_bp.post("/orders/<int:order_id>/pay")
def pay_order(order_id: int):
    """Record payment for an order."""
    return jsonify(pay_svc.pay_order(order_id, _body()))


@sales_bp.get("/orders/<int:order_id>/invoice")
def get_invoice(order_id: int):
    """Return invoice JSON for an order."""
    return jsonify(ord_svc.get_invoice(order_id))


@sales_bp.get("/dues")
def list_dues():
    """List pending dues (PLACED orders with PENDING payment)."""
    return jsonify(pay_svc.list_dues(request.args.get("branch_id", type=int)))


# --- Returns ---
@sales_bp.post("/returns")
def process_return():
    """Process a customer or supplier return."""
    return jsonify(ord_svc.process_return(_body())), 201


# --- Purchase Orders ---
@sales_bp.get("/purchase-orders")
def list_purchase_orders():
    """List purchase orders."""
    return jsonify(ord_svc.list_purchase_orders(
        status=request.args.get("status"),
        branch_id=request.args.get("branch_id", type=int),
    ))


@sales_bp.post("/purchase-orders")
def create_purchase_order():
    """Create a DRAFT purchase order."""
    return jsonify(ord_svc.create_purchase_order(_body())), 201


@sales_bp.post("/purchase-orders/<int:po_id>/receive")
def receive_purchase_order(po_id: int):
    """Receive a purchase order and restock."""
    return jsonify(ord_svc.receive_purchase_order(po_id))


@sales_bp.post("/purchase-orders/<int:po_id>/cancel")
def cancel_purchase_order(po_id: int):
    """Cancel a DRAFT or ORDERED purchase order."""
    return jsonify(ord_svc.cancel_purchase_order(po_id))


@sales_bp.post("/purchase-orders/auto-draft")
def auto_draft_purchase_orders():
    """Create DRAFT purchase orders from low-stock items for a branch."""
    branch_id = _body().get("branch_id")
    if not branch_id:
        raise AppError("VALIDATION_ERROR", "'branch_id' is required.", 400)
    return jsonify(ord_svc.auto_draft_purchase_orders(int(branch_id))), 201
