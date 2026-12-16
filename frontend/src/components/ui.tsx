import type { ReactNode } from "react";

export function Page({ title, hint, actions, children }: { title: string; hint?: string; actions?: ReactNode; children: ReactNode }) {
  return (
    <div className="grid gap-5">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="h1">{title}</h1>
          {hint && <p className="muted mt-1 max-w-3xl">{hint}</p>}
        </div>
        {actions}
      </header>
      {children}
    </div>
  );
}

export const Panel = ({ title, children }: { title?: string; children: ReactNode }) => (
  <section className="panel min-w-0">
    {title && <h2 className="h2">{title}</h2>}
    {children}
  </section>
);

export const Badge = ({ children }: { children: ReactNode }) => <span className="badge">{children}</span>;

/** Loading, error and empty states for a query. */
export function State({ query, empty, children }: {
  query: { isLoading: boolean; error: unknown; data?: any };
  empty?: string;
  children: (data: any) => ReactNode;
}) {
  if (query.isLoading) return <p className="muted" role="status">Loading…</p>;
  if (query.error) return <p className="error" role="alert">{(query.error as Error).message}</p>;
  const list = query.data?.items ?? query.data;
  if (empty && Array.isArray(list) && list.length === 0) return <p className="muted">{empty}</p>;
  return <>{children(query.data)}</>;
}

export const Field = ({ name, children }: { name: string; children: ReactNode }) => (
  <label className="block">
    <span className="label">{name}</span>
    {children}
  </label>
);

export function Table({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  return (
    <div className="overflow-x-auto">
      <table className="table">
        <thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}
        </tbody>
      </table>
    </div>
  );
}
