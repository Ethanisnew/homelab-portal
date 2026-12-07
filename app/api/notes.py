"""Notes API blueprint."""
from flask import Blueprint, request, jsonify, send_from_directory
import os

from app.services import notes_service, NoteData

notes_bp = Blueprint("notes", __name__, url_prefix="/api/notes")


@notes_bp.route("", methods=["GET"])
def list_notes():
    """Get all notes."""
    notes = notes_service.list_notes()
    return jsonify([
        {
            "id": n.id,
            "title": n.title,
            "filename": n.filename,
            "created_at": n.created_at,
        }
        for n in notes
    ])


@notes_bp.route("", methods=["POST"])
def create_note():
    """Create a new note."""
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    content = (data.get("content") or "").strip()

    if not title or not content:
        return jsonify({"error": "Title and content are required"}), 400

    if len(title) > 120:
        return jsonify({"error": "Title too long (max 120 characters)"}), 400

    note = notes_service.create_note(title, content)
    return jsonify(
        {"message": "Note created", "id": note.id, "filename": note.filename}
    ), 201


@notes_bp.route("/<int:note_id>", methods=["GET"])
def get_note(note_id: int):
    """Get a single note with content."""
    note = notes_service.get_note(note_id)
    if not note:
        return jsonify({"error": "Not found"}), 404

    return jsonify(
        {
            "id": note.id,
            "title": note.title,
            "filename": note.filename,
            "created_at": note.created_at,
            "content": note.content,
        }
    )


@notes_bp.route("/<int:note_id>", methods=["DELETE"])
def delete_note(note_id: int):
    """Delete a note."""
    deleted = notes_service.delete_note(note_id)
    if not deleted:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"message": "Note deleted"})


@notes_bp.route("/file/<path:filename>")
def view_note_file(filename: str):
    """Serve note file for viewing."""
    from app.config import config as cfg
    notes_dir = cfg["default"].NOTES_FOLDER
    return send_from_directory(notes_dir, filename, mimetype="text/plain")