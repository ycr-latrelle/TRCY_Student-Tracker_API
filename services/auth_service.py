import os
import random
import requests
from datetime import datetime, timezone
from firebase_admin import auth, exceptions as firebase_exceptions
from config.firebase_config import get_auth, get_db

FIREBASE_API_KEY = os.getenv("FIREBASE_API_KEY")
SIGN_IN_URL = (
    "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword"
    "?key={api_key}"
)

def _generate_unique_user_id() -> str:
    """Generate unique user ID starting with '525' + 6 random digits."""
    random_digits = ''.join([str(random.randint(0, 9)) for _ in range(6)])
    return f"525{random_digits}"

def register_user(email: str, password: str, username: str, student_name: str = ""):
    """
    1. Creates user in Firebase Authentication.
    2. Generates unique User ID starting with '525'.
    3. Stores profile data in Firestore 'users' collection.
    Returns the new user's UID and generated user_id.
    """
    firebase_auth = get_auth()
    db = get_db()
    
    # ── Create in Firebase Auth ─
    try:
        user_record = firebase_auth.create_user(
            email=email,
            password=password,
            display_name=username,
        )
    except firebase_exceptions.AlreadyExistsError:
        raise ValueError("An account with this email already exists.")
    except Exception as e:
        raise ValueError(f"Registration failed: {str(e)}")

    # ── Generate unique User ID ──
    user_id = _generate_unique_user_id()
    
    # ─ Store profile in Firestore ──
    try:
        db.collection("users").document(user_record.uid).set({
            "uid": user_record.uid,
            "user_id": user_id,
            "email": email,
            "username": username,
            "student_name": student_name,
            "nickname": "",          # ADD THIS
            "school": "",            # ADD THIS
            "program": "",           # ADD THIS
            "section": "",           # ADD THIS
            "role": "student",
            "profile_picture": "",
            "bio": "",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "is_active": True,
        })
    except Exception as e:
        # Rollback: delete the Auth user if Firestore write fails
        firebase_auth.delete_user(user_record.uid)
        raise ValueError(f"Failed to save user profile: {str(e)}")

    return {"uid": user_record.uid, "user_id": user_id}

def login_user(email: str, password: str) -> dict:
    """Login and return profile data including unique User ID."""
    if not FIREBASE_API_KEY:
        raise EnvironmentError("FIREBASE_API_KEY is not set in .env")
    
    response = requests.post(
        SIGN_IN_URL.format(api_key=FIREBASE_API_KEY),
        json={"email": email, "password": password, "returnSecureToken": True},
        timeout=10,
    )

    data = response.json()

    if not response.ok:
        error_message = data.get("error", {}).get("message", "Login failed.")
        if error_message in ("EMAIL_NOT_FOUND", "INVALID_LOGIN_CREDENTIALS", "WRONG_PASSWORD"):
            raise ValueError("Invalid email or password.")
        if error_message == "USER_DISABLED":
            raise ValueError("This account has been disabled.")
        raise ValueError(f"Authentication error: {error_message}")

    uid = data["localId"]
    id_token = data["idToken"]
    refresh_token = data["refreshToken"]

    db = get_db()
    user_doc = db.collection("users").document(uid).get()  # type: ignore[union-attr]
    profile = user_doc.to_dict() if user_doc.exists else {}  # type: ignore[union-attr]

    return {
        "uid": uid,
        "user_id": profile.get("user_id", ""),
        "id_token": id_token,
        "refresh_token": refresh_token,
        "email": data.get("email"),
        "username": profile.get("username", ""),
        "student_name": profile.get("student_name", ""),
        "nickname": profile.get("nickname", ""),
        "school": profile.get("school", ""),
        "program": profile.get("program", ""),
        "section": profile.get("section", ""),
        "profile_picture": profile.get("profile_picture", ""),
        "bio": profile.get("bio", ""),
        "role": profile.get("role", "student"),
    }

def get_user_profile(uid: str) -> dict | None:
    """Fetch user profile from Firestore by Firebase UID."""
    db = get_db()
    user_doc = db.collection("users").document(uid).get()  # type: ignore[union-attr]
    
    if not user_doc.exists:  # type: ignore[union-attr]
        return None
    
    return user_doc.to_dict()  # type: ignore[union-attr]

def update_user_profile(uid: str, updates: dict) -> bool:
    """Update user profile in Firestore."""
    db = get_db()
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    allowed_fields = [
        "username", "student_name", "nickname", "school", 
        "program", "section", "bio", "profile_picture"
    ]
    filtered_updates = {k: v for k, v in updates.items() if k in allowed_fields}
    
    if filtered_updates:
        db.collection("users").document(uid).update(filtered_updates)  # type: ignore[union-attr]
    return True

def send_password_reset(email: str) -> None:
    """Sends a password reset email via Firebase Auth."""
    try:
        _send_reset_via_rest(email)
    except Exception:
        pass

def _send_reset_via_rest(email: str) -> None:
    """Triggers Firebase to send the reset email directly."""
    if not FIREBASE_API_KEY:
        return
    requests.post(
        f"https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={FIREBASE_API_KEY}",
        json={"requestType": "PASSWORD_RESET", "email": email},
        timeout=10,
    )

def verify_token(id_token: str) -> dict:
    """Verifies a Firebase ID token."""
    firebase_auth = get_auth()
    try:
        decoded = firebase_auth.verify_id_token(id_token)
        return decoded
    except firebase_auth.ExpiredIdTokenError:
        raise ValueError("Token has expired. Please log in again.")
    except firebase_auth.InvalidIdTokenError:
        raise ValueError("Invalid token.")
    except Exception as e:
        raise ValueError(f"Token verification failed: {str(e)}")