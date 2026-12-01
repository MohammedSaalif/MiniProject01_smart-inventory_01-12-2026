"""Inventory, branches, customers, suppliers, and offers API routes."""

from flask import Blueprint, jsonify, request
from services import inventory_service as svc

inventory_bp = Blueprint("inventory", __name__, url_prefix="/api")


def _body() -> dict:
    """Return parsed JSON dict or empty dict."""
    return request.get_json(silent=True) or {}


# --- Branches & Stock ---
@inventory_bp.get("/branches")
def list_branches():
    """List all branches."""
    return jsonify(svc.list_branches())


@inventory_bp.post("/branches")
def create_branch():
    """Create a new branch."""
    return jsonify(svc.create_branch(_body())), 201


@inventory_bp.get("/stock")
def get_stock():
    """List stock, optionally filtered by branch_id."""
    branch_id = request.args.get("branch_id", type=int)
    return jsonify(svc.get_stock(branch_id))


# --- Products ---
@inventory_bp.get("/products")
def list_products():
    """List products with optional search (?q=) and category."""
    return jsonify(svc.list_products(request.args.get("q"), request.args.get("category")))


@inventory_bp.post("/products")
def create_product():
    """Create a product."""
    return jsonify(svc.create_product(_body())), 201


@inventory_bp.get("/products/low-stock")
def low_stock():
    """List low-stock products per branch."""
    branch_id = request.args.get("branch_id", type=int)
    return jsonify(svc.get_low_stock(branch_id))


@inventory_bp.get("/products/<int:prod_id>")
def get_product(prod_id: int):
    """Get a single product."""
    return jsonify(svc.get_product(prod_id))


@inventory_bp.put("/products/<int:prod_id>")
def update_product(prod_id: int):
    """Update a product."""
    return jsonify(svc.update_product(prod_id, _body()))


@inventory_bp.delete("/products/<int:prod_id>")
def delete_product(prod_id: int):
    """Delete a product."""
    svc.delete_product(prod_id)
    return jsonify({"deleted": True})


@inventory_bp.post("/products/<int:prod_id>/adjust")
def adjust_stock(prod_id: int):
    """Adjust stock for a product in a branch."""
    return jsonify(svc.adjust_stock(prod_id, _body()))


# --- Customers ---
@inventory_bp.get("/customers")
def list_customers():
    """List or search customers."""
    return jsonify(svc.list_customers(request.args.get("q")))


@inventory_bp.post("/customers")
def create_customer():
    """Create a customer."""
    return jsonify(svc.create_customer(_body())), 201


@inventory_bp.get("/customers/<int:cust_id>")
def get_customer(cust_id: int):
    """Get a single customer."""
    return jsonify(svc.get_customer(cust_id))


@inventory_bp.put("/customers/<int:cust_id>")
def update_customer(cust_id: int):
    """Update a customer."""
    return jsonify(svc.update_customer(cust_id, _body()))


@inventory_bp.delete("/customers/<int:cust_id>")
def delete_customer(cust_id: int):
    """Delete a customer."""
    svc.delete_customer(cust_id)
    return jsonify({"deleted": True})


@inventory_bp.get("/customers/<int:cust_id>/orders")
def customer_orders(cust_id: int):
    """List orders for a customer."""
    return jsonify(svc.list_customer_orders(cust_id))


# --- Suppliers ---
@inventory_bp.get("/suppliers")
def list_suppliers():
    """List all suppliers."""
    return jsonify(svc.list_suppliers())


@inventory_bp.post("/suppliers")
def create_supplier():
    """Create a supplier."""
    return jsonify(svc.create_supplier(_body())), 201


@inventory_bp.put("/suppliers/<int:supplier_id>")
def update_supplier(supplier_id: int):
    """Update a supplier."""
    return jsonify(svc.update_supplier(supplier_id, _body()))


@inventory_bp.delete("/suppliers/<int:supplier_id>")
def delete_supplier(supplier_id: int):
    """Delete a supplier."""
    svc.delete_supplier(supplier_id)
    return jsonify({"deleted": True})


@inventory_bp.get("/suppliers/<int:supplier_id>/products")
def supplier_products(supplier_id: int):
    """List products supplied by a supplier."""
    return jsonify(svc.list_supplier_products(supplier_id))


@inventory_bp.post("/suppliers/<int:supplier_id>/products")
def link_supplier_product(supplier_id: int):
    """Link a product to a supplier."""
    return jsonify(svc.link_supplier_product(supplier_id, _body())), 201


# --- Offers ---
@inventory_bp.get("/offers")
def list_offers():
    """List discount offers."""
    return jsonify(svc.list_offers())


@inventory_bp.post("/offers")
def create_offer():
    """Create a discount offer."""
    return jsonify(svc.create_offer(_body())), 201


@inventory_bp.delete("/offers/<int:offer_id>")
def delete_offer(offer_id: int):
    """Delete a discount offer."""
    svc.delete_offer(offer_id)
    return jsonify({"deleted": True})
