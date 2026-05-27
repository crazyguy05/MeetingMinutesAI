import logging
import os
import tempfile
from dataclasses import asdict

from backend.services import s3, transcription, summarization, meetings_repo

log = logging.getLogger(__name__)


def run(meeting_id: str, s3_key: str) -> None:
    """Background pipeline: download -> transcribe -> summarize -> persist."""
    local_path: str | None = None
    try:
        meetings_repo.set_status(meeting_id, "transcribing")

        suffix = os.path.splitext(s3_key)[1] or ".audio"
        fd, local_path = tempfile.mkstemp(prefix=f"{meeting_id}_", suffix=suffix)
        os.close(fd)
        log.info("Downloading %s -> %s", s3_key, local_path)
        s3.download_file(s3_key, local_path)

        result = transcription.transcribe(local_path)
        log.info("Transcription complete: %d utterances, %.1fs", len(result.utterances), result.duration_seconds)

        utt_dicts = [asdict(u) for u in result.utterances]
        transcript_key = f"transcripts/{meeting_id}.txt"
        try:
            s3.upload_text(result.full_text, transcript_key)
        except Exception:
            log.warning("Transcript upload to S3 failed (continuing)", exc_info=True)
            transcript_key = None

        meetings_repo.set_transcription(
            meeting_id=meeting_id,
            transcript=result.full_text,
            utterances=utt_dicts,
            duration_seconds=result.duration_seconds,
            participants=result.speakers,
            transcript_key=transcript_key,
        )

        meetings_repo.set_status(meeting_id, "summarizing")
        dialogue = transcription.utterances_as_dialogue(result.utterances) or result.full_text
        summary = summarization.summarize(dialogue, known_speakers=result.speakers)
        meetings_repo.set_summary(meeting_id, summary.model_dump())
        log.info("Summary written for %s", meeting_id)

    except Exception as e:
        log.exception("Pipeline failed for %s", meeting_id)
        meetings_repo.set_status(meeting_id, "failed", error=str(e))
    finally:
        if local_path and os.path.exists(local_path):
            try:
                os.remove(local_path)
            except OSError:
                pass
