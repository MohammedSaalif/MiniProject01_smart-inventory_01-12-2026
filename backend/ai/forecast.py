"""Pure-Python demand forecasting, backtesting, smart reorder plan, and slow-mover detection."""

import math
from datetime import date, timedelta
import dao
from services import inventory_service as inv_svc
from services import order_service as ord_svc


def _exp_smooth_forecast(series: list[float], alpha: float = 0.3, horizon: int = 14) -> tuple[list[float], float, float]:
    """Exponential smoothing with optional day-of-week seasonality when >= 56 days."""
    if not series:
        return [0.0] * horizon, 0.0, 0.0
    n = len(series)
    level = series[0]
    residuals = []
    for val in series:
        residuals.append(val - level)
        level = alpha * val + (1 - alpha) * level

    dow_mult = [1.0] * 7
    if n >= 56 and level > 0:
        avg_all = sum(series) / n or 1.0
        buckets = [[] for _ in range(7)]
        for idx, val in enumerate(series):
            buckets[idx % 7].append(val)
        dow_mult = [(sum(b) / len(b)) / avg_all if b else 1.0 for b in buckets]

    spread = math.sqrt(sum(r * r for r in residuals) / max(len(residuals), 1))
    forecasts = [max(0.0, round(level * dow_mult[(n + h) % 7], 2)) for h in range(horizon)]
    return forecasts, round(level, 2), round(1.28 * spread, 2)


def backtest_mae(series: list[float], holdout: int = 14) -> dict:
    """Backtest exponential smoothing vs naive mean baseline on last 14 days."""
    if len(series) <= holdout + 3:
        return {"model_mae": None, "baseline_mae": None, "improvement_pct": 0.0}
    train, test = series[:-holdout], series[-holdout:]
    preds, _, _ = _exp_smooth_forecast(train, horizon=holdout)
    naive = sum(train) / len(train)
    model_mae = sum(abs(a - p) for a, p in zip(test, preds)) / holdout
    base_mae = sum(abs(a - naive) for a in test) / holdout
    imp = ((base_mae - model_mae) / base_mae * 100) if base_mae > 0 else 0.0
    return {
        "model_mae": round(model_mae, 2),
        "baseline_mae": round(base_mae, 2),
        "improvement_pct": round(imp, 1),
    }


def _daily_series_by_product(days: int = 90, branch_id: int | None = None) -> tuple[dict[int, list[float]], list[str]]:
    """Build aligned daily unit-sales arrays for the last N days."""
    today = date.today()
    start = today - timedelta(days=days - 1)
    dates = [(start + timedelta(days=i)).isoformat() for i in range(days)]
    date_idx = {d: i for i, d in enumerate(dates)}

    orders = dao.list_orders_for_reports(start.isoformat(), today.isoformat(), branch_id)
    series_map: dict[int, list[float]] = {}
    for o in orders:
        d_str = str(o["order_date"])[:10]
        idx = date_idx.get(d_str)
        if idx is None:
            continue
        for item in o.get("order_items", []):
            pid = int(item["prod_id"])
            arr = series_map.setdefault(pid, [0.0] * days)
            arr[idx] += float(item["quantity"])
    return series_map, dates


def get_reorder_plan(branch_id: int | None = None) -> dict:
    """Generate 14-day demand forecasts, backtest metrics, and suggested reorder quantities."""
    series_map, _ = _daily_series_by_product(90, branch_id)
    stock_rows = dao.list_branch_stock(branch_id)
    stock_by_prod: dict[int, dict] = {}
    for r in stock_rows:
        pid = int(r["prod_id"])
        entry = stock_by_prod.setdefault(pid, {"stock": 0, "product": r.get("products") or {}})
        entry["stock"] += int(r["quantity"])

    lead_by_prod: dict[int, int] = {}
    for sp in dao.list_all_supplier_products():
        pid = int(sp["prod_id"])
        lead_by_prod[pid] = min(lead_by_prod.get(pid, 999), int(sp.get("lead_time_days", 7)))

    safety_days = 3
    items = []
    for pid, info in stock_by_prod.items():
        prod = info["product"]
        stock = info["stock"]
        series = series_map.get(pid, [0.0] * 30)
        fc14, level, band = _exp_smooth_forecast(series, horizon=14)
        avg_fc = sum(fc14) / 14 if fc14 else 0.0
        lead = lead_by_prod.get(pid, 7)
        days_cover = round(stock / avg_fc, 1) if avg_fc > 0.05 else 999.0
        stockout_date = (date.today() + timedelta(days=int(days_cover))).isoformat() if days_cover < 365 else None
        reorder_pt = math.ceil(avg_fc * (lead + safety_days))
        suggested = max(0, math.ceil(avg_fc * (lead + 14 + safety_days) - stock))
        bt = backtest_mae(series)

        items.append({
            "prod_id": pid,
            "name": prod.get("name", f"Product {pid}"),
            "sku": prod.get("sku", ""),
            "current_stock": stock,
            "forecast_per_day": round(avg_fc, 2),
            "band_80": band,
            "days_of_cover": days_cover,
            "estimated_stockout_date": stockout_date,
            "lead_time_days": lead,
            "reorder_point": reorder_pt,
            "suggested_qty": suggested,
            "forecast_14d": fc14,
            "backtest": bt,
            "reason": f"Avg forecast {round(avg_fc,2)}/day (α=0.3), stock={stock}, lead={lead}d + {safety_days}d safety",
        })

    items.sort(key=lambda x: x["days_of_cover"])
    return {"items": items}


def create_reorder_drafts(branch_id: int) -> list[dict]:
    """Create DRAFT POs for products where current_stock <= reorder_point."""
    plan = get_reorder_plan(branch_id)["items"]
    all_sp = dao.list_all_supplier_products()
    preferred: dict[int, dict] = {}
    for sp in all_sp:
        pid = int(sp["prod_id"])
        if pid not in preferred or float(sp["unit_cost"]) < float(preferred[pid]["unit_cost"]):
            preferred[pid] = sp

    grouped: dict[int, list[dict]] = {}
    for row in plan:
        if row["current_stock"] > row["reorder_point"] or row["suggested_qty"] <= 0:
            continue
        sp = preferred.get(row["prod_id"])
        if not sp:
            continue
        grouped.setdefault(int(sp["supplier_id"]), []).append({
            "prod_id": row["prod_id"],
            "quantity": row["suggested_qty"],
            "unit_cost": sp["unit_cost"],
        })

    return [
        ord_svc.create_purchase_order({"supplier_id": sup_id, "branch_id": branch_id, "items": items})
        for sup_id, items in grouped.items()
    ]


def get_slow_movers(branch_id: int | None = None) -> list[dict]:
    """Identify high days-of-cover items and suggest a 10-30% clearance discount."""
    plan = get_reorder_plan(branch_id)["items"]
    slow = []
    for row in plan:
        if row["current_stock"] > 0 and row["days_of_cover"] >= 45:
            pct = min(30, max(10, int(row["days_of_cover"] // 10) * 5))
            slow.append({
                "prod_id": row["prod_id"],
                "name": row["name"],
                "sku": row["sku"],
                "current_stock": row["current_stock"],
                "days_of_cover": row["days_of_cover"],
                "suggested_discount_percent": pct,
                "reason": f"{row['days_of_cover']} days of cover at {row['forecast_per_day']}/day; suggest {pct}% offer",
            })
    return slow
