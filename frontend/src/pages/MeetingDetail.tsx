import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import type { MeetingDetail as MeetingDetailT, StructuredSummary } from "../types";
import StatusPill from "../components/StatusPill";
import SummaryView from "../components/SummaryView";
import SummaryEditor from "../components/SummaryEditor";

function downloadText(filename: string, body: string, mime = "text/plain") {
  const blob = new Blob([body], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export default function MeetingDetail() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const [m, setM] = useState<MeetingDetailT | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [editing, setEditing] = useState(false);
  const [tab, setTab] = useState<"summary" | "transcript">("summary");

  const load = useCallback(async () => {
    try {
      setM(await api.getMeeting(id));
      setErr(null);
    } catch (e: any) {
      setErr(e?.detail || e?.message || "Failed to load");
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (!m) return;
    if (m.status === "completed" || m.status === "failed") return;
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [m, load]);

  if (err) return <div className="rounded-md bg-red-50 p-3 text-sm text-red-700">{err}</div>;
  if (!m) return <p className="text-sm text-slate-500">Loading…</p>;

  const onSave = async (s: StructuredSummary) => {
    const updated = await api.updateSummary(m.meeting_id, s);
    setM(updated);
    setEditing(false);
  };

  const retry = async () => {
    await api.retry(m.meeting_id);
    load();
  };

  const remove = async () => {
    if (!confirm("Delete this meeting? This cannot be undone.")) return;
    await api.remove(m.meeting_id);
    nav("/");
  };

  const downloadMd = async () => {
    const md = await api.exportMarkdown(m.meeting_id);
    downloadText(`${m.summary?.title || m.original_filename}.md`, md, "text/markdown");
  };
  const downloadTranscript = async () => {
    const t = await api.exportTranscript(m.meeting_id);
    downloadText(`${m.original_filename}.transcript.txt`, t);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <button
            onClick={() => nav("/")}
            className="mb-2 text-sm text-slate-500 hover:text-slate-700"
          >
            ← All meetings
          </button>
          <h1 className="text-2xl font-semibold tracking-tight">
            {m.summary?.title || m.original_filename}
          </h1>
          <p className="mt-1 flex items-center gap-2 text-xs text-slate-500">
            <StatusPill status={m.status} />
            <span>·</span>
            <span>{new Date(m.created_at).toLocaleString()}</span>
            {m.duration_seconds && (
              <>
                <span>·</span>
                <span>
                  {Math.floor(m.duration_seconds / 60)}m {Math.floor(m.duration_seconds % 60)}s
                </span>
              </>
            )}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {m.summary && !editing && (
            <button className="btn-secondary" onClick={() => setEditing(true)}>
              Edit summary
            </button>
          )}
          {m.summary && (
            <button className="btn-secondary" onClick={downloadMd}>
              Export .md
            </button>
          )}
          {(m.transcript || m.utterances.length > 0) && (
            <button className="btn-secondary" onClick={downloadTranscript}>
              Transcript .txt
            </button>
          )}
          {m.status === "failed" && (
            <button className="btn-primary" onClick={retry}>
              Retry
            </button>
          )}
          <button className="btn-danger" onClick={remove}>
            Delete
          </button>
        </div>
      </div>

      {m.status === "failed" && m.error && (
        <div className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          <strong>Pipeline failed:</strong> {m.error}
        </div>
      )}

      {(m.status === "uploaded" ||
        m.status === "transcribing" ||
        m.status === "summarizing") && (
        <div className="card">
          <div className="flex items-center gap-3 text-sm text-slate-600">
            <div className="h-2 w-2 animate-pulse rounded-full bg-brand-500" />
            {m.status === "uploaded" && "Queued for processing…"}
            {m.status === "transcribing" && "Transcribing audio with speaker diarization…"}
            {m.status === "summarizing" && "Generating structured meeting minutes…"}
          </div>
          <div className="mt-3 h-1 w-full overflow-hidden rounded-full bg-slate-100">
            <div className="h-full w-1/3 animate-pulse rounded-full bg-brand-500" />
          </div>
        </div>
      )}

      {(m.transcript || m.utterances.length > 0) && (
        <div className="flex gap-2 border-b border-slate-200">
          {(["summary", "transcript"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`-mb-px border-b-2 px-3 py-2 text-sm font-medium transition ${
                tab === t
                  ? "border-brand-600 text-brand-700"
                  : "border-transparent text-slate-500 hover:text-slate-700"
              }`}
            >
              {t === "summary" ? "Summary" : "Transcript"}
            </button>
          ))}
        </div>
      )}

      {tab === "summary" && m.summary && (
        <div className="card">
          {editing ? (
            <SummaryEditor
              summary={m.summary}
              onSave={onSave}
              onCancel={() => setEditing(false)}
            />
          ) : (
            <SummaryView s={m.summary} />
          )}
        </div>
      )}

      {tab === "transcript" && (m.utterances.length > 0 || m.transcript) && (
        <div className="card space-y-3">
          {m.utterances.length > 0 ? (
            m.utterances.map((u, i) => (
              <div key={i} className="flex gap-3">
                <span className="w-24 shrink-0 text-xs font-semibold uppercase tracking-wide text-brand-600">
                  {u.speaker}
                </span>
                <p className="flex-1 text-sm text-slate-700">{u.text}</p>
              </div>
            ))
          ) : (
            <p className="whitespace-pre-wrap text-sm text-slate-700">{m.transcript}</p>
          )}
        </div>
      )}
    </div>
  );
}
