from datetime import datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------

class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(min_length=1, max_length=80)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: "UserPublic"


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    name: str


# ---------- Meetings ----------

MeetingStatus = Literal[
    "uploaded",
    "transcribing",
    "summarizing",
    "completed",
    "failed",
]


class ActionItem(BaseModel):
    owner: str | None = None
    task: str
    due: str | None = None


class StructuredSummary(BaseModel):
    title: str
    overview: str
    key_points: list[str] = []
    decisions: list[str] = []
    action_items: list[ActionItem] = []
    participants: list[str] = []


class UtteranceSegment(BaseModel):
    speaker: str
    text: str
    start_ms: int
    end_ms: int


class MeetingPublic(BaseModel):
    meeting_id: str
    filename: str
    original_filename: str
    status: MeetingStatus
    created_at: datetime
    updated_at: datetime
    duration_seconds: float | None = None
    error: str | None = None
    summary: StructuredSummary | None = None
    transcript_preview: str | None = None
    participants: list[str] = []


class MeetingDetail(MeetingPublic):
    transcript: str | None = None
    utterances: list[UtteranceSegment] = []


class MeetingListResponse(BaseModel):
    meetings: list[MeetingPublic]


class UploadResponse(BaseModel):
    meeting_id: str
    status: MeetingStatus


class StatusResponse(BaseModel):
    meeting_id: str
    status: MeetingStatus
    error: str | None = None


class UpdateSummaryRequest(BaseModel):
    summary: StructuredSummary


TokenResponse.model_rebuild()
