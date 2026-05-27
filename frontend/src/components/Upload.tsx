import { ChangeEvent, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";

export default function Upload({ onUploaded }: { onUploaded?: () => void }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const nav = useNavigate();

  const upload = async (file: File) => {
    setErr(null);
    setBusy(true);
    try {
      const res = await api.uploadMeeting(file);
      onUploaded?.();
      nav(`/meetings/${res.meeting_id}`);
    } catch (e: any) {
      setErr(e?.detail || e?.message || "Upload failed");
    } finally {
      setBusy(false);
    }
  };

  const onChange = (e: ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) upload(f);
  };

  return (
    <div className="card">
      <h2 className="text-base font-semibold">Upload meeting audio</h2>
      <p className="mt-1 text-sm text-slate-500">
        mp3, wav, m4a, webm or ogg. Up to 200 MB. Processing runs in the background.
      </p>
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          const f = e.dataTransfer.files?.[0];
          if (f) upload(f);
        }}
        className={`mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition ${
          dragOver
            ? "border-brand-500 bg-brand-50"
            : "border-slate-200 bg-slate-50 hover:bg-slate-100"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept="audio/*"
          className="hidden"
          onChange={onChange}
          disabled={busy}
        />
        <span className="text-sm font-medium text-slate-700">
          {busy ? "Uploading…" : "Drop a file here, or click to browse"}
        </span>
        <span className="mt-1 text-xs text-slate-400">
          Audio is transcribed with speaker labels, then summarized.
        </span>
      </label>
      {err && (
        <p className="mt-3 rounded-md bg-red-50 px-3 py-2 text-xs text-red-700">{err}</p>
      )}
    </div>
  );
}
