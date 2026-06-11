"""
app/db/database.py
------------------
Firebase Firestore async client — single instance for the whole app.
Uses google-cloud-firestore AsyncClient with the service account credentials
from the Firebase Admin SDK JSON file (same file used for Auth).
"""
import json
import logging
from pathlib import Path

from google.cloud import firestore as _firestore
from google.oauth2 import service_account

from app.core.config import settings

logger = logging.getLogger(__name__)

_db: _firestore.AsyncClient | None = None


async def connect_db() -> None:
    global _db
    cred_path = settings.FIREBASE_ADMIN_CREDENTIALS

    if not cred_path or not Path(cred_path).exists():
        raise RuntimeError(
            f"Firebase credentials not found at '{cred_path}'. "
            "Set FIREBASE_ADMIN_CREDENTIALS in .env"
        )

    # Read project_id from service account JSON
    with open(cred_path) as f:
        sa_info = json.load(f)
    project_id = sa_info.get("project_id")
    if not project_id:
        raise RuntimeError("project_id missing from Firebase service account JSON")

    creds = service_account.Credentials.from_service_account_file(
        cred_path,
        scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )

    _db = _firestore.AsyncClient(project=project_id, credentials=creds)
    logger.info("Firestore AsyncClient connected — project: %s", project_id)


async def close_db() -> None:
    global _db
    if _db:
        _db.close()
        logger.info("Firestore connection closed.")


async def get_db() -> _firestore.AsyncClient:
    """FastAPI dependency — yields the Firestore async client."""
    if _db is None:
        raise RuntimeError("Firestore not initialised. Call connect_db() first.")
    return _db
