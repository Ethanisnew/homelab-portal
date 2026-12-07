"""Notes service for managing notes with .txt file storage."""
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, List

from app.config import config as cfg
from app.models import (
    get_all_notes,
    get_note_by_id,
    create_note,
    delete_note,
)


@dataclass
class NoteData:
    """Note data for API responses."""
    id: int
    title: str
    filename: str
    created_at: str  # ISO format
    content: Optional[str] = None


class NotesService:
    """Service for managing notes with .txt file storage."""

    def __init__(self, notes_dir: str = None):
        self.notes_dir = Path(notes_dir or cfg["default"].NOTES_FOLDER)
        self.notes_dir.mkdir(parents=True, exist_ok=True)

    def _generate_filename(self, title: str) -> str:
        """Generate a safe filename from title."""
        # Remove invalid characters, replace spaces with underscores
        slug = re.sub(r"[^a-zA-Z0-9_\- ]", "", title).strip().replace(" ", "_")
        slug = slug or "note"
        timestamp = int(time.time())
        return f"{slug}_{timestamp}.txt"

    def _write_note_file(self, filename: str, title: str, content: str) -> Path:
        """Write note content to .txt file."""
        filepath = self.notes_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"{title}\n\n{content}\n")
        return filepath

    def _read_note_file(self, filename: str) -> Optional[str]:
        """Read note content from .txt file."""
        filepath = self.notes_dir / filename
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return f.read()
        return None

    def _delete_note_file(self, filename: str) -> bool:
        """Delete note file."""
        filepath = self.notes_dir / filename
        if filepath.exists():
            filepath.unlink()
            return True
        return False

    def list_notes(self) -> List[NoteData]:
        """Get all notes with metadata."""
        notes = get_all_notes()
        return [
            NoteData(
                id=n["id"],
                title=n["title"],
                filename=n["filename"],
                created_at=n["created_at"].isoformat() if n["created_at"] else None,
            )
            for n in notes
        ]

    def get_note(self, note_id: int) -> Optional[NoteData]:
        """Get a single note with content."""
        note = get_note_by_id(note_id)
        if not note:
            return None

        content = self._read_note_file(note["filename"])
        return NoteData(
            id=note["id"],
            title=note["title"],
            filename=note["filename"],
            created_at=note["created_at"].isoformat() if note["created_at"] else None,
            content=content,
        )

    def create_note(self, title: str, content: str) -> NoteData:
        """Create a new note."""
        filename = self._generate_filename(title)
        self._write_note_file(filename, title, content)

        note_id = create_note(title, content, filename)

        return NoteData(
            id=note_id,
            title=title,
            filename=filename,
            created_at=None,  # Will be set by DB
            content=content,
        )

    def delete_note(self, note_id: int) -> bool:
        """Delete a note."""
        filename = delete_note(note_id)
        if filename:
            self._delete_note_file(filename)
            return True
        return False


# Singleton instance
notes_service = NotesService()