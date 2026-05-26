from datetime import datetime, timezone
from config.firebase_config import get_db


def _fmt_time(hour: int, minute: int) -> str:
    return f"{str(hour).zfill(2)}:{str(minute).zfill(2)}"


# ── Get all schedules for a user ──────────────────────────────────────────────
def get_schedules(uid: str) -> list:
    db   = get_db()
    docs = db.collection("schedules").where("uid", "==", uid).stream()
    return [{"id": doc.id, **(doc.to_dict() or {})} for doc in docs]  # type: ignore[union-attr]


# ── Create a new schedule ─────────────────────────────────────────────────────
def create_schedule(uid: str, data: dict) -> str:
    db = get_db()

    schedule = {
        "uid":         uid,
        "subjectName": data.get("subjectName", ""),
        "subjectCode": data.get("subjectCode", ""),
        "teacher":     data.get("teacher", ""),
        "room":        data.get("room", ""),
        "startTime":   _fmt_time(data.get("startHour", 8), data.get("startMinute", 0)),
        "endTime":     _fmt_time(data.get("endHour", 10), data.get("endMinute", 0)),
        "days":        data.get("days", []),
        "type":        data.get("type", "onsite"),
        "createdAt":   datetime.now(timezone.utc).isoformat(),
        "updatedAt":   datetime.now(timezone.utc).isoformat(),
    }

    # Use client-provided id so Flutter can match local ↔ remote
    doc_id = data.get("id")
    if doc_id:
        db.collection("schedules").document(doc_id).set(schedule)
        return doc_id
    else:
        ref = db.collection("schedules").add(schedule)
        return ref[1].id


# ── Delete a schedule ─────────────────────────────────────────────────────────
def delete_schedule(schedule_id: str) -> bool:
    db  = get_db()
    doc = db.collection("schedules").document(schedule_id)
    if not doc.get().exists:  # type: ignore[union-attr]
        return False
    doc.delete()
    return True