import { useState } from "react";
import type { StructuredSummary, ActionItem } from "../types";

export default function SummaryEditor({
  summary,
  onSave,
  onCancel,
}: {
  summary: StructuredSummary;
  onSave: (s: StructuredSummary) => Promise<void>;
  onCancel: () => void;
}) {
  const [draft, setDraft] = useState<StructuredSummary>(JSON.parse(JSON.stringify(summary)));
  const [saving, setSaving] = useState(false);

  const updateList = (field: "key_points" | "decisions", idx: number, value: string) => {
    const next = [...draft[field]];
    next[idx] = value;
    setDraft({ ...draft, [field]: next });
  };

  const addList = (field: "key_points" | "decisions") =>
    setDraft({ ...draft, [field]: [...draft[field], ""] });

  const removeList = (field: "key_points" | "decisions", idx: number) =>
    setDraft({ ...draft, [field]: draft[field].filter((_, i) => i !== idx) });

  const updateAction = (idx: number, patch: Partial<ActionItem>) => {
    const next = [...draft.action_items];
    next[idx] = { ...next[idx], ...patch };
    setDraft({ ...draft, action_items: next });
  };
  const addAction = () =>
    setDraft({
      ...draft,
      action_items: [...draft.action_items, { owner: "", task: "", due: "" }],
    });
  const removeAction = (idx: number) =>
    setDraft({ ...draft, action_items: draft.action_items.filter((_, i) => i !== idx) });

  const save = async () => {
    setSaving(true);
    try {
      const clean: StructuredSummary = {
        ...draft,
        key_points: draft.key_points.map((x) => x.trim()).filter(Boolean),
        decisions: draft.decisions.map((x) => x.trim()).filter(Boolean),
        action_items: draft.action_items
          .filter((a) => a.task.trim())
          .map((a) => ({
            owner: a.owner?.toString().trim() || null,
            task: a.task.trim(),
            due: a.due?.toString().trim() || null,
          })),
      };
      await onSave(clean);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <label className="mb-1 block text-xs font-medium text-slate-600">Title</label>
        <input
          className="input"
          value={draft.title}
          onChange={(e) => setDraft({ ...draft, title: e.target.value })}
        />
      </div>
      <div>
        <label className="mb-1 block text-xs font-medium text-slate-600">Overview</label>
        <textarea
          className="input min-h-[80px]"
          value={draft.overview}
          onChange={(e) => setDraft({ ...draft, overview: e.target.value })}
        />
      </div>

      {(["key_points", "decisions"] as const).map((field) => (
        <div key={field}>
          <div className="mb-1 flex items-center justify-between">
            <label className="text-xs font-medium text-slate-600">
              {field === "key_points" ? "Key points" : "Decisions"}
            </label>
            <button type="button" onClick={() => addList(field)} className="text-xs text-brand-600">
              + Add
            </button>
          </div>
          <div className="space-y-2">
            {draft[field].map((v, i) => (
              <div key={i} className="flex gap-2">
                <input className="input" value={v} onChange={(e) => updateList(field, i, e.target.value)} />
                <button type="button" className="btn-danger" onClick={() => removeList(field, i)}>
                  ×
                </button>
              </div>
            ))}
          </div>
        </div>
      ))}

      <div>
        <div className="mb-1 flex items-center justify-between">
          <label className="text-xs font-medium text-slate-600">Action items</label>
          <button type="button" onClick={addAction} className="text-xs text-brand-600">
            + Add
          </button>
        </div>
        <div className="space-y-2">
          {draft.action_items.map((a, i) => (
            <div key={i} className="grid gap-2 sm:grid-cols-[140px_1fr_120px_auto]">
              <input
                className="input"
                placeholder="Owner"
                value={a.owner ?? ""}
                onChange={(e) => updateAction(i, { owner: e.target.value })}
              />
              <input
                className="input"
                placeholder="Task"
                value={a.task}
                onChange={(e) => updateAction(i, { task: e.target.value })}
              />
              <input
                className="input"
                placeholder="Due"
                value={a.due ?? ""}
                onChange={(e) => updateAction(i, { due: e.target.value })}
              />
              <button type="button" className="btn-danger" onClick={() => removeAction(i)}>
                ×
              </button>
            </div>
          ))}
        </div>
      </div>

      <div className="flex justify-end gap-2 pt-2">
        <button className="btn-secondary" onClick={onCancel} disabled={saving}>
          Cancel
        </button>
        <button className="btn-primary" onClick={save} disabled={saving}>
          {saving ? "Saving…" : "Save changes"}
        </button>
      </div>
    </div>
  );
}
