from flask import Blueprint, jsonify, request, session
from services.supabase_client import supabase

reactions_bp = Blueprint("reactions", __name__)


@reactions_bp.route(
    "/api/articles/<int:article_id>/reaction",
    methods=["POST"]
)
def react_to_article(article_id):

    user = session.get("user")

    if not user:
        return jsonify({
            "error": "Login required"
        }), 401

    data = request.get_json(silent=True) or {}
    reaction = data.get("reaction")

    if reaction not in ("like", "dislike"):
        return jsonify({
            "error": "Invalid reaction"
        }), 400

    try:
        result = supabase.rpc(
            "toggle_article_reaction",
            {
                "p_user_id": user["id"],
                "p_article_id": article_id,
                "p_reaction": reaction
            }
        ).execute()

        return jsonify(result.data), 200

    except Exception:
        return jsonify({
            "error": "Unable to update reaction"
        }), 500