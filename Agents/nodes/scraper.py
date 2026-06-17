from typing import List
from Agents.state import State, NewsItem
from Agents.nodes.base import DEFAULT_SCRAPE_TOPICS, SCRAPER_MAX_LINKS_PER_TOPIC, SCRAPER_HEADLESS
from Agents.nodes.helpers import load_recent_posted_cache, matches_posted_news, persist_raw_news_items
from scraper import run as scraper_run

def run_scraper(state: State) -> dict:
    scrape_topics = max(1, int(state.get("scrape_topics") or DEFAULT_SCRAPE_TOPICS))
    force_remake = bool(state.get("force_remake", False))

    print(f"[scraper] topics={scrape_topics}, links/topic={SCRAPER_MAX_LINKS_PER_TOPIC}, headless={SCRAPER_HEADLESS}")
    data = scraper_run(max_topics=scrape_topics, max_links_per_topic=SCRAPER_MAX_LINKS_PER_TOPIC, headless=SCRAPER_HEADLESS)

    raw_news: List[NewsItem] = [
        NewsItem(link=item["source"], heading=item["heading"], content=item["content"])
        for item in data
    ]

    if not force_remake:
        posted_cache = load_recent_posted_cache()
        filtered: List[NewsItem] = []
        skipped = 0
        for item in raw_news:
            if matches_posted_news(title=item.heading, source_links=[item.link], posted_cache=posted_cache):
                skipped += 1
                continue
            filtered.append(item)
        raw_news = filtered
        if skipped: print(f"[dedupe] Skipped {skipped} raw items already posted earlier.")

    persist_raw_news_items(raw_news)
    return {"raw_news_items": raw_news}
