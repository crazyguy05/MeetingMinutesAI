import logging
import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse

from backend.config import get_settings
from backend.deps import get_current_user
from backend.schemas import (
    MeetingDetail, MeetingListResponse, StatusResponse, UploadResponse,
    UpdateSummaryRequest, UserPublic,
)
from backend.services import meetings_repo, pipeline, s3

log = logging.getLogger(__name__)
router = APIRouter(prefix="/meetings", tags=["meetings"])

MAX_BYTES = 0  # initialized lazily


def _max_bytes() -> int:
    return get_settings().max_upload_mb * 1024 * 1024


@router.post("", response_model=UploadResponse, status_code=201)
async def upload(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    user: UserPublic = Depends(get_current_user),
) -> UploadResponse:
    settings = get_settings()

    if file.content_type not in settings.allowed_mimes_set:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported audio type {file.content_type!r}. "
                   f"Allowed: {sorted(settings.allowed_mimes_set)}",
        )

    contents = await file.read()
    size = len(contents)
    if size == 0:
        raise HTTPException(status_code=400, detail="Empty file")
    if size > _max_bytes():
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size / 1_048_576:.1f} MB). Max {settings.max_upload_mb} MB.",
        )

    meeting_id = str(uuid.uuid4())
    safe_name = (file.filename or "audio").replace("/", "_").replace("\\", "_")
    s3_key = f"uploads/{user.id}/{meeting_id}_{safe_name}"

    import io
    s3.upload_fileobj(io.BytesIO(contents), s3_key, content_type=file.content_type)
    meetings_repo.create(user.id, meeting_id, s3_key, original_filename=safe_name)

    background.add_task(pipeline.run, meeting_id, s3_key)
    return UploadResponse(meeting_id=meeting_id, status="uploaded")


@router.get("", response_model=MeetingListResponse)
def list_meetings(
    q: str | None = Query(default=None, max_length=200),
    user: UserPublic = Depends(get_current_user),
) -> MeetingListResponse:
    docs = meetings_repo.list_for_owner(user.id, q=q)
    return MeetingListResponse(meetings=[meetings_repo.to_public(d) for d in docs])


def _get_or_404(meeting_id: str, user: UserPublic) -> dict:
    doc = meetings_repo.get_for_owner(meeting_id, user.id)
    if not doc:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return doc


@router.get("/{meeting_id}", response_model=MeetingDetail)
def get_meeting(meeting_id: str, user: UserPublic = Depends(get_current_user)) -> MeetingDetail:
    return meetings_repo.to_detail(_get_or_404(meeting_id, user))


@router.get("/{meeting_id}/status", response_model=StatusResponse)
def status(meeting_id: str, user: UserPublic = Depends(get_current_user)) -> StatusResponse:
    doc = _get_or_404(meeting_id, user)
    return StatusResponse(meeting_id=meeting_id, status=doc["status"], error=doc.get("error"))


@router.put("/{meeting_id}/summary", response_model=MeetingDetail)
def update_summary(
    meeting_id: str,
    req: UpdateSummaryRequest,
    user: UserPublic = Depends(get_current_user),
) -> MeetingDetail:
    _get_or_404(meeting_id, user)
    meetings_repo.set_summary(meeting_id, req.summary.model_dump())
    return meetings_repo.to_detail(_get_or_404(meeting_id, user))


@router.post("/{meeting_id}/retry", response_model=StatusResponse, status_code=202)
def retry(
    meeting_id: str,
    background: BackgroundTasks,
    user: UserPublic = Depends(get_current_user),
) -> StatusResponse:
    doc = _get_or_404(meeting_id, user)
    if doc["status"] in ("transcribing", "summarizing"):
        raise HTTPException(status_code=409, detail="Already in progress")
    meetings_repo.set_status(meeting_id, "uploaded", error=None)
    background.add_task(pipeline.run, meeting_id, doc["s3_key"])
    return StatusResponse(meeting_id=meeting_id, status="uploaded", error=None)


@router.delete("/{meeting_id}", status_code=204)
def delete_meeting(meeting_id: str, user: UserPublic = Depends(get_current_user)) -> None:
    if not meetings_repo.delete_for_owner(meeting_id, user.id):
        raise HTTPException(status_code=404, detail="Meeting not found")


# ---------- Export ----------

def _summary_to_markdown(doc: dict) -> str:
    s = doc.get("summary") or {}
    lines = [f"# {s.get('title') or 'Meeting Minutes'}", ""]
    if doc.get("created_at"):
        lines.append(f"_Date: {doc['created_at'].strftime('%Y-%m-%d %H:%M UTC')}_")
    if doc.get("duration_seconds"):
        m, sec = divmod(int(doc["duration_seconds"]), 60)
        lines.append(f"_Duration: {m}m {sec}s_")
    if s.get("participants"):
        lines.append(f"_Participants: {', '.join(s['participants'])}_")
    lines.append("")
    if s.get("overview"):
        lines += ["## Overview", s["overview"], ""]
    if s.get("key_points"):
        lines.append("## Key Points")
        lines += [f"- {kp}" for kp in s["key_points"]]
        lines.append("")
    if s.get("decisions"):
        lines.append("## Decisions")
        lines += [f"- {d}" for d in s["decisions"]]
        lines.append("")
    if s.get("action_items"):
        lines.append("## Action Items")
        for ai in s["action_items"]:
            if isinstance(ai, dict):
                owner = ai.get("owner") or "—"
                due = f" (due {ai['due']})" if ai.get("due") else ""
                lines.append(f"- **{owner}**: {ai.get('task','')}{due}")
            else:
                lines.append(f"- {ai}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


@router.get("/{meeting_id}/export.md", response_class=PlainTextResponse)
def export_md(meeting_id: str, user: UserPublic = Depends(get_current_user)) -> str:
    doc = _get_or_404(meeting_id, user)
    return _summary_to_markdown(doc)


@router.get("/{meeting_id}/transcript.txt", response_class=PlainTextResponse)
def export_transcript(meeting_id: str, user: UserPublic = Depends(get_current_user)) -> str:
    doc = _get_or_404(meeting_id, user)
    utts = doc.get("utterances") or []
    if utts:
        return "\n".join(f"{u['speaker']}: {u['text']}" for u in utts)
    return doc.get("transcript") or ""
