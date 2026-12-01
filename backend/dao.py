"""Data Access Object (DAO) — the only module that talks to Supabase."""

from typing import Any
from config import AppError, get_supabase_client


def _db():
    """Return configured Supabase client or raise 500."""
    sb = get_supabase_client()
    if sb is None:
        raise AppError("DB_NOT_CONFIGURED", "Supabase credentials are not configured.", 500)
    return sb


# --- Auth ---
def auth_sign_in(email: str, password: str) -> dict[str, Any]:
    """Authenticate user with Supabase Auth email+password."""
    res = _db().auth.sign_in_with_password({"email": email, "password": password})
    if not res.session or not res.user:
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", 401)
    return {
        "access_token": res.session.access_token,
        "user": {"id": res.user.id, "email": res.user.email},
    }


def auth_get_user(token: str) -> dict[str, Any]:
    """Verify a Supabase JWT and return user info."""
    res = _db().auth.get_user(token)
    if not res or not res.user:
        raise AppError("UNAUTHORIZED", "Invalid or expired token.", 401)
    return {"id": res.user.id, "email": res.user.email}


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
