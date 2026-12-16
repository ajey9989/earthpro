import type * as GeoJSON from "geojson";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { lazy, Suspense, useState } from "react";
import { useNavigate } from "react-router-dom";
import MapView, { type Feature } from "../components/MapView";
import { Field, Page, Panel, State } from "../components/ui";
import { api } from "../lib/api";

const GlobeView = lazy(() => import("../components/GlobeView"));
const hasWebGL = () => Boolean(document.createElement("canvas").getContext("webgl2"));

export default function MapPage() {
  const client = useQueryClient();
  const navigate = useNavigate();
  const regions = useQuery({ queryKey: ["regions"], queryFn: () => api("/regions?limit=200") });
  const [drawing, setDrawing] = useState(false);
  const [points, setPoints] = useState<number[][]>([]);
  const [name, setName] = useState("");
  const [geojson, setGeojson] = useState("");
  const [selected, setSelected] = useState("");
  const [view, setView] = useState<"globe" | "map">(() => (hasWebGL() ? "globe" : "map"));

  const drawn = points.length >= 3 ? { type: "Polygon", coordinates: [[...points, points[0]]] } : null;
  const save = useMutation({
    mutationFn: async () => {
      const geometry = geojson.trim() ? JSON.parse(geojson) : drawn;
      return api("/regions", { method: "POST", body: { name, geometry } });
    },
    onSuccess: (region) => {
      setPoints([]); setName(""); setGeojson(""); setDrawing(false); setSelected(region.id);
      void client.invalidateQueries({ queryKey: ["regions"] });
    },
  });
  const remove = useMutation({
    mutationFn: (id: string) => api(`/regions/${id}`, { method: "DELETE" }),
    onSuccess: () => { setSelected(""); void client.invalidateQueries({ queryKey: ["regions"] }); },
  });

  const list: any[] = regions.data?.items ?? [];
  const chosen = list.filter((r) => !selected || r.id === selected);
  const features: Feature[] = chosen.map((r) => ({
    type: "Feature", geometry: r.geometry,
    properties: { kind: "region", name: r.name, area_ha: r.area_ha },
  }));
  if (points.length) {
    features.push({ type: "Feature", properties: { kind: "draft" }, geometry:
      drawn ? (drawn as GeoJSON.Polygon) : points.length === 2 ? { type: "LineString", coordinates: points } : { type: "Point", coordinates: points[0] } });
  }

  return (
    <Page title="Earth map" hint="Explore regions on the globe, or switch to the map to draw a polygon. The server validates rings, self-intersection and size before saving."
      actions={<div className="flex gap-2" role="group" aria-label="View">
        {([["globe", "3D globe"], ["map", "2D map"]] as const).map(([key, name]) => (
          <button key={key} className={`btn btn-sm ${view === key ? "btn-primary" : "btn-outline"}`} aria-pressed={view === key}
            onClick={() => { setView(key); if (key === "globe") { setDrawing(false); setPoints([]); } }}>{name}</button>
        ))}
      </div>}>
      <div className="grid gap-4 xl:grid-cols-[1fr_320px]">
        <div className="min-w-0">
          {view === "globe" ? (
            <Suspense fallback={<p className="muted">Loading globe…</p>}>
              <GlobeView regions={list} selected={selected} onSelect={setSelected} />
            </Suspense>
          ) : (
            <MapView features={features} fit={`${selected}:${list.length}`}
              onClick={drawing ? (x, y) => setPoints((p) => [...p, [+x.toFixed(6), +y.toFixed(6)]]) : undefined} />
          )}
        </div>
        <div className="grid content-start gap-4">
          <Panel title="New region">
            <div className="grid gap-3">
              <div className="flex gap-2">
                <button className="btn btn-outline btn-sm" onClick={() => { setDrawing(!drawing); setPoints([]); setGeojson(""); setView("map"); }}>
                  {drawing ? "Cancel drawing" : "Draw polygon"}
                </button>
                {drawing && <button className="btn btn-ghost btn-sm" onClick={() => setPoints((p) => p.slice(0, -1))}>Undo point</button>}
              </div>
              {drawing && <p className="muted">{points.length} points. Click the map; 3 or more close the shape.</p>}
              <Field name="Name"><input className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={200} /></Field>
              <Field name="…or paste a GeoJSON Polygon">
                <textarea className="input h-24 font-mono text-xs" value={geojson} onChange={(e) => setGeojson(e.target.value)} />
              </Field>
              {save.error && <p className="error" role="alert">{save.error.message}</p>}
              <button className="btn btn-primary btn-sm" disabled={!name || (!drawn && !geojson.trim()) || save.isPending} onClick={() => save.mutate()}>
                Validate and save
              </button>
            </div>
          </Panel>
          <Panel title="Regions">
            <State query={regions} empty="No regions yet.">{() => (
              <ul className="grid gap-2 text-sm">
                {list.map((r) => (
                  <li key={r.id} className="flex items-center justify-between gap-2">
                    <button className={`text-left ${selected === r.id ? "font-bold underline" : ""}`} onClick={() => setSelected(selected === r.id ? "" : r.id)}>
                      {r.name} <span className="muted">{r.area_ha.toLocaleString()} ha</span>
                    </button>
                    <span className="flex gap-1">
                      <button className="btn btn-ghost btn-sm" onClick={() => navigate(`/app/investigations?region=${r.id}`)}>Investigate</button>
                      <button className="btn btn-ghost btn-sm" aria-label={`Delete ${r.name}`}
                        onClick={() => confirm(`Delete region "${r.name}" and its investigations?`) && remove.mutate(r.id)}>✕</button>
                    </span>
                  </li>
                ))}
              </ul>
            )}</State>
          </Panel>
        </div>
      </div>
    </Page>
  );
}
