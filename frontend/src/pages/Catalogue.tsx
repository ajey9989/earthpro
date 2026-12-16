import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Badge, Field, Page, Panel, State, Table } from "../components/ui";
import { api } from "../lib/api";
import { day } from "../lib/format";

export default function Catalogue() {
  const client = useQueryClient();
  const regions = useQuery({ queryKey: ["regions"], queryFn: () => api("/regions?limit=200") });
  const sources = useQuery({ queryKey: ["sources"], queryFn: () => api("/data/sources") });
  const scenes = useQuery({ queryKey: ["scenes"], queryFn: () => api("/data/scenes?limit=50") });
  const jobs = useQuery({ queryKey: ["ingestion"], queryFn: () => api("/data/ingestion?limit=20"), refetchInterval: (q) =>
    ((q.state.data as any)?.items.some((j: any) => ["QUEUED", "DOWNLOADING", "VALIDATING", "PREPROCESSING"].includes(j.status)) ? 5000 : false) });
  const [form, setForm] = useState({ region_id: "", source: "nasa_hls", start: "2024-01-01", end: "2024-02-28" });
  const ingest = useMutation({
    mutationFn: () => api("/data/ingestion", { method: "POST", body: form }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["ingestion"] }),
  });
  const set = (key: string, v: string) => setForm({ ...form, [key]: v });

  return (
    <Page title="Satellite data catalogue" hint="Only metadata and asset links are stored. Pixels are read from the provider when an analysis needs them.">
      <Panel title="Ingest">
        <div className="grid items-end gap-3 md:grid-cols-5">
          <Field name="Region">
            <select className="input" value={form.region_id} onChange={(e) => set("region_id", e.target.value)}>
              <option value="">Choose…</option>
              {regions.data?.items.map((r: any) => <option key={r.id} value={r.id}>{r.name}</option>)}
            </select>
          </Field>
          <Field name="Source">
            <select className="input" value={form.source} onChange={(e) => set("source", e.target.value)}>
              <option value="nasa_hls">NASA HLS scenes</option>
              <option value="nasa_power">NASA POWER meteorology</option>
              <option value="gbif">GBIF occurrences</option>
            </select>
          </Field>
          <Field name="Start"><input className="input" type="date" value={form.start} onChange={(e) => set("start", e.target.value)} /></Field>
          <Field name="End"><input className="input" type="date" value={form.end} onChange={(e) => set("end", e.target.value)} /></Field>
          <button className="btn btn-primary" disabled={!form.region_id || ingest.isPending} onClick={() => ingest.mutate()}>Ingest</button>
        </div>
        {ingest.error && <p className="error mt-3" role="alert">{ingest.error.message}</p>}
      </Panel>
      <Panel title="Ingestion jobs">
        <State query={jobs} empty="No jobs yet.">{(d) => (
          <Table head={["Source", "Status", "New records", "Message", "Created"]} rows={d.items.map((j: any) =>
            [j.source_key, <Badge>{j.status}</Badge>, j.records, j.error ?? "—", day(j.created_at)])} />
        )}</State>
      </Panel>
      <Panel title="Scenes">
        <State query={scenes} empty="No scenes registered yet.">{(d) => (
          <Table head={["Scene", "Observed", "Cloud %", "Licence"]} rows={d.items.map((s: any) =>
            [s.external_id, day(s.observed_at), s.cloud_cover ?? "—", s.licence])} />
        )}</State>
      </Panel>
      <Panel title="Sources">
        <State query={sources}>{(rows) => (
          <div className="grid gap-3 md:grid-cols-2">
            {rows.map((s: any) => (
              <article className="panel" key={s.key}>
                <b><a className="underline" href={s.homepage} target="_blank" rel="noreferrer">{s.name}</a></b>
                {Object.entries(s).filter(([k]) => ["licence", "attribution", "limitations", "auth", "resolution", "update_frequency"].includes(k))
                  .map(([k, v]) => <p className="muted" key={k}><b>{k}:</b> {Array.isArray(v) ? v.join(" ") : String(v ?? "—")}</p>)}
              </article>
            ))}
          </div>
        )}</State>
      </Panel>
    </Page>
  );
}
