"""Reports and dashboard API routes (with optional ?format=csv export)."""

from flask import Blueprint, Response, jsonify, request
from services import report_service as rep_svc

reports_bp = Blueprint("reports", __name__, url_prefix="/api")


def _respond(data, filename: str):
    """Return JSON or CSV download when ?format=csv is passed."""
    if request.args.get("format", "").lower() == "csv":
        rows = data if isinstance(data, list) else [data]
        csv_text = rep_svc.to_csv(rows)
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    return jsonify(data)


def _filters():
    """Extract common report query parameters."""
    return (
        request.args.get("from"),
        request.args.get("to"),
        request.args.get("branch_id", type=int),
    )


@reports_bp.get("/reports/sales")
def sales():
    """Daily or monthly sales report."""
    period = request.args.get("period", "daily")
    d_from, d_to, branch_id = _filters()
    return _respond(rep_svc.sales_report(period, d_from, d_to, branch_id), f"sales_{period}.csv")


@reports_bp.get("/reports/top-products")
def top_products():
    """Top-selling products report."""
    d_from, d_to, branch_id = _filters()
    limit = request.args.get("limit", default=10, type=int)
    return _respond(rep_svc.top_products_report(d_from, d_to, branch_id, limit), "top_products.csv")


@reports_bp.get("/reports/purchases")
def purchases():
    """Supplier purchase report."""
    d_from, d_to, branch_id = _filters()
    return _respond(rep_svc.purchases_report(d_from, d_to, branch_id), "purchases.csv")


@reports_bp.get("/reports/profit-loss")
def profit_loss():
    """Profit and loss summary report."""
    d_from, d_to, branch_id = _filters()
    return _respond(rep_svc.profit_loss_report(d_from, d_to, branch_id), "profit_loss.csv")


@reports_bp.get("/reports/stock-summary")
def stock_summary():
    """Current stock summary report."""
    branch_id = request.args.get("branch_id", type=int)
    return _respond(rep_svc.stock_summary_report(branch_id), "stock_summary.csv")


@reports_bp.get("/reports/top-customers")
def top_customers():
    """Top customers report."""
    d_from, d_to, branch_id = _filters()
    limit = request.args.get("limit", default=10, type=int)
    return _respond(rep_svc.top_customers_report(d_from, d_to, branch_id, limit), "top_customers.csv")


@reports_bp.get("/dashboard")
def dashboard():
    """Dashboard KPIs, 30-day sales chart, and top products."""
    branch_id = request.args.get("branch_id", type=int)
    return jsonify(rep_svc.dashboard_summary(branch_id))
