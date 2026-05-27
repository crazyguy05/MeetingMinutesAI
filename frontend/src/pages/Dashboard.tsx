import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import type { MeetingPublic } from "../types";
import Upload from "../components/Upload";
import MeetingCard from "../components/MeetingCard";

export default function Dashboard() {
  const [meetings, setMeetings] = useState<MeetingPublic[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  const load = useCallback(async (query?: string) => {
    try {
      const res = await api.listMeetings(query);
      setMeetings(res.meetings);
      setErr(null);
    } catch (e: any) {
      setErr(e?.detail || e?.message || "Failed to load meetings");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Light polling so in-progress meetings update on the dashboard too.
  useEffect(() => {
    const anyActive = meetings.some(
      (m) => m.status === "transcribing" || m.status === "summarizing" || m.status === "uploaded",
    );
    if (!anyActive) return;
    const id = setInterval(() => load(q), 5000);
    return () => clearInterval(id);
  }, [meetings, load, q]);

  return (
    <div className="space-y-8">
      <Upload onUploaded={() => load(q)} />

      <div>
        <div className="mb-3 flex items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">Your meetings</h2>
          <input
            className="input max-w-xs"
            placeholder="Search title, transcript, decisions…"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              load(e.target.value || undefined);
            }}
          />
        </div>

        {err && (
          <div className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{err}</div>
        )}

        {loading ? (
          <p className="text-sm text-slate-500">Loading…</p>
        ) : meetings.length === 0 ? (
          <div className="card text-center text-sm text-slate-500">
            No meetings yet. Upload your first one above.
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {meetings.map((m) => (
              <MeetingCard key={m.meeting_id} m={m} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
