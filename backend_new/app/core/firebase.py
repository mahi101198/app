"""
app/core/firebase.py
--------------------
Firebase Admin SDK singleton initialisation.
Import `firebase_app` wherever you need the SDK initialised.
"""
import logging
from pathlib import Path

import firebase_admin
from firebase_admin import credentials

from app.core.config import settings

logger = logging.getLogger(__name__)

_firebase_app: firebase_admin.App | None = None


def init_firebase() -> None:
    """Initialise Firebase Admin SDK exactly once."""
    global _firebase_app
    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        return

    cred_path = settings.FIREBASE_ADMIN_CREDENTIALS
    if not cred_path or not Path(cred_path).exists():
        logger.warning(
            "Firebase Admin credentials not found at '%s'. "
            "Auth features will not work.",
            cred_path,
        )
        return

    try:
        cred = credentials.Certificate(cred_path)
        _firebase_app = firebase_admin.initialize_app(cred)
        logger.info("Firebase Admin SDK initialised successfully.")
    except Exception as exc:
        logger.error("Failed to initialise Firebase Admin SDK: %s", exc)
        raise
