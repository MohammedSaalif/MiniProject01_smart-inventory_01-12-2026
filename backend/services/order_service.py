"""Business logic for orders, pricing/discounts, returns, invoices, and purchase orders."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import dao
from config import AppError, TAX_RATE
from services import inventory_service as inv_svc


def _q(val: Decimal) -> Decimal:
    """Quantize a Decimal to 2 decimal places."""
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_order_totals(items_req: list[dict], products_map: dict[int, dict], active_discounts: list[dict]) -> dict:
    """Pure pricing calculation: line totals, highest active offer per product, flat tax."""
    if not items_req:
        raise AppError("VALIDATION_ERROR", "'items' must be a non-empty list.", 400)

    best_pct: dict[int, Decimal] = {}
    for d in active_discounts:
        pid = int(d["prod_id"])
        pct = Decimal(str(d["discount_percent"]))
        if pct > best_pct.get(pid, Decimal("0")):
            best_pct[pid] = pct

    subtotal = Decimal("0.00")
    discount_total = Decimal("0.00")
    resolved_items = []

    for row in items_req:
        try:
            pid = int(row["prod_id"])
            qty = int(row["quantity"])
        except (KeyError, TypeError, ValueError):
            raise AppError("VALIDATION_ERROR", "Each item needs integer 'prod_id' and 'quantity'.", 400)
        if qty <= 0:
            raise AppError("VALIDATION_ERROR", f"Quantity for product {pid} must be > 0.", 400)
        prod = products_map.get(pid)
        if not prod:
            raise AppError("NOT_FOUND", f"Product {pid} not found.", 404)

        price = _q(Decimal(str(prod["price"])))
        unit_cost = _q(Decimal(str(prod.get("cost_price", 0))))
        pct = best_pct.get(pid, Decimal("0.00"))
        line_sub = _q(price * qty)
        line_disc = _q(line_sub * pct / Decimal("100"))
        subtotal += line_sub
        discount_total += line_disc

        resolved_items.append({
            "prod_id": pid,
            "name": prod["name"],
            "sku": prod["sku"],
            "quantity": qty,
            "price": str(price),
            "unit_cost": str(unit_cost),
            "discount_percent": str(_q(pct)),
            "line_discount": str(line_disc),
            "line_total": str(_q(line_sub - line_disc)),
        })

    taxable = subtotal - discount_total
    tax_total = _q(taxable * TAX_RATE)
    total = _q(taxable + tax_total)
    return {
        "items": resolved_items,
        "subtotal": str(_q(subtotal)),
        "discount_total": str(_q(discount_total)),
        "tax_total": str(tax_total),
        "total_amount": str(total),
    }


def preview_order(data: dict) -> dict:
    """Calculate order totals from DB prices and active offers."""
    items_req = data.get("items") or []
    if not isinstance(items_req, list) or not items_req:
        raise AppError("VALIDATION_ERROR", "'items' must be a non-empty list.", 400)
    prod_ids = []
    for item in items_req:
        try:
            prod_ids.append(int(item["prod_id"]))
        except (KeyError, TypeError, ValueError):
            raise AppError("VALIDATION_ERROR", "Each item must include integer 'prod_id'.", 400)
    products = dao.get_products_by_ids(list(set(prod_ids)))
    products_map = {int(p["prod_id"]): p for p in products}
    discounts = dao.list_active_discounts(list(set(prod_ids)), date.today().isoformat())
    return compute_order_totals(items_req, products_map, discounts)


def place_order(data: dict) -> dict:
    """Validate customer/branch, compute totals, and atomically place order via RPC."""
    try:
        cust_id = int(data["cust_id"])
        branch_id = int(data["branch_id"])
    except (KeyError, TypeError, ValueError):
        raise AppError("VALIDATION_ERROR", "'cust_id' and 'branch_id' are required integers.", 400)
    inv_svc.get_customer(cust_id)
    totals = preview_order(data)
    rpc_items = [
        {"prod_id": i["prod_id"], "quantity": i["quantity"], "price": i["price"], "unit_cost": i["unit_cost"]}
        for i in totals["items"]
    ]
    try:
        order_id = dao.place_order_rpc(
            cust_id, branch_id, rpc_items,
            totals["subtotal"], totals["discount_total"], totals["tax_total"], totals["total_amount"],
        )
    except Exception as e:
        msg = str(e)
        if "INSUFFICIENT_STOCK" in msg:
            raise AppError("INSUFFICIENT_STOCK", f"Insufficient stock in branch {branch_id}.", 409)
        raise
    return dao.get_order_full(order_id)


def list_orders(status: str | None = None, payment_status: str | None = None, branch_id: int | None = None) -> list[dict]:
    """List orders with optional filters."""
    return dao.list_orders(status=status, payment_status=payment_status, branch_id=branch_id)


def get_order(order_id: int) -> dict:
    """Get full order details or raise 404."""
    order = dao.get_order_full(order_id)
    if not order:
        raise AppError("NOT_FOUND", f"Order {order_id} not found.", 404)
    return order


def cancel_order(order_id: int) -> dict:
    """Cancel order atomically (restocks items and refunds if paid)."""
    try:
        dao.cancel_order_rpc(order_id)
    except Exception as e:
        msg = str(e)
        if "ORDER_NOT_FOUND" in msg:
            raise AppError("NOT_FOUND", f"Order {order_id} not found.", 404)
        if "ORDER_ALREADY_CANCELLED" in msg:
            raise AppError("CONFLICT", f"Order {order_id} is already cancelled.", 409)
        raise
    return dao.get_order_full(order_id)


def get_invoice(order_id: int) -> dict:
    """Return structured invoice JSON for an order."""
    order = get_order(order_id)
    return {
        "invoice_number": f"INV-{order['order_id']:06d}",
        "order_id": order["order_id"],
        "order_date": order["order_date"],
        "status": order["status"],
        "payment_status": order["payment_status"],
        "customer": order.get("customers"),
        "branch": order.get("branches"),
        "items": order.get("order_items", []),
        "subtotal": order["subtotal"],
        "discount_total": order["discount_total"],
        "tax_total": order["tax_total"],
        "total_amount": order["total_amount"],
        "payment": order.get("payments"),
    }


def process_return(data: dict) -> dict:
    """Process a CUSTOMER or SUPPLIER return atomically via RPC."""
    kind = str(data.get("kind", "")).strip().upper()
    if kind not in ("CUSTOMER", "SUPPLIER"):
        raise AppError("VALIDATION_ERROR", "'kind' must be CUSTOMER or SUPPLIER.", 400)
    try:
        ref_id = int(data["ref_id"])
        branch_id = int(data["branch_id"])
    except (KeyError, TypeError, ValueError):
        raise AppError("VALIDATION_ERROR", "'ref_id' and 'branch_id' are required integers.", 400)
    items_req = data.get("items") or []
    if not isinstance(items_req, list) or not items_req:
        raise AppError("VALIDATION_ERROR", "'items' must be a non-empty list.", 400)

    prod_ids = [int(i["prod_id"]) for i in items_req]
    products_map = {int(p["prod_id"]): p for p in dao.get_products_by_ids(list(set(prod_ids)))}

    # Resolve unit_amount from DB (order_items price for CUSTOMER, cost_price for SUPPLIER)
    ref_prices: dict[int, str] = {}
    if kind == "CUSTOMER":
        order = get_order(ref_id)
        for oi in order.get("order_items", []):
            ref_prices[int(oi["prod_id"])] = str(oi["price"])
    else:
        po = dao.get_purchase_order(ref_id)
        if not po:
            raise AppError("NOT_FOUND", f"Purchase order {ref_id} not found.", 404)
        for pi in po.get("purchase_order_items", []):
            ref_prices[int(pi["prod_id"])] = str(pi["unit_cost"])

    rpc_items = []
    for row in items_req:
        pid = int(row["prod_id"])
        qty = int(row["quantity"])
        if qty <= 0:
            raise AppError("VALIDATION_ERROR", f"Quantity for product {pid} must be > 0.", 400)
        prod = products_map.get(pid)
        if not prod:
            raise AppError("NOT_FOUND", f"Product {pid} not found.", 404)
        fallback = prod["price"] if kind == "CUSTOMER" else prod["cost_price"]
        unit_amount = ref_prices.get(pid, str(fallback))
        rpc_items.append({"prod_id": pid, "quantity": qty, "unit_amount": unit_amount})

    reason = str(data.get("reason", "")).strip()
    try:
        return_id = dao.process_return_rpc(kind, ref_id, branch_id, rpc_items, reason)
    except Exception as e:
        if "INSUFFICIENT_STOCK" in str(e):
            raise AppError("INSUFFICIENT_STOCK", "Insufficient stock for supplier return.", 409)
        raise
    return {"return_id": return_id, "kind": kind, "ref_id": ref_id, "branch_id": branch_id}


# --- Purchase Orders ---
def list_purchase_orders(status: str | None = None, branch_id: int | None = None) -> list[dict]:
    """List purchase orders."""
    return dao.list_purchase_orders(status=status, branch_id=branch_id)


def create_purchase_order(data: dict) -> dict:
    """Create a DRAFT purchase order with items and computed total_cost."""
    try:
        supplier_id = int(data["supplier_id"])
        branch_id = int(data["branch_id"])
    except (KeyError, TypeError, ValueError):
        raise AppError("VALIDATION_ERROR", "'supplier_id' and 'branch_id' are required integers.", 400)
    items_req = data.get("items") or []
    if not isinstance(items_req, list) or not items_req:
        raise AppError("VALIDATION_ERROR", "'items' must be a non-empty list.", 400)

    sup_prods = {int(sp["prod_id"]): sp for sp in dao.list_supplier_products(supplier_id)}
    prod_ids = [int(i["prod_id"]) for i in items_req]
    products_map = {int(p["prod_id"]): p for p in dao.get_products_by_ids(list(set(prod_ids)))}

    total_cost = Decimal("0.00")
    po_items = []
    for row in items_req:
        pid = int(row["prod_id"])
        qty = int(row["quantity"])
        if qty <= 0:
            raise AppError("VALIDATION_ERROR", f"Quantity for product {pid} must be > 0.", 400)
        prod = products_map.get(pid)
        if not prod:
            raise AppError("NOT_FOUND", f"Product {pid} not found.", 404)
        raw_cost = row.get("unit_cost") or (sup_prods.get(pid, {}).get("unit_cost")) or prod["cost_price"]
        unit_cost = _q(Decimal(str(raw_cost)))
        total_cost += _q(unit_cost * qty)
        po_items.append({"prod_id": pid, "quantity": qty, "unit_cost": str(unit_cost)})

    po_data = {
        "supplier_id": supplier_id,
        "branch_id": branch_id,
        "status": "DRAFT",
        "total_cost": str(_q(total_cost)),
    }
    return dao.create_purchase_order(po_data, po_items)


def receive_purchase_order(po_id: int) -> dict:
    """Receive a purchase order atomically via RPC."""
    try:
        dao.receive_purchase_order_rpc(po_id)
    except Exception as e:
        msg = str(e)
        if "PO_NOT_FOUND" in msg:
            raise AppError("NOT_FOUND", f"Purchase order {po_id} not found.", 404)
        if "PO_INVALID_STATUS" in msg:
            raise AppError("CONFLICT", f"Purchase order {po_id} cannot be received in its current status.", 409)
        raise
    return dao.get_purchase_order(po_id)


def cancel_purchase_order(po_id: int) -> dict:
    """Cancel a DRAFT or ORDERED purchase order."""
    po = dao.get_purchase_order(po_id)
    if not po:
        raise AppError("NOT_FOUND", f"Purchase order {po_id} not found.", 404)
    if po["status"] in ("RECEIVED", "CANCELLED"):
        raise AppError("CONFLICT", f"Purchase order {po_id} is already {po['status']}.", 409)
    dao.update_purchase_order_status(po_id, "CANCELLED")
    return dao.get_purchase_order(po_id)


def auto_draft_purchase_orders(branch_id: int) -> list[dict]:
    """Create DRAFT POs for low-stock items in a branch, grouped by preferred supplier."""
    low_items = inv_svc.get_low_stock(branch_id)
    if not low_items:
        return []
    all_sp = dao.list_all_supplier_products()
    # Pick lowest unit_cost supplier per prod_id
    preferred: dict[int, dict] = {}
    for sp in all_sp:
        pid = int(sp["prod_id"])
        if pid not in preferred or Decimal(str(sp["unit_cost"])) < Decimal(str(preferred[pid]["unit_cost"])):
            preferred[pid] = sp

    grouped: dict[int, list[dict]] = {}
    for row in low_items:
        pid = int(row["prod_id"])
        sp = preferred.get(pid)
        if not sp:
            continue
        reorder = int((row.get("products") or {}).get("reorder_level", 10))
        qty = max(reorder * 2 - int(row["quantity"]), 1)
        grouped.setdefault(int(sp["supplier_id"]), []).append({
            "prod_id": pid,
            "quantity": qty,
            "unit_cost": sp["unit_cost"],
        })

    created = []
    for sup_id, items in grouped.items():
        created.append(create_purchase_order({"supplier_id": sup_id, "branch_id": branch_id, "items": items}))
    return created
