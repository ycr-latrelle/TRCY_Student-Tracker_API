from datetime import datetime, timezone
from config.firebase_config import get_db

def get_profile_by_user_id(user_id: str):
    """Fetch profile by the unique user_id (525XXXXXX format)."""
    db = get_db()
    docs = db.collection("users").where("user_id", "==", user_id).limit(1).stream()  # type: ignore[union-attr]
    
    for doc in docs:
        return {"uid": doc.id, **(doc.to_dict() or {})}
    return None

def get_profile_by_uid(uid: str):
    """Fetch profile by Firebase UID."""
    db = get_db()
    doc = db.collection("users").document(uid).get()  # type: ignore[union-attr]
    
    if not doc.exists:  # type: ignore[union-attr]
        return None
    return {"uid": doc.id, **(doc.to_dict() or {})}  # type: ignore[union-attr]

def update_profile(uid: str, updates: dict):
    """Update user profile fields."""
    db = get_db()

    allowed_fields = [
        "username", "student_name", "nickname", "school",
        "program", "section", "bio", "profile_picture"
    ]
    filtered_updates = {k: v for k, v in updates.items() if k in allowed_fields}

    # Add updated_at AFTER filtering so it always gets saved
    filtered_updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    if filtered_updates:
        db.collection("users").document(uid).update(filtered_updates)
    return True

def upload_profile_picture(uid: str, photo_url: str):
    """Update profile picture URL."""
    return update_profile(uid, {"profile_picture": photo_url})

def update_bio(uid: str, bio: str):
    """Update user bio."""
    return update_profile(uid, {"bio": bio})