from __future__ import annotations

import argparse
import os
from typing import Any, Dict
from uuid import uuid4

from dotenv import load_dotenv

from mongo_store import MongoSettings, MongoStore
from utils import summarize_error
from Agents.nodes.base import MONGO_URI, MONGO_DB_NAME, INSTAGRAM_IG_USER_ID
from Agents.nodes.instagram import graph_post, graph_get, build_instagram_caption

def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(
        description=(
            "Publish already-uploaded Cloudinary assets to Instagram using Mongo asset records "
            "(without running scraper/image generation)."
        )
    )
    parser.add_argument("--limit", type=int, default=10, help="Maximum number of assets to publish in this run.")
    parser.add_argument(
        "--include-failed",
        action="store_true",
        help="Also retry assets currently marked as INSTAGRAM_FAILED.",
    )
    args = parser.parse_args()

    if args.limit <= 0:
        raise RuntimeError("--limit must be >= 1")

    # Verify Instagram/FB user ID is configured
    if not INSTAGRAM_IG_USER_ID:
        raise RuntimeError("Missing required environment variable: INSTAGRAM_IG_USER_ID")

    run_id = os.getenv("PIPELINE_RUN_ID", uuid4().hex)

    store = MongoStore(MongoSettings(uri=MONGO_URI, db_name=MONGO_DB_NAME))
    try:
        assets_col = store.db["assets"]
        query: Dict[str, Any] = {
            "cloudinary_url": {"$exists": True, "$type": "string", "$ne": ""},
            "$or": [
                {"instagram_media_id": {"$exists": False}},
                {"instagram_media_id": None},
                {"instagram_media_id": ""},
            ],
        }
        if not args.include_failed:
            query["status"] = {"$ne": "INSTAGRAM_FAILED"}

        candidates = list(
            assets_col.find(query).sort("updated_at", 1).limit(args.limit)
        )
        if not candidates:
            print("No pending uploaded assets found to publish.")
            return

        print(f"Found {len(candidates)} pending assets to publish.")

        published = 0
        failed = 0

        for doc in candidates:
            category = str(doc.get("category", "")).strip() or "IMPORTANT NOTICE"
            canonical_title = str(doc.get("canonical_title", "")).strip()
            cloudinary_url = str(doc.get("cloudinary_url", "")).strip()
            if not canonical_title or not cloudinary_url:
                continue

            caption = str(doc.get("instagram_caption") or "").strip()
            if not caption:
                raw_sources = doc.get("source_links", [])
                source_links = [str(link).strip() for link in raw_sources if str(link).strip()] if isinstance(raw_sources, list) else ([str(raw_sources).strip()] if raw_sources else [])
                caption = build_instagram_caption(
                    category=category,
                    title=canonical_title,
                    merged_content="",
                    source_links=source_links,
                )

            print(f"\nPosting: [{category}] {canonical_title}")
            try:
                create_resp = graph_post(
                    f"{INSTAGRAM_IG_USER_ID}/media",
                    {"image_url": cloudinary_url, "caption": caption},
                )
                creation_id = create_resp.get("id")
                if not creation_id:
                    raise RuntimeError("Missing creation id from /media response")

                publish_resp = graph_post(
                    f"{INSTAGRAM_IG_USER_ID}/media_publish",
                    {"creation_id": creation_id},
                )
                media_id = publish_resp.get("id")
                if not media_id:
                    raise RuntimeError("Missing media id from /media_publish response")

                permalink = None
                try:
                    details = graph_get(
                        str(media_id),
                        {"fields": "id,permalink"},
                    )
                    permalink = details.get("permalink")
                except Exception as details_exc:
                    print(f"  Warning: permalink fetch failed: {summarize_error(details_exc)}")

                store.set_asset_instagram(
                    category=category,
                    canonical_title=canonical_title,
                    caption=caption,
                    instagram_creation_id=str(creation_id),
                    instagram_media_id=str(media_id),
                    instagram_permalink=permalink,
                    status="INSTAGRAM_POSTED",
                    error=None,
                    run_id=run_id,
                )
                store.set_merged_status(
                    category=category,
                    canonical_title=canonical_title,
                    status="POSTED",
                    run_id=run_id,
                )

                published += 1
                print(f"  Posted media_id={media_id}")
                if permalink:
                    print(f"  Permalink={permalink}")

            except Exception as exc:
                short_error = summarize_error(exc)
                failed += 1
                print(f"  Failed: {short_error}")

                store.set_asset_instagram(
                    category=category,
                    canonical_title=canonical_title,
                    caption=caption,
                    instagram_creation_id=None,
                    instagram_media_id=None,
                    instagram_permalink=None,
                    status="INSTAGRAM_FAILED",
                    error=short_error,
                    run_id=run_id,
                )
                store.set_merged_status(
                    category=category,
                    canonical_title=canonical_title,
                    status="POST_FAILED",
                    run_id=run_id,
                )

        print("\nDone.")
        print(f"Published: {published}")
        print(f"Failed   : {failed}")
    finally:
        store.close()


if __name__ == "__main__":
    main()
