import os
import firebase_admin
from firebase_admin import credentials, auth, firestore
from dotenv import load_dotenv

load_dotenv()

_app = None

def init_firebase():
    """Initialize Firebase Admin SDK (safe to call multiple times)."""
    global _app
    if _app is not None:
        return

    service_account_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH", "serviceAccountKey.json")

    if not os.path.exists(service_account_path):
        raise FileNotFoundError(
            f"Firebase service account file not found at: '{service_account_path}'\n"
            "Download it from Firebase Console > Project Settings > Service Accounts."
        )

    cred = credentials.Certificate(service_account_path)
    _app = firebase_admin.initialize_app(cred)
    print("✅ Firebase initialized successfully.")


def get_auth():
    """Returns Firebase Auth client."""
    return auth


def get_db():
    """Returns Firestore client."""
    return firestore.client()
