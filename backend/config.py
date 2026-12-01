"""Application configuration and Supabase client setup."""

import os
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
TAX_RATE = Decimal(os.getenv("TAX_RATE", "0.05"))
ENABLE_AI = os.getenv("ENABLE_AI", "true").lower() == "true"
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()
CORS_ORIGIN = os.getenv("CORS_ORIGIN", "http://localhost:5173")


def get_supabase_client():
    """Return a configured Supabase client, or None if credentials are missing."""
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        return None
    from supabase import create_client
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
