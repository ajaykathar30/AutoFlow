# 🤖 AutoFlow

AutoFlow is an autonomous AI agentic pipeline designed to scrape, synthesize, and publish educational and career updates. Built with **LangGraph** and powered by **Google Gemini**, the system turns raw web data into stunning modern social media news cards and automatically posts them to Instagram.

---

## ✨ Key Features

*   **🌐 Autonomous Scraper:** Dynamically crawls and scrapes educational, exam, and job news.
*   **🧠 AI Merger & Deduplicator:** Merges related articles and filters out duplicates using fuzzy Jaccard similarity.
*   **🎨 Card Generator:** Uses Gemini to dynamically generate visual assets (1080x1080px) with custom dark gradient themes tailored to the category.
*   **☁️ Cloudinary Upload:** Uploads generated images to Cloudinary with secure URL generation.
*   **📸 Instagram Publisher:** Uses Meta Graph API to automatically publish posts with context-rich captions, hashtags, and source domains.
*   **💾 Robust MongoDB State:** Tracks every state of the pipeline (Scraped, Merged, Generated, Uploaded, Posted) to handle failures elegantly and prevent reposting.

---

## 📂 Project Structure

The project has been refactored into a highly modular package:

```text
AutoFlow/
├── main.py                     # CLI Entrypoint to run the LangGraph workflow
├── publish_pending_instagram.py # Utility to recover/publish pending assets
├── config.py                   # Centralized configuration & environment loader
├── mongo_store.py              # MongoDB state and asset storage layer
├── scraper.py                  # Headless Playwright crawling logic
├── utils.py                    # Shared utility & helper functions
└── Agents/
    ├── graph.py                # LangGraph state workflow compilation
    ├── state.py                # Pipeline State type definitions
    └── nodes/                  # Modular pipeline node package
        ├── base.py             # Global DB, LLM, and platform initializations
        ├── helpers.py          # Persistence and deduplication helper functions
        ├── utils.py            # User interaction prompts
        ├── scraper.py          # Scraper node
        ├── merger.py           # Merger & synthesizer node
        ├── store.py            # Card generator node
        ├── cloudinary.py       # Cloudinary uploader node
        └── instagram.py        # Instagram publisher & queue recovery node
```

---

## 🚀 Getting Started

### 1. Installation
Install the required dependencies:
```bash
pip install -r requirements.txt
```

### 2. Environment Variables
Create a `.env` file in the root directory and configure the following variables:
```env
# Google Gemini
GOOGLE_API_KEY=your_gemini_key

# MongoDB
MONGODB_URI=your_mongodb_connection_string
MONGODB_DB_NAME=autoflow

# Cloudinary
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret

# Instagram Graph API
INSTAGRAM_ACCESS_TOKEN=your_facebook_graph_token
INSTAGRAM_IG_USER_ID=your_instagram_business_account_id

# Pipeline Defaults (Optional)
DEFAULT_SCRAPE_TOPICS=3
DEFAULT_POST_LIMIT=1
DUPLICATE_TITLE_SIMILARITY=0.72
```

### 3. Usage

#### Run the main pipeline:
```bash
python main.py
```
This runs the full scraper -> merger -> image generation -> cloudinary -> Instagram workflow.

#### Run the pending publish recovery script:
```bash
python publish_pending_instagram.py --limit 5
```
This script acts as a safety net. It finds images that were generated and uploaded to Cloudinary, but failed to post to Instagram (due to network or API limits), and publishes them directly.

---

## ⚙️ Deduplication Settings
Duplicate checking is performed using fuzzy title comparison. If you find the system is not merging posts that are highly related, you can make the merging more aggressive by reducing `DUPLICATE_TITLE_SIMILARITY` in your `.env` (e.g., set to `0.50` or `0.60`).
