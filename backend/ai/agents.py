"""5-Agent AI Command Center + Survival Mode (Crisis) engine."""

from datetime import date, datetime, timedelta
from decimal import Decimal
import dao
from ai import anomaly, forecast
from services import payment_service as pay_svc


def _seasonal_pattern(orders: list[dict]) -> dict:
    """Compare weekend vs weekday average daily revenue from order history."""
    wknd_days, wkdy_days = {}, {}
    for o in orders:
        d_str = str(o["order_date"])[:10]
        try:
            wd = date.fromisoformat(d_str).weekday()
        except ValueError:
            continue
        amt = float(o["total_amount"])
        target = wknd_days if wd >= 5 else wkdy_days
        target[d_str] = target.get(d_str, 0.0) + amt

    avg_wknd = sum(wknd_days.values()) / max(len(wknd_days), 1)
    avg_wkdy = sum(wkdy_days.values()) / max(len(wkdy_days), 1)
    lift = round(((avg_wknd - avg_wkdy) / avg_wkdy) * 100, 1) if avg_wkdy > 0 else 0.0
    return {
        "weekend_avg_sales": round(avg_wknd, 2),
        "weekday_avg_sales": round(avg_wkdy, 2),
        "weekend_lift_percent": lift,
        "summary": f"Weekends average {lift:+.1f}% vs weekdays (₹{round(avg_wknd, 0)} vs ₹{round(avg_wkdy, 0)}/day).",
    }


def get_command_center(branch_id: int | None = None, survival_mode: bool = False) -> dict:
    """Build outputs for all 5 AI Agents, adapting priorities when survival_mode is True."""
    plan = forecast.get_reorder_plan(branch_id)["items"]
    slow = forecast.get_slow_movers(branch_id)
    anomalies = anomaly.get_anomalies()
    dues = pay_svc.list_dues(branch_id)

    today = date.today()
    start_90 = (today - timedelta(days=89)).isoformat()
    orders_90 = dao.list_orders_for_reports(start_90, today.isoformat(), branch_id)
    seasonality = _seasonal_pattern(orders_90)

    products_by_id = {int(p["prod_id"]): p for p in dao.list_products()}
    suppliers_by_id = {int(s["supplier_id"]): s for s in dao.list_suppliers()}
    sp_rows = dao.list_all_supplier_products()
    pref_sup: dict[int, dict] = {}
    for sp in sp_rows:
        pid = int(sp["prod_id"])
        if pid not in pref_sup or float(sp["unit_cost"]) < float(pref_sup[pid]["unit_cost"]):
            pref_sup[pid] = sp

    # 1. Inventory Intelligence Agent
    urgent_stockouts = [
        i for i in plan
        if i["days_of_cover"] < (7 if survival_mode else 14) and i["suggested_qty"] > 0
    ]
    overstocked = [i for i in plan if i["current_stock"] > 0 and i["days_of_cover"] >= 45]
    inventory_agent = {
        "low_stock_risk_count": len(urgent_stockouts),
        "overstock_count": len(overstocked),
        "seasonality": seasonality,
        "urgent_items": urgent_stockouts[:6],
    }

    # 2. Supplier Negotiation Agent
    negotiations = []
    grouped_sup: dict[int, list[dict]] = {}
    for item in urgent_stockouts[:10]:
        sp = pref_sup.get(item["prod_id"])
        if not sp:
            continue
        grouped_sup.setdefault(int(sp["supplier_id"]), []).append({
            "name": item["name"],
            "qty": max(1, item["suggested_qty"] // 2) if survival_mode else item["suggested_qty"],
            "unit_cost": float(sp["unit_cost"]),
        })

    for sid, items in grouped_sup.items():
        sup = suppliers_by_id.get(sid, {"name": f"Supplier #{sid}", "email": ""})
        total_est = sum(i["qty"] * i["unit_cost"] for i in items)
        target_disc = 8 if total_est >= 15000 else 5
        target_total = round(total_est * (1 - target_disc / 100), 2)
        lines = "\n".join(f"- {i['name']}: {i['qty']} units (last cost ₹{i['unit_cost']})" for i in items)
        email_body = (
            f"Hi {sup.get('name', 'Team')},\n\n"
            f"We are planning our next restock order:\n{lines}\n\n"
            f"Given our ongoing volume, could you confirm a {target_disc}% bulk discount "
            f"(target total ₹{target_total} vs ₹{round(total_est, 2)}) and earliest dispatch?\n\n"
            f"Thanks,\nStore Manager"
        )
        negotiations.append({
            "supplier_id": sid,
            "supplier_name": sup.get("name"),
            "supplier_email": sup.get("email") or "",
            "item_count": len(items),
            "estimated_cost": round(total_est, 2),
            "target_cost": target_total,
            "target_discount_pct": target_disc,
            "email_subject": f"Restock Quote & Bulk Pricing Request - {sup.get('name')}",
            "email_body": email_body,
        })

    # 3. Marketing Automation Agent
    promo_items = slow[:3] if slow else plan[-3:]
    campaigns = []
    for p in promo_items:
        disc = min(35, p.get("suggested_discount_percent", 15) + (10 if survival_mode else 0))
        campaigns.append({
            "prod_id": p["prod_id"],
            "product_name": p["name"],
            "discount_percent": disc,
            "instagram_post": f"Flash Deal! Get {disc}% OFF on {p['name']} this week only. Limited stock — visit us today! #SmartStore #Deals",
            "whatsapp_msg": f"Hi! Special offer just for you: {disc}% OFF on {p['name']} while stocks last. Reply ORDER to reserve yours!",
            "festival_hook": f"Clearance / Weekend Special: {disc}% OFF {p['name']}",
        })

    # 4. Pricing Strategy Agent
    pricing_ideas = []
    for s in slow[:6]:
        prod = products_by_id.get(s["prod_id"], {})
        price = float(prod.get("price", 0))
        cost = float(prod.get("cost_price", 0))
        if price <= 0:
            continue
        base_disc = s["suggested_discount_percent"]
        rec_disc = min(35, base_disc + 10) if survival_mode else base_disc
        new_price = max(cost, round(price * (1 - rec_disc / 100), 2))
        actual_disc = round((1 - new_price / price) * 100, 1)
        cur_margin = round(((price - cost) / price) * 100, 1)
        new_margin = round(((new_price - cost) / new_price) * 100, 1) if new_price > 0 else 0.0
        pricing_ideas.append({
            "prod_id": s["prod_id"],
            "name": s["name"],
            "days_of_cover": s["days_of_cover"],
            "current_price": price,
            "cost_price": cost,
            "recommended_discount_pct": actual_disc,
            "suggested_price": new_price,
            "current_margin_pct": cur_margin,
            "new_margin_pct": new_margin,
            "strategy": "Cash-Recovery Liquidation" if survival_mode else "Stock-Age Dynamic Markdown",
        })

    # 5. Founder / CEO Dashboard Agent
    dues_amt = sum(float(d["total_amount"]) for d in dues)
    trapped_cash = sum(
        float((products_by_id.get(s["prod_id"]) or {}).get("cost_price", 0)) * s["current_stock"]
        for s in overstocked
    )
    score = max(15, min(100, 100 - len(urgent_stockouts) * 4 - len(anomalies) * 6 - len(dues) * 3))
    focus_items = []
    if survival_mode:
        focus_items.append({"priority": "CRITICAL", "title": f"Collect ₹{round(dues_amt, 2)} in pending dues ({len(dues)} orders)", "action": "Open Orders → Filter PLACED/PENDING"})
        focus_items.append({"priority": "CRITICAL", "title": f"Liquidate ₹{round(trapped_cash, 0)} trapped in {len(overstocked)} overstocked items", "action": "Use Pricing Agent cash-recovery discounts"})
        focus_items.append({"priority": "HIGH", "title": f"Freeze non-urgent POs; reorder only {len(urgent_stockouts)} <7d stockout risks", "action": "Review Supplier Negotiation drafts"})
    else:
        if urgent_stockouts:
            focus_items.append({"priority": "HIGH", "title": f"Prevent {len(urgent_stockouts)} upcoming stockouts (earliest: {urgent_stockouts[0]['name']})", "action": "Click Create Draft POs"})
        if dues:
            focus_items.append({"priority": "MEDIUM", "title": f"Follow up on {len(dues)} pending dues (₹{round(dues_amt, 2)})", "action": "Collect via UPI/Card in Orders"})
        if overstocked:
            focus_items.append({"priority": "MEDIUM", "title": f"Free ₹{round(trapped_cash, 0)} cash from {len(overstocked)} slow movers", "action": "Launch Marketing / Pricing offers"})
        if anomalies:
            focus_items.append({"priority": "HIGH", "title": f"Investigate {len(anomalies)} recent sales/stock anomaly alert(s)", "action": "Check Anomaly Alerts below"})
        if not focus_items:
            focus_items.append({"priority": "LOW", "title": "Store operations look healthy today!", "action": "Review 14-day demand forecast"})

    return {
        "survival_mode": survival_mode,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "health_score": score,
        "founder_agent": {
            "headline": "SURVIVAL MODE: Cash Preservation & Crisis Triage" if survival_mode else "Daily CEO Briefing: What to Focus On Today",
            "pending_dues_amount": round(dues_amt, 2),
            "trapped_cash": round(trapped_cash, 2),
            "focus_items": focus_items,
        },
        "inventory_agent": inventory_agent,
        "supplier_agent": {"negotiations": negotiations},
        "marketing_agent": {"campaigns": campaigns},
        "pricing_agent": {"recommendations": pricing_ideas},
        "anomalies": anomalies,
    }
