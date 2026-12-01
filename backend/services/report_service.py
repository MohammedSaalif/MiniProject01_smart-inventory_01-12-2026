"""Business logic for sales, products, purchases, P&L, stock summary, customer reports, and dashboard KPIs."""

import csv
import io
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import dao
from config import AppError
from services import inventory_service as inv_svc


def _q(val: Decimal) -> str:
    """Format Decimal to 2 decimal places."""
    return str(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def to_csv(rows: list[dict], columns: list[str] | None = None) -> str:
    """Serialize a list of flat dicts to CSV string."""
    if not rows:
        return ""
    cols = columns or list(rows[0].keys())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def sales_report(period: str = "daily", date_from: str | None = None, date_to: str | None = None, branch_id: int | None = None) -> list[dict]:
    """Aggregate sales revenue, discounts, tax, and order count by day or month."""
    if period not in ("daily", "monthly"):
        raise AppError("VALIDATION_ERROR", "'period' must be 'daily' or 'monthly'.", 400)
    orders = dao.list_orders_for_reports(date_from, date_to, branch_id)
    buckets: dict[str, dict] = {}
    slice_len = 10 if period == "daily" else 7
    for o in orders:
        key = str(o["order_date"])[:slice_len]
        b = buckets.setdefault(key, {
            "period": key,
            "order_count": 0,
            "subtotal": Decimal("0.00"),
            "discount_total": Decimal("0.00"),
            "tax_total": Decimal("0.00"),
            "total_sales": Decimal("0.00"),
        })
        b["order_count"] += 1
        b["subtotal"] += Decimal(str(o["subtotal"]))
        b["discount_total"] += Decimal(str(o["discount_total"]))
        b["tax_total"] += Decimal(str(o["tax_total"]))
        b["total_sales"] += Decimal(str(o["total_amount"]))

    return [
        {
            "period": b["period"],
            "order_count": b["order_count"],
            "subtotal": _q(b["subtotal"]),
            "discount_total": _q(b["discount_total"]),
            "tax_total": _q(b["tax_total"]),
            "total_sales": _q(b["total_sales"]),
        }
        for b in sorted(buckets.values(), key=lambda x: x["period"])
    ]


def top_products_report(date_from: str | None = None, date_to: str | None = None, branch_id: int | None = None, limit: int = 10) -> list[dict]:
    """Return top-selling products ranked by units sold and revenue."""
    orders = dao.list_orders_for_reports(date_from, date_to, branch_id)
    agg: dict[int, dict] = {}
    for o in orders:
        for item in o.get("order_items", []):
            pid = int(item["prod_id"])
            prod = item.get("products") or {}
            entry = agg.setdefault(pid, {
                "prod_id": pid,
                "name": prod.get("name", f"Product {pid}"),
                "sku": prod.get("sku", ""),
                "category": prod.get("category", ""),
                "units_sold": 0,
                "revenue": Decimal("0.00"),
            })
            qty = int(item["quantity"])
            entry["units_sold"] += qty
            entry["revenue"] += Decimal(str(item["price"])) * qty

    ranked = sorted(agg.values(), key=lambda x: (x["units_sold"], x["revenue"]), reverse=True)[:limit]
    for r in ranked:
        r["revenue"] = _q(r["revenue"])
    return ranked


def purchases_report(date_from: str | None = None, date_to: str | None = None, branch_id: int | None = None) -> list[dict]:
    """Aggregate received purchase orders by supplier."""
    pos = dao.list_purchases_for_reports(date_from, date_to, branch_id)
    agg: dict[int, dict] = {}
    for po in pos:
        sid = int(po["supplier_id"])
        sup = po.get("suppliers") or {}
        entry = agg.setdefault(sid, {
            "supplier_id": sid,
            "supplier_name": sup.get("name", f"Supplier {sid}"),
            "po_count": 0,
            "total_cost": Decimal("0.00"),
        })
        entry["po_count"] += 1
        entry["total_cost"] += Decimal(str(po["total_cost"]))

    result = sorted(agg.values(), key=lambda x: x["total_cost"], reverse=True)
    for r in result:
        r["total_cost"] = _q(r["total_cost"])
    return result


def profit_loss_report(date_from: str | None = None, date_to: str | None = None, branch_id: int | None = None) -> dict:
    """Compute gross revenue, discounts, COGS (from frozen unit_cost), and gross profit."""
    orders = dao.list_orders_for_reports(date_from, date_to, branch_id)
    gross_sales = Decimal("0.00")
    discounts = Decimal("0.00")
    tax = Decimal("0.00")
    cogs = Decimal("0.00")

    for o in orders:
        gross_sales += Decimal(str(o["subtotal"]))
        discounts += Decimal(str(o["discount_total"]))
        tax += Decimal(str(o["tax_total"]))
        for item in o.get("order_items", []):
            cogs += Decimal(str(item["unit_cost"])) * int(item["quantity"])

    net_revenue = gross_sales - discounts
    gross_profit = net_revenue - cogs
    margin_pct = (gross_profit / net_revenue * Decimal("100")) if net_revenue > 0 else Decimal("0.00")
    return {
        "order_count": len(orders),
        "gross_sales": _q(gross_sales),
        "discounts": _q(discounts),
        "net_revenue": _q(net_revenue),
        "tax_collected": _q(tax),
        "cogs": _q(cogs),
        "gross_profit": _q(gross_profit),
        "gross_margin_percent": _q(margin_pct),
    }


def stock_summary_report(branch_id: int | None = None) -> list[dict]:
    """Return current stock levels, reorder levels, and low-stock flag."""
    rows = dao.list_branch_stock(branch_id)
    summary = []
    for r in rows:
        prod = r.get("products") or {}
        branch = r.get("branches") or {}
        qty = int(r["quantity"])
        reorder = int(prod.get("reorder_level", 0))
        price = Decimal(str(prod.get("price", 0)))
        summary.append({
            "branch_id": r["branch_id"],
            "branch_name": branch.get("name", ""),
            "prod_id": r["prod_id"],
            "name": prod.get("name", ""),
            "sku": prod.get("sku", ""),
            "category": prod.get("category", ""),
            "quantity": qty,
            "reorder_level": reorder,
            "low_stock": qty <= reorder,
            "stock_value": _q(price * qty),
        })
    return summary


def top_customers_report(date_from: str | None = None, date_to: str | None = None, branch_id: int | None = None, limit: int = 10) -> list[dict]:
    """Return top customers ranked by total spend."""
    orders = dao.list_orders_for_reports(date_from, date_to, branch_id)
    agg: dict[int, dict] = {}
    for o in orders:
        cid = int(o["cust_id"])
        cust = o.get("customers") or {}
        entry = agg.setdefault(cid, {
            "cust_id": cid,
            "customer_name": cust.get("name", f"Customer {cid}"),
            "order_count": 0,
            "total_spend": Decimal("0.00"),
        })
        entry["order_count"] += 1
        entry["total_spend"] += Decimal(str(o["total_amount"]))

    ranked = sorted(agg.values(), key=lambda x: x["total_spend"], reverse=True)[:limit]
    for r in ranked:
        r["total_spend"] = _q(r["total_spend"])
    return ranked


def _local_date(iso_ts: str) -> str:
    """Convert ISO timestamp to local YYYY-MM-DD."""
    try:
        dt = datetime.fromisoformat(str(iso_ts).replace("Z", "+00:00"))
        return dt.astimezone().date().isoformat() if dt.tzinfo else dt.date().isoformat()
    except ValueError:
        return str(iso_ts)[:10]


def dashboard_summary(branch_id: int | None = None) -> dict:
    """Return KPIs, 30-day sales trend, category breakdown, P&L, low-stock items, and top products."""
    today_str = date.today().isoformat()
    start_30 = (date.today() - timedelta(days=29)).isoformat()

    orders_30 = dao.list_orders_for_reports(start_30, today_str, branch_id)
    today_sales = Decimal("0.00")
    today_orders = 0
    net_rev_30 = Decimal("0.00")
    cogs_30 = Decimal("0.00")
    cat_agg: dict[str, dict] = {}

    for o in orders_30:
        if _local_date(o["order_date"]) == today_str:
            today_sales += Decimal(str(o["total_amount"]))
            today_orders += 1
        net_rev_30 += Decimal(str(o["subtotal"])) - Decimal(str(o["discount_total"]))
        for item in o.get("order_items", []):
            qty = int(item["quantity"])
            cogs_30 += Decimal(str(item["unit_cost"])) * qty
            cat = (item.get("products") or {}).get("category") or "Other"
            c_entry = cat_agg.setdefault(cat, {"category": cat, "revenue": Decimal("0.00"), "units": 0})
            c_entry["revenue"] += Decimal(str(item["price"])) * qty
            c_entry["units"] += qty

    gross_profit_30 = net_rev_30 - cogs_30
    margin_30 = (gross_profit_30 / net_rev_30 * Decimal("100")) if net_rev_30 > 0 else Decimal("0.00")
    category_sales = [
        {"category": c["category"], "revenue": float(c["revenue"].quantize(Decimal("0.01"))), "units": c["units"]}
        for c in sorted(cat_agg.values(), key=lambda x: x["revenue"], reverse=True)
    ]

    dues = dao.list_pending_dues(branch_id)
    dues_total = sum((Decimal(str(d["total_amount"])) for d in dues), Decimal("0.00"))
    low_stock = inv_svc.get_low_stock(branch_id)
    low_items = [
        {
            "prod_id": r["prod_id"],
            "name": (r.get("products") or {}).get("name", f"Prod #{r['prod_id']}"),
            "branch": (r.get("branches") or {}).get("name", ""),
            "quantity": r["quantity"],
            "reorder_level": (r.get("products") or {}).get("reorder_level", 0),
        }
        for r in sorted(low_stock, key=lambda x: x["quantity"])[:6]
    ]

    return {
        "today_sales": _q(today_sales),
        "today_orders": today_orders,
        "revenue_30d": _q(net_rev_30),
        "gross_profit_30d": _q(gross_profit_30),
        "margin_30d_pct": _q(margin_30),
        "low_stock_count": len(low_stock),
        "low_stock_items": low_items,
        "pending_dues_count": len(dues),
        "pending_dues_amount": _q(dues_total),
        "category_sales": category_sales,
        "sales_30_days": sales_report("daily", start_30, today_str, branch_id),
        "top_products": top_products_report(start_30, today_str, branch_id, limit=5),
    }
