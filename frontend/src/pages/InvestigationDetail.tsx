import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import MapView, { type Feature } from "../components/MapView";
import { Badge, Page, Panel, State, Table } from "../components/ui";
import { api, token } from "../lib/api";
import { bbox, day, label, previewUrl, value } from "../lib/format";

const ACTIVE = ["queued", "running"];

function Compare({ scenes, geometry, start }: { scenes: any[]; geometry: any; start: string }) {
  const [split, setSplit] = useState(50);
  const sorted = [...scenes].sort((a, b) => a.observed_at.localeCompare(b.observed_at));
  const current = sorted.filter((s) => s.observed_at >= start);
  const earlier = sorted.filter((s) => s.observed_at < start);
  const clearest = (l: any[]) => [...l].sort((a, b) => a.measurements.cloud_cover_percent - b.measurements.cloud_cover_percent)[0];
  const before = clearest(earlier), after = clearest(current);
  if (!before || !after) return <p className="muted">A before/after pair is not available.</p>;
  const box = bbox(geometry);
  const url = (s: any) => previewUrl(s.provider_metadata.collection, s.external_id, box);
  return (
    <div className="grid gap-2">
      <div className="relative overflow-hidden rounded-xl bg-black/40">
        <img src={url(before)} alt={`Earlier scene, ${day(before.observed_at)}`} className="block w-full" />
        <img src={url(after)} alt={`Recent scene, ${day(after.observed_at)}`} className="absolute inset-0 h-full w-full"
          style={{ clipPath: `inset(0 0 0 ${split}%)` }} />
        <div className="absolute inset-y-0 w-0.5 bg-white" style={{ left: `${split}%` }} />
      </div>
      <input type="range" min={0} max={100} value={split} onChange={(e) => setSplit(+e.target.value)} aria-label="Before and after divider" />
      <p className="muted">Left: {day(before.observed_at)} · Right: {day(after.observed_at)} · true colour, NASA HLS. Single scenes, so cloud may be visible; measurements use masked composites.</p>
    </div>
  );
}

function Scenes({ geometry, start, id }: { geometry: any; start: string; id: string }) {
  const query = useQuery({ queryKey: ["scenes-used", id], queryFn: () => api(`/investigations/${id}/scenes`) });
  return <State query={query}>{(rows) => <Compare scenes={rows} geometry={geometry} start={start} />}</State>;
}

export default function InvestigationDetail() {
  const { id } = useParams();
  const client = useQueryClient();
  const [live, setLive] = useState<any[]>([]);
  const inv = useQuery({
    queryKey: ["investigation", id], queryFn: () => api(`/investigations/${id}`),
    refetchInterval: (q) => ([...ACTIVE, "created"].includes((q.state.data as any)?.status) ? 4000 : false),
  });
  const status = inv.data?.status;
  const done = status === "completed";
  const evidence = useQuery({ queryKey: ["evidence", id], queryFn: () => api(`/investigations/${id}/evidence`), enabled: done });
  const hypotheses = useQuery({ queryKey: ["hypotheses", id], queryFn: () => api(`/investigations/${id}/hypotheses`), enabled: done });
  const report = useQuery({ queryKey: ["report", inv.data?.report_id], queryFn: () => api(`/reports/${inv.data.report_id}`), enabled: Boolean(inv.data?.report_id) });

  useEffect(() => {
    if (!ACTIVE.includes(status)) return;
    setLive([]);
    const scheme = location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${scheme}://${location.host}/ws/investigations/${id}`);
    socket.onopen = () => socket.send(token() ?? "");
    socket.onmessage = (e) => {
      const message = JSON.parse(e.data);
      setLive((events) => [...events, ...message.events]);
      if (!ACTIVE.includes(message.status)) void client.invalidateQueries({ queryKey: ["investigation", id] });
    };
    return () => socket.close();
  }, [id, status, client]);

  const act = useMutation({
    mutationFn: (path: string) => api(`/investigations/${id}/${path}`, { method: "POST" }),
    // Refresh shortly after sending: a run request may not answer until the run ends.
    onMutate: () => void setTimeout(() => client.invalidateQueries({ queryKey: ["investigation", id] }), 1500),
    onSettled: () => client.invalidateQueries({ queryKey: ["investigation", id] }),
  });
  const [comment, setComment] = useState("");
  const review = useMutation({
    mutationFn: (decision: string) => api(`/reports/${inv.data.report_id}/review`, { method: "POST", body: { decision, comment } }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["report"] }),
  });

  return (
    <State query={inv}>{(d) => {
      const features: Feature[] = [
        { type: "Feature", geometry: d.region.geometry, properties: { kind: "region", name: d.region.name } },
        ...(Object.values(d.layers ?? {}).flat() as Feature[]),
      ];
      const content = d.agent_runs.length ? report.data?.content : null;
      const events = live.length ? live : d.timeline;
      return (
        <Page title={d.title} hint={`${d.region.name} · ${d.region.area_ha} ha · ${d.start_date} to ${d.end_date}`}
          actions={<div className="flex items-center gap-2">
            <Badge>{d.status}</Badge>
            {ACTIVE.includes(d.status)
              ? <button className="btn btn-outline btn-sm" onClick={() => act.mutate("cancel")}>Cancel</button>
              : <button className="btn btn-outline btn-sm" onClick={() => act.mutate("start")}>Run again</button>}
          </div>}>
          {d.error && <p className="error" role="alert">{d.error}</p>}
          {act.error && <p className="error" role="alert">{act.error.message}</p>}
          <MapView features={features} fit={`${id}:${d.status}`} />
          {done && (
            <div className="grid gap-4 xl:grid-cols-2">
              <Panel title="Before and after">
                <Scenes geometry={d.region.geometry} start={d.start_date} id={id!} />
              </Panel>
              {d.series?.rainfall_mm && <Panel title="Rainfall in the same window, by year (mm, NASA POWER)">
                <Table head={["Year", "Rainfall mm"]} rows={d.series.rainfall_mm.years.map((y: number, i: number) => [y, d.series.rainfall_mm.values[i]])} />
              </Panel>}
            </div>
          )}
          <Panel title="Agent timeline">
            {events.length === 0 ? <p className="muted">Not started.</p> : (
              <ol className="grid gap-1 text-sm">
                {events.map((e: any, i: number) => <li key={i}><span className="muted">{e.at.slice(11, 19)}</span> <b>{label(e.agent)}</b> — {e.message}</li>)}
              </ol>
            )}
          </Panel>
          {done && <>
            <Panel title="Evidence">
              <State query={evidence} empty="No evidence.">{(rows) => (
                <div className="grid gap-3 lg:grid-cols-2">
                  {rows.map((e: any) => (
                    <article className="panel" key={e.id}>
                      <div className="flex justify-between gap-2"><b>{e.id} · {label(e.domain)}</b><Badge>{e.kind}</Badge></div>
                      <p className="my-2 text-sm">{e.statement}</p>
                      <p className="muted">Sources: {e.sources.join(", ")} · {e.period} · {e.pipeline_version}</p>
                      <p className="muted">Quality {e.quality} (source {e.quality_components.source_quality} × coverage {e.quality_components.data_coverage})</p>
                      <details className="mt-2 text-sm">
                        <summary>Measurements and limitations</summary>
                        <Table head={["Metric", "Value"]} rows={Object.entries(e.metrics).map(([k, v]) => [label(k), value(v)])} />
                        <ul className="muted list-disc pl-5">{e.limitations.map((l: string) => <li key={l}>{l}</li>)}</ul>
                      </details>
                    </article>
                  ))}
                </div>
              )}</State>
            </Panel>
            <Panel title="Hypotheses (possible explanations, not proven causes)">
              <State query={hypotheses} empty="No hypothesis applies to the available evidence.">{(rows) => (
                <div className="grid gap-3">
                  {rows.map((h: any) => (
                    <article className="panel" key={h.key}>
                      <div className="flex flex-wrap justify-between gap-2"><b>{h.statement}</b><span><Badge>{label(h.status)}</Badge> support score {h.support_score}</span></div>
                      <ul className="mt-2 text-sm">
                        {h.supporting.map((x: any) => <li key={x.rule}>✔ Supports: {x.rule} [{x.evidence_id}]</li>)}
                        {h.contradicting.map((x: any) => <li key={x.rule}>✖ Contradicts: {x.rule} [{x.evidence_id}]</li>)}
                        {h.missing.map((x: string) => <li key={x} className="muted">? Missing: {x}</li>)}
                      </ul>
                    </article>
                  ))}
                  <p className="muted">The support score is a rule-weighted value, not a calibrated probability.</p>
                </div>
              )}</State>
            </Panel>
          </>}
          {d.missing?.length > 0 && <Panel title="Missing data">
            <ul className="list-disc pl-5 text-sm">{d.missing.map((m: string) => <li key={m}>{m}</li>)}</ul>
          </Panel>}
          {content && <Panel title="Report">
            <div className="grid gap-3 text-sm">
              <div>Review status: <Badge>{label(report.data.review_status)}</Badge></div>
              <p>{content.summary}</p>
              {content.narrative && <p className="note">AI-written summary (checked for evidence IDs and numbers): {content.narrative}</p>}
              <p className="note">{content.disclaimer}</p>
              <ul className="muted">{content.attribution.map((a: any) => <li key={a.source}>{a.source} — {a.attribution}</li>)}</ul>
              {report.data.reviews.map((r: any) => <p key={r.id}>{day(r.created_at)}: {label(r.decision)} — {r.comment}</p>)}
              <textarea className="input" placeholder="Review comment (reviewer or admin role)" value={comment} onChange={(e) => setComment(e.target.value)} />
              <div className="flex flex-wrap gap-2">
                {["approved", "needs_revision", "rejected"].map((x) => <button key={x} className="btn btn-outline btn-sm" onClick={() => review.mutate(x)}>{label(x)}</button>)}
              </div>
              {review.error && <p className="error" role="alert">{review.error.message}</p>}
            </div>
          </Panel>}
        </Page>
      );
    }}</State>
  );
}
