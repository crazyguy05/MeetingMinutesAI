import type { StructuredSummary } from "../types";

function Section({
  title,
  children,
  count,
}: {
  title: string;
  children: React.ReactNode;
  count?: number;
}) {
  return (
    <section>
      <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
        {title}
        {typeof count === "number" && (
          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600">
            {count}
          </span>
        )}
      </h3>
      {children}
    </section>
  );
}

export default function SummaryView({ s }: { s: StructuredSummary }) {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">{s.title}</h2>
        {s.overview && <p className="mt-2 text-slate-700">{s.overview}</p>}
      </div>

      {s.participants.length > 0 && (
        <Section title="Participants">
          <div className="flex flex-wrap gap-2">
            {s.participants.map((p) => (
              <span key={p} className="pill bg-slate-100 text-slate-700">
                {p}
              </span>
            ))}
          </div>
        </Section>
      )}

      {s.key_points.length > 0 && (
        <Section title="Key points" count={s.key_points.length}>
          <ul className="list-disc space-y-1.5 pl-5 text-slate-700">
            {s.key_points.map((k, i) => (
              <li key={i}>{k}</li>
            ))}
          </ul>
        </Section>
      )}

      {s.decisions.length > 0 && (
        <Section title="Decisions" count={s.decisions.length}>
          <ul className="list-disc space-y-1.5 pl-5 text-slate-700">
            {s.decisions.map((d, i) => (
              <li key={i}>{d}</li>
            ))}
          </ul>
        </Section>
      )}

      {s.action_items.length > 0 && (
        <Section title="Action items" count={s.action_items.length}>
          <ul className="space-y-2">
            {s.action_items.map((a, i) => (
              <li key={i} className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <span className="font-medium text-slate-900">
                    {a.owner || "Unassigned"}
                  </span>
                  {a.due && (
                    <span className="text-xs text-slate-500">due {a.due}</span>
                  )}
                </div>
                <p className="mt-0.5 text-sm text-slate-700">{a.task}</p>
              </li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  );
}
