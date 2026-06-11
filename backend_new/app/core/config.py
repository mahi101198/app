"""
app/core/config.py
------------------
Centralised configuration using Pydantic Settings.
All environment variables are validated and typed here.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────────────────────
    APP_NAME: str = "DairyBook API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # ── Firebase (Auth + Firestore) ───────────────────────────────────────────
    FIREBASE_ADMIN_CREDENTIALS: str = ""
    FIREBASE_STORAGE_BUCKET: str = ""  # e.g. dairybook-42e1f.firebasestorage.app

    # ── Razorpay ──────────────────────────────────────────────────────────────
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""

    # ── Email (Resend) ────────────────────────────────────────────────────────
    RESEND_API_KEY: str = ""
    SENDER_EMAIL: str = "onboarding@resend.dev"

    # ── CORS ──────────────────────────────────────────────────────────────────
    CORS_ORIGINS: str = "*"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


# Singleton instance — import this everywhere
settings = Settings()
