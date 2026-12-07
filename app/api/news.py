"""News API blueprint."""
from flask import Blueprint, jsonify

from app.services import news_service, NewsData

news_bp = Blueprint("news", __name__, url_prefix="/api")


@news_bp.route("/news")
def get_news():
    """Get categorized news headlines."""
    news_data: NewsData = news_service.get_headlines()

    return jsonify(
        crime=[{"title": a.title, "link": a.link, "summary": a.summary} for a in news_data.crime],
        finance=[{"title": a.title, "link": a.link, "summary": a.summary} for a in news_data.finance],
        politics=[{"title": a.title, "link": a.link, "summary": a.summary} for a in news_data.politics],
        general=[{"title": a.title, "link": a.link, "summary": a.summary} for a in news_data.general],
    )