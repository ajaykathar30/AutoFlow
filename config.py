import os
import re
from uuid import uuid4
from dotenv import load_dotenv

load_dotenv()

# unique id 
RUN_ID = uuid4().hex

# ─────────────────────────────────────────────
# ENV HELPERS
# ─────────────────────────────────────────────

def int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value > 0 else default

def float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return value if 0 <= value <= 1 else default

def bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "y", "on"}

# ─────────────────────────────────────────────
# DATABASE & LLM CONFIG
# ─────────────────────────────────────────────

MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGODB_DB_NAME", "autoflow")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_TEXT_MODEL = os.getenv("GEMINI_TEXT_MODEL", "gemini-2.5-flash")
GEMINI_IMAGE_MODEL = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
ENABLE_IMAGE_GENERATION = bool_env("ENABLE_IMAGE_GENERATION", True)

# ─────────────────────────────────────────────
# CLOUDINARY CONFIG
# ─────────────────────────────────────────────

ENABLE_CLOUDINARY_UPLOAD = bool_env("ENABLE_CLOUDINARY_UPLOAD", True)
CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY", "").strip()
CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET", "").strip()
CLOUDINARY_UPLOAD_PRESET = os.getenv("CLOUDINARY_UPLOAD_PRESET", "").strip()
CLOUDINARY_FOLDER = os.getenv("CLOUDINARY_FOLDER", "autoflow/generated").strip()

# ─────────────────────────────────────────────
# INSTAGRAM CONFIG
# ─────────────────────────────────────────────

ENABLE_INSTAGRAM_PUBLISH = bool_env("ENABLE_INSTAGRAM_PUBLISH", True)
INSTAGRAM_ACCESS_TOKEN = os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
INSTAGRAM_IG_USER_ID = os.getenv("INSTAGRAM_IG_USER_ID", "").strip()
INSTAGRAM_GRAPH_API_VERSION = os.getenv("INSTAGRAM_GRAPH_API_VERSION", "v25.0").strip() or "v25.0"

# ─────────────────────────────────────────────
# PIPELINE TUNING
# ─────────────────────────────────────────────

DEFAULT_SCRAPE_TOPICS = int_env("DEFAULT_SCRAPE_TOPICS", 3)
DEFAULT_POST_LIMIT = int_env("DEFAULT_POST_LIMIT", 1)
SCRAPER_MAX_LINKS_PER_TOPIC = int_env("SCRAPER_MAX_LINKS_PER_TOPIC", 3)
SCRAPER_HEADLESS = bool_env("SCRAPER_HEADLESS", False)
DUPLICATE_BUFFER_SIZE = int_env("DUPLICATE_BUFFER_SIZE", 300)
DUPLICATE_TITLE_SIMILARITY = float_env("DUPLICATE_TITLE_SIMILARITY", 0.40)
PENDING_PUBLISH_SCAN_LIMIT = int_env("PENDING_PUBLISH_SCAN_LIMIT", 200)

