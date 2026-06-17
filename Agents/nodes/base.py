import os
import cloudinary.uploader
from langchain_google_genai import ChatGoogleGenerativeAI
from config import (
    GOOGLE_API_KEY, GEMINI_TEXT_MODEL, GEMINI_IMAGE_MODEL,
    MONGO_URI, MONGO_DB_NAME, RUN_ID,
    DUPLICATE_BUFFER_SIZE, DUPLICATE_TITLE_SIMILARITY,
    ENABLE_IMAGE_GENERATION, ENABLE_CLOUDINARY_UPLOAD,
    CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET,
    CLOUDINARY_FOLDER, CLOUDINARY_UPLOAD_PRESET,
    ENABLE_INSTAGRAM_PUBLISH, INSTAGRAM_ACCESS_TOKEN, INSTAGRAM_IG_USER_ID, INSTAGRAM_GRAPH_API_VERSION,
    DEFAULT_SCRAPE_TOPICS, SCRAPER_MAX_LINKS_PER_TOPIC, SCRAPER_HEADLESS,
    DEFAULT_POST_LIMIT, PENDING_PUBLISH_SCAN_LIMIT
)
from mongo_store import MongoSettings, MongoStore

# ─────────────────────────────────────────────
# INITIALIZATION
# ─────────────────────────────────────────────

mongo_store = MongoStore(MongoSettings(uri=MONGO_URI, db_name=MONGO_DB_NAME))

llm = ChatGoogleGenerativeAI(
    model=GEMINI_TEXT_MODEL,
    temperature=0.3,
    google_api_key=GOOGLE_API_KEY or None,
)

image_llm = ChatGoogleGenerativeAI(
    model=GEMINI_IMAGE_MODEL,
    temperature=0.3,
    google_api_key=GOOGLE_API_KEY or None,
)

def init_persistence() -> None:
    try:
        mongo_store.ensure_indexes()
        mongo_store.backfill_instagram_posted_flags()
        print(f"[mongo] Connected: {MONGO_DB_NAME}")
    except Exception as exc:
        from utils import summarize_error
        print(f"[mongo] WARNING: persistence unavailable - {summarize_error(exc)}")

def init_cloudinary() -> bool:
    if not ENABLE_CLOUDINARY_UPLOAD:
        print("[cloudinary] Upload disabled (ENABLE_CLOUDINARY_UPLOAD=false)")
        return False
    if not (CLOUDINARY_CLOUD_NAME and CLOUDINARY_API_KEY and CLOUDINARY_API_SECRET):
        print("[cloudinary] Upload disabled (missing Cloudinary credentials)")
        return False
    cloudinary.config(
        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET,
        secure=True,
    )
    print(f"[cloudinary] Configured for cloud '{CLOUDINARY_CLOUD_NAME}'")
    return True

def init_instagram() -> bool:
    if not ENABLE_INSTAGRAM_PUBLISH:
        print("[instagram] Publish disabled (ENABLE_INSTAGRAM_PUBLISH=false)")
        return False
    if not INSTAGRAM_ACCESS_TOKEN or not INSTAGRAM_IG_USER_ID:
        print("[instagram] Publish disabled (missing access token or IG user id)")
        return False
    print(f"[instagram] Configured for IG user '{INSTAGRAM_IG_USER_ID}'")
    return True
