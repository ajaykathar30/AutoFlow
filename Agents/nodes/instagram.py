from typing import Any, Dict, List
from Agents.state import State, PendingPublishItem
from Agents.nodes.base import (
    init_instagram, mongo_store, INSTAGRAM_IG_USER_ID, INSTAGRAM_GRAPH_API_VERSION,
    INSTAGRAM_ACCESS_TOKEN, DEFAULT_POST_LIMIT, PENDING_PUBLISH_SCAN_LIMIT
)
from Agents.nodes.helpers import persist_asset_instagram
from Agents.nodes.utils import prompt_yes_no, prompt_text, parse_selection
from utils import summarize_error, get_domain_only
import requests

def build_instagram_caption(*, category: str, title: str, merged_content: str, source_links: List[str]) -> str:
    domains = [get_domain_only(link) for link in source_links]
    domains = [d for d in domains if d]
    source_line = " | ".join(domains[:3])

    hashtags_by_category = {
        "RESULT DECLARED": "#ExamResults #StudentUpdate #EducationNews #trending #contentcreator #marketing #branding  ",
        "ADMIT CARD": "#AdmitCard #ExamAlert #StudentUpdate #trending #contentcreator #marketing #branding  ",
        "EXAM SCHEDULE": "#ExamSchedule #DateSheet #EducationNews #trending #contentcreator #marketing #branding #influencer ",
        "IMPORTANT NOTICE": "#ImportantNotice #StudentAlert #EducationNews #trending #contentcreator #marketing #branding  ",
        "JOB OPENING": "#JobOpening #Recruitment #CareerUpdate #trending #contentcreator #marketing #branding  ",
        "ANSWER KEY": "#AnswerKey #ExamUpdate #StudentAlert #trending #contentcreator #marketing #branding #influencer ",
        "MERIT LIST": "#MeritList #SelectionUpdate #EducationNews #trending #contentcreator #marketing #branding  ",
        "SCHOLARSHIP": "#Scholarship #FinancialAid #StudentSupport #trending #contentcreator #marketing #branding #influencer ",
        "ADMISSION OPEN": "#AdmissionOpen #CollegeAdmission #EducationUpdate #trending #contentcreator #marketing #branding ",
        "DEADLINE ALERT": "#DeadlineAlert #ApplyNow #StudentNotice #trending #contentcreator #marketing #branding  ",
    }

    words = (merged_content or "").split()
    summary = " ".join(words[:55]).strip() + ("..." if len(words) > 55 else "")
    hashtags = hashtags_by_category.get(category, "#EducationUpdate #StudentAlert #AutoFlow, #trending, #explore")

    lines = [f"{category}: {title}", "", summary, "", "Follow for daily education and job updates.", hashtags]
    if source_line: lines.extend(["", f"Sources: {source_line}"])
    return "\n".join(lines).strip()[:2200]

def _parse_graph_response(response: requests.Response) -> Dict[str, Any]:
    try:
        payload = response.json()
    except ValueError:
        raise RuntimeError(f"Graph API HTTP {response.status_code}: {response.text[:300]}")
    if response.status_code >= 400 or "error" in payload:
        err = payload.get("error", {})
        raise RuntimeError(f"Graph API error type={err.get('type')} code={err.get('code')} message={err.get('message')}")
    return payload

def graph_post(path: str, data: Dict[str, Any]) -> Dict[str, Any]:
    url = f"https://graph.facebook.com/{INSTAGRAM_GRAPH_API_VERSION}/{path.lstrip('/')}"
    payload = {**data, "access_token": INSTAGRAM_ACCESS_TOKEN}
    response = requests.post(url, data=payload, timeout=60)
    return _parse_graph_response(response)

def graph_get(path: str, params: Dict[str, Any]) -> Dict[str, Any]:
    url = f"https://graph.facebook.com/{INSTAGRAM_GRAPH_API_VERSION}/{path.lstrip('/')}"
    query = {**params, "access_token": INSTAGRAM_ACCESS_TOKEN}
    response = requests.get(url, params=query, timeout=60)
    return _parse_graph_response(response)

def publish_via_graph(*, cloudinary_url: str, caption: str) -> Dict[str, Any]:
    create_resp = graph_post(f"{INSTAGRAM_IG_USER_ID}/media", {"image_url": cloudinary_url, "caption": caption})
    creation_id = create_resp.get("id")
    if not creation_id: raise RuntimeError("Missing creation id from /media response")
    publish_resp = graph_post(f"{INSTAGRAM_IG_USER_ID}/media_publish", {"creation_id": creation_id})
    media_id = publish_resp.get("id")
    if not media_id: raise RuntimeError("Missing media id from /media_publish response")
    permalink = None
    try:
        media_details = graph_get(str(media_id), {"fields": "id,permalink"})
        permalink = media_details.get("permalink")
    except Exception as details_exc:
        print(f"  [instagram] Could not fetch permalink for media {media_id}: {summarize_error(details_exc)}")
    return {"creation_id": str(creation_id), "media_id": str(media_id), "permalink": permalink}

def _category_or_default(value: str | None) -> str:
    category = str(value or "").strip()
    return category if category else "IMPORTANT NOTICE"

def startup_pending_publish_queue() -> None:
    try:
        docs = mongo_store.get_pending_uploaded_assets(limit=PENDING_PUBLISH_SCAN_LIMIT)
    except Exception as exc:
        print(f"[pending] WARNING: failed to load pending cloudinary assets: {summarize_error(exc)}")
        return
    queue_by_category: Dict[str, List[PendingPublishItem]] = {}
    for doc in docs:
        title, cloudinary_url = str(doc.get("canonical_title", "")).strip(), str(doc.get("cloudinary_url", "")).strip()
        if not title or not cloudinary_url: continue
        raw_sources = doc.get("source_links", [])
        source_links = [str(link).strip() for link in raw_sources if str(link).strip()] if isinstance(raw_sources, list) else ([str(raw_sources).strip()] if raw_sources else [])
        item: PendingPublishItem = {
            "category": _category_or_default(doc.get("category")), "canonical_title": title, "cloudinary_url": cloudinary_url,
            "cloudinary_public_id": doc.get("cloudinary_public_id"), "source_links": source_links, "instagram_caption": doc.get("instagram_caption"),
        }
        queue_by_category.setdefault(item["category"], []).append(item)
    if not queue_by_category: return
    print("\n" + "=" * 50 + "\nPENDING CLOUDINARY ASSETS (NOT POSTED YET)\n" + "=" * 50)
    flat_queue, counter = [], 1
    for category in sorted(queue_by_category.keys()):
        items = queue_by_category[category]
        print(f"\n[{category}] {len(items)} item(s)")
        for item in items:
            print(f"  [{counter}] {item['canonical_title']}\n      URL: {item['cloudinary_url']}")
            flat_queue.append(item)
            counter += 1
    if not prompt_yes_no("Pending Cloudinary URLs found. Publish any now", default=False): return
    if not init_instagram(): return
    selection_text = prompt_text("Select pending item numbers (e.g. 1,3 or 1-2 or all)", default="all")
    selected_indices = parse_selection(selection_text, len(flat_queue))
    for idx in selected_indices:
        item = flat_queue[idx]
        category, title = item["category"], item["canonical_title"]
        if mongo_store.is_asset_posted(category=category, canonical_title=title): continue
        caption = str(item.get("instagram_caption") or "").strip() or build_instagram_caption(category=category, title=title, merged_content="", source_links=item.get("source_links", []))
        try:
            result = publish_via_graph(cloudinary_url=item["cloudinary_url"], caption=caption)
            print(f"  📸 Pending posted: {title} -> {result['media_id']}")
            persist_asset_instagram(category=category, canonical_title=title, caption=caption, instagram_creation_id=result["creation_id"], instagram_media_id=result["media_id"], instagram_permalink=result["permalink"], status="INSTAGRAM_POSTED", error=None)
        except Exception as exc:
            short_error = summarize_error(exc)
            print(f"  📸 Pending publish failed for '{title}': {short_error}")
            persist_asset_instagram(category=category, canonical_title=title, caption=caption, instagram_creation_id=None, instagram_media_id=None, instagram_permalink=None, status="INSTAGRAM_FAILED", error=short_error)

def publishToInstagram(state: State) -> dict:
    final_assets: Dict[str, Any] = {}
    is_instagram_ready = init_instagram()
    force_remake = bool(state.get("force_remake", False))
    post_limit = max(1, int(state.get("post_limit") or DEFAULT_POST_LIMIT))
    merged_lookup = {item.canonical_title: item for item in state.get("merged_news", [])}

    publish_candidates: List[Dict[str, Any]] = []

    for title, asset in state.get("generated_assets", {}).items():
        category, cloudinary_url = str(asset.get("category", "")).strip(), str(asset.get("cloudinary_url") or "").strip()

        if not is_instagram_ready:
            final_assets[title] = {**asset, "instagram_status": "skipped_not_configured"}
            continue

        if not cloudinary_url:
            final_assets[title] = {**asset, "instagram_status": "skipped_no_cloudinary_url"}
            persist_asset_instagram(category=category, canonical_title=title, caption=None, instagram_creation_id=None, instagram_media_id=asset.get("instagram_media_id"), instagram_permalink=asset.get("instagram_permalink"), status="INSTAGRAM_SKIPPED", error="cloudinary_url_missing")
            continue

        if not force_remake and mongo_store.is_asset_posted(category=category, canonical_title=title):
            existing = mongo_store.get_asset(category=category, canonical_title=title) or {}
            existing_media_id, existing_permalink = existing.get("instagram_media_id") or asset.get("instagram_media_id"), existing.get("instagram_permalink") or asset.get("instagram_permalink")
            final_assets[title] = {**asset, "instagram_status": "skipped_already_posted", "instagram_media_id": existing_media_id, "instagram_permalink": existing_permalink}
            persist_asset_instagram(category=category, canonical_title=title, caption=None, instagram_creation_id=None, instagram_media_id=existing_media_id, instagram_permalink=existing_permalink, status="INSTAGRAM_POSTED", error=None)
            continue

        merged_item = merged_lookup.get(title)
        caption = build_instagram_caption(category=category or "IMPORTANT NOTICE", title=title, merged_content=merged_item.merged_content if merged_item else "", source_links=merged_item.source_links if merged_item else list(asset.get("sources", [])))
        publish_candidates.append({"title": title, "category": category, "asset": asset, "cloudinary_url": cloudinary_url, "caption": caption})

    if not publish_candidates: return {"generated_assets": final_assets}

    print("\n" + "=" * 50 + "\nINSTAGRAM PUBLISH CANDIDATES\n" + "=" * 50)
    for i, candidate in enumerate(publish_candidates, 1): print(f"[{i}] [{candidate['category']}] {candidate['title']}\n    URL: {candidate['cloudinary_url']}")

    if not prompt_yes_no("Publish to Instagram now", default=False):
        for c in publish_candidates:
            final_assets[c["title"]] = {**c["asset"], "instagram_status": "skipped_user_declined_now"}
            persist_asset_instagram(category=c["category"], canonical_title=c["title"], caption=c["caption"], instagram_creation_id=None, instagram_media_id=c["asset"].get("instagram_media_id"), instagram_permalink=c["asset"].get("instagram_permalink"), status="INSTAGRAM_SKIPPED", error="user_declined_publish_now")
        return {"generated_assets": final_assets}

    selection_text = prompt_text("Select image numbers (e.g. 1,3 or 1-2 or all)", default="all")
    selected_indices = parse_selection(selection_text, len(publish_candidates))
    if len(selected_indices) > post_limit:
        print(f"[instagram] Limiting selected posts to {post_limit} as requested.")
        selected_indices = selected_indices[:post_limit]
    selected_set = set(selected_indices)

    for idx, c in enumerate(publish_candidates):
        if idx not in selected_set:
            final_assets[c["title"]] = {**c["asset"], "instagram_status": "skipped_user_not_selected"}
            persist_asset_instagram(category=c["category"], canonical_title=c["title"], caption=c["caption"], instagram_creation_id=None, instagram_media_id=c["asset"].get("instagram_media_id"), instagram_permalink=c["asset"].get("instagram_permalink"), status="INSTAGRAM_SKIPPED", error="user_not_selected")
            continue
        try:
            result = publish_via_graph(cloudinary_url=c["cloudinary_url"], caption=c["caption"])
            print(f"  📸 Instagram posted: {c['title']} -> {result['media_id']}")
            final_assets[c["title"]] = {**c["asset"], "instagram_status": "posted", "instagram_creation_id": str(result["creation_id"]), "instagram_media_id": str(result["media_id"]), "instagram_permalink": result["permalink"]}
            persist_asset_instagram(category=c["category"], canonical_title=c["title"], caption=c["caption"], instagram_creation_id=str(result["creation_id"]), instagram_media_id=str(result["media_id"]), instagram_permalink=result["permalink"], status="INSTAGRAM_POSTED", error=None)
        except Exception as exc:
            short_error = summarize_error(exc)
            print(f"  📸 Instagram publish failed for '{c['title']}': {short_error}")
            final_assets[c["title"]] = {**c["asset"], "instagram_status": f"failed: {short_error}"}
            persist_asset_instagram(category=c["category"], canonical_title=c["title"], caption=c["caption"], instagram_creation_id=None, instagram_media_id=None, instagram_permalink=None, status="INSTAGRAM_FAILED", error=short_error)

    return {"generated_assets": final_assets}
