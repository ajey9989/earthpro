import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Field, Page, Panel, State, Table } from "../components/ui";
import { api } from "../lib/api";
import { day, label } from "../lib/format";

const METRICS: Record<string, string[]> = {
  vegetation: ["decline_area_ha", "mean_ndvi_change", "gain_area_ha"],
  water: ["water_change_percent", "gain_area_ha", "loss_area_ha"],
  climate: ["rainfall_anomaly_percent", "temperature_anomaly_c", "longest_dry_spell_days"],
  flood: ["potential_inundation_ha"],
  habitat: ["connectivity_index", "habitat_area_ha", "patch_count"],
};

export default function Monitoring() {
  const client = useQueryClient();
  const regions = useQuery({ queryKey: ["regions"], queryFn: () => api("/regions?limit=200") });
  const rules = useQuery({ queryKey: ["rules"], queryFn: () => api("/monitoring/rules") });
  const alerts = useQuery({ queryKey: ["alerts", "all"], queryFn: () => api("/alerts?limit=100") });
  const [form, setForm] = useState({ region_id: "", domain: "vegetation", metric: "decline_area_ha", operator: "gt", threshold: 10, interval_days: 16 });
  const refresh = () => Promise.all(["rules", "alerts"].map((k) => client.invalidateQueries({ queryKey: [k] })));
  const create = useMutation({ mutationFn: () => api("/monitoring/rules", { method: "POST", body: form }), onSuccess: refresh });
  const patch = useMutation({ mutationFn: ({ path, body }: { path: string; body: unknown }) => api(path, { method: "PATCH", body }), onSuccess: refresh });
  const set = (key: string, v: string | number) => setForm({ ...form, [key]: v });

  return (
    <Page title="Alerts and monitoring" hint="The scheduler checks monitored regions for newer imagery, runs an investigation and compares the result with your thresholds. Alerts are research signals, not official warnings.">
      <Panel title="New alert rule">
        <div className="grid items-end gap-3 md:grid-cols-7">
          <Field name="Region">
            <select className="input" value={form.region_id} onChange={(e) => set("region_id", e.target.value)}>
              <option value="">Choose…</option>
              {regions.data?.items.map((r: any) => <option key={r.id} value={r.id}>{r.name}</option>)}
            </select>
          </Field>
          <Field name="Domain">
            <select className="input" value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value, metric: METRICS[e.target.value][0] })}>
              {Object.keys(METRICS).map((d) => <option key={d} value={d}>{label(d)}</option>)}
            </select>
          </Field>
          <Field name="Metric">
            <select className="input" value={form.metric} onChange={(e) => set("metric", e.target.value)}>
              {METRICS[form.domain].map((m) => <option key={m} value={m}>{label(m)}</option>)}
            </select>
          </Field>
          <Field name="Condition">
            <select className="input" value={form.operator} onChange={(e) => set("operator", e.target.value)}>
              <option value="gt">Above</option><option value="lt">Below</option>
            </select>
          </Field>
          <Field name="Threshold"><input className="input" type="number" value={form.threshold} onChange={(e) => set("threshold", +e.target.value)} /></Field>
          <Field name="Every (days)"><input className="input" type="number" min={1} max={120} value={form.interval_days} onChange={(e) => set("interval_days", +e.target.value)} /></Field>
          <button className="btn btn-primary" disabled={!form.region_id} onClick={() => create.mutate()}>Add rule</button>
        </div>
        {create.error && <p className="error mt-3" role="alert">{create.error.message}</p>}
      </Panel>
      <Panel title="Rules">
        <State query={rules} empty="No rules yet.">{(rows) => (
          <Table head={["Domain", "Metric", "Condition", "State"]} rows={rows.map((r: any) => [
            label(r.domain), label(r.metric), `${r.operator === "gt" ? "above" : "below"} ${r.threshold}`,
            <button className="btn btn-ghost btn-sm" onClick={() => patch.mutate({ path: `/monitoring/rules/${r.id}`, body: { active: !r.active } })}>
              {r.active ? "● Active" : "○ Paused"}
            </button>])} />
        )}</State>
      </Panel>
      <Panel title="Alerts">
        <State query={alerts} empty="No alerts.">{(d) => (
          <Table head={["Alert", "Raised", "Status", "Actions"]} rows={d.items.map((a: any) => [
            <Link className="underline" to={`/app/investigations/${a.investigation_id}`}>{a.message}</Link>,
            day(a.created_at), <Badge>{a.status}</Badge>,
            <span className="flex gap-1">
              {["acknowledged", "resolved"].map((s) => <button key={s} className="btn btn-ghost btn-sm" onClick={() => patch.mutate({ path: `/alerts/${a.id}`, body: { status: s } })}>{label(s)}</button>)}
            </span>])} />
        )}</State>
      </Panel>
    </Page>
  );
}
