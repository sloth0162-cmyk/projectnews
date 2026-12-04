import feedparser
import requests
from bs4 import BeautifulSoup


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

MAX_ARTICLES_PER_FEED = 6
MAX_ARTICLES = 24

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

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


def clean_text(value: str) -> str:
    if not value:
        return ""

    soup = BeautifulSoup(value, "html.parser")
    return " ".join(soup.get_text(" ", strip=True).split())


def extract_rss_content(entry) -> str:
    """
    Extract the richest text available directly inside the RSS/Atom entry.
    """
    if getattr(entry, "content", None):
        for block in entry.content:
            text = clean_text(block.get("value", ""))
            if text:
                return text

    summary = clean_text(getattr(entry, "summary", ""))
    if summary:
        return summary

    return clean_text(getattr(entry, "description", ""))


def fetch_full_article(url: str, rss_fallback: str) -> tuple[str, str]:
    """
    Fetch and parse the full article body from the webpage URL.
    Falls back to RSS content if the site blocks scraping or is paywalled.
    Returns (content, extraction_mode).
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=20)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        for tag in soup(NOISE_TAGS):
            tag.decompose()

        container = (
            soup.find("article")
            or soup.find(attrs={"role": "main"})
            or soup.find("main")
            or soup.body
        )

        if not container:
            return rss_fallback, "RSS"

        paragraphs = []
        seen = set()

        for p in container.find_all("p"):
            text = " ".join(p.get_text(" ", strip=True).split())
            # Filter short UI/caption lines and duplicate cookie/promo text
            if len(text) < 45 or text in seen:
                continue
            seen.add(text)
            paragraphs.append(text)

        full_text = "\n\n".join(paragraphs)

        # Use full scraped text only if it provides substantially more detail than RSS
        if len(full_text) > max(len(rss_fallback), 250):
            return full_text, "Full Web"

        return rss_fallback, "RSS"

    except Exception:
        return rss_fallback, "RSS"


def fetch_feed(feed: dict):
    source = feed["source"]
    url = feed["url"]

    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()

        parsed = feedparser.parse(response.content)

        if not parsed.entries:
            return [], f"{source}: RSS returned no items"

        return parsed.entries, None

    except requests.exceptions.Timeout:
        return [], f"{source}: request timed out"

    except Exception as e:
        return [], f"{source}: {type(e).__name__}: {e}"


def scrape_news() -> list[dict]:
    print("\n🚀 NEWS SCRAPER STARTED")

    articles = []
    seen_urls = set()
    errors = []

    for feed in RSS_FEEDS:
        if len(articles) >= MAX_ARTICLES:
            break

        source = feed["source"]
        entries, error = fetch_feed(feed)

        if error:
            errors.append(error)
            print(f"❌ {error}")
            continue

        added_from_source = 0

        for entry in entries:
            if len(articles) >= MAX_ARTICLES or added_from_source >= MAX_ARTICLES_PER_FEED:
                break

            title = clean_text(getattr(entry, "title", ""))
            link = getattr(entry, "link", "").strip()

            if not title or not link:
                continue

            normalized_url = link.split("?")[0].rstrip("/")
            if normalized_url in seen_urls:
                continue

            rss_text = extract_rss_content(entry)
            content, mode = fetch_full_article(link, rss_text)

            if not content:
                print(f"⚠️ {source}: no content — {title}")
                continue

            seen_urls.add(normalized_url)
            articles.append({
                "title": title,
                "url": link,
                "source": source,
                "content": content,
            })

            added_from_source += 1
            print(f"✅ Added [{mode} | {len(content)} chars]: {source} - {title}")

        if added_from_source == 0:
            error = f"{source}: no usable articles found"
            errors.append(error)
            print(f"⚠️ {error}")

    scrape_news.last_errors = errors

    print(
        f"📊 Scraper finished — "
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


scrape_news.last_errors = []