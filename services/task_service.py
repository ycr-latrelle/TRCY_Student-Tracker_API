from datetime import datetime, timezone
from config.firebase_config import get_db


# ── Get all tasks for a user ──────────────────────────────────────────────────
def get_tasks(uid: str) -> list:
    db   = get_db()
    docs = db.collection("tasks").where("uid", "==", uid).stream()
    return [{"id": doc.id, **(doc.to_dict() or {})} for doc in docs]  # type: ignore[union-attr]


# ── Create a new task ─────────────────────────────────────────────────────────
def create_task(uid: str, data: dict) -> str:
    db = get_db()

    task = {
        "uid":         uid,
        "title":       data.get("title", ""),
        "description": data.get("description", ""),
        "subjectCode": data.get("subjectCode", ""),
        "deadline":    data.get("deadline", ""),
        "priority":    data.get("priority", "medium"),
        "status":      data.get("status", "pending"),
        "type":        data.get("type", "assignment"),
        "createdAt":   datetime.now(timezone.utc).isoformat(),
        "updatedAt":   datetime.now(timezone.utc).isoformat(),
    }

    doc_id = data.get("id")
    if doc_id:
        db.collection("tasks").document(doc_id).set(task)
        return doc_id
    else:
        ref = db.collection("tasks").add(task)
        return ref[1].id


# ── Update a task ─────────────────────────────────────────────────────────────
def update_task(task_id: str, updates: dict) -> bool:
    db  = get_db()
    doc = db.collection("tasks").document(task_id)
    if not doc.get().exists:  # type: ignore[union-attr]
        return False
    updates["updatedAt"] = datetime.now(timezone.utc).isoformat()
    doc.update(updates)
    return True


# ── Delete a task ─────────────────────────────────────────────────────────────
def delete_task(task_id: str) -> bool:
    db  = get_db()
    doc = db.collection("tasks").document(task_id)
    if not doc.get().exists:  # type: ignore[union-attr]
        return False
    doc.delete()
    return True