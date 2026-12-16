import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge, Field, Page, Panel, State, Table } from "../components/ui";
import { api } from "../lib/api";
import { label, value } from "../lib/format";

const DOMAINS: Record<string, { title: string; hint: string; analysis: string; scenario?: string }> = {
  vegetation: { title: "Forest intelligence", analysis: "vegetation", hint: "NDVI decline and gain against the same season in earlier years. Decline is not automatically deforestation." },
  water: { title: "Water intelligence", analysis: "water", scenario: "water_expansion", hint: "Surface water from MNDWI. Cloud, shadow and thresholds affect results." },
  flood: { title: "Flood intelligence", analysis: "flood", scenario: "water_expansion", hint: "Potential inundation from new water, terrain slope and rainfall. This is not a flood warning." },
  wildlife: { title: "Wildlife intelligence", analysis: "habitat", hint: "GBIF occurrence records show where species were reported, not abundance or absence. Locations are generalised, more strongly for threatened species." },
  habitat: { title: "Habitat intelligence", analysis: "habitat", scenario: "habitat_patch_loss", hint: "Patches of dense vegetation, their connectivity and model-suggested corridors." },
  climate: { title: "Climate intelligence", analysis: "climate", hint: "Rainfall and temperature for the window compared with previous years (NASA POWER, coarse grid)." },
};

export default function Domain() {
  const { domain = "" } = useParams();
  const config = DOMAINS[domain];
  if (!config) return <Navigate to="/app" replace />;
  return <DomainView key={domain} domain={domain} config={config} />;
}

function DomainView({ domain, config }: { domain: string; config: (typeof DOMAINS)[string] }) {
  const regions = useQuery({ queryKey: ["regions"], queryFn: () => api("/regions?limit=200") });
  const done = useQuery({ queryKey: ["investigations", "completed"], queryFn: () => api("/investigations?status=completed&limit=50") });
  const [form, setForm] = useState({ region_id: "", start: "2024-01-01", end: "2024-02-28" });
  const [picked, setPicked] = useState("");
  const current = picked || done.data?.items[0]?.id;
  const evidence = useQuery({ queryKey: ["evidence", current], queryFn: () => api(`/investigations/${current}/evidence`), enabled: Boolean(current) });
  const detail = useQuery({ queryKey: ["investigation", current], queryFn: () => api(`/investigations/${current}`), enabled: Boolean(current) });
  const analyse = useMutation({ mutationFn: () => api(`/analysis/${config.analysis}`, { method: "POST", body: form }) });
  const set = (key: string, v: string) => setForm({ ...form, [key]: v });

  const rain = detail.data?.series?.rainfall_mm;
  const forecast = useMutation({ mutationFn: () => api("/analysis/forecast", { method: "POST", body: { values: rain.values, horizon: 1 } }) });

  const [jobId, setJobId] = useState("");
  const simulate = useMutation({
    mutationFn: () => api("/analysis/simulate", { method: "POST", body: { ...form, scenario: config.scenario } }),
    onSuccess: (run) => setJobId(run.id),
  });
  const job = useQuery({
    queryKey: ["job", jobId], queryFn: () => api(`/analysis/jobs/${jobId}`), enabled: Boolean(jobId),
    refetchInterval: (q) => (["queued", "running"].includes((q.state.data as any)?.status) || !q.state.data ? 3000 : false),
  });

  return (
    <Page title={config.title} hint={config.hint}>
      <Panel title="Run an analysis">
        <div className="grid items-end gap-3 md:grid-cols-5">
          <Field name="Region">
            <select className="input" value={form.region_id} onChange={(e) => set("region_id", e.target.value)}>
              <option value="">Choose…</option>
              {regions.data?.items.map((r: any) => <option key={r.id} value={r.id}>{r.name}</option>)}
            </select>
          </Field>
          <Field name="Start"><input className="input" type="date" value={form.start} onChange={(e) => set("start", e.target.value)} /></Field>
          <Field name="End"><input className="input" type="date" value={form.end} onChange={(e) => set("end", e.target.value)} /></Field>
          <button className="btn btn-primary" disabled={!form.region_id || analyse.isPending} onClick={() => analyse.mutate()}>Analyse</button>
          {config.scenario && (
            <button className="btn btn-outline" disabled={!form.region_id || simulate.isPending} onClick={() => simulate.mutate()}>
              What-if: {label(config.scenario)}
            </button>
          )}
        </div>
        {(analyse.error || simulate.error) && <p className="error mt-3" role="alert">{(analyse.error || simulate.error)!.message}</p>}
        {analyse.data && <p className="mt-3 text-sm">Started. <Link className="underline" to={`/app/investigations/${analyse.data.job_id}`}>Follow progress</Link></p>}
      </Panel>

      {jobId && (
        <Panel title="Simulation (hypothetical, not an observation)">
          <State query={job}>{(run) => (
            <div className="grid gap-2 text-sm">
              <Badge>{run.status}</Badge>
              {run.result?.error && <p className="error">{run.result.error}</p>}
              {run.result?.before && <Table head={["Metric", "Before", "Simulated"]} rows={Object.keys(run.result.before).map((k) => [label(k), value(run.result.before[k]), value(run.result.after[k])])} />}
              {run.result?.assumptions && <p className="muted">Assumptions: {value(run.result.assumptions)}</p>}
            </div>
          )}</State>
        </Panel>
      )}

      <Panel title="Latest findings">
        <State query={done} empty="No completed investigations yet.">{(d) => (
          <div className="grid gap-3">
            <select className="input !w-auto" value={current} onChange={(e) => setPicked(e.target.value)} aria-label="Investigation">
              {d.items.map((i: any) => <option key={i.id} value={i.id}>{i.title}</option>)}
            </select>
            <State query={evidence}>{(rows) => {
              const found = rows.filter((e: any) => e.domain === domain);
              if (!found.length) return <p className="muted">This investigation has no {domain} evidence.</p>;
              return found.map((e: any) => (
                <article className="panel" key={e.id}>
                  <p className="mb-2 text-sm">{e.statement}</p>
                  <p className="muted mb-2">{e.sources.join(", ")} · {e.period} · quality {e.quality}</p>
                  <Table head={["Metric", "Value"]} rows={Object.entries(e.metrics).map(([k, v]) => [label(k), value(v)])} />
                  <ul className="muted mt-2 list-disc pl-5">{e.limitations.map((l: string) => <li key={l}>{l}</li>)}</ul>
                </article>
              ));
            }}</State>
          </div>
        )}</State>
      </Panel>

      {domain === "climate" && rain && (
        <Panel title="Rainfall in the same window by year (mm, NASA POWER)">
          <div style={{ height: 260 }}>
            <ResponsiveContainer>
              <LineChart data={rain.years.map((year: number, i: number) => ({ year, mm: rain.values[i] }))}>
                <XAxis dataKey="year" stroke="currentColor" fontSize={11} />
                <YAxis stroke="currentColor" fontSize={11} />
                <Tooltip contentStyle={{ background: "var(--bg-2)", border: "1px solid var(--line)" }} />
                <Line dataKey="mm" stroke="var(--accent)" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <button className="btn btn-outline btn-sm mt-3" onClick={() => forecast.mutate()}>Baseline forecast for the next year</button>
          {forecast.data && (forecast.data.status === "ok" ? (
            <div className="mt-2 text-sm">
              <p>Prediction: {forecast.data.predictions[0]} mm (80% error interval {forecast.data.interval_80[0].join(" to ")}), model {label(forecast.data.model)}.</p>
              <Table head={["Model", "MAE", "RMSE", "Folds"]} rows={Object.entries<any>(forecast.data.evaluation).map(([name, s]) => [label(name), s.mae, s.rmse, s.folds])} />
              <p className="muted">{forecast.data.assumptions.join(" ")}</p>
            </div>
          ) : <p className="muted mt-2">{forecast.data.reason}</p>)}
        </Panel>
      )}
    </Page>
  );
}
