import type { MeetingStatus } from "../types";

const STYLES: Record<MeetingStatus, string> = {
  uploaded: "bg-slate-100 text-slate-700",
  transcribing: "bg-blue-100 text-blue-700",
  summarizing: "bg-amber-100 text-amber-700",
  completed: "bg-emerald-100 text-emerald-700",
  failed: "bg-red-100 text-red-700",
};

const LABELS: Record<MeetingStatus, string> = {
  uploaded: "Queued",
  transcribing: "Transcribing",
  summarizing: "Summarizing",
  completed: "Ready",
  failed: "Failed",
};

export default function StatusPill({ status }: { status: MeetingStatus }) {
  return <span className={`pill ${STYLES[status]}`}>{LABELS[status]}</span>;
}
