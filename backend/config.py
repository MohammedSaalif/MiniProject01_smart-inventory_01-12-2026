"""Application configuration, shared error type, and Supabase client."""

import os
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
TAX_RATE = Decimal(os.getenv("TAX_RATE", "0.05"))
ENABLE_AI = os.getenv("ENABLE_AI", "true").lower() == "true"
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "").strip()
CORS_ORIGIN = os.getenv("CORS_ORIGIN", "http://localhost:5173")

_client = None


class AppError(Exception):
    """Domain/validation error mapped to a structured JSON HTTP response."""

    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def get_supabase_client():
    """Return a cached Supabase client using the service-role key, or None."""
    global _client
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        return None
    if _client is None:
        from supabase import create_client
        _client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
    return _client


def get_auth_client():
    """Return a fresh Supabase client for auth calls so the DB client's service_role header is never overwritten."""
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        return None
    from supabase import create_client
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)
