import { Link } from "react-router-dom";
import type { MeetingPublic } from "../types";
import StatusPill from "./StatusPill";

function fmtDuration(seconds: number | null) {
  if (!seconds) return "—";
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}m ${s}s`;
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export default function MeetingCard({ m }: { m: MeetingPublic }) {
  return (
    <Link
      to={`/meetings/${m.meeting_id}`}
      className="card transition hover:shadow-md hover:ring-brand-200"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="truncate font-semibold text-slate-900">
            {m.summary?.title || m.original_filename}
          </h3>
          <p className="mt-0.5 text-xs text-slate-500">
            {fmtDate(m.created_at)} · {fmtDuration(m.duration_seconds)}
            {m.participants.length > 0 && ` · ${m.participants.length} speakers`}
          </p>
        </div>
        <StatusPill status={m.status} />
      </div>
      {m.summary?.overview && (
        <p className="mt-3 line-clamp-3 text-sm text-slate-600">{m.summary.overview}</p>
      )}
      {m.status === "failed" && m.error && (
        <p className="mt-3 line-clamp-2 rounded-md bg-red-50 px-2 py-1 text-xs text-red-700">
          {m.error}
        </p>
      )}
      {(m.status === "transcribing" || m.status === "summarizing") && (
        <div className="mt-3 h-1 w-full overflow-hidden rounded-full bg-slate-100">
          <div className="h-full w-1/3 animate-pulse rounded-full bg-brand-500" />
        </div>
      )}
    </Link>
  );
}
