"""AI extension API routes (gated by ENABLE_AI)."""

from flask import Blueprint, jsonify, request
import config
from config import AppError
from ai import agents, anomaly, assistant, basket, forecast

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


@ai_bp.before_request
def check_ai_enabled():
    """Block AI endpoints cleanly when ENABLE_AI is false."""
    if not config.ENABLE_AI:
        raise AppError("AI_DISABLED", "AI features are disabled (ENABLE_AI=false).", 503)


@ai_bp.get("/agents")
def command_center():
    """Return 5-Agent AI Command Center insights with optional survival_mode=true."""
    branch_id = request.args.get("branch_id", type=int)
    survival = request.args.get("survival_mode", "false").lower() == "true"
    return jsonify(agents.get_command_center(branch_id=branch_id, survival_mode=survival))


@ai_bp.get("/reorder-plan")
def reorder_plan():
    """Return 14-day demand forecasts, backtest MAE, and suggested reorder quantities."""
    return jsonify(forecast.get_reorder_plan(request.args.get("branch_id", type=int)))


@ai_bp.post("/reorder-plan/create-drafts")
def create_drafts():
    """Create DRAFT purchase orders from AI reorder plan (human-in-the-loop)."""
    branch_id = (request.get_json(silent=True) or {}).get("branch_id")
    if not branch_id:
        raise AppError("VALIDATION_ERROR", "'branch_id' is required.", 400)
    return jsonify(forecast.create_reorder_drafts(int(branch_id))), 201


@ai_bp.get("/slow-movers")
def slow_movers():
    """Return slow-moving items with suggested clearance discounts."""
    return jsonify(forecast.get_slow_movers(request.args.get("branch_id", type=int)))


@ai_bp.get("/anomalies")
def anomalies():
    """Return sales spike/drop and large stock adjustment alerts."""
    return jsonify(anomaly.get_anomalies())


@ai_bp.get("/basket")
def basket_suggestions():
    """Return frequently bought together suggestions for ?prod_ids=1,2."""
    raw = request.args.get("prod_ids", "")
    try:
        prod_ids = [int(x) for x in raw.split(",") if x.strip()]
    except ValueError:
        raise AppError("VALIDATION_ERROR", "'prod_ids' must be comma-separated integers.", 400)
    return jsonify(basket.suggest_for_cart(prod_ids))


@ai_bp.post("/ask")
def ask():
    """Ask the read-only store assistant a question."""
    q = (request.get_json(silent=True) or {}).get("question", "")
    return jsonify(assistant.ask_store(q))
