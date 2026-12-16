import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Page, Panel, State, Table } from "../components/ui";
import { api } from "../lib/api";
import { day, label } from "../lib/format";

export default function Overview() {
  const overview = useQuery({ queryKey: ["overview"], queryFn: () => api("/overview"), refetchInterval: (q) =>
    ((q.state.data as any)?.active_investigations ? 15000 : false) });
  const alerts = useQuery({ queryKey: ["alerts"], queryFn: () => api("/alerts?limit=5") });
  const jobs = useQuery({ queryKey: ["ingestion"], queryFn: () => api("/data/ingestion?limit=5") });
  return (
    <Page title="Overview">
      <State query={overview}>{(d) => {
        const totals = d.anomalies.reduce((acc: Record<string, number>, a: any) => {
          acc[label(a.kind)] = Math.round((acc[label(a.kind)] ?? 0) + a.area_ha);
          return acc;
        }, {});
        return (
          <>
            <div className="stats !mt-0">
              {[["Regions", d.regions], ["Monitored", d.monitored_regions],
                ["Active investigations", d.active_investigations], ["New alerts", d.new_alerts]].map(([name, v]) => (
                <div className="stat" key={name}><div className="stat-value">{v}</div><div className="stat-label">{name}</div></div>
              ))}
            </div>
            <div className="grid gap-4 xl:grid-cols-2">
              <Panel title="Largest recent changes">
                {d.anomalies.length === 0 ? <p className="muted">No changes detected yet. <Link className="underline" to="/app/map">Draw a region</Link> to begin.</p> : (
                  <Table head={["Change", "Region", "Area (ha)", "Period end"]} rows={d.anomalies.map((a: any) => [
                    <Link className="underline" to={`/app/investigations/${a.investigation_id}`}>{label(a.kind)}</Link>,
                    a.region, a.area_ha, day(a.end)])} />
                )}
              </Panel>
              <Panel title="Area by change type (listed changes, ha)">
                <div style={{ height: 240 }}>
                  <ResponsiveContainer>
                    <BarChart data={Object.entries(totals).map(([name, ha]) => ({ name, ha }))}>
                      <XAxis dataKey="name" stroke="currentColor" fontSize={11} />
                      <YAxis stroke="currentColor" fontSize={11} />
                      <Tooltip contentStyle={{ background: "var(--bg-2)", border: "1px solid var(--line)" }} />
                      <Bar dataKey="ha" fill="var(--accent)" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Panel>
              <Panel title="Recent alerts">
                <State query={alerts} empty="No alerts.">{(a) => (
                  <Table head={["Alert", "Status"]} rows={a.items.map((x: any) => [x.message, x.status])} />
                )}</State>
              </Panel>
              <Panel title="Data acquisition">
                <State query={jobs} empty="No ingestion jobs yet.">{(j) => (
                  <Table head={["Source", "Status", "New records"]} rows={j.items.map((x: any) => [x.source_key, x.status, x.records])} />
                )}</State>
              </Panel>
              <Panel title="Latest satellite observations">
                {d.latest_scenes.length === 0 ? <p className="muted">No scenes registered yet.</p> : (
                  <Table head={["Scene", "Observed", "Cloud %"]} rows={d.latest_scenes.map((s: any) => [s.external_id, day(s.observed_at), s.cloud_cover])} />
                )}
              </Panel>
            </div>
          </>
        );
      }}</State>
    </Page>
  );
}
