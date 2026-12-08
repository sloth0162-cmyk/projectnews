
import os
import time

from agents.scraper_agent import scrape_news
from agents.summarizer_agent import summarize_text
from pipeline.validate import validate_article
from agents.classifier_agent import classify_article, save_tags_to_article

from services.supabase_client import save_summary_to_db, supabase

from image_generation.image_generate import create_news_image
from image_generation.upload_image_to_supabase import upload_image


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

SENSITIVE_ENV_HINTS = (
    "KEY",
    "TOKEN",
    "SECRET",
    "PASSWORD",
    "PASS",
    "SUPABASE",
    "DATABASE",
)


# --------------------------------------------------
# 2. HELPER FUNCTIONS
# --------------------------------------------------

def redact_sensitive_data(value, limit=500):
    """
    Hide sensitive environment values from debug logs.

    Also limits the length of log messages so the debug
    response does not become unnecessarily large.
    """

    text = str(value)

    secrets = []

    # Collect sensitive values from environment variables
    for name, env_value in os.environ.items():

        if any(hint in name.upper() for hint in SENSITIVE_ENV_HINTS):
            secrets.append(env_value)

    # Also include the configured pipeline password
    try:
        from config import Config

        pipeline_password = getattr(Config, "PIPELINE_PASSWORD", None)

        if pipeline_password:
            secrets.append(pipeline_password)

    except (ImportError, AttributeError):
        pass

    # Replace sensitive values before logging
    for secret in secrets:

        if secret and len(str(secret)) >= 4:
            text = text.replace(str(secret), "[REDACTED]")

    return text if len(text) <= limit else text[:limit] + "…"


def calculate_pipeline_stats(debug_log, fetched, saved, start_time):
    """
    Calculate pipeline statistics from the debug log.
    """

    article_entries = [
        entry
        for entry in debug_log
        if entry["step"].startswith("article[")
    ]

    return {
        "articles_fetched": fetched,
        "articles_saved": saved,
        "skipped": sum(
            1 for entry in article_entries
            if entry["status"] == "skipped"
        ),
        "failed": sum(
            1 for entry in article_entries
            if entry["status"] == "failed"
        ),
        "warnings": sum(
            1 for entry in debug_log
            if entry["status"] == "warning"
        ),
        "total_elapsed_s": round(
            time.monotonic() - start_time,
            2
        ),
    }


# --------------------------------------------------
# 3. MAIN PIPELINE
# --------------------------------------------------

def run_pipeline():
    """
    Execute the complete Sloth Newz pipeline.

    Workflow:
    1. Scrape news articles.
    2. Check for duplicate articles.
    3. Generate summaries.
    4. Validate and repair summaries.
    5. Generate article images.
    6. Upload images to Supabase Storage.
    7. Save articles to Supabase.
    8. Classify articles and save tags.

    Returns pipeline data to the Flask route.
    It does not handle HTTP requests or responses.
    """

    print("\n🚀 NEWS PIPELINE STARTED")

    start_time = time.monotonic()

    debug_log = []
    fetched = 0
    processed = 0

    # ----------------------------------------------
    # LOGGING HELPER
    # ----------------------------------------------

    def log_step(step, status, detail=""):
        """
        Add a timestamped entry to the pipeline debug log.
        """

        elapsed = round(
            time.monotonic() - start_time,
            2
        )

        debug_log.append({
            "step": step,
            "status": status,
            "detail": redact_sensitive_data(detail),
            "elapsed_s": elapsed,
        })

        print(f"[{status}] {step}: {detail}")

    # ----------------------------------------------
    # RESPONSE DATA HELPER
    # ----------------------------------------------

    def build_result(error=None):
        """
        Prepare pipeline results for app.py.

        Flask will decide whether to return JSON
        or render the pipeline template.
        """

        return {
            "error": error,
            "debug_log": debug_log,
            "stats": calculate_pipeline_stats(
                debug_log,
                fetched,
                processed,
                start_time,
            ),
        }

    log_step("pipeline", "start")

    # ----------------------------------------------
    # 4. SCRAPE NEWS
    # ----------------------------------------------

    log_step("scrape", "start")

    try:

        articles = scrape_news()

        scraper_errors = getattr(
            scrape_news,
            "last_errors",
            [],
        )

        # Record individual RSS feed warnings
        if scraper_errors:

            log_step(
                "scrape",
                "warning",
                f"{len(scraper_errors)} feed error(s)",
            )

            for feed_error in list(scraper_errors)[:10]:

                log_step(
                    "scrape.feed",
                    "warning",
                    feed_error,
                )

        fetched = len(articles) if articles else 0

        log_step(
            "scrape",
            "ok",
            f"{fetched} article(s) fetched",
        )

    except Exception as error:

        log_step(
            "scrape",
            "failed",
            f"{type(error).__name__}: {error}",
        )

        return build_result(
            error=redact_sensitive_data(
                f"Scraper failed: {error}"
            )
        )

    if not articles:

        log_step(
            "scrape",
            "failed",
            "0 articles returned",
        )

        return build_result(
            error="No articles were returned by the scraper."
        )

    # ----------------------------------------------
    # 5. PROCESS ARTICLES
    # ----------------------------------------------

    for index, article in enumerate(articles, start=1):

        try:

            title = (article.get("title") or "").strip()
            content = (article.get("content") or "").strip()

            source = article.get("source") or "Unknown"
            url = article.get("url") or "Unknown"

            # Check required article information
            if not title:

                log_step(
                    f"article[{index}]",
                    "skipped",
                    "no title",
                )

                continue

            if not content:

                log_step(
                    f"article[{index}]",
                    "skipped",
                    "no content",
                )

                continue

            log_step(
                f"article[{index}]",
                "start",
                f"{source}: {title}",
            )

            # --------------------------------------
            # 6. CHECK FOR DUPLICATES
            # --------------------------------------

            try:

                existing_article = (
                    supabase
                    .table("articles")
                    .select("id")
                    .eq("title", title)
                    .execute()
                )

                matches = existing_article.data or []

            except Exception as error:

                log_step(
                    f"article[{index}]",
                    "failed",
                    f"dup-check error: "
                    f"{type(error).__name__}: {error}",
                )

                continue

            if matches:

                log_step(
                    f"article[{index}]",
                    "skipped",
                    f"duplicate: {title}",
                )

                continue

            # --------------------------------------
            # 7. GENERATE SUMMARY
            # --------------------------------------

            try:

                summary = summarize_text(content)

                if not summary:

                    log_step(
                        f"article[{index}]",
                        "failed",
                        "summarizer returned empty result",
                    )

                    continue

            except Exception as error:

                log_step(
                    f"article[{index}]",
                    "failed",
                    f"summarizer error: "
                    f"{type(error).__name__}: {error}",
                )

                continue

            # --------------------------------------
            # 8. VALIDATE ARTICLE QUALITY
            # --------------------------------------

            try:

                validation = validate_article(
                    title,
                    summary,
                    content,
                )

                validation_status = validation.get("status")
                validation_reason = validation.get("reason", "No reason provided")

                if validation_status != "valid":

                    log_step(
                        f"article[{index}]",
                        "skipped" if validation_status == "rejected" else "failed",
                        f"quality control {validation_status or 'returned an invalid result'}: "
                        f"{validation_reason}",
                    )

                    continue

                validated_summary = validation.get("summary")

                if not isinstance(validated_summary, str) or not validated_summary.strip():

                    log_step(
                        f"article[{index}]",
                        "failed",
                        "quality control returned an empty or invalid summary",
                    )

                    continue

                summary = validated_summary.strip()

                log_step(
                    f"article[{index}].quality_control",
                    "ok",
                    f"passed after {validation.get('attempts', 0)} repair attempt(s): "
                    f"{validation_reason}",
                )

            except Exception as error:

                log_step(
                    f"article[{index}]",
                    "failed",
                    f"quality-control error: {type(error).__name__}: {error}",
                )

                continue

            # --------------------------------------
            # 9. GENERATE ARTICLE IMAGE
            # --------------------------------------

            try:

                image_bytes = create_news_image(
                    title,
                    summary,
                )

                if not image_bytes:

                    log_step(
                        f"article[{index}]",
                        "failed",
                        "image generation returned empty result",
                    )

                    continue

                if not isinstance(image_bytes, (bytes, bytearray)):

                    log_step(
                        f"article[{index}]",
                        "failed",
                        f"image generation returned "
                        f"{type(image_bytes).__name__}, expected bytes",
                    )

                    continue

            except Exception as error:

                log_step(
                    f"article[{index}]",
                    "failed",
                    f"image-gen error: "
                    f"{type(error).__name__}: {error}",
                )

                continue

            # --------------------------------------
            # 9. UPLOAD IMAGE
            # --------------------------------------

            try:

                image_url = upload_image(image_bytes)

                if not image_url:

                    log_step(
                        f"article[{index}]",
                        "failed",
                        "image upload returned empty result",
                    )

                    continue

            except Exception as error:

                log_step(
                    f"article[{index}]",
                    "failed",
                    f"image-upload error: "
                    f"{type(error).__name__}: {error}",
                )

                continue

            # --------------------------------------
            # 10. SAVE ARTICLE TO SUPABASE
            # --------------------------------------

            try:

                save_summary_to_db(
                    title,
                    summary,
                    image_url,
                )

                processed += 1

                log_step(
                    f"article[{index}]",
                    "ok",
                    f"saved: {title}",
                )

            except Exception as error:

                log_step(
                    f"article[{index}]",
                    "failed",
                    f"db-save error: "
                    f"{type(error).__name__}: {error}",
                )

                continue

            # --------------------------------------
            # 11. CLASSIFY ARTICLE AND SAVE TAGS
            # --------------------------------------

            try:

                tags = classify_article(title, summary)

                save_tags_to_article(title, tags)

                if tags:

                    log_step(
                        f"article[{index}]",
                        "ok",
                        f"tags saved: {tags}",
                    )

                else:

                    log_step(
                        f"article[{index}]",
                        "warning",
                        "classifier returned no tags "
                        "(save was still attempted)",
                    )

            except Exception as error:

                log_step(
                    f"article[{index}]",
                    "warning",
                    f"tagging error: "
                    f"{type(error).__name__}: {error}",
                )

        except Exception as error:

            log_step(
                f"article[{index}]",
                "failed",
                f"unexpected error: "
                f"{type(error).__name__}: {error}",
            )

            continue

    # ----------------------------------------------
    # 12. PIPELINE COMPLETED
    # ----------------------------------------------

    total_elapsed = round(
        time.monotonic() - start_time,
        2,
    )

    log_step(
        "pipeline",
        "finished",
        f"{processed} saved, {total_elapsed}s total",
    )

    print("\n📊 PIPELINE COMPLETED")
    print(f"Articles fetched: {fetched}")
    print(f"Articles saved: {processed}")
    print(f"Execution time: {total_elapsed}s")

    return build_result()
