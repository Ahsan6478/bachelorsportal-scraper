"""Configuration loaded from environment variables."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- Proxy ---
PROXY_USERNAME = os.getenv("PROXY_USERNAME", "")
PROXY_PASSWORD = os.getenv("PROXY_PASSWORD", "")
PROXY_SERVER = os.getenv("PROXY_SERVER", "us.smartproxy.com")
PROXY_PORT_START = int(os.getenv("PROXY_PORT_START", "10000"))
PROXY_PORT_END = int(os.getenv("PROXY_PORT_END", "10099"))

# --- API ---
PRTL_API_TOKEN = os.getenv("PRTL_API_TOKEN", "")

# --- Scraper ---
SEARCH_PAGE_SIZE = int(os.getenv("SEARCH_PAGE_SIZE", "100"))
ID_FETCH_THREADS = int(os.getenv("ID_FETCH_THREADS", "10"))
DETAIL_FETCH_THREADS = int(os.getenv("DETAIL_FETCH_THREADS", "30"))
REQUEST_DELAY = int(os.getenv("REQUEST_DELAY", "2"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "10"))

# --- Paths ---
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
PAYLOAD_FILE = BASE_DIR / "payload_bachelors.json"

# --- Validation ---
_missing = []
if not PROXY_USERNAME:
    _missing.append("PROXY_USERNAME")
if not PROXY_PASSWORD:
    _missing.append("PROXY_PASSWORD")
if not PRTL_API_TOKEN:
    _missing.append("PRTL_API_TOKEN")

if _missing:
    print(f"ERROR: Missing required env vars: {', '.join(_missing)}")
    print("Copy .env.example to .env and fill in your credentials.")
    sys.exit(1)
