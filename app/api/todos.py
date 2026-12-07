"""Todos/Tasks API blueprint."""
from flask import Blueprint, request, jsonify

from app.models import (
    get_all_todos,
    create_todo,
    toggle_todo,
    delete_todo,
)

todos_bp = Blueprint("todos", __name__, url_prefix="/api/todos")


@todos_bp.route("", methods=["GET"])
def get_todos():
    """Get all todos."""
    todos = get_all_todos()
    return jsonify([
        {
            "id": t["id"],
            "task": t["task"],
            "completed": t["completed"],
            "due_date": t["due_date"].isoformat() if t["due_date"] else None,
            "created_at": t["created_at"].isoformat() if t["created_at"] else None,
        }
        for t in todos
    ])


@todos_bp.route("", methods=["POST"])
def add_todo():
    """Create a new todo."""
    data = request.get_json(silent=True) or {}
    task = (data.get("task") or "").strip()

    if not task:
        return jsonify({"error": "Task is required"}), 400

    due_date = data.get("due_date")
    # Validate due_date format if provided
    if due_date:
        try:
            from datetime import datetime
            datetime.fromisoformat(due_date.replace("Z", "+00:00"))
        except ValueError:
            return jsonify({"error": "Invalid due_date format. Use ISO 8601."}), 400

    todo_id = create_todo(task[:500], due_date)
    return jsonify({"message": "Task added", "id": todo_id}), 201


@todos_bp.route("/<int:todo_id>", methods=["PUT"])
def toggle_todo_endpoint(todo_id: int):
    """Toggle todo completion status."""
    completed = toggle_todo(todo_id)
    if completed is None:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"completed": completed})


@todos_bp.route("/<int:todo_id>", methods=["DELETE"])
def delete_todo_endpoint(todo_id: int):
    """Delete a todo."""
    deleted = delete_todo(todo_id)
    if not deleted:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"message": "Task deleted"})