import base64
import os
import re
from urllib.parse import urlparse
from langchain_core.messages import AIMessage
from config import  RUN_ID
from constants import DARK_GRADIENT_VARIANTS

def summarize_error(error: Exception, limit: int = 300) -> str:
    compact = re.sub(r"\s+", " ", str(error)).strip()
    return compact[:limit]

def normalize_title(value: str) -> str:
    lowered = value.lower().strip()
    lowered = re.sub(r"[^a-z0-9\s]", " ", lowered)
    return re.sub(r"\s+", " ", lowered).strip()

def title_tokens(value: str) -> set[str]:
    norm = normalize_title(value)
    return {token for token in norm.split() if len(token) > 2}

def title_similarity(a: str, b: str) -> float:
    tokens_a = title_tokens(a)
    tokens_b = title_tokens(b)
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)

def normalize_source_url(url: str) -> str:
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return ""
    host = parsed.netloc.lower().strip()
    path = parsed.path.rstrip("/").strip().lower()
    if host.startswith("www."):
        host = host[4:]
    return f"{host}{path}"

def get_domain_only(url: str) -> str:
    try:
        parsed = urlparse(url.strip())
        host = parsed.netloc.lower().strip()
        if host.startswith("www."):
            host = host[4:]
        return host
    except Exception:
        return ""

def pick_dark_gradient_style(title: str, category: str, index: int) -> str:
    key = f"{RUN_ID}|{category}|{title}|{index}"
    pos = abs(hash(key)) % len(DARK_GRADIENT_VARIANTS)
    return DARK_GRADIENT_VARIANTS[pos]

def get_image_base64(response: AIMessage) -> str:
    image_block = next(
        block for block in response.content if isinstance(block, dict) and block.get("image_url")
    )
    url = image_block["image_url"].get("url", "")
    return url.split(",")[-1]

def save_base64_as_image(base64_str: str, title: str, folder: str = "output_images") -> str:
    os.makedirs(folder, exist_ok=True)
    safe_name = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")
    file_path = os.path.join(folder, f"{safe_name}.png")

    if "," in base64_str:
        base64_str = base64_str.split(",", 1)[1]

    image_data = base64.b64decode(base64_str)
    with open(file_path, "wb") as f:
        f.write(image_data)
    return file_path
