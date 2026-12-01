"""Unit tests for core pricing, discount precedence, and stock rollback."""

import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app
from config import AppError
from services import inventory_service as inv_svc
from services import payment_service as pay_svc
from services.order_service import compute_order_totals, place_order, cancel_order, process_return
from services.report_service import profit_loss_report, sales_report, to_csv
from ai.forecast import _exp_smooth_forecast, backtest_mae
from ai.anomaly import detect_anomalies_from_series
from ai.basket import compute_basket_suggestions
from ai.agents import get_command_center
from ai import assistant
import config


def test_pricing_and_tax():
    products = {
        1: {"prod_id": 1, "name": "Widget", "sku": "W-1", "price": "100.00", "cost_price": "60.00"},
    }
    res = compute_order_totals([{"prod_id": 1, "quantity": 2}], products, [])
    assert res["subtotal"] == "200.00"
    assert res["discount_total"] == "0.00"
    assert res["tax_total"] == "10.00"
    assert res["total_amount"] == "210.00"


def test_highest_active_discount_precedence():
    products = {
        1: {"prod_id": 1, "name": "Widget", "sku": "W-1", "price": "100.00", "cost_price": "60.00"},
    }
    discounts = [
        {"prod_id": 1, "discount_percent": "10.00"},
        {"prod_id": 1, "discount_percent": "25.00"},
        {"prod_id": 1, "discount_percent": "15.00"},
    ]
    res = compute_order_totals([{"prod_id": 1, "quantity": 1}], products, discounts)
    assert res["discount_total"] == "25.00"
    assert res["tax_total"] == "3.75"
    assert res["total_amount"] == "78.75"


def test_place_then_cancel_restores_stock():
    stock = {1: 10}
    orders = {}
    products = {1: {"prod_id": 1, "name": "Widget", "sku": "W-1", "price": "50.00", "cost_price": "30.00"}}

    def fake_place_rpc(cust_id, branch_id, items, sub, disc, tax, total):
        for i in items:
            stock[i["prod_id"]] -= i["quantity"]
        orders[99] = {"order_id": 99, "status": "PLACED", "payment_status": "PENDING", "items": items}
        return 99

    def fake_cancel_rpc(order_id):
        for i in orders[order_id]["items"]:
            stock[i["prod_id"]] += i["quantity"]
        orders[order_id]["status"] = "CANCELLED"

    with patch("services.order_service.inv_svc.get_customer", return_value={"cust_id": 1}), \
         patch("services.order_service.dao.get_products_by_ids", return_value=[products[1]]), \
         patch("services.order_service.dao.list_active_discounts", return_value=[]), \
         patch("services.order_service.dao.place_order_rpc", side_effect=fake_place_rpc), \
         patch("services.order_service.dao.cancel_order_rpc", side_effect=fake_cancel_rpc), \
         patch("services.order_service.dao.get_order_full", side_effect=lambda oid: orders[oid]):
        placed = place_order({"cust_id": 1, "branch_id": 1, "items": [{"prod_id": 1, "quantity": 4}]})
        assert placed["status"] == "PLACED"
        assert stock[1] == 6
        cancelled = cancel_order(99)
        assert cancelled["status"] == "CANCELLED"
        assert stock[1] == 10


def test_profit_loss_and_csv():
    fake_orders = [
        {
            "order_date": "2026-12-01T10:00:00Z",
            "subtotal": "200.00",
            "discount_total": "20.00",
            "tax_total": "9.00",
            "total_amount": "189.00",
            "order_items": [{"prod_id": 1, "quantity": 2, "price": "100.00", "unit_cost": "60.00"}],
        }
    ]
    with patch("services.report_service.dao.list_orders_for_reports", return_value=fake_orders):
        pl = profit_loss_report()
        assert pl["net_revenue"] == "180.00"
        assert pl["cogs"] == "120.00"
        assert pl["gross_profit"] == "60.00"
        daily = sales_report("daily")
        assert daily[0]["period"] == "2026-12-01"
        csv_out = to_csv(daily)
        assert "period,order_count" in csv_out
        assert "2026-12-01,1" in csv_out


def test_auth_required_on_all_protected_routes():
    client = app.test_client()
    public = {"/api/health", "/api/auth/login"}
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api") or rule.rule in public:
            continue
        path = rule.rule.replace("<int:prod_id>", "1").replace("<int:cust_id>", "1") \
            .replace("<int:supplier_id>", "1").replace("<int:offer_id>", "1") \
            .replace("<int:order_id>", "1").replace("<int:po_id>", "1")
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            resp = client.open(path, method=method)
            assert resp.status_code == 401, f"{method} {path} returned {resp.status_code}"


def test_input_validation_errors():
    for fn, args in [
        (inv_svc.create_product, ({"name": "", "sku": "S1", "price": 10, "category": "Cat"},)),
        (inv_svc.create_product, ({"name": "P1", "sku": "S1", "price": -5, "category": "Cat"},)),
        (pay_svc.pay_order, (1, {"method": "BITCOIN"})),
        (process_return, ({"kind": "OTHER", "ref_id": 1, "branch_id": 1, "items": [{"prod_id": 1, "quantity": 1}]},)),
        (sales_report, ("weekly",)),
    ]:
        try:
            fn(*args)
            assert False, f"Expected AppError for {fn.__name__}"
        except AppError as e:
            assert e.status_code == 400


def test_ai_forecast_and_backtest():
    series = [10.0] * 40 + [14.0] * 20
    fc, level, band = _exp_smooth_forecast(series, horizon=14)
    assert len(fc) == 14
    assert level > 10.0
    bt = backtest_mae(series)
    assert bt["model_mae"] is not None


def test_ai_anomaly_detection():
    series = [(f"2026-11-{d:02d}", 100.0 + (d % 3)) for d in range(1, 30)]
    series.append(("2026-11-30", 500.0))
    alerts = detect_anomalies_from_series(series, [{"prod_id": 1, "change_quantity": -15, "action_date": "2026-11-30", "note": "Damaged"}])
    types = {a["type"] for a in alerts}
    assert "SALES_SPIKE" in types
    assert "LARGE_NEGATIVE_ADJUSTMENT" in types


def test_ai_basket_suggestions():
    baskets = [{1, 2}, {1, 2}, {1, 2, 3}, {4, 5}, {6, 7}]
    prods = {2: {"prod_id": 2, "name": "Mouse", "sku": "M-1", "price": "20.00"}}
    res = compute_basket_suggestions(baskets, [1], prods)
    assert len(res) >= 1
    assert res[0]["prod_id"] == 2
    assert res[0]["lift"] > 1.0


def test_enable_ai_flag_off():
    client = app.test_client()
    orig = config.ENABLE_AI
    try:
        config.ENABLE_AI = False
        with patch("dao.auth_get_user", return_value={"id": "u1", "email": "m@test.com"}):
            resp = client.get("/api/ai/anomalies", headers={"Authorization": "Bearer tok"})
            assert resp.status_code == 503
            assert resp.get_json()["error"] == "AI_DISABLED"
            h = client.get("/api/health").get_json()
            assert h["status"] == "ok"
    finally:
        config.ENABLE_AI = orig


def test_ai_command_center_and_survival_mode():
    fake_plan = {"items": [
        {"prod_id": 1, "name": "Mouse", "sku": "M1", "current_stock": 3, "forecast_per_day": 1.0, "days_of_cover": 3.0, "suggested_qty": 20, "forecast_14d": [1.0] * 14},
        {"prod_id": 2, "name": "Tripod", "sku": "T1", "current_stock": 100, "forecast_per_day": 0.2, "days_of_cover": 500.0, "suggested_qty": 0, "forecast_14d": [0.2] * 14},
    ]}
    fake_slow = [{"prod_id": 2, "name": "Tripod", "sku": "T1", "current_stock": 100, "days_of_cover": 500.0, "suggested_discount_percent": 20}]
    with patch("ai.agents.forecast.get_reorder_plan", return_value=fake_plan), \
         patch("ai.agents.forecast.get_slow_movers", return_value=fake_slow), \
         patch("ai.agents.anomaly.get_anomalies", return_value=[]), \
         patch("ai.agents.pay_svc.list_dues", return_value=[{"total_amount": "500.00"}]), \
         patch("ai.agents.dao.list_orders_for_reports", return_value=[]), \
         patch("ai.agents.dao.list_products", return_value=[{"prod_id": 2, "price": "100.00", "cost_price": "50.00"}]), \
         patch("ai.agents.dao.list_suppliers", return_value=[{"supplier_id": 1, "name": "Apex", "email": "a@b.com"}]), \
         patch("ai.agents.dao.list_all_supplier_products", return_value=[{"supplier_id": 1, "prod_id": 1, "unit_cost": "40.00"}]):
        normal = get_command_center(survival_mode=False)
        crisis = get_command_center(survival_mode=True)
        assert normal["survival_mode"] is False
        assert crisis["survival_mode"] is True
        assert crisis["pricing_agent"]["recommendations"][0]["recommended_discount_pct"] > normal["pricing_agent"]["recommendations"][0]["recommended_discount_pct"]
        assert "SURVIVAL MODE" in crisis["founder_agent"]["headline"]


def test_nvidia_assistant_tool_calling():
    class FakeResp:
        def __init__(self, msg):
            self.status_code = 200
            self._msg = msg
        def json(self):
            return {"choices": [{"message": self._msg}]}

    calls = [
        FakeResp({"role": "assistant", "tool_calls": [{"id": "c1", "function": {"name": "get_sales_summary", "arguments": "{}"}}]}),
        FakeResp({"role": "assistant", "content": "Gross profit is ₹60.00."}),
    ]
    with patch.object(assistant, "NVIDIA_API_KEY", "nvapi-test"), \
         patch("ai.assistant.rep_svc.profit_loss_report", return_value={"gross_profit": "60.00"}), \
         patch("ai.assistant.httpx.post", side_effect=calls):
        res = assistant.ask_store("What is my gross profit?")
        assert res["configured"] is True
        assert "60.00" in res["answer"]
        assert res["data_used"][0]["tool"] == "get_sales_summary"
