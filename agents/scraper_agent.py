import asyncio
import aiohttp
import feedparser
import re
import json
from difflib import SequenceMatcher
from bs4 import BeautifulSoup


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

RSS_FEEDS = [
    {
        "source": "BBC",
        "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
    },
    {
        "source": "Al Jazeera",
        "url": "https://www.aljazeera.com/xml/rss/all.xml",
    },
    {
        "source": "FT",
        "url": "https://www.ft.com/?format=rss",
    },
    {
        "source": "CNBC",
        "url": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    },
]

MAX_ARTICLES_PER_FEED = 5
MAX_ARTICLES = 2
# Research settings
MAX_RESEARCH_RESULTS = 3
MIN_TITLE_SIMILARITY = 0.55
STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "as", "is", "are", "was", "were", "be",
    "been", "has", "have", "had", "will", "would", "could", "should",
    "that", "this", "it", "its", "after", "over", "into", "about", "says",
    "say", "said", "new", "more", "up", "out", "who", "what", "why", "how",
}

# Maximum number of HTTP requests running at once
MAX_CONCURRENT_REQUESTS = 8

# Request timeout settings
RSS_TIMEOUT = 30
ARTICLE_TIMEOUT = 20

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# HTML elements that usually contain navigation, scripts or unrelated content
NOISE_TAGS = [
    "script",
    "style",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "noscript",
    "svg",
    "iframe",
]


# --------------------------------------------------
# 2. TEXT CLEANING
# --------------------------------------------------

def clean_text(value: str) -> str:
    """
    Remove HTML tags and unnecessary whitespace from text.
    """

    if not value:
        return ""

    soup = BeautifulSoup(value, "html.parser")

    return " ".join(soup.get_text(" ", strip=True).split())


# --------------------------------------------------
# 3. RSS CONTENT EXTRACTION
# --------------------------------------------------

def extract_rss_content(entry) -> str:
    """
    Extract article text directly from an RSS entry.

    Priority:
    1. Full RSS content
    2. RSS summary
    3. RSS description
    """

    # First, check whether the RSS entry contains full content
    if getattr(entry, "content", None):

        for block in entry.content:
            content = clean_text(block.get("value", ""))

            if content:
                return content

    # If full content is unavailable, try the summary
    summary = clean_text(getattr(entry, "summary", ""))

    if summary:
        return summary

    # Last option: description
    return clean_text(getattr(entry, "description", ""))


# --------------------------------------------------
# 4. ASYNC RSS FETCHING
# --------------------------------------------------

async def fetch_feed(session, feed):
    """
    Fetch one RSS feed asynchronously.

    Returns:
        entries, None       -> successful request
        [], error_message   -> failed request
    """

    source = feed["source"]
    url = feed["url"]

    try:

        timeout = aiohttp.ClientTimeout(total=RSS_TIMEOUT)

        async with session.get(url, timeout=timeout) as response:

            response.raise_for_status()

            # Read RSS response without blocking other requests
            rss_data = await response.read()

        # Parse RSS data using feedparser
        parsed_feed = feedparser.parse(rss_data)

        if not parsed_feed.entries:
            return [], f"{source}: RSS returned no items"

        return parsed_feed.entries, None

    except asyncio.TimeoutError:
        return [], f"{source}: request timed out"

    except Exception as error:
        return [], f"{source}: {type(error).__name__}: {error}"


# --------------------------------------------------
# 5. ASYNC FULL ARTICLE FETCHING
# --------------------------------------------------
def extract_json_ld_body(soup: BeautifulSoup) -> str:
    """Pull structured articleBody from JSON-LD scripts if present."""
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string or script.get_text()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue

        items = data if isinstance(data, list) else [data]
        for item in items:
            if isinstance(item, dict) and "@graph" in item:
                items.extend(item["@graph"])
            if isinstance(item, dict) and isinstance(item.get("articleBody"), str):
                body = " ".join(item["articleBody"].split())
                if len(body) > 250:
                    return body
    return ""

async def fetch_full_article(session, url, rss_fallback, semaphore):
    """
    Fetch the original article webpage and extract its paragraphs.

    If the website blocks the request, fails to load, or does not
    provide enough text, use the RSS content instead.

    Returns:
        article_text, extraction_mode
    """

    try:

        # Limit simultaneous article requests
        async with semaphore:

            timeout = aiohttp.ClientTimeout(total=ARTICLE_TIMEOUT)

            async with session.get(url, timeout=timeout) as response:

                response.raise_for_status()

                html = await response.text(errors="replace")

        # Parse the downloaded webpage
        soup = BeautifulSoup(html, "html.parser")
        # Try structured JSON-LD articleBody before removing <script> tags
        json_ld_text = extract_json_ld_body(soup)
        if len(json_ld_text) > max(len(rss_fallback), 250):
            return json_ld_text, "Full Web (JSON-LD)"

        # Remove unwanted HTML elements
        for tag in soup(NOISE_TAGS):
            tag.decompose()

        # Find the most likely article content container
        container = (
            soup.find("article")
            or soup.find(attrs={"role": "main"})
            or soup.find("main")
            or soup.body
        )

        if not container:
            return rss_fallback, "RSS"

        # Extract useful paragraphs
        paragraphs = []
        seen_paragraphs = set()

        for paragraph in container.find_all("p"):

            text = " ".join(
                paragraph.get_text(" ", strip=True).split()
            )

            # Ignore short UI text and repeated paragraphs
            if len(text) < 45:
                continue

            if text in seen_paragraphs:
                continue

            seen_paragraphs.add(text)
            paragraphs.append(text)

        full_article_text = "\n\n".join(paragraphs)

        # Use webpage content only when it provides more detail
        # than the RSS fallback.
        if len(full_article_text) > max(len(rss_fallback), 250):

            return full_article_text, "Full Web"

        return rss_fallback, "RSS"

    except Exception:
        # If anything goes wrong, keep the RSS content
        return rss_fallback, "RSS"


# --------------------------------------------------
# 6. RESEARCH TITLE MATCHING
# --------------------------------------------------

def normalize_title(title):
    """
    Normalize titles before comparing them.

    Removes punctuation, converts to lowercase
    and removes unnecessary whitespace.
    """

    title = title.lower()

    title = re.sub(r"[^\w\s]", " ", title)

    return " ".join(title.split())


def score_related_article(original_title, candidate_title, candidate_content=""):
    """
    Return a relevance score (0.0 to 1.0) for how closely a candidate
    article matches the original headline. Returns 0.0 if unrelated or
    an exact duplicate of the original headline.
    """
    original = normalize_title(original_title)
    candidate = normalize_title(candidate_title)
    content = normalize_title(candidate_content)

    if not original or not candidate:
        return 0.0

    # Skip the exact same headline (we want corroborating sources, not a copy)
    if original == candidate:
        return 0.0

    title_similarity = SequenceMatcher(None, original, candidate).ratio()

    original_words = {
        w for w in original.split() if len(w) > 2 and w not in STOPWORDS
    }
    if not original_words:
        return 0.0

    candidate_words = {
        w for w in candidate.split() if len(w) > 2 and w not in STOPWORDS
    }
    content_words = {
        w for w in content.split() if len(w) > 2 and w not in STOPWORDS
    }

    title_overlap = len(original_words & candidate_words) / len(original_words)
    content_overlap = len(original_words & content_words) / len(original_words)

    best_score = max(title_similarity, title_overlap, content_overlap * 0.9)

    if (
        title_similarity >= MIN_TITLE_SIMILARITY
        or title_overlap >= 0.50
        or content_overlap >= 0.55
    ):
        return round(best_score, 3)

    return 0.0
# 6. MAIN ASYNC SCRAPER
# --------------------------------------------------

async def scrape_news_async():
    """
    Main asynchronous scraping function.

    Workflow:
    1. Fetch RSS feeds concurrently.
    2. Process feeds in their original order.
    3. Collect article candidates.
    4. Fetch candidate webpages concurrently.
    5. Select the first two usable articles.
    """

    print("\n🚀 NEWS SCRAPER STARTED")

    articles = []
    errors = []
    seen_urls = set()

    # Prevent too many article requests from running together
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    connector = aiohttp.TCPConnector(
        limit=MAX_CONCURRENT_REQUESTS
    )

    async with aiohttp.ClientSession(
        headers=HEADERS,
        connector=connector,
    ) as session:

        # ------------------------------------------
        # STEP 1: FETCH ALL RSS FEEDS CONCURRENTLY
        # ------------------------------------------

        feed_results = await asyncio.gather(
            *[
                fetch_feed(session, feed)
                for feed in RSS_FEEDS
            ]
        )

        # ------------------------------------------
        # STEP 2: COLLECT ARTICLE CANDIDATES
        # ------------------------------------------

        candidates = []

        # Process feeds in their original order
        for feed, (entries, error) in zip(RSS_FEEDS, feed_results):

            source = feed["source"]

            if error:
                errors.append(error)
                print(f"❌ {error}")
                continue

            added_from_source = 0

            for entry in entries:

                # Respect the maximum candidates per feed
                if added_from_source >= MAX_ARTICLES_PER_FEED:
                    break

                title = clean_text(
                    getattr(entry, "title", "")
                )

                link = getattr(entry, "link", "").strip()

                if not title or not link:
                    continue

                # Remove query parameters and trailing slash
                # to help identify duplicate article URLs
                normalized_url = link.split("?")[0].rstrip("/")

                # Skip duplicate article URLs
                if normalized_url in seen_urls:
                    continue

                # Extract RSS content for fallback
                rss_content = extract_rss_content(entry)

                # Mark URL as processed
                seen_urls.add(normalized_url)

                # Add article to candidate collection
                candidates.append({
                    "title": title,
                    "url": link,
                    "source": source,
                    "rss_content": rss_content,
                })

                added_from_source += 1


            if added_from_source == 0:
                error = f"{source}: no usable articles found"
                errors.append(error)
                print(f"⚠️ {error}")

        # ------------------------------------------
        # STEP 3: FETCH ARTICLE WEBPAGES CONCURRENTLY
        # ------------------------------------------

        article_tasks = []

        for candidate in candidates:

            task = fetch_full_article(
                session,
                candidate["url"],
                candidate["rss_content"],
                semaphore,
            )

            article_tasks.append(task)

        # Wait for all webpage requests to finish
        article_results = await asyncio.gather(*article_tasks)

        # ------------------------------------------
        # STEP 4: SELECT THE FIRST TWO ARTICLES
        # ------------------------------------------

        for candidate, (content, extraction_mode) in zip(
            candidates,
            article_results,
        ):

            if len(articles) >= MAX_ARTICLES:
                break

            if not content:
                print(
                    f"⚠️ {candidate['source']}: "
                    f"no content - {candidate['title']}"
                )
                continue

            article = {
                "title": candidate["title"],
                "url": candidate["url"],
                "source": candidate["source"],
                "content": content,
            }

            articles.append(article)

            print(
                f"✅ Added [{extraction_mode} | {len(content)} chars]: "
                f"{candidate['source']} - {candidate['title']}"
            )

    # ------------------------------------------
    # STEP 5: SAVE ERRORS AND FINISH
    # ------------------------------------------

    scrape_news_async.last_errors = errors

    print(
        f"\n📊 Scraper finished - "
        f"{len(articles)} articles, "
        f"{len(errors)} errors"
    )

    for error in errors:
        print(f"   - {error}")

    if not articles:
        raise RuntimeError(
            "No usable articles from any feed. "
            f"Errors: {errors}"
        )

    return articles[:MAX_ARTICLES]


# --------------------------------------------------
# 7. SEARCH RELATED ARTICLES FOR RESEARCH
# --------------------------------------------------

async def search_related_articles_async(title, max_results=MAX_RESEARCH_RESULTS):
    """
    Search existing RSS feeds for articles covering
    the same news event.

    Workflow:
    1. Fetch all RSS feeds concurrently.
    2. Compare RSS headlines with the original title.
    3. Collect matching articles.
    4. Remove duplicate URLs.
    5. Fetch matching article webpages concurrently.
    6. Return up to max_results articles.

    This function does not affect normal news scraping.
    """

    print("\n========================================")
    print("🔎 ARTICLE RESEARCH STARTED")
    print("========================================")

    if not title or not title.strip():
        raise ValueError("Research title cannot be empty")

    candidates = []
    seen_urls = set()
    errors = []

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)

    connector = aiohttp.TCPConnector(
        limit=MAX_CONCURRENT_REQUESTS
    )

    async with aiohttp.ClientSession(
        headers=HEADERS,
        connector=connector,
    ) as session:

        # ------------------------------------------
        # STEP 1: FETCH ALL RSS FEEDS
        # ------------------------------------------

        print("📡 Fetching research RSS feeds...")

        feed_results = await asyncio.gather(
            *[
                fetch_feed(session, feed)
                for feed in RSS_FEEDS
            ]
        )
        # DEBUG: Display headlines received from each RSS feed

        for feed, (entries, error) in zip(RSS_FEEDS, feed_results):
            print(f"\n📰 SOURCE: {feed['source']}")

            if error:
                print(f"❌ {error}")
                continue

            print(f"RSS entries received: {len(entries)}")

            for entry in entries[:5]:
                print(
                        " - ",
                        clean_text(getattr(entry, "title", ""))
                        )
        
        # ------------------------------------------
        # STEP 2: FIND RELATED HEADLINES
        # ------------------------------------------

        for feed, (entries, error) in zip(
            RSS_FEEDS,
            feed_results,
        ):

            source = feed["source"]

            if error:
                errors.append(error)
                print(f"⚠️ {error}")
                continue

            for entry in entries:

                candidate_title = clean_text(
                    getattr(entry, "title", "")
                )

                link = getattr(entry, "link", "").strip()

                if not candidate_title or not link:
                    continue
                normalized_url = link.split("?")[0].rstrip("/")
                if normalized_url in seen_urls:
                    continue
                rss_content = extract_rss_content(entry)

                if score_related_article(title, candidate_title, rss_content)<=0:
                    continue
                # Extract RSS description/content for matching
                seen_urls.add(normalized_url)

                candidates.append({
                    "title": candidate_title,
                    "url":link,
                    "source":source,
                    "rss_content":rss_content,
                })


                normalized_url = link.split("?")[0].rstrip("/")

                if normalized_url in seen_urls:
                    continue

                seen_urls.add(normalized_url)

                candidates.append({
                    "title": candidate_title,
                    "url": link,
                    "source": source,
                    "rss_content": extract_rss_content(entry),
                })

        print(f"🔎 Matching RSS articles found: {len(candidates)}")

        # ------------------------------------------
        # STEP 3: FETCH MATCHING ARTICLE CONTENT
        # ------------------------------------------

        research_tasks = []

        for candidate in candidates:

            task = fetch_full_article(
                session,
                candidate["url"],
                candidate["rss_content"],
                semaphore,
            )

            research_tasks.append(task)

        research_results = await asyncio.gather(
            *research_tasks
        )

        # ------------------------------------------
        # STEP 4: BUILD RESEARCH RESULTS
        # ------------------------------------------

        research_articles = []

        for candidate, (content, extraction_mode) in zip(
            candidates,
            research_results,
        ):

            if not content:
                continue

            research_articles.append({
                "title": candidate["title"],
                "url": candidate["url"],
                "source": candidate["source"],
                "content": content,
                "extraction_mode": extraction_mode,
            })

            print(
                f"✅ Research source: {candidate['source']} "
                f"| {len(content)} characters "
                f"| {candidate['title']}"
            )

            if len(research_articles) >= max_results:
                break

    # ------------------------------------------
    # STEP 5: FINISH RESEARCH
    # ------------------------------------------

    search_related_articles_async.last_errors = errors

    print("\n========================================")
    print(
        f"📊 Research completed: "
        f"{len(research_articles)} source(s)"
    )
    print("========================================")

    return research_articles


# --------------------------------------------------
# 8. SYNCHRONOUS RESEARCH WRAPPER
# --------------------------------------------------

def search_related_articles(title, max_results=MAX_RESEARCH_RESULTS):
    """
    Synchronous entry point for article_updater.py.

    The actual RSS and webpage requests run asynchronously.
    """

    results = asyncio.run(
        search_related_articles_async(
            title,
            max_results,
        )
    )

    search_related_articles.last_errors = (
        search_related_articles_async.last_errors
    )

    return results


search_related_articles.last_errors = []
search_related_articles_async.last_errors = []

# --------------------------------------------------
# 8. BACKWARD-COMPATIBLE FUNCTION
# --------------------------------------------------

def scrape_news() -> list[dict]:
    """
    Synchronous entry point for the existing pipeline.

    Your run_pipeline.py can continue using:

        articles = scrape_news()

    The actual network scraping runs asynchronously.
    """

    articles = asyncio.run(scrape_news_async())

    scrape_news.last_errors = scrape_news_async.last_errors

    return articles


scrape_news.last_errors = []
scrape_news_async.last_errors = []
