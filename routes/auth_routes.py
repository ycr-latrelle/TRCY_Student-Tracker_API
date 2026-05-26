from extensions import limiter, cache
from flask import Blueprint, request, jsonify
from services.auth_service import (
    register_user,
    login_user,
    send_password_reset,
    verify_token,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def handle_options():
    """Return 200 for CORS preflight OPTIONS requests."""
    if request.method == "OPTIONS":
        return jsonify({}), 200
    return None


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/auth/register
# ─────────────────────────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["POST", "OPTIONS"])
@limiter.limit("5 per hour", exempt_when=lambda: request.method == "OPTIONS")
def register():
    preflight = handle_options()
    if preflight:
        return preflight

    data = request.get_json(silent=True) or {}

    email        = data.get("email", "").strip()
    password     = data.get("password", "")
    username     = data.get("username", "").strip()
    student_name = data.get("student_name", "").strip()

    errors = {}
    if not email:
        errors["email"] = "Email is required."
    if not password or len(password) < 6:
        errors["password"] = "Password must be at least 6 characters."
    if not username:
        errors["username"] = "Username is required."
    if errors:
        return jsonify({"success": False, "errors": errors}), 422

    try:
        result = register_user(
            email=email,
            password=password,
            username=username,
            student_name=student_name,
        )
        cache.delete(f"user_{email}")
        return jsonify({
            "success": True,
            "message": "Account created successfully.",
            "uid": result["uid"],
            "user_id": result["user_id"],
        }), 201
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 409
    except Exception:
        return jsonify({"success": False, "message": "An unexpected error occurred."}), 500


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/auth/login
# ─────────────────────────────────────────────────────────────────────────────

@auth_bp.route("/login", methods=["POST", "OPTIONS"])
@limiter.limit("10 per minute", exempt_when=lambda: request.method == "OPTIONS")
def login():
    preflight = handle_options()
    if preflight:
        return preflight

    data = request.get_json(silent=True) or {}

    email    = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email and password are required.",
        }), 422

    cache_key  = f"user_{email}"
    cached_uid = cache.get(cache_key)

    try:
        result = login_user(email=email, password=password)
        cache.set(cache_key, result["uid"], timeout=300)
        return jsonify({
            "success": True,
            "message": "Login successful.",
            "data": result,
        }), 200
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 401
    except EnvironmentError as e:
        return jsonify({"success": False, "message": str(e)}), 500
    except Exception:
        return jsonify({"success": False, "message": "An unexpected error occurred."}), 500


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/auth/reset-password
# ─────────────────────────────────────────────────────────────────────────────

@auth_bp.route("/reset-password", methods=["POST", "OPTIONS"])
@limiter.limit("3 per hour", exempt_when=lambda: request.method == "OPTIONS")
def reset_password():
    preflight = handle_options()
    if preflight:
        return preflight

    data  = request.get_json(silent=True) or {}
    email = data.get("email", "").strip()

    if not email:
        return jsonify({"success": False, "message": "Email is required."}), 422

    send_password_reset(email)
    return jsonify({
        "success": True,
        "message": "If this email is registered, a reset link has been sent.",
    }), 200


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/auth/verify-token
# ─────────────────────────────────────────────────────────────────────────────

@auth_bp.route("/verify-token", methods=["POST", "OPTIONS"])
@limiter.limit("30 per minute", exempt_when=lambda: request.method == "OPTIONS")
def verify():
    preflight = handle_options()
    if preflight:
        return preflight

    data     = request.get_json(silent=True) or {}
    id_token = data.get("id_token", "").strip()

    if not id_token:
        return jsonify({"success": False, "message": "id_token is required."}), 422

    cache_key = f"token_{id_token[:32]}"
    cached    = cache.get(cache_key)

    if cached:
        return jsonify({
            "success": True,
            "uid": cached["uid"],
            "email": cached["email"],
            "cached": True,
        }), 200

    try:
        decoded = verify_token(id_token)
        payload = {"uid": decoded.get("uid"), "email": decoded.get("email")}
        cache.set(cache_key, payload, timeout=300)
        return jsonify({"success": True, **payload, "cached": False}), 200
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 401