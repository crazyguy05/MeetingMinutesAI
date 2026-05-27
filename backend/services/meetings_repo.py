from datetime import datetime, timezone
from typing import Any
from bson import ObjectId

from backend.database import meetings_collection
from backend.schemas import (
    MeetingPublic, MeetingDetail, StructuredSummary, ActionItem, UtteranceSegment
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def create(owner_id: str, meeting_id: str, s3_key: str, original_filename: str) -> None:
    now = _now()
    meetings_collection().insert_one({
        "meeting_id": meeting_id,
        "owner_id": ObjectId(owner_id),
        "s3_key": s3_key,
        "filename": s3_key,
        "original_filename": original_filename,
        "status": "uploaded",
        "transcript_key": None,
        "transcript": None,
        "utterances": [],
        "summary": None,
        "duration_seconds": None,
        "participants": [],
        "error": None,
        "created_at": now,
        "updated_at": now,
    })


def set_status(meeting_id: str, status: str, error: str | None = None) -> None:
    update: dict[str, Any] = {"status": status, "updated_at": _now()}
    if error is not None:
        update["error"] = error
    meetings_collection().update_one({"meeting_id": meeting_id}, {"$set": update})


def set_transcription(
    meeting_id: str,
    transcript: str,
    utterances: list[dict],
    duration_seconds: float,
    participants: list[str],
    transcript_key: str | None,
) -> None:
    meetings_collection().update_one(
        {"meeting_id": meeting_id},
        {"$set": {
            "transcript": transcript,
            "utterances": utterances,
            "duration_seconds": duration_seconds,
            "participants": participants,
            "transcript_key": transcript_key,
            "updated_at": _now(),
        }},
    )


def set_summary(meeting_id: str, summary: dict) -> None:
    meetings_collection().update_one(
        {"meeting_id": meeting_id},
        {"$set": {"summary": summary, "status": "completed", "updated_at": _now(), "error": None}},
    )


def get_for_owner(meeting_id: str, owner_id: str) -> dict | None:
    return meetings_collection().find_one(
        {"meeting_id": meeting_id, "owner_id": ObjectId(owner_id)}
    )


def list_for_owner(owner_id: str, q: str | None = None) -> list[dict]:
    filt: dict[str, Any] = {"owner_id": ObjectId(owner_id)}
    if q:
        filt["$or"] = [
            {"original_filename": {"$regex": q, "$options": "i"}},
            {"summary.title": {"$regex": q, "$options": "i"}},
            {"summary.overview": {"$regex": q, "$options": "i"}},
            {"summary.key_points": {"$regex": q, "$options": "i"}},
            {"summary.decisions": {"$regex": q, "$options": "i"}},
            {"transcript": {"$regex": q, "$options": "i"}},
        ]
    cursor = meetings_collection().find(filt).sort("created_at", -1).limit(200)
    return list(cursor)


def delete_for_owner(meeting_id: str, owner_id: str) -> bool:
    res = meetings_collection().delete_one(
        {"meeting_id": meeting_id, "owner_id": ObjectId(owner_id)}
    )
    return res.deleted_count > 0


# ---------- doc -> schema ----------

def _summary_from_doc(d: dict | None) -> StructuredSummary | None:
    if not d:
        return None
    return StructuredSummary(
        title=d.get("title", ""),
        overview=d.get("overview", ""),
        key_points=list(d.get("key_points") or []),
        decisions=list(d.get("decisions") or []),
        action_items=[
            ActionItem(**ai) if isinstance(ai, dict) else ActionItem(task=str(ai))
            for ai in (d.get("action_items") or [])
        ],
        participants=list(d.get("participants") or []),
    )


def to_public(doc: dict) -> MeetingPublic:
    summary = _summary_from_doc(doc.get("summary"))
    transcript = doc.get("transcript") or None
    preview = (transcript[:240] + "...") if transcript and len(transcript) > 240 else transcript
    return MeetingPublic(
        meeting_id=doc["meeting_id"],
        filename=doc.get("filename", ""),
        original_filename=doc.get("original_filename", ""),
        status=doc.get("status", "uploaded"),
        created_at=doc["created_at"],
        updated_at=doc.get("updated_at", doc["created_at"]),
        duration_seconds=doc.get("duration_seconds"),
        error=doc.get("error"),
        summary=summary,
        transcript_preview=preview,
        participants=list(doc.get("participants") or []),
    )


def to_detail(doc: dict) -> MeetingDetail:
    pub = to_public(doc)
    utterances = [UtteranceSegment(**u) for u in (doc.get("utterances") or [])]
    return MeetingDetail(
        **pub.model_dump(),
        transcript=doc.get("transcript"),
        utterances=utterances,
    )
