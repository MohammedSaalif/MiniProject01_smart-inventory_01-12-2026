"""Data Access Object (DAO) — the only module that talks to Supabase."""

import time
from typing import Any
from config import AppError, get_auth_client, get_supabase_client

_AUTH_CACHE: dict[str, tuple[dict[str, Any], float]] = {}


def _db():
    """Return configured Supabase client or raise 500."""
    sb = get_supabase_client()
    if sb is None:
        raise AppError("DB_NOT_CONFIGURED", "Supabase credentials are not configured.", 500)
    return sb


def _auth():
    """Return a fresh Supabase client for auth calls."""
    sb = get_auth_client()
    if sb is None:
        raise AppError("DB_NOT_CONFIGURED", "Supabase credentials are not configured.", 500)
    return sb


# --- Auth ---
def auth_sign_in(email: str, password: str) -> dict[str, Any]:
    """Authenticate user with Supabase Auth email+password."""
    res = _auth().auth.sign_in_with_password({"email": email, "password": password})
    if not res.session or not res.user:
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", 401)
    return {
        "access_token": res.session.access_token,
        "user": {"id": res.user.id, "email": res.user.email},
    }


def auth_get_user(token: str) -> dict[str, Any]:
    """Verify a Supabase JWT (with 60s in-memory cache) and return user info."""
    now = time.time()
    cached = _AUTH_CACHE.get(token)
    if cached and cached[1] > now:
        return cached[0]
    res = _auth().auth.get_user(token)
    if not res or not res.user:
        raise AppError("UNAUTHORIZED", "Invalid or expired token.", 401)
    user = {"id": res.user.id, "email": res.user.email}
    _AUTH_CACHE[token] = (user, now + 60.0)
    if len(_AUTH_CACHE) > 200:
        _AUTH_CACHE.clear()
    return user


# --- Branches & Stock ---
def list_branches() -> list[dict]:
    """Return all branches ordered by branch_id."""
    return _db().table("branches").select("*").order("branch_id").execute().data


def create_branch(data: dict) -> dict:
    """Insert a new branch."""
    return _db().table("branches").insert(data).execute().data[0]


def list_branch_stock(branch_id: int | None = None) -> list[dict]:
    """Return branch stock joined with product and branch details."""
    q = _db().table("branch_stock").select("branch_id, prod_id, quantity, products(name, sku, price, category, reorder_level), branches(name, city)")
    if branch_id is not None:
        q = q.eq("branch_id", branch_id)
    return q.order("prod_id").execute().data


def adjust_stock_rpc(prod_id: int, branch_id: int, change: int, note: str = "") -> int:
    """Call atomic adjust_stock RPC."""
    return _db().rpc("adjust_stock", {
        "p_prod_id": prod_id, "p_branch_id": branch_id, "p_change": change, "p_note": note,
    }).execute().data


# --- Products ---
def list_products(search: str | None = None, category: str | None = None) -> list[dict]:
    """Return products with optional name/sku search or category filter."""
    q = _db().table("products").select("*")
    if category:
        q = q.eq("category", category)
    if search:
        q = q.or_(f"name.ilike.%{search}%,sku.ilike.%{search}%")
    return q.order("prod_id").execute().data


def get_product(prod_id: int) -> dict | None:
    """Return a single product by ID or None."""
    rows = _db().table("products").select("*").eq("prod_id", prod_id).limit(1).execute().data
    return rows[0] if rows else None


def create_product(data: dict) -> dict:
    """Insert a new product."""
    return _db().table("products").insert(data).execute().data[0]


def update_product(prod_id: int, data: dict) -> dict | None:
    """Update product fields and return updated row."""
    rows = _db().table("products").update(data).eq("prod_id", prod_id).execute().data
    return rows[0] if rows else None


def delete_product(prod_id: int) -> bool:
    """Delete a product by ID."""
    rows = _db().table("products").delete().eq("prod_id", prod_id).execute().data
    return len(rows) > 0


# --- Customers ---
def list_customers(query: str | None = None) -> list[dict]:
    """Return customers, optionally filtered by name/email/phone."""
    q = _db().table("customers").select("*")
    if query:
        q = q.or_(f"name.ilike.%{query}%,email.ilike.%{query}%,phone.ilike.%{query}%")
    return q.order("cust_id").execute().data


def get_customer(cust_id: int) -> dict | None:
    """Return a single customer by ID or None."""
    rows = _db().table("customers").select("*").eq("cust_id", cust_id).limit(1).execute().data
    return rows[0] if rows else None


def create_customer(data: dict) -> dict:
    """Insert a new customer."""
    return _db().table("customers").insert(data).execute().data[0]


def update_customer(cust_id: int, data: dict) -> dict | None:
    """Update customer fields and return updated row."""
    rows = _db().table("customers").update(data).eq("cust_id", cust_id).execute().data
    return rows[0] if rows else None


def delete_customer(cust_id: int) -> bool:
    """Delete a customer by ID."""
    rows = _db().table("customers").delete().eq("cust_id", cust_id).execute().data
    return len(rows) > 0


def list_customer_orders(cust_id: int) -> list[dict]:
    """Return all orders for a given customer."""
    return _db().table("orders").select("*").eq("cust_id", cust_id).order("order_date", desc=True).execute().data


# --- Suppliers & Supplier Products ---
def list_suppliers() -> list[dict]:
    """Return all suppliers."""
    return _db().table("suppliers").select("*").order("supplier_id").execute().data


def create_supplier(data: dict) -> dict:
    """Insert a new supplier."""
    return _db().table("suppliers").insert(data).execute().data[0]


def update_supplier(supplier_id: int, data: dict) -> dict | None:
    """Update supplier fields."""
    rows = _db().table("suppliers").update(data).eq("supplier_id", supplier_id).execute().data
    return rows[0] if rows else None


def delete_supplier(supplier_id: int) -> bool:
    """Delete a supplier by ID."""
    rows = _db().table("suppliers").delete().eq("supplier_id", supplier_id).execute().data
    return len(rows) > 0


def list_supplier_products(supplier_id: int) -> list[dict]:
    """Return products linked to a supplier."""
    return (
        _db().table("supplier_products")
        .select("supplier_id, prod_id, unit_cost, lead_time_days, products(name, sku, category)")
        .eq("supplier_id", supplier_id)
        .execute()
        .data
    )


def upsert_supplier_product(data: dict) -> dict:
    """Link or update a product supplied by a supplier."""
    return _db().table("supplier_products").upsert(data, on_conflict="supplier_id,prod_id").execute().data[0]


# --- Offers (Discounts) ---
def list_offers() -> list[dict]:
    """Return all discount offers with product info."""
    return _db().table("discounts").select("*, products(name, sku, price)").order("offer_id", desc=True).execute().data


def create_offer(data: dict) -> dict:
    """Insert a new discount offer."""
    return _db().table("discounts").insert(data).execute().data[0]


def delete_offer(offer_id: int) -> bool:
    """Delete a discount offer by ID."""
    rows = _db().table("discounts").delete().eq("offer_id", offer_id).execute().data
    return len(rows) > 0


def list_active_discounts(prod_ids: list[int], today_iso: str) -> list[dict]:
    """Return active discount rows for given product IDs on today's date."""
    if not prod_ids:
        return []
    return (
        _db().table("discounts")
        .select("prod_id, discount_percent")
        .in_("prod_id", prod_ids)
        .lte("start_date", today_iso)
        .gte("end_date", today_iso)
        .execute()
        .data
    )


def get_products_by_ids(prod_ids: list[int]) -> list[dict]:
    """Fetch multiple products by ID list."""
    if not prod_ids:
        return []
    return _db().table("products").select("*").in_("prod_id", prod_ids).execute().data


# --- Orders & Payments ---
def place_order_rpc(
    cust_id: int, branch_id: int, items: list[dict],
    subtotal: str, discount_total: str, tax_total: str, total: str,
) -> int:
    """Call atomic place_order RPC and return new order_id."""
    return _db().rpc("place_order", {
        "p_cust_id": cust_id,
        "p_branch_id": branch_id,
        "p_items": items,
        "p_subtotal": subtotal,
        "p_discount_total": discount_total,
        "p_tax_total": tax_total,
        "p_total": total,
    }).execute().data


def pay_order_rpc(order_id: int, method: str) -> None:
    """Call atomic pay_order RPC."""
    _db().rpc("pay_order", {"p_order_id": order_id, "p_method": method}).execute()


def cancel_order_rpc(order_id: int) -> None:
    """Call atomic cancel_order RPC."""
    _db().rpc("cancel_order", {"p_order_id": order_id}).execute()


def list_orders(status: str | None = None, payment_status: str | None = None, branch_id: int | None = None) -> list[dict]:
    """Return orders with customer and branch summary."""
    q = _db().table("orders").select("*, customers(name, email, phone), branches(name)")
    if status:
        q = q.eq("status", status)
    if payment_status:
        q = q.eq("payment_status", payment_status)
    if branch_id is not None:
        q = q.eq("branch_id", branch_id)
    return q.order("order_date", desc=True).execute().data


def get_order_full(order_id: int) -> dict | None:
    """Return a single order with customer, branch, items, and payment."""
    rows = (
        _db().table("orders")
        .select("*, customers(*), branches(*), order_items(*, products(name, sku)), payments(*)")
        .eq("order_id", order_id)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def list_pending_dues(branch_id: int | None = None) -> list[dict]:
    """Return PLACED orders with PENDING payment."""
    return list_orders(status="PLACED", payment_status="PENDING", branch_id=branch_id)


# --- Returns ---
def process_return_rpc(kind: str, ref_id: int, branch_id: int, items: list[dict], reason: str) -> int:
    """Call atomic process_return RPC and return return_id."""
    return _db().rpc("process_return", {
        "p_kind": kind,
        "p_ref_id": ref_id,
        "p_branch_id": branch_id,
        "p_items": items,
        "p_reason": reason,
    }).execute().data


# --- Purchase Orders ---
def list_purchase_orders(status: str | None = None, branch_id: int | None = None) -> list[dict]:
    """Return purchase orders with supplier, branch, and items."""
    q = _db().table("purchase_orders").select(
        "*, suppliers(name), branches(name), purchase_order_items(*, products(name, sku))"
    )
    if status:
        q = q.eq("status", status)
    if branch_id is not None:
        q = q.eq("branch_id", branch_id)
    return q.order("created_at", desc=True).execute().data


def get_purchase_order(po_id: int) -> dict | None:
    """Return a single purchase order with items."""
    rows = (
        _db().table("purchase_orders")
        .select("*, suppliers(*), branches(*), purchase_order_items(*, products(name, sku))")
        .eq("po_id", po_id)
        .limit(1)
        .execute()
        .data
    )
    return rows[0] if rows else None


def create_purchase_order(po_data: dict, items: list[dict]) -> dict:
    """Insert a purchase order and its line items."""
    po = _db().table("purchase_orders").insert(po_data).execute().data[0]
    for item in items:
        item["po_id"] = po["po_id"]
    _db().table("purchase_order_items").insert(items).execute()
    return get_purchase_order(po["po_id"])


def update_purchase_order_status(po_id: int, status: str) -> dict | None:
    """Update purchase order status."""
    rows = _db().table("purchase_orders").update({"status": status}).eq("po_id", po_id).execute().data
    return rows[0] if rows else None


def receive_purchase_order_rpc(po_id: int) -> None:
    """Call atomic receive_purchase_order RPC."""
    _db().rpc("receive_purchase_order", {"p_po_id": po_id}).execute()


def list_all_supplier_products() -> list[dict]:
    """Return all supplier_products rows for auto-drafting POs."""
    return _db().table("supplier_products").select("*").execute().data


# --- Reports ---
def list_orders_for_reports(date_from: str | None = None, date_to: str | None = None, branch_id: int | None = None) -> list[dict]:
    """Return non-cancelled orders with items and customer names for reporting."""
    q = (
        _db().table("orders")
        .select("order_id, cust_id, branch_id, order_date, status, subtotal, discount_total, tax_total, total_amount, payment_status, customers(name), order_items(prod_id, quantity, price, unit_cost, products(name, sku, category))")
        .neq("status", "CANCELLED")
    )
    if date_from:
        q = q.gte("order_date", f"{date_from}T00:00:00Z")
    if date_to:
        q = q.lte("order_date", f"{date_to}T23:59:59Z")
    if branch_id is not None:
        q = q.eq("branch_id", branch_id)
    return q.order("order_date", desc=True).execute().data


def list_purchases_for_reports(date_from: str | None = None, date_to: str | None = None, branch_id: int | None = None) -> list[dict]:
    """Return received purchase orders for supplier purchase reporting."""
    q = (
        _db().table("purchase_orders")
        .select("po_id, supplier_id, branch_id, status, total_cost, created_at, received_at, suppliers(name)")
        .eq("status", "RECEIVED")
    )
    if date_from:
        q = q.gte("received_at", f"{date_from}T00:00:00Z")
    if date_to:
        q = q.lte("received_at", f"{date_to}T23:59:59Z")
    if branch_id is not None:
        q = q.eq("branch_id", branch_id)
    return q.order("received_at", desc=True).execute().data


def list_inventory_logs(action_type: str | None = None, limit: int = 500) -> list[dict]:
    """Return recent inventory logs with product info."""
    q = _db().table("inventory_logs").select("*, products(name, sku)")
    if action_type:
        q = q.eq("action_type", action_type)
    return q.order("action_date", desc=True).limit(limit).execute().data
