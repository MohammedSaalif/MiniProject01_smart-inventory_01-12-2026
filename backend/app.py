"""Flask application entry point, auth guard, error handlers, and routes."""

from flask import Flask, g, jsonify, request
from flask_cors import CORS
from postgrest.exceptions import APIError
import dao
from config import AppError, CORS_ORIGIN, ENABLE_AI, get_supabase_client
from routes.inventory import inventory_bp
from routes.sales import sales_bp
from routes.reports import reports_bp
from routes.ai import ai_bp

app = Flask(__name__)
CORS(app, origins=[CORS_ORIGIN])

PUBLIC_PATHS = {"/api/health", "/api/auth/login"}


@app.before_request
def require_auth():
    """Require a valid Supabase Bearer token for all protected /api routes."""
    if request.method == "OPTIONS" or not request.path.startswith("/api"):
        return None
    if request.path in PUBLIC_PATHS:
        return None
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "UNAUTHORIZED", "message": "Missing Bearer token."}), 401
    token = auth_header.split(" ", 1)[1].strip()
    try:
        g.user = dao.auth_get_user(token)
    except AppError as e:
        return jsonify({"error": e.code, "message": e.message}), e.status_code
    except Exception:
        return jsonify({"error": "UNAUTHORIZED", "message": "Invalid or expired token."}), 401
    return None


@app.errorhandler(AppError)
def handle_app_error(err: AppError):
    """Return structured JSON for domain/validation errors."""
    return jsonify({"error": err.code, "message": err.message}), err.status_code


@app.errorhandler(APIError)
def handle_db_error(err: APIError):
    """Map Supabase/Postgres errors to clean JSON responses."""
    msg = err.message or "Database error."
    if err.code == "23505":
        return jsonify({"error": "CONFLICT", "message": "Duplicate record already exists."}), 409
    if err.code == "23503":
        return jsonify({"error": "CONFLICT", "message": "Referenced record not found or in use."}), 409
    return jsonify({"error": "DB_ERROR", "message": msg}), 400


@app.errorhandler(404)
def handle_404(_err):
    """Return JSON for unknown endpoints."""
    return jsonify({"error": "NOT_FOUND", "message": "Endpoint not found."}), 404


@app.errorhandler(500)
def handle_500(_err):
    """Return JSON for unexpected server errors."""
    return jsonify({"error": "INTERNAL_ERROR", "message": "Unexpected server error."}), 500


@app.get("/api/health")
def health():
    """Verify API and Supabase configuration status."""
    client = get_supabase_client()
    return jsonify({
        "status": "ok",
        "supabase_configured": client is not None,
        "ai_enabled": ENABLE_AI,
    })


@app.post("/api/auth/login")
def login():
    """Authenticate manager via Supabase Auth email+password."""
    body = request.get_json(silent=True) or {}
    email = str(body.get("email", "")).strip()
    password = str(body.get("password", ""))
    if not email or not password:
        raise AppError("VALIDATION_ERROR", "Email and password are required.", 400)
    try:
        return jsonify(dao.auth_sign_in(email, password))
    except AppError:
        raise
    except Exception:
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", 401)


@app.get("/api/auth/me")
def me():
    """Return currently authenticated user."""
    return jsonify({"user": g.user})


app.register_blueprint(inventory_bp)
app.register_blueprint(sales_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(ai_bp)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
