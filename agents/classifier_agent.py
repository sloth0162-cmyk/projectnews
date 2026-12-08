# agents/classifier_agent.py

import re
from services.llm_utils import generate_summary
from services.supabase_client import supabase


ALLOWED_TAGS = {
    "India",
    "Finance",
    "Economy",
    "Geopolitics",
    "Technology",
    "Energy",
    "Global",
    "Conflict",
    "Market",
    "Policy",
}

TAG_LOOKUP = {tag.lower(): tag for tag in ALLOWED_TAGS}


def _parse_tags(raw_response: str) -> list[str]:
    """
    Parse and validate up to 3 canonical tags from the LLM response,
    handling commas, newlines, bullets, numbering, quotes, or 'Tags:' prefixes.
    """
    if not raw_response:
        return []

    cleaned_response = re.sub(
        r"^\s*tags?\s*:\s*",
        "",
        raw_response.strip(),
        flags=re.IGNORECASE,
    )

    tags = []
    candidates = re.split(r"[,\n;|]+", cleaned_response)

    for item in candidates:
        cleaned = re.sub(r"^[\s\-\*\d\.\)\(\"']+|[\s\"'\.]+$", "", item).lower()
        if cleaned in TAG_LOOKUP:
            canonical = TAG_LOOKUP[cleaned]
            if canonical not in tags:
                tags.append(canonical)
        if len(tags) == 3:
            break

    return tags


def classify_article(title: str, summary: str) -> list[str]:
    """
    Use AI to classify an article into 2-3 allowed tags.
    Returns a deduplicated list of valid canonical tags.
    """
    title_text = (title or "").strip()
    summary_text = (summary or "").strip()

    if not title_text and not summary_text:
        return []

    prompt = f"""
You are a news taxonomy classifier. Assign 2 to 3 tags that best represent the PRIMARY subject of this article.

ALLOWED TAGS (use ONLY from this exact list):
India, Finance, Economy, Geopolitics, Technology, Energy, Global, Conflict, Market, Policy

CLASSIFICATION RULES:
1. Choose the 2-3 most specific tags based on the core topic, not minor passing mentions.
2. Tag "India" ONLY if India, Indian institutions, markets, or policies are directly involved.
3. Distinguish financial tags carefully:
  - "Market": stock indices, bonds, commodities, currencies, trading, investor sentiment.
  - "Finance": banks, corporate earnings, M&A, fintech, central bank rates, venture capital.
  - "Economy": GDP, inflation, employment, trade balances, macro growth, consumer spending.
4. Distinguish international/state tags carefully:
  - "Geopolitics": diplomacy, sanctions, alliances, foreign policy, international relations.
  - "Conflict": wars, military strikes, armed clashes, security crises.
  - "Policy": domestic legislation, regulation, government budgets, court rulings.
  - "Global": use ONLY when the story has broad multi-region impact and no more specific tag fits.
5. Output ONLY the exact tag names separated by commas. No explanations, bullets, or extra words.

Title: {title_text}
Summary: {summary_text[:2000]}
"""

    try:
        response = generate_summary(prompt)
    except Exception as e:
        print(f"[!] Classification LLM error for '{title_text}': {e}")
        return []

    return _parse_tags(response)


def save_tags_to_article(title: str, tags: list[str], article_id=None):
    """
    Update the article's tags in Supabase.
    Works with both save_tags_to_article(title, tags) from run_pipeline.py
    and save_tags_to_article(title, tags, article_id=...) from batch runs.
    """
    query = supabase.table("articles").update({"tags": tags})

    if article_id is not None:
        query = query.eq("id", article_id)
    else:
        query = query.eq("title", title)

    return query.execute()


def classify_and_update_articles():
    """
    Fetch untagged articles, classify them, and update their tags in Supabase.
    """
    result = (
        supabase
        .table("articles")
        .select("*")
        .execute()
    )

    articles = result.data or []
    classified_count = 0

    for article in articles:
        if article.get("tags"):
            continue

        article_id = article.get("id")
        title = (article.get("title") or "").strip()
        text_body = (article.get("summary") or article.get("content") or "").strip()

        if not title or not text_body:
            continue

        tags = classify_article(title, text_body)

        if not tags:
            print(f"[!] No valid tags generated for '{title}'")
            continue

        save_tags_to_article(title, tags, article_id=article_id)
        classified_count += 1
        print(f"[+] Classified '{title}' -> Tags: {tags}")

    print(f"[✓] Finished classification. Updated {classified_count} articles.")


if __name__ == "__main__":
    classify_and_update_articles()