from extensions import limiter, cache
from flask import Blueprint, request, jsonify
from services.task_service import get_tasks, create_task, update_task, delete_task

task_bp = Blueprint("task", __name__, url_prefix="/api/tasks")


def handle_options():
    if request.method == "OPTIONS":
        return jsonify({}), 200
    return None


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/tasks/<uid>
# ─────────────────────────────────────────────────────────────────────────────

@task_bp.route("/<uid>", methods=["GET", "OPTIONS"])
@limiter.limit("60 per minute", exempt_when=lambda: request.method == "OPTIONS")
def fetch_tasks(uid):
    preflight = handle_options()
    if preflight:
        return preflight

    cache_key = f"tasks_{uid}"
    cached    = cache.get(cache_key)

    if cached:
        return jsonify({"success": True, "tasks": cached, "cached": True}), 200

    try:
        tasks = get_tasks(uid)
        cache.set(cache_key, tasks, timeout=120)
        return jsonify({"success": True, "tasks": tasks}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/tasks
# ─────────────────────────────────────────────────────────────────────────────

@task_bp.route("", methods=["POST", "OPTIONS"])
@limiter.limit("60 per minute", exempt_when=lambda: request.method == "OPTIONS")
def add_task():
    preflight = handle_options()
    if preflight:
        return preflight

    data = request.get_json(silent=True) or {}
    uid  = data.get("uid", "").strip()

    if not uid:
        return jsonify({"success": False, "message": "uid is required."}), 422
    if not data.get("title"):
        return jsonify({"success": False, "message": "title is required."}), 422

    try:
        task_id = create_task(uid, data)
        cache.delete(f"tasks_{uid}")
        return jsonify({
            "success": True,
            "message": "Task created.",
            "id": task_id,
        }), 201
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# PUT /api/tasks/<task_id>
# ─────────────────────────────────────────────────────────────────────────────

@task_bp.route("/<task_id>", methods=["PUT", "OPTIONS"])
@limiter.limit("60 per minute", exempt_when=lambda: request.method == "OPTIONS")
def edit_task(task_id):
    preflight = handle_options()
    if preflight:
        return preflight

    data = request.get_json(silent=True) or {}

    try:
        success = update_task(task_id, data)
        if not success:
            return jsonify({"success": False, "message": "Task not found."}), 404
        # Invalidate cache for this user if uid provided
        uid = data.get("uid")
        if uid:
            cache.delete(f"tasks_{uid}")
        return jsonify({"success": True, "message": "Task updated."}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# DELETE /api/tasks/<task_id>
# ─────────────────────────────────────────────────────────────────────────────

@task_bp.route("/<task_id>", methods=["DELETE", "OPTIONS"])
@limiter.limit("60 per minute", exempt_when=lambda: request.method == "OPTIONS")
def remove_task(task_id):
    preflight = handle_options()
    if preflight:
        return preflight

    try:
        success = delete_task(task_id)
        if not success:
            return jsonify({"success": False, "message": "Task not found."}), 404
        return jsonify({"success": True, "message": "Task deleted."}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500