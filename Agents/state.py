from typing import Annotated, Any, Dict, List, TypedDict
from pydantic import BaseModel, Field

# ─────────────────────────────────────────────
# STATE MODELS
# ─────────────────────────────────────────────

class NewsItem(BaseModel):
    link: str
    heading: str
    content: str

class MergedNews(BaseModel):
    category: str
    canonical_title: str
    merged_content: str
    source_links: List[str]

class NewsList(BaseModel):
    news: List[MergedNews] = Field(description="A list of merged and summarized news objects")

def merge_dicts(existing: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    return {**existing, **new}

class State(TypedDict):
    raw_news_items: List[NewsItem]
    merged_news: List[MergedNews]
    generated_assets: Annotated[Dict[str, Any], merge_dicts]
    scrape_topics: int
    post_limit: int
    force_remake: bool

class PendingPublishItem(TypedDict):
    category: str
    canonical_title: str
    cloudinary_url: str
    cloudinary_public_id: str | None
    source_links: List[str]
    instagram_caption: str | None
