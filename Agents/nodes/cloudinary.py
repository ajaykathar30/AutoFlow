import cloudinary.uploader
from typing import Any, Dict
from Agents.state import State
from Agents.nodes.base import init_cloudinary, CLOUDINARY_FOLDER, CLOUDINARY_UPLOAD_PRESET
from Agents.nodes.helpers import persist_asset_upload
from utils import summarize_error

def uploadToCloudinary(state: State) -> dict:
    uploaded_assets: Dict[str, Any] = {}
    is_cloudinary_ready = init_cloudinary()

    for title, asset in state.get("generated_assets", {}).items():
        category = str(asset.get("category", "")).strip()
        local_path, status = asset.get("local_path"), str(asset.get("status", "")).strip()

        if not is_cloudinary_ready:
            uploaded_assets[title] = {**asset, "status": "upload_skipped_cloudinary_not_configured"}
            persist_asset_upload(category=category, canonical_title=title, cloudinary_url=asset.get("cloudinary_url"), cloudinary_public_id=asset.get("cloudinary_public_id"), status="UPLOAD_SKIPPED")
            continue

        if status != "saved" or not local_path:
            uploaded_assets[title] = {**asset, "status": "upload_skipped_no_new_local_asset"}
            persist_asset_upload(category=category, canonical_title=title, cloudinary_url=asset.get("cloudinary_url"), cloudinary_public_id=asset.get("cloudinary_public_id"), status="UPLOAD_SKIPPED")
            continue

        try:
            upload_kwargs: Dict[str, Any] = {"folder": CLOUDINARY_FOLDER}
            if CLOUDINARY_UPLOAD_PRESET: upload_kwargs["upload_preset"] = CLOUDINARY_UPLOAD_PRESET
            
            response = cloudinary.uploader.upload(local_path, **upload_kwargs)
            cloudinary_url, cloudinary_public_id = response.get("secure_url"), response.get("public_id")

            uploaded_assets[title] = {**asset, "cloudinary_url": cloudinary_url, "cloudinary_public_id": cloudinary_public_id, "status": "uploaded"}
            print(f"  ☁ Uploaded: {title} -> {cloudinary_public_id}")
            persist_asset_upload(category=category, canonical_title=title, cloudinary_url=cloudinary_url, cloudinary_public_id=cloudinary_public_id, status="UPLOADED")
        except Exception as exc:
            short_error = summarize_error(exc)
            uploaded_assets[title] = {**asset, "cloudinary_url": None, "cloudinary_public_id": None, "status": f"upload_error: {short_error}"}
            print(f"  ☁ Upload failed for '{title}': {short_error}")
            persist_asset_upload(category=category, canonical_title=title, cloudinary_url=None, cloudinary_public_id=None, status="UPLOAD_FAILED")

    return {"generated_assets": uploaded_assets}
