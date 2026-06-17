from typing import Any, Dict, List
from Agents.nodes.base import mongo_store, RUN_ID, DUPLICATE_BUFFER_SIZE, DUPLICATE_TITLE_SIMILARITY
from utils import normalize_title, normalize_source_url, title_similarity, summarize_error
from Agents.state import NewsItem, MergedNews

# ─────────────────────────────────────────────
# PERSISTENCE HELPERS
# ─────────────────────────────────────────────

def persist_raw_news_items(raw_news: List[NewsItem]) -> None:
    try:
        mongo_store.upsert_raw_news([item.model_dump() for item in raw_news], run_id=RUN_ID)
    except Exception as exc:
        print(f"[mongo] WARNING: raw_news persistence failed - {summarize_error(exc)}")

def persist_merged_news_items(merged_news: List[MergedNews]) -> None:
    try:
        mongo_store.upsert_merged_news([item.model_dump() for item in merged_news], run_id=RUN_ID)
    except Exception as exc:
        print(f"[mongo] WARNING: merged_news persistence failed - {summarize_error(exc)}")

def persist_asset_item(
    *, category: str, canonical_title: str, local_path: str | None, source_links: List[str], status: str
) -> None:
    try:
        mongo_store.upsert_asset({
            "category": category, "canonical_title": canonical_title, "local_path": local_path,
            "source_links": source_links, "status": status,
        }, run_id=RUN_ID)

        merged_status: str | None = None
        if status == "saved": merged_status = "IMAGE_GENERATED"
        elif status == "skipped_already_posted": merged_status = "SKIPPED_ALREADY_POSTED"
        elif status in {"skipped_image_generation", "skipped_user_declined_generation"}: merged_status = "IMAGE_SKIPPED"
        elif status.startswith("error"): merged_status = "IMAGE_FAILED"

        if merged_status:
            mongo_store.set_merged_status(category=category, canonical_title=canonical_title, status=merged_status, run_id=RUN_ID)
    except Exception as exc:
        print(f"[mongo] WARNING: assets persistence failed - {summarize_error(exc)}")

def persist_asset_upload(
    *, category: str, canonical_title: str, cloudinary_url: str | None, cloudinary_public_id: str | None, status: str
) -> None:
    try:
        mongo_store.set_asset_upload(
            category=category, canonical_title=canonical_title, cloudinary_url=cloudinary_url,
            cloudinary_public_id=cloudinary_public_id, status=status, run_id=RUN_ID
        )
        if status == "UPLOADED":
            mongo_store.set_merged_status(category=category, canonical_title=canonical_title, status="UPLOADED", run_id=RUN_ID)
        elif status == "UPLOAD_FAILED":
            mongo_store.set_merged_status(category=category, canonical_title=canonical_title, status="UPLOAD_FAILED", run_id=RUN_ID)
    except Exception as exc:
        print(f"[mongo] WARNING: cloudinary persistence failed - {summarize_error(exc)}")

def persist_asset_instagram(
    *, category: str, canonical_title: str, caption: str | None, instagram_creation_id: str | None,
    instagram_media_id: str | None, instagram_permalink: str | None, status: str, error: str | None
) -> None:
    try:
        mongo_store.set_asset_instagram(
            category=category, canonical_title=canonical_title, caption=caption,
            instagram_creation_id=instagram_creation_id, instagram_media_id=instagram_media_id,
            instagram_permalink=instagram_permalink, status=status, error=error, run_id=RUN_ID
        )
        if status == "INSTAGRAM_POSTED":
            mongo_store.set_merged_status(category=category, canonical_title=canonical_title, status="POSTED", run_id=RUN_ID)
        elif status == "INSTAGRAM_FAILED":
            mongo_store.set_merged_status(category=category, canonical_title=canonical_title, status="POST_FAILED", run_id=RUN_ID)
    except Exception as exc:
        print(f"[mongo] WARNING: instagram persistence failed - {summarize_error(exc)}")

# ─────────────────────────────────────────────
# DEDUPLICATION HELPERS
# ─────────────────────────────────────────────

def load_recent_posted_cache() -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []
    try:
        docs.extend(mongo_store.get_recent_posted_news(limit=DUPLICATE_BUFFER_SIZE))
        docs.extend(mongo_store.get_recent_posted_assets(limit=DUPLICATE_BUFFER_SIZE))
    except Exception as exc:
        print(f"[dedupe] WARNING: failed to load posted buffer: {summarize_error(exc)}")
        docs = []

    cache: List[Dict[str, Any]] = []
    seen_keys: set[str] = set()
    for doc in docs:
        title = str(doc.get("canonical_title", "")).strip()
        if not title: continue
        key = normalize_title(title)
        if not key or key in seen_keys: continue
        seen_keys.add(key)
        category = str(doc.get("category", "")).strip()
        source_links = [normalize_source_url(link) for link in doc.get("source_links", []) if isinstance(link, str)]
        cache.append({
            "category": category, "title": title, "sources": {link for link in source_links if link},
        })

    return cache

def matches_posted_news(*, title: str, source_links: List[str], posted_cache: List[Dict[str, Any]]) -> bool:
    if not posted_cache: return False

    normalized_sources = {normalize_source_url(link) for link in source_links if link}
    normalized_sources.discard("")

    for posted in posted_cache:
        posted_title = str(posted.get("title", ""))
        posted_sources = posted.get("sources", set())
        if normalized_sources and posted_sources and (normalized_sources & posted_sources):
            return True
        if title_similarity(title, posted_title) >= DUPLICATE_TITLE_SIMILARITY:
            return True
    return False
