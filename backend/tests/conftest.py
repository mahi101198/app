import os
import pytest
import requests
from dotenv import load_dotenv
from pathlib import Path

# Load frontend .env to get REACT_APP_BACKEND_URL (public URL)
load_dotenv(Path(__file__).resolve().parents[2] / "frontend" / ".env")

# Try public URL first; fall back to localhost if preview routing is broken
import requests as _req
_PUB = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
_LOCAL = "http://localhost:8001"
def _resolve_base():
    if _PUB:
        try:
            r = _req.get(f"{_PUB}/api/health", timeout=5)
            if r.status_code == 200:
                return _PUB
        except Exception:
            pass
    return _LOCAL
BASE_URL = _resolve_base()


@pytest.fixture(scope="session")
def base_url():
    assert BASE_URL, "REACT_APP_BACKEND_URL is not set"
    return BASE_URL


@pytest.fixture(scope="session")
def api_client():
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session
