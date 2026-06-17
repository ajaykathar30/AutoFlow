from Agents.graph import app
from Agents.nodes import (
    init_persistence, startup_pending_publish_queue,
    prompt_int, prompt_yes_no, mongo_store
)
from config import (
    DEFAULT_SCRAPE_TOPICS, DEFAULT_POST_LIMIT,
    DUPLICATE_BUFFER_SIZE, DUPLICATE_TITLE_SIMILARITY
)

def run_app() -> None:
    # 1. Initialize Persistence Layer and Pending Queue
    init_persistence()
    startup_pending_publish_queue()

    # 2. Capture User Input (CLI Interface)
    scrape_topics = prompt_int(
        "How many trending topics to scrape this run",
        default=DEFAULT_SCRAPE_TOPICS,
        min_value=1,
        max_value=20,
    )
    post_limit = prompt_int(
        "How many posts max to push to Instagram this run",
        default=DEFAULT_POST_LIMIT,
        min_value=1,
        max_value=20,
    )
    force_remake = prompt_yes_no(
        "Remake mode (allow already posted news to regenerate/repost)",
        default=False,
    )

    print(
        "\n[run] "
        f"topics={scrape_topics}, post_limit={post_limit}, force_remake={force_remake}, "
        f"duplicate_buffer={DUPLICATE_BUFFER_SIZE}, similarity={DUPLICATE_TITLE_SIMILARITY}"
    )

    try:
        # 3. Execute the LangGraph Workflow
        final_state = app.invoke(
            {
                "merged_news": [],
                "raw_news_items": [],
                "generated_assets": {},
                "scrape_topics": scrape_topics,
                "post_limit": post_limit,
                "force_remake": force_remake,
            }
        )

        # 4. Display Merged News Results
        print("\n" + "=" * 50)
        print("MERGED NEWS RESULTS")
        print("=" * 50)

        if not final_state.get("merged_news"):
            print("No relevant new news found.")
        else:
            for i, news in enumerate(final_state["merged_news"], 1):
                print(f"\n[{i}] CATEGORY : {news.category}")
                print(f"    TITLE    : {news.canonical_title}")
                print(f"    SUMMARY  : {news.merged_content[:120]}...")
                print(f"    SOURCES  : {', '.join(news.source_links)}")

        # 5. Display Asset Generation & Upload Results
        print("\n" + "=" * 50)
        print("GENERATED ASSETS")
        print("=" * 50)

        for title, asset in final_state.get("generated_assets", {}).items():
            print(f"\n  [{asset.get('category', '')}] {title}")
            print(f"  Status : {asset.get('status')}")
            print(f"  Path   : {asset.get('local_path')}")
            if asset.get("cloudinary_url"):
                print(f"  URL    : {asset.get('cloudinary_url')}")
                print(f"  PubID  : {asset.get('cloudinary_public_id')}")
            if asset.get("instagram_status"):
                print(f"  IG     : {asset.get('instagram_status')}")
            if asset.get("instagram_media_id"):
                print(f"  IG_ID  : {asset.get('instagram_media_id')}")
            if asset.get("instagram_permalink"):
                print(f"  IG_URL : {asset.get('instagram_permalink')}")

    finally:
        # 6. Graceful Shutdown
        mongo_store.close()

if __name__ == "__main__":
    run_app()
