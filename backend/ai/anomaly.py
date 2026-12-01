"""Sales and stock adjustment anomaly detection using trailing z-scores."""

import math
from datetime import date, timedelta
import dao


def detect_anomalies_from_series(daily_totals: list[tuple[str, float]], adj_logs: list[dict]) -> list[dict]:
    """Compute |z| >= 3 spikes/drops over trailing 28 days and flag large negative adjustments."""
    alerts = []
    if len(daily_totals) >= 10:
        for i in range(7, len(daily_totals)):
            d_str, val = daily_totals[i]
            window = [v for _, v in daily_totals[max(0, i - 28):i]]
            mean = sum(window) / len(window)
            var = sum((x - mean) ** 2 for x in window) / len(window)
            std = math.sqrt(var)
            if std > 0:
                z = (val - mean) / std
                if abs(z) >= 3.0:
                    kind = "SPIKE" if z > 0 else "DROP"
                    alerts.append({
                        "type": f"SALES_{kind}",
                        "date": d_str,
                        "value": round(val, 2),
                        "z_score": round(z, 2),
                        "reason": f"Daily sales ₹{round(val,2)} vs 28d mean ₹{round(mean,2)} (z={round(z,2)})",
                    })

    for log in adj_logs:
        chg = int(log.get("change_quantity", 0))
        if chg <= -10:
            prod = (log.get("products") or {}).get("name", f"Prod #{log['prod_id']}")
            alerts.append({
                "type": "LARGE_NEGATIVE_ADJUSTMENT",
                "date": str(log.get("action_date", ""))[:10],
                "value": chg,
                "z_score": None,
                "reason": f"Adjustment of {chg} units on {prod}: {log.get('note') or 'no note'}",
            })
    return sorted(alerts, key=lambda x: x["date"], reverse=True)


def get_anomalies() -> list[dict]:
    """Fetch recent 60 days of sales + adjustment logs and return anomaly alerts."""
    today = date.today()
    start = (today - timedelta(days=59)).isoformat()
    orders = dao.list_orders_for_reports(start, today.isoformat())
    by_day: dict[str, float] = {}
    for o in orders:
        d = str(o["order_date"])[:10]
        by_day[d] = by_day.get(d, 0.0) + float(o["total_amount"])

    series = []
    for i in range(60):
        d = (today - timedelta(days=59 - i)).isoformat()
        series.append((d, by_day.get(d, 0.0)))

    adj_logs = dao.list_inventory_logs(action_type="ADJUSTMENT", limit=200)
    return detect_anomalies_from_series(series, adj_logs)
