
from flask import Blueprint, render_template, request, jsonify, session
from services.supabase_client import supabase

second = Blueprint("second", __name__)


# ---------------------------------
# FETCH REACTION COUNTS
# ---------------------------------

def get_reaction_counts():
    try:
        result = supabase.rpc(
            "get_article_reaction_counts"
        ).execute()

        reaction_data = {
            str(row["article_id"]): row
            for row in (result.data or [])
        }

        print(
            f"[secondpage] Reaction summaries fetched: "
            f"{len(reaction_data)}"
        )

        return reaction_data

    except Exception as e:
        print(f"[secondpage] Reaction count error: {e}")
        return {}


# ---------------------------------
# FETCH ARTICLES BY TAG
# ---------------------------------

def get_articles_by_tag(tag, reaction_data, limit=12):
    try:
        result = (
            supabase.table("articles")
            .select("*")
            .contains("tags", [tag])
            .order("id", desc=True)
            .limit(limit)
            .execute()
        )

        articles = result.data or []

        # Attach reaction counts to each article
        for article in articles:
            data = reaction_data.get(str(article["id"]), {})

            article["likes"] = data.get("likes", 0)
            article["dislikes"] = data.get("dislikes", 0)

            # User-specific reaction is handled separately
            article["user_reaction"] = None

        print(
            f"[secondpage] Tag: {tag!r} | "
            f"Articles found: {len(articles)}"
        )

        return articles

    except Exception as e:
        print(f"[secondpage] ERROR for tag {tag!r}: {e}")
        return []


# ---------------------------------
# DASHBOARD / SECOND PAGE
# ---------------------------------

@second.route("/")
def secondpage():

    # Fetch aggregate reaction counts only once
    reaction_data = get_reaction_counts()

    return render_template(
        "secondpage/secondpage.html",

        crypto_articles=get_articles_by_tag(
            "Crypto", reaction_data
        ),

        business_articles=get_articles_by_tag(
            "Finance", reaction_data
        ),

        indianmarket_articles=get_articles_by_tag(
            "India", reaction_data
        ),

        realestate_articles=get_articles_by_tag(
            "Real Estate", reaction_data
        ),

        commodities_articles=get_articles_by_tag(
            "Energy", reaction_data
        ),

        tech_articles=get_articles_by_tag(
            "Technology", reaction_data
        ),

        stockmarket_articles=get_articles_by_tag(
            "Market", reaction_data
        ),
    )


# ---------------------------------
# NEWSLETTER SUBSCRIPTION
# ---------------------------------

@second.route("/subscribe", methods=["POST"])
def subscribe_newsletter():

    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip().lower()

    if not email or "@" not in email:
        return jsonify({
            "success": False,
            "message": "Please enter a valid email address."
        }), 400

    try:
        existing = (
            supabase.table("newsletter_subscribers")
            .select("id, is_active")
            .eq("email", email)
            .execute()
        )

        if existing.data:
            subscriber = existing.data[0]

            if subscriber["is_active"]:
                return jsonify({
                    "success": False,
                    "message": "You're already subscribed!"
                }), 409

            supabase.table("newsletter_subscribers").update({
                "is_active": True
            }).eq("email", email).execute()

        else:
            supabase.table("newsletter_subscribers").insert({
                "email": email
            }).execute()

        return jsonify({
            "success": True,
            "message": "Welcome to Sloth News Intelligence Briefing!"
        })

    except Exception as e:
        print(f"[newsletter] ERROR: {e}")

        return jsonify({
            "success": False,
            "message": "Subscription failed. Please try again later."
        }), 500
