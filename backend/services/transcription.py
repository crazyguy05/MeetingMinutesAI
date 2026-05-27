import logging
from dataclasses import dataclass
import assemblyai as aai

from backend.config import get_settings

log = logging.getLogger(__name__)


@dataclass
class Utterance:
    speaker: str
    text: str
    start_ms: int
    end_ms: int


@dataclass
class TranscriptionResult:
    full_text: str
    utterances: list[Utterance]
    duration_seconds: float
    speakers: list[str]


def _configure() -> None:
    aai.settings.api_key = get_settings().assemblyai_api_key


def transcribe(audio_path: str) -> TranscriptionResult:
    """Transcribe an audio file with speaker diarization via AssemblyAI."""
    _configure()
    config = aai.TranscriptionConfig(
        speaker_labels=True,
        punctuate=True,
        format_text=True,
    )
    transcriber = aai.Transcriber(config=config)
    log.info("Submitting audio to AssemblyAI: %s", audio_path)
    transcript = transcriber.transcribe(audio_path)

    if transcript.status == aai.TranscriptStatus.error:
        raise RuntimeError(f"AssemblyAI failed: {transcript.error}")

    utterances: list[Utterance] = []
    speakers_seen: list[str] = []
    if transcript.utterances:
        for u in transcript.utterances:
            speaker = f"Speaker {u.speaker}" if u.speaker else "Speaker"
            if speaker not in speakers_seen:
                speakers_seen.append(speaker)
            utterances.append(
                Utterance(
                    speaker=speaker,
                    text=u.text or "",
                    start_ms=int(u.start or 0),
                    end_ms=int(u.end or 0),
                )
            )

    full_text = transcript.text or "\n".join(f"{u.speaker}: {u.text}" for u in utterances)
    duration = float(transcript.audio_duration or 0)
    return TranscriptionResult(
        full_text=full_text,
        utterances=utterances,
        duration_seconds=duration,
        speakers=speakers_seen,
    )


def utterances_as_dialogue(utterances: list[Utterance]) -> str:
    return "\n".join(f"{u.speaker}: {u.text}" for u in utterances)
