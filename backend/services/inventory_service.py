"""Business logic for products, branches, stock, customers, suppliers, and offers."""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import dao
from config import AppError


def _require_str(data: dict, field: str) -> str:
    """Return stripped non-empty string or raise 400."""
    val = str(data.get(field, "")).strip()
    if not val:
        raise AppError("VALIDATION_ERROR", f"'{field}' is required.", 400)
    return val


def _to_money(val, field: str) -> str:
    """Validate non-negative money value and return 2-decimal string."""
    try:
        d = Decimal(str(val)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError):
        raise AppError("VALIDATION_ERROR", f"'{field}' must be a valid number.", 400)
    if d < 0:
        raise AppError("VALIDATION_ERROR", f"'{field}' cannot be negative.", 400)
    return str(d)


def _to_int(val, field: str, minimum: int = 0) -> int:
    """Validate integer >= minimum."""
    try:
        n = int(val)
    except (TypeError, ValueError):
        raise AppError("VALIDATION_ERROR", f"'{field}' must be an integer.", 400)
    if n < minimum:
        raise AppError("VALIDATION_ERROR", f"'{field}' must be >= {minimum}.", 400)
    return n


# --- Branches & Stock ---
def list_branches() -> list[dict]:
    """List all branches."""
    return dao.list_branches()


def create_branch(data: dict) -> dict:
    """Validate and create a branch."""
    return dao.create_branch({
        "name": _require_str(data, "name"),
        "city": _require_str(data, "city"),
    })


def get_stock(branch_id: int | None = None) -> list[dict]:
    """List branch stock."""
    return dao.list_branch_stock(branch_id)


def get_low_stock(branch_id: int | None = None) -> list[dict]:
    """Return branch stock items where quantity <= product reorder_level."""
    rows = dao.list_branch_stock(branch_id)
    alerts = []
    for row in rows:
        prod = row.get("products") or {}
        reorder = prod.get("reorder_level", 0)
        if row["quantity"] <= reorder:
            alerts.append(row)
    return alerts


def adjust_stock(prod_id: int, data: dict) -> dict:
    """Adjust stock atomically for a product in a branch."""
    if not dao.get_product(prod_id):
        raise AppError("NOT_FOUND", f"Product {prod_id} not found.", 404)
    branch_id = _to_int(data.get("branch_id"), "branch_id", 1)
    change = _to_int(data.get("change"), "change", -1000000)
    if change == 0:
        raise AppError("VALIDATION_ERROR", "'change' cannot be 0.", 400)
    note = str(data.get("note", "")).strip()
    try:
        new_qty = dao.adjust_stock_rpc(prod_id, branch_id, change, note)
    except Exception as e:
        if "INSUFFICIENT_STOCK" in str(e):
            raise AppError("INSUFFICIENT_STOCK", f"Insufficient stock for product {prod_id} in branch {branch_id}.", 409)
        raise
    return {"prod_id": prod_id, "branch_id": branch_id, "quantity": new_qty}


# --- Products ---
def list_products(search: str | None = None, category: str | None = None) -> list[dict]:
    """List products."""
    return dao.list_products(search=search, category=category)


def get_product(prod_id: int) -> dict:
    """Get a single product or raise 404."""
    prod = dao.get_product(prod_id)
    if not prod:
        raise AppError("NOT_FOUND", f"Product {prod_id} not found.", 404)
    return prod


def create_product(data: dict) -> dict:
    """Validate and create a product."""
    payload = {
        "name": _require_str(data, "name"),
        "sku": _require_str(data, "sku"),
        "price": _to_money(data.get("price"), "price"),
        "cost_price": _to_money(data.get("cost_price", 0), "cost_price"),
        "stock_quantity": _to_int(data.get("stock_quantity", 0), "stock_quantity", 0),
        "category": _require_str(data, "category"),
        "reorder_level": _to_int(data.get("reorder_level", 10), "reorder_level", 0),
    }
    return dao.create_product(payload)


def update_product(prod_id: int, data: dict) -> dict:
    """Validate and update product fields."""
    get_product(prod_id)
    updates = {"updated_at": datetime.now(timezone.utc).isoformat()}
    for key in ("name", "sku", "category"):
        if key in data:
            updates[key] = _require_str(data, key)
    if "price" in data:
        updates["price"] = _to_money(data["price"], "price")
    if "cost_price" in data:
        updates["cost_price"] = _to_money(data["cost_price"], "cost_price")
    if "reorder_level" in data:
        updates["reorder_level"] = _to_int(data["reorder_level"], "reorder_level", 0)
    return dao.update_product(prod_id, updates)


def delete_product(prod_id: int) -> None:
    """Delete product or raise 404."""
    if not dao.delete_product(prod_id):
        raise AppError("NOT_FOUND", f"Product {prod_id} not found.", 404)


# --- Customers ---
def list_customers(query: str | None = None) -> list[dict]:
    """List or search customers."""
    return dao.list_customers(query)


def get_customer(cust_id: int) -> dict:
    """Get customer or raise 404."""
    cust = dao.get_customer(cust_id)
    if not cust:
        raise AppError("NOT_FOUND", f"Customer {cust_id} not found.", 404)
    return cust


def create_customer(data: dict) -> dict:
    """Validate and create a customer."""
    payload = {
        "name": _require_str(data, "name"),
        "email": str(data.get("email", "")).strip() or None,
        "phone": str(data.get("phone", "")).strip() or None,
        "city": str(data.get("city", "")).strip() or None,
    }
    return dao.create_customer(payload)


def update_customer(cust_id: int, data: dict) -> dict:
    """Validate and update customer."""
    get_customer(cust_id)
    updates = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if "name" in data:
        updates["name"] = _require_str(data, "name")
    for key in ("email", "phone", "city"):
        if key in data:
            updates[key] = str(data[key]).strip() or None
    return dao.update_customer(cust_id, updates)


def delete_customer(cust_id: int) -> None:
    """Delete customer or raise 404."""
    if not dao.delete_customer(cust_id):
        raise AppError("NOT_FOUND", f"Customer {cust_id} not found.", 404)


def list_customer_orders(cust_id: int) -> list[dict]:
    """Return customer's order history."""
    get_customer(cust_id)
    return dao.list_customer_orders(cust_id)


# --- Suppliers ---
def list_suppliers() -> list[dict]:
    """List all suppliers."""
    return dao.list_suppliers()


def create_supplier(data: dict) -> dict:
    """Validate and create a supplier."""
    return dao.create_supplier({
        "name": _require_str(data, "name"),
        "phone": str(data.get("phone", "")).strip() or None,
        "email": str(data.get("email", "")).strip() or None,
        "city": str(data.get("city", "")).strip() or None,
    })


def update_supplier(supplier_id: int, data: dict) -> dict:
    """Update supplier fields."""
    updates = {}
    if "name" in data:
        updates["name"] = _require_str(data, "name")
    for key in ("phone", "email", "city"):
        if key in data:
            updates[key] = str(data[key]).strip() or None
    updated = dao.update_supplier(supplier_id, updates)
    if not updated:
        raise AppError("NOT_FOUND", f"Supplier {supplier_id} not found.", 404)
    return updated


def delete_supplier(supplier_id: int) -> None:
    """Delete supplier or raise 404."""
    if not dao.delete_supplier(supplier_id):
        raise AppError("NOT_FOUND", f"Supplier {supplier_id} not found.", 404)


def list_supplier_products(supplier_id: int) -> list[dict]:
    """List products supplied by a supplier."""
    return dao.list_supplier_products(supplier_id)


def link_supplier_product(supplier_id: int, data: dict) -> dict:
    """Link a product to a supplier with unit_cost and lead_time_days."""
    return dao.upsert_supplier_product({
        "supplier_id": supplier_id,
        "prod_id": _to_int(data.get("prod_id"), "prod_id", 1),
        "unit_cost": _to_money(data.get("unit_cost"), "unit_cost"),
        "lead_time_days": _to_int(data.get("lead_time_days", 7), "lead_time_days", 0),
    })


# --- Offers ---
def list_offers() -> list[dict]:
    """List all offers."""
    return dao.list_offers()


def create_offer(data: dict) -> dict:
    """Validate and create a discount offer."""
    prod_id = _to_int(data.get("prod_id"), "prod_id", 1)
    if not dao.get_product(prod_id):
        raise AppError("NOT_FOUND", f"Product {prod_id} not found.", 404)
    try:
        pct = Decimal(str(data.get("discount_percent", -1)))
    except (InvalidOperation, TypeError):
        raise AppError("VALIDATION_ERROR", "'discount_percent' must be a number.", 400)
    if pct < 0 or pct > 100:
        raise AppError("VALIDATION_ERROR", "'discount_percent' must be between 0 and 100.", 400)
    start_str = _require_str(data, "start_date")
    end_str = _require_str(data, "end_date")
    try:
        start_d = date.fromisoformat(start_str)
        end_d = date.fromisoformat(end_str)
    except ValueError:
        raise AppError("VALIDATION_ERROR", "'start_date' and 'end_date' must be YYYY-MM-DD.", 400)
    if end_d < start_d:
        raise AppError("VALIDATION_ERROR", "'end_date' must be >= 'start_date'.", 400)
    return dao.create_offer({
        "prod_id": prod_id,
        "discount_percent": str(pct.quantize(Decimal("0.01"))),
        "start_date": start_str,
        "end_date": end_str,
    })


def delete_offer(offer_id: int) -> None:
    """Delete offer or raise 404."""
    if not dao.delete_offer(offer_id):
        raise AppError("NOT_FOUND", f"Offer {offer_id} not found.", 404)
