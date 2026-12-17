import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Badge, Field, Page, Panel, State, Table } from "../components/ui";
import { api } from "../lib/api";
import { day } from "../lib/format";

export default function Investigations() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const regions = useQuery({ queryKey: ["regions"], queryFn: () => api("/regions?limit=200") });
  const list = useQuery({ queryKey: ["investigations"], queryFn: () => api("/investigations?limit=100"), refetchInterval: (q) =>
    ((q.state.data as any)?.items.some((i: any) => ["queued", "running"].includes(i.status)) ? 5000 : false) });
  const [form, setForm] = useState({ region_id: params.get("region") ?? "", start: "2024-01-01", end: "2024-02-28", baseline_years: 3, max_scenes: 4 });
  const create = useMutation({
    mutationFn: async () => {
      const inv = await api("/investigations", { method: "POST", body: form });
      // On serverless hosting this request stays open for the whole run; do not wait for it.
      const started = api(`/investigations/${inv.id}/start`, { method: "POST" });
      started.catch(() => {}); // failures show up as the investigation status
      await Promise.race([started, new Promise((resolve) => setTimeout(resolve, 1500))]);
      return inv;
    },
    onSuccess: (inv) => navigate(`/app/investigations/${inv.id}`),
  });
  const set = (key: string, v: string | number) => setForm({ ...form, [key]: v });

  return (
    <Page title="Investigations" hint="The analysis period is compared with the same dates in previous years. Real imagery is read on demand, so a run can take several minutes.">
      <Panel title="New investigation">
        <div className="grid items-end gap-3 md:grid-cols-6">
          <Field name="Region">
            <select className="input" value={form.region_id} onChange={(e) => set("region_id", e.target.value)}>
              <option value="">Choose…</option>
              {regions.data?.items.map((r: any) => <option key={r.id} value={r.id}>{r.name}</option>)}
            </select>
          </Field>
          <Field name="Start"><input className="input" type="date" value={form.start} onChange={(e) => set("start", e.target.value)} /></Field>
          <Field name="End"><input className="input" type="date" value={form.end} onChange={(e) => set("end", e.target.value)} /></Field>
          <Field name="Baseline years"><input className="input" type="number" min={2} max={6} value={form.baseline_years} onChange={(e) => set("baseline_years", +e.target.value)} /></Field>
          <Field name="Scenes per year"><input className="input" type="number" min={1} max={10} value={form.max_scenes} onChange={(e) => set("max_scenes", +e.target.value)} /></Field>
          <button className="btn btn-primary" disabled={!form.region_id || create.isPending} onClick={() => create.mutate()}>Run</button>
        </div>
        {create.error && <p className="error mt-3" role="alert">{create.error.message}</p>}
      </Panel>
      <Panel title="History">
        <State query={list} empty="No investigations yet.">{(d) => (
          <Table head={["Title", "Period", "Status", "Created"]} rows={d.items.map((i: any) => [
            <Link className="underline" to={`/app/investigations/${i.id}`}>{i.title}</Link>,
            `${i.start_date} → ${i.end_date}`, <Badge>{i.status}</Badge>, day(i.created_at)])} />
        )}</State>
      </Panel>
    </Page>
  );
}
