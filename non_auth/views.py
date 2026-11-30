import logging

logger = logging.getLogger(__name__)

def increment_article_views(supabase, article_id):
    """
    Increment an article's view count.

    Returns the updated count, or None if the
    article does not exist or the update fails.
    """

    try:
        response = supabase.rpc(
            "increment_article_views",
            {
                "p_article_id": int(article_id)
            }
        ).execute()

        return response.data

    except Exception:
        logger.exception(
            "Failed to increment views for article %s",
            article_id
        )
        return None