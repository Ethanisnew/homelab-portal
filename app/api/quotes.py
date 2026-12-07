"""Quotes API blueprint."""
from flask import Blueprint, jsonify

from app.services import quotes_service, QuoteData

quotes_bp = Blueprint("quotes", __name__, url_prefix="/api")


@quotes_bp.route("/quotes")
def get_quote():
    """Get a random quote."""
    quote_data: QuoteData = quotes_service.get_random_quote()
    return jsonify(quote=quote_data.quote, author=quote_data.author)