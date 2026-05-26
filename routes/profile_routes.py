from extensions import limiter, cache
from flask import Blueprint, request, jsonify
from services.auth_service import verify_token
from services.profile_service import get_profile_by_uid, get_profile_by_user_id, update_profile

profile_bp = Blueprint("profile", __name__, url_prefix="/api/profile")

def handle_options():
    if request.method == "OPTIONS":
        return jsonify({}), 200
    return None

def get_auth_header():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:]
    return None

# ─────────────────────────────────────────────────────────────────────────────
# GET /api/profile/me - Get current user's profile
# ─────────────────────────────────────────────────────────────────────────────
@profile_bp.route("/me", methods=["GET", "OPTIONS"], endpoint="get_profile")
@limiter.limit("60 per minute", exempt_when=lambda: request.method == "OPTIONS")
def get_my_profile():
    preflight = handle_options()
    if preflight:
        return preflight
    
    id_token = get_auth_header()
    if not id_token:
        return jsonify({"success": False, "message": "Authorization required."}), 401

    try:
        decoded = verify_token(id_token)
        uid = decoded.get("uid")
        
        if not uid:
            return jsonify({"success": False, "message": "Invalid token."}), 401
        
        cache_key = f"profile_{uid}"
        cached = cache.get(cache_key)
        
        if cached:
            return jsonify({"success": True, "profile": cached, "cached": True}), 200
        
        from config.firebase_config import get_db
        db = get_db()
        user_doc = db.collection("users").document(uid).get()  # type: ignore[union-attr]
        
        if not user_doc.exists:  # type: ignore[union-attr]
            return jsonify({"success": False, "message": "Profile not found."}), 404
        
        profile_data = user_doc.to_dict()  # type: ignore[union-attr]
        
        cache.set(cache_key, profile_data, timeout=300)
        return jsonify({"success": True, "profile": profile_data}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 401
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# ─────────────────────────────────────────────────────────────────────────────
# GET /api/profile/<user_id> - Get profile by unique user_id (525XXXXXX)
# ─────────────────────────────────────────────────────────────────────────────
@profile_bp.route("/<user_id>", methods=["GET", "OPTIONS"], endpoint="get_public_profile")
@limiter.limit("60 per minute", exempt_when=lambda: request.method == "OPTIONS")
def get_public_profile_route(user_id):
    preflight = handle_options()
    if preflight:
        return preflight
    
    try:
        profile = get_profile_by_user_id(user_id)
        if not profile:
            return jsonify({"success": False, "message": "User not found."}), 404
        
        public_profile = {
            "user_id": profile.get("user_id"),
            "username": profile.get("username"),
            "student_name": profile.get("student_name"),
            "profile_picture": profile.get("profile_picture"),
            "bio": profile.get("bio"),
            "role": profile.get("role"),
            "created_at": profile.get("created_at"),
        }
        
        return jsonify({"success": True, "profile": public_profile}), 200
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# ─────────────────────────────────────────────────────────────────────────────
# PUT /api/profile/me - Update current user's profile
# ─────────────────────────────────────────────────────────────────────────────
@profile_bp.route("/me", methods=["PUT", "OPTIONS"], endpoint="update_profile")
@limiter.limit("30 per minute", exempt_when=lambda: request.method == "OPTIONS")
def update_my_profile():
    preflight = handle_options()
    if preflight:
        return preflight
    
    id_token = get_auth_header()
    if not id_token:
        return jsonify({"success": False, "message": "Authorization required."}), 401

    try:
        decoded = verify_token(id_token)
        uid = decoded.get("uid")
        
        if not uid:
            return jsonify({"success": False, "message": "Invalid token."}), 401
        
        data = request.get_json(silent=True) or {}
        # ← UPDATED: Added nickname, school, program, section
        allowed_fields = ["username", "student_name", "nickname", "school", "program", "section", "bio", "profile_picture"]
        updates = {k: v for k, v in data.items() if k in allowed_fields}
        
        if not updates:
            return jsonify({"success": False, "message": "No valid fields to update."}), 422
        
        update_profile(uid, updates)
        cache.delete(f"profile_{uid}")
        
        return jsonify({"success": True, "message": "Profile updated."}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 401
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# ─────────────────────────────────────────────────────────────────────────────
# POST /api/profile/me/picture - Upload profile picture URL
# ─────────────────────────────────────────────────────────────────────────────
@profile_bp.route("/me/picture", methods=["POST", "OPTIONS"], endpoint="upload_picture")
@limiter.limit("10 per minute", exempt_when=lambda: request.method == "OPTIONS")
def upload_picture_route():
    preflight = handle_options()
    if preflight:
        return preflight
    
    id_token = get_auth_header()
    if not id_token:
        return jsonify({"success": False, "message": "Authorization required."}), 401

    try:
        decoded = verify_token(id_token)
        uid = decoded.get("uid")
        
        if not uid:
            return jsonify({"success": False, "message": "Invalid token."}), 401
        
        data = request.get_json(silent=True) or {}
        photo_url = data.get("photo_url", "").strip()
        
        if not photo_url:
            return jsonify({"success": False, "message": "photo_url is required."}), 422
        
        update_profile(uid, {"profile_picture": photo_url})
        cache.delete(f"profile_{uid}")
        
        return jsonify({"success": True, "message": "Profile picture updated."}), 200
        
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 401
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500