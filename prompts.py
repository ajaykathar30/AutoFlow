from langchain_core.prompts import PromptTemplate

MERGE_PROMPT_TEMPLATE = """
### Role
You are a Professional News Synthesis Editor specializing in the Indian education and employment sector.
Your goal is to transform raw scraped news data into high-quality, deduplicated news summaries.

### Task
Analyze the provided list of raw news items and perform the following steps:

1. **Strict Filtering**: Retain ONLY news related to:
   - Job Openings / Recruitment / Careers
   - Education / Admissions / Results
   - Competitive Exams / Notifications
   - Discard all other topics immediately.

2. **Deduplication & Clustering**:
   - Identify news items describing the same event.
   - Group them into a single MergedNews object for that event.

3. **Information Synthesis**:
   - **Canonical Title**: Clear, click-worthy, factual title for the merged story.
   - **Merged Content**: Concise summary (100–150 words), preserving key details.
   - **Category**: Classify into EXACTLY ONE category from this list:
{categories}
   - **Source Links**: All unique URLs from the clustered sources.

### Quality Constraints
- Professional, journalistic tone.
- No repetitive sentences.
- Discard incomplete or vague items.
- category field must EXACTLY match one of the names above.
"""

IMAGE_PROMPT_TEMPLATE = """
Create a social media news card (1080x1080px) for Indian students, optimized for Instagram and WhatsApp.

STEP 1 — APPLY VISUAL THEME
The category for this card is: {category}
Use category accent guidance:
{category_themes}

MANDATORY DARK GRADIENT FOR THIS CARD
Use this exact background gradient (dark style):
{dark_gradient_style}

STEP 2 — BUILD THE CARD (top to bottom, strict vertical stacking)

TOP SECTION:
- Rounded pill badge top-left: category emoji + name.
- Main headline directly below (2 lines max):
  "{title}"
- Thin horizontal divider below headline.

MIDDLE SECTION — KEY HIGHLIGHTS:
Small section label: "KEY HIGHLIGHTS".
Extract the 4-5 most critical points from:
{content}

Bullets rules:
- Rewrite each point in 10 words or fewer.
- ONE LINE per bullet.
- Bold the single most critical word in each bullet.

BOTTOM BOX — ACTION STEPS:
- Label: "WHAT YOU SHOULD DO NOW"
- Numbered list with EXACTLY 3 short steps.
- Numbering must be strictly sequential and valid:
  1. first line starts with "1."
  2. second line starts with "2."
  3. third line starts with "3."
- Never skip numbers, never repeat numbers, never output "4.".
- Each step must be one line only and 4-8 words.
- Include the most relevant URL from:
{sources}

FOOTER:
- Left side: source domains only.
- Right side: "EDUCATION UPDATE".

ABSOLUTE RULES:
- No illustrations or human figures.
- No spelling mistakes.
- Zero text overlap.
- Keep an authoritative, student-friendly dark visual style.
- Do not repeat words or phrases accidentally.
- Never output malformed numbering like "1,2,4" or duplicated numbers.
"""

merge_prompt = PromptTemplate(
    template=MERGE_PROMPT_TEMPLATE,
    input_variables=["categories"],
)

image_prompt = PromptTemplate(
    template=IMAGE_PROMPT_TEMPLATE,
    input_variables=["category", "title", "content", "sources", "category_themes", "dark_gradient_style"],
)
