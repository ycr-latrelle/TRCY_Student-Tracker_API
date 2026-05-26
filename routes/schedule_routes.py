from extensions import limiter, cache
from flask import Blueprint, request, jsonify
from services.schedule_service import get_schedules, create_schedule, delete_schedule

schedule_bp = Blueprint("schedule", __name__, url_prefix="/api/schedule")


def handle_options():
    if request.method == "OPTIONS":
        return jsonify({}), 200
    return None


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/schedule/<uid>
# ─────────────────────────────────────────────────────────────────────────────

@schedule_bp.route("/<uid>", methods=["GET", "OPTIONS"])
@limiter.limit("60 per minute", exempt_when=lambda: request.method == "OPTIONS")
def fetch_schedules(uid):
    preflight = handle_options()
    if preflight:
        return preflight

    cache_key = f"schedules_{uid}"
    cached    = cache.get(cache_key)

    if cached:
        return jsonify({"success": True, "schedules": cached, "cached": True}), 200

    try:
        schedules = get_schedules(uid)
        cache.set(cache_key, schedules, timeout=120)
        return jsonify({"success": True, "schedules": schedules}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/schedule
# ─────────────────────────────────────────────────────────────────────────────

@schedule_bp.route("", methods=["POST", "OPTIONS"])
@limiter.limit("30 per minute", exempt_when=lambda: request.method == "OPTIONS")
def add_schedule():
    preflight = handle_options()
    if preflight:
        return preflight

    data = request.get_json(silent=True) or {}
    uid  = data.get("uid", "").strip()

    if not uid:
        return jsonify({"success": False, "message": "uid is required."}), 422
    if not data.get("subjectName"):
        return jsonify({"success": False, "message": "subjectName is required."}), 422
    if not data.get("days"):
        return jsonify({"success": False, "message": "At least one day is required."}), 422

    try:
        schedule_id = create_schedule(uid, data)
        cache.delete(f"schedules_{uid}")
        return jsonify({
            "success": True,
            "message": "Schedule created.",
            "id": schedule_id,
        }), 201
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


# ─────────────────────────────────────────────────────────────────────────────
# DELETE /api/schedule/<schedule_id>
# ─────────────────────────────────────────────────────────────────────────────

@schedule_bp.route("/item/<schedule_id>", methods=["DELETE", "OPTIONS"])
@limiter.limit("30 per minute", exempt_when=lambda: request.method == "OPTIONS")
def remove_schedule(schedule_id):
    preflight = handle_options()
    if preflight:
        return preflight

    try:
        success = delete_schedule(schedule_id)
        if not success:
            return jsonify({"success": False, "message": "Schedule not found."}), 404
        return jsonify({"success": True, "message": "Schedule deleted."}), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500