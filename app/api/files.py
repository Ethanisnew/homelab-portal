"""File upload API blueprint."""
from flask import Blueprint, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os

from app.models import get_all_files, create_file_record
from app.config import config as cfg

files_bp = Blueprint("files", __name__, url_prefix="/api/files")


@files_bp.route("", methods=["GET"])
def list_files():
    """Get all uploaded files."""
    files = get_all_files()
    return jsonify([
        {
            "id": f["id"],
            "filename": f["filename"],
            "filesize": f["filesize"],
            "uploaded_at": f["uploaded_at"].isoformat() if f["uploaded_at"] else None,
        }
        for f in files
    ])


@files_bp.route("/upload", methods=["POST"])
def upload_file():
    """Upload a file."""
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "No file selected"}), 400

    filename = secure_filename(file.filename)
    if not filename:
        return jsonify({"error": "Invalid filename"}), 400

    upload_folder = cfg["default"].UPLOAD_FOLDER
    path = os.path.join(upload_folder, filename)
    file.save(path)

    filesize = os.path.getsize(path)
    create_file_record(filename, path, filesize)

    return jsonify({"message": "File uploaded", "filename": filename}), 201


@files_bp.route("/download/<path:filename>")
def download_file(filename: str):
    """Download a file."""
    upload_folder = cfg["default"].UPLOAD_FOLDER
    return send_from_directory(upload_folder, filename, as_attachment=True)