import json
import logging
import re
from openai import OpenAI

from backend.config import get_settings
from backend.schemas import StructuredSummary, ActionItem

log = logging.getLogger(__name__)

# Roughly 4 chars per token; chunk at ~6k words to stay well under context.
CHUNK_CHAR_TARGET = 24_000
CHUNK_OVERLAP = 1_500


def _client() -> OpenAI:
    s = get_settings()
    return OpenAI(api_key=s.openrouter_api_key, base_url=s.openrouter_base_url)


def _extra_headers() -> dict:
    s = get_settings()
    return {"HTTP-Referer": s.openrouter_referer, "X-Title": s.openrouter_title}


def _chunk(text: str) -> list[str]:
    if len(text) <= CHUNK_CHAR_TARGET:
        return [text]
    chunks: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + CHUNK_CHAR_TARGET, n)
        # snap to nearest paragraph/sentence boundary
        if end < n:
            for sep in ("\n\n", ". ", "\n"):
                idx = text.rfind(sep, start + CHUNK_CHAR_TARGET // 2, end)
                if idx != -1:
                    end = idx + len(sep)
                    break
        chunks.append(text[start:end])
        if end == n:
            break
        start = max(0, end - CHUNK_OVERLAP)
    return chunks


def _parse_json_strict(content: str) -> dict:
    # Strip code fences if model wrapped them
    cleaned = content.strip()
    fence = re.match(r"^```(?:json)?\s*(.*)\s*```$", cleaned, re.DOTALL)
    if fence:
        cleaned = fence.group(1).strip()
    return json.loads(cleaned)


def _llm_json(system: str, user: str) -> dict:
    s = get_settings()
    resp = _client().chat.completions.create(
        model=s.summarizer_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_tokens=2048,
        extra_headers=_extra_headers(),
    )
    return _parse_json_strict(resp.choices[0].message.content or "{}")


_CHUNK_SCHEMA_HINT = """\
Return JSON only, matching exactly:
{
  "title": "string",
  "overview": "1-2 sentence summary of this chunk",
  "key_points": ["string"],
  "decisions": ["string"],
  "action_items": [{"owner": "string|null", "task": "string", "due": "string|null"}],
  "participants": ["string"]
}
"""

_FINAL_SCHEMA_HINT = """\
Return JSON only, matching exactly:
{
  "title": "concise meeting title (5-9 words)",
  "overview": "2-4 sentence executive overview",
  "key_points": ["string"],
  "decisions": ["string"],
  "action_items": [{"owner": "string|null", "task": "string", "due": "string|null"}],
  "participants": ["string"]
}
Merge duplicates, dedupe, prefer clearer phrasing.
"""


def _summarize_chunk(chunk: str, idx: int, total: int) -> dict:
    system = (
        "You are an expert meeting minutes generator. You produce strict JSON output. "
        "Capture concrete facts, decisions, and action items. Never fabricate names or dates."
    )
    user = (
        f"This is chunk {idx + 1} of {total} from a meeting transcript.\n\n"
        f"Transcript chunk:\n---\n{chunk}\n---\n\n{_CHUNK_SCHEMA_HINT}"
    )
    return _llm_json(system, user)


def _reduce(partials: list[dict]) -> dict:
    system = (
        "You merge multiple partial meeting summaries into one coherent set of minutes. "
        "Output strict JSON. Deduplicate. Preserve specifics (names, numbers, dates)."
    )
    user = (
        "Merge these partial summaries into a single set of meeting minutes.\n\n"
        f"Partials JSON:\n{json.dumps(partials, indent=2)}\n\n{_FINAL_SCHEMA_HINT}"
    )
    return _llm_json(system, user)


def _coerce(d: dict) -> StructuredSummary:
    return StructuredSummary(
        title=str(d.get("title") or "Meeting Minutes")[:140],
        overview=str(d.get("overview") or "").strip(),
        key_points=[str(x).strip() for x in (d.get("key_points") or []) if str(x).strip()],
        decisions=[str(x).strip() for x in (d.get("decisions") or []) if str(x).strip()],
        action_items=[
            ActionItem(
                owner=(ai.get("owner") or None) if isinstance(ai, dict) else None,
                task=str((ai.get("task") if isinstance(ai, dict) else ai) or "").strip(),
                due=(ai.get("due") or None) if isinstance(ai, dict) else None,
            )
            for ai in (d.get("action_items") or [])
            if (isinstance(ai, dict) and str(ai.get("task") or "").strip())
            or (isinstance(ai, str) and ai.strip())
        ],
        participants=[str(x).strip() for x in (d.get("participants") or []) if str(x).strip()],
    )


def summarize(transcript: str, known_speakers: list[str] | None = None) -> StructuredSummary:
    """Map-reduce summarization. Returns a StructuredSummary."""
    if not transcript.strip():
        raise ValueError("Empty transcript")

    chunks = _chunk(transcript)
    log.info("Summarizing transcript: %d chars, %d chunk(s)", len(transcript), len(chunks))

    if len(chunks) == 1:
        raw = _summarize_chunk(chunks[0], 0, 1)
        result = _coerce(raw)
    else:
        partials = [_summarize_chunk(c, i, len(chunks)) for i, c in enumerate(chunks)]
        merged = _reduce(partials)
        result = _coerce(merged)

    # Prefer real speaker labels if AssemblyAI gave us any.
    if known_speakers and not result.participants:
        result.participants = list(known_speakers)
    return result
