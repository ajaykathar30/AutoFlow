import json
from typing import List
from langchain_core.messages import HumanMessage, SystemMessage
from Agents.state import State, MergedNews, NewsList
from Agents.nodes.base import llm, mongo_store, RUN_ID
from Agents.nodes.helpers import load_recent_posted_cache, matches_posted_news, persist_merged_news_items
from constants import CATEGORIES
from utils import normalize_title, summarize_error
from prompts import merge_prompt

def mergeNews(state: State) -> dict:
    if not state.get("raw_news_items"):
        print("[merge] No raw news available after dedupe.")
        return {"merged_news": []}

    merger = llm.with_structured_output(NewsList)
    formatted_prompt = merge_prompt.format(categories=CATEGORIES)
    raw_data_string = json.dumps([item.model_dump() for item in state["raw_news_items"]])

    result = merger.invoke([
        SystemMessage(content=formatted_prompt),
        HumanMessage(content=f"Raw Data: {raw_data_string}"),
    ])

    merged_items: List[MergedNews] = []
    seen_keys: set[str] = set()
    for item in result.news:
        key = f"{item.category.lower()}|{normalize_title(item.canonical_title)}"
        if key in seen_keys: continue
        seen_keys.add(key)
        merged_items.append(item)

    force_remake = bool(state.get("force_remake", False))
    if not force_remake:
        posted_cache = load_recent_posted_cache()
        filtered_items: List[MergedNews] = []
        skipped = 0
        for item in merged_items:
            if matches_posted_news(title=item.canonical_title, source_links=item.source_links, posted_cache=posted_cache):
                skipped += 1
                mongo_store.set_merged_status(category=item.category, canonical_title=item.canonical_title, status="SKIPPED_ALREADY_POSTED", run_id=RUN_ID)
                continue
            filtered_items.append(item)
        merged_items = filtered_items
        if skipped: print(f"[dedupe] Skipped {skipped} merged stories already posted earlier.")

    persist_merged_news_items(merged_items)
    return {"merged_news": merged_items}
