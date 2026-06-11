"""
app/services/storage_service.py
---------------------------------
Firebase Storage service for uploading APK files.
Uses google-cloud-storage with the same service account credentials as Firestore.
"""
import json
import logging
import mimetypes
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)


class StorageService:
    """Handles APK uploads to Firebase Storage and returns public download URLs."""

    def __init__(self):
        self._bucket = None

    def _get_bucket(self):
        """Lazily initialise the GCS bucket client."""
        if self._bucket is not None:
            return self._bucket

        try:
            from google.cloud import storage as gcs
            from google.oauth2 import service_account as sa

            cred_path = settings.FIREBASE_ADMIN_CREDENTIALS
            if not cred_path or not Path(cred_path).exists():
                raise RuntimeError(
                    f"Firebase credentials not found at '{cred_path}'."
                )

            with open(cred_path) as f:
                sa_info = json.load(f)

            project_id = sa_info.get("project_id")
            if not project_id:
                raise RuntimeError("project_id missing from service account JSON")

            # Derive bucket name from project — Firebase default pattern
            # Can be overridden via FIREBASE_STORAGE_BUCKET env var
            bucket_name = getattr(settings, "FIREBASE_STORAGE_BUCKET", None) or f"{project_id}.firebasestorage.app"

            credentials = sa.Credentials.from_service_account_info(
                sa_info,
                scopes=["https://www.googleapis.com/auth/cloud-platform"],
            )
            client = gcs.Client(project=project_id, credentials=credentials)
            self._bucket = client.bucket(bucket_name)
            logger.info("Firebase Storage client ready — bucket: %s", bucket_name)
            return self._bucket

        except ImportError:
            raise RuntimeError(
                "google-cloud-storage is not installed. "
                "Add it to requirements.txt: google-cloud-storage"
            )

    async def upload_apk(self, file_bytes: bytes, filename: str) -> str:
        """
        Upload APK bytes to Firebase Storage under apk/<filename>.
        Makes the object publicly readable and returns the download URL.
        """
        import asyncio

        bucket = self._get_bucket()
        blob_name = f"apk/{filename}"

        def _upload():
            blob = bucket.blob(blob_name)
            blob.upload_from_string(
                file_bytes,
                content_type="application/vnd.android.package-archive",
            )
            # Make it public so anyone with the URL can download
            blob.make_public()
            return blob.public_url

        # Run the blocking upload in a thread pool
        loop = asyncio.get_event_loop()
        public_url = await loop.run_in_executor(None, _upload)
        logger.info("APK uploaded: %s → %s", blob_name, public_url)
        return public_url
