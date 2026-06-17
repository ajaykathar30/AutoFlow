from typing import Any, Dict, List
from Agents.state import State, MergedNews
from Agents.nodes.base import image_llm, mongo_store, ENABLE_IMAGE_GENERATION, RUN_ID
from Agents.nodes.helpers import load_recent_posted_cache, matches_posted_news, persist_asset_item
from Agents.nodes.utils import prompt_yes_no, prompt_text, parse_selection
from constants import CATEGORY_THEMES
from utils import pick_dark_gradient_style, save_base64_as_image, get_image_base64, summarize_error
from prompts import image_prompt

def storeImages(state: State) -> dict:
    new_assets: Dict[str, Any] = {}
    merged_news = state.get("merged_news", [])
    force_remake = bool(state.get("force_remake", False))

    if not merged_news: return {"generated_assets": new_assets}

    if not ENABLE_IMAGE_GENERATION:
        print("[image] Skipped image generation (ENABLE_IMAGE_GENERATION=false)")
        for item in merged_news:
            new_assets[item.canonical_title] = {"category": item.category, "local_path": None, "sources": item.source_links, "status": "skipped_image_generation"}
            persist_asset_item(category=item.category, canonical_title=item.canonical_title, local_path=None, source_links=item.source_links, status="skipped_image_generation")
        return {"generated_assets": new_assets}

    posted_cache = [] if force_remake else load_recent_posted_cache()
    items_to_generate: List[tuple[int, MergedNews]] = []

    for idx, item in enumerate(merged_news):
        already_posted = False
        if not force_remake:
            already_posted = mongo_store.is_asset_posted(category=item.category, canonical_title=item.canonical_title) or \
                             matches_posted_news(title=item.canonical_title, source_links=item.source_links, posted_cache=posted_cache)
        if already_posted:
            existing = mongo_store.get_asset(category=item.category, canonical_title=item.canonical_title) or {}
            print(f"\n🖼  Skipping image (already posted): [{item.category}] {item.canonical_title}")
            new_assets[item.canonical_title] = {
                "category": item.category, "local_path": existing.get("local_path"), "sources": item.source_links, "status": "skipped_already_posted",
                "cloudinary_url": existing.get("cloudinary_url"), "cloudinary_public_id": existing.get("cloudinary_public_id"),
                "instagram_media_id": existing.get("instagram_media_id"), "instagram_permalink": existing.get("instagram_permalink"),
            }
            persist_asset_item(category=item.category, canonical_title=item.canonical_title, local_path=existing.get("local_path"), source_links=item.source_links, status="skipped_already_posted")
            continue
        items_to_generate.append((idx, item))

    if not items_to_generate:
        print("[image] No fresh non-posted stories available for image generation.")
        return {"generated_assets": new_assets}

    print("\n" + "=" * 50 + "\nFRESH STORIES (NOT POSTED) - READY FOR IMAGE GENERATION\n" + "=" * 50)
    for i, (_, item) in enumerate(items_to_generate, 1): print(f"[{i}] [{item.category}] {item.canonical_title}")

    if not prompt_yes_no("Generate images for these fresh stories now", default=False):
        for _, item in items_to_generate:
            new_assets[item.canonical_title] = {"category": item.category, "local_path": None, "sources": item.source_links, "status": "skipped_user_declined_generation"}
            persist_asset_item(category=item.category, canonical_title=item.canonical_title, local_path=None, source_links=item.source_links, status="skipped_user_declined_generation")
        print("[image] Generation skipped by user.")
        return {"generated_assets": new_assets}

    selection_text = prompt_text("Select story numbers (e.g. 1,3 or 1-2 or all)", default="all")
    selected_indices = parse_selection(selection_text, len(items_to_generate))
    selected_set = set(selected_indices)

    for position, (idx, item) in enumerate(items_to_generate):
        if position not in selected_set:
            new_assets[item.canonical_title] = {"category": item.category, "local_path": None, "sources": item.source_links, "status": "skipped_user_declined_generation"}
            persist_asset_item(category=item.category, canonical_title=item.canonical_title, local_path=None, source_links=item.source_links, status="skipped_user_declined_generation")
            continue

        print(f"\n🖼  Generating image for: [{item.category}] {item.canonical_title}")
        dark_gradient_style = pick_dark_gradient_style(item.canonical_title, item.category, idx)
        formatted_image_prompt = image_prompt.format(
            category=item.category, title=item.canonical_title, content=item.merged_content,
            sources=", ".join(item.source_links), category_themes=CATEGORY_THEMES, dark_gradient_style=dark_gradient_style
        )

        try:
            response = image_llm.invoke(formatted_image_prompt)
            base64_data = get_image_base64(response)
            filename_key = f"{item.category}_{item.canonical_title}"
            path_on_disk = save_base64_as_image(base64_data, filename_key)

            new_assets[item.canonical_title] = {"category": item.category, "local_path": path_on_disk, "sources": item.source_links, "status": "saved"}
            persist_asset_item(category=item.category, canonical_title=item.canonical_title, local_path=path_on_disk, source_links=item.source_links, status="saved")
        except Exception as exc:
            short_error = summarize_error(exc)
            print(f"  ✗ Failed for '{item.canonical_title}': {short_error}")
            new_assets[item.canonical_title] = {"category": item.category, "local_path": None, "sources": item.source_links, "status": f"error: {short_error}"}
            persist_asset_item(category=item.category, canonical_title=item.canonical_title, local_path=None, source_links=item.source_links, status=f"error: {short_error}")

    return {"generated_assets": new_assets}
