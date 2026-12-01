"""Flask application entry point."""

from flask import Flask, jsonify
from flask_cors import CORS
from config import CORS_ORIGIN, ENABLE_AI, get_supabase_client

app = Flask(__name__)
CORS(app, origins=[CORS_ORIGIN])


@app.get("/api/health")
def health():
    """Verify API and Supabase configuration status."""
    client = get_supabase_client()
    return jsonify({
        "status": "ok",
        "supabase_configured": client is not None,
        "ai_enabled": ENABLE_AI,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)
