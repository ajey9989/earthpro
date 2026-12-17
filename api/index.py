"""Vercel entry point: serves the FastAPI app from one serverless function."""
import ctypes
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

# rasterio's wheel needs libexpat, which the runtime lacks; the build step copies it here.
if (expat := ROOT / "syslib" / "libexpat.so.1").exists():
    ctypes.CDLL(str(expat), mode=ctypes.RTLD_GLOBAL)

from app.main import app  # noqa: E402, F401
