"""Shared pytest fixtures.

We mock MongoDB with mongomock and the external services (S3, AssemblyAI, OpenRouter)
with monkeypatches so tests run with zero external dependencies.
"""
import os
import sys
from pathlib import Path

# Make backend importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Set env BEFORE settings are imported
os.environ.setdefault("MONGO_URI", "mongodb://test")
os.environ.setdefault("AWS_BUCKET_NAME", "test-bucket")
os.environ.setdefault("ASSEMBLYAI_API_KEY", "test-aai")
os.environ.setdefault("OPENROUTER_API_KEY", "test-or")
os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret-test-secret")

import mongomock
import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.config import get_settings


@pytest.fixture(autouse=True)
def _mock_mongo(monkeypatch):
    client = mongomock.MongoClient()
    monkeypatch.setattr(database, "get_client", lambda: client)
    yield
    client.close()


@pytest.fixture(autouse=True)
def _stub_external(monkeypatch):
    """Stub S3, AssemblyAI, and the LLM client so pipeline can run end-to-end."""
    from backend.services import s3, transcription, summarization
    from backend.schemas import StructuredSummary, ActionItem

    monkeypatch.setattr(s3, "upload_fileobj", lambda *a, **k: "s3://stub")
    monkeypatch.setattr(s3, "upload_text", lambda *a, **k: "s3://stub")
    monkeypatch.setattr(s3, "download_file", lambda key, dest: open(dest, "wb").close() or dest)
    monkeypatch.setattr(s3, "get_text", lambda *a, **k: "stub")

    def fake_transcribe(_path):
        return transcription.TranscriptionResult(
            full_text="Speaker A: hello world. Speaker B: hi there.",
            utterances=[
                transcription.Utterance(speaker="Speaker A", text="hello world", start_ms=0, end_ms=1000),
                transcription.Utterance(speaker="Speaker B", text="hi there", start_ms=1000, end_ms=2000),
            ],
            duration_seconds=2.0,
            speakers=["Speaker A", "Speaker B"],
        )

    monkeypatch.setattr(transcription, "transcribe", fake_transcribe)

    def fake_summarize(_transcript, known_speakers=None):
        return StructuredSummary(
            title="Test Meeting",
            overview="A short test.",
            key_points=["point 1", "point 2"],
            decisions=["ship it"],
            action_items=[ActionItem(owner="A", task="follow up", due=None)],
            participants=known_speakers or [],
        )

    monkeypatch.setattr(summarization, "summarize", fake_summarize)
    get_settings.cache_clear()


@pytest.fixture
def client():
    from backend.main import app
    # `with` triggers lifespan, which creates the unique-email index.
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_client(client):
    r = client.post(
        "/auth/signup",
        json={"email": "alice@example.com", "password": "supersecret123", "name": "Alice"},
    )
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client
