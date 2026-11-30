from flask import Blueprint, render_template, session
from services.supabase_client import supabase
from auth.savedarticles import get_saved_articles
from non_auth.views import increment_article_views

article_bp = Blueprint("article", __name__)


@article_bp.route("/article/<int:article_id>")
def article(article_id):

    try:
        result = (
            supabase
            .table("articles")
            .select("*")
            .eq("id", article_id)
            .execute()
        )
        articles_data = result.data or []

    except Exception as e:
        print(f"Error fetching article #{article_id}: {e}")
        articles_data = []

    if not articles_data:
        return render_template(
            "article.html",
            article=None,
            related_articles=[]
        ), 404

    target_article = articles_data[0]
    # Fetch article reactions
    likes = 0
    dislikes = 0
    user_Reaction = None

    try:
        reactions_result=(
            supabase
            .table("article_reactions")
            .select("*")
            .eq("article_id", article_id)
            .execute()
        )
        reactions =reactions_result.data or []

        likes = sum(r["reaction"] == "like" for r in reactions)
        dislikes = sum(r["reaction"] == "dislike" for r in reactions)

        user = session.get("user")

        if user:user_reaction = next(
                 (
                    r["reaction"]
                    for r in reactions
                    if str(r["user_id"]) == str(user["id"])
                    ),
                    None
        )
    except Exception as e:
        print(f"Error fetching article reactions: {e}")

    

    # Check whether the article is saved
    user = session.get("user")
    is_saved = False

    if user:
        saved_articles = get_saved_articles(user["id"])

        is_saved = any(
            saved_article["id"] == article_id
            for saved_article in saved_articles
        )

    # Increment article views
    updated_views = increment_article_views(
        supabase,
        article_id
    )

    if updated_views is not None:
        target_article["views"] = updated_views

    # Fetch recent related stories
    related_articles = []

    try:
        related_result = (
            supabase
            .table("articles")
            .select("*")
            .neq("id", article_id)
            .order("id", desc=True)
            .limit(4)
            .execute()
        )

        related_articles = related_result.data or []

    except Exception as e:
        print(f"Error fetching related articles: {e}")

    return render_template(
        "article.html",
        article=target_article,
        related_articles=related_articles,
        is_saved=is_saved,
        likes=likes,
        dislikes=dislikes,
        user_reaction=user_reaction
    )