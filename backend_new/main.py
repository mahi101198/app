"""
main.py  (project root entry point)
-------------------------------------
Run with:  uvicorn main:app --reload
"""
from app.main import app  # noqa: F401 — re-export for uvicorn
