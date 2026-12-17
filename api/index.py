"""Vercel entry point: serves the FastAPI app from one serverless function."""
import os
import sys
from pathlib import Path

import certifi

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]

# Serverless functions freeze after responding and only /tmp is writable.
os.environ.setdefault("TASK_MODE", "request")
os.environ.setdefault("ENVIRONMENT", "production")
os.environ.setdefault("ARTIFACT_DIR", "/tmp/artifacts")
os.environ.setdefault("CURL_CA_BUNDLE", certifi.where())  # GDAL reads imagery over HTTPS

from app.main import app  # noqa: E402, F401
