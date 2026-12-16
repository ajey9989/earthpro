import type * as GeoJSON from "geojson";
import maplibregl, { type GeoJSONSource, type StyleSpecification } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import { label } from "../lib/format";

// Each kind has a colour AND an outline pattern, so colour is never the only cue.
export const KINDS: Record<string, { color: string; dash: number[]; symbol: string }> = {
  region: { color: "#c1faff", dash: [1, 0], symbol: "▢ solid" },
  vegetation_decline: { color: "#ff7a59", dash: [2, 1], symbol: "▨ dashed" },
  water_gain: { color: "#3aa0ff", dash: [1, 0], symbol: "■ solid" },
  water_loss: { color: "#e8b04a", dash: [1, 1], symbol: "▤ dotted" },
  potential_inundation: { color: "#b37bff", dash: [4, 1], symbol: "▦ long dash" },
  habitat_patch: { color: "#5df0a8", dash: [1, 0], symbol: "▣ solid" },
  potential_corridor: { color: "#ffffff", dash: [3, 2], symbol: "┄ line" },
  occurrence: { color: "#ffd27a", dash: [1, 0], symbol: "● point" },
  draft: { color: "#ff5fa2", dash: [2, 2], symbol: "✚ drawing" },
};

const tiles = (url: string, attribution: string) => ({
  type: "raster" as const, tiles: [url], tileSize: 256, attribution, maxzoom: 15,
});

const style: StyleSpecification = {
  version: 8,
  sources: {
    streets: tiles("https://tile.openstreetmap.org/{z}/{x}/{y}.png", "© OpenStreetMap contributors"),
    satellite: tiles(
      "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg",
      "Sentinel-2 cloudless 2016 by EOX (modified Copernicus Sentinel data), CC BY 4.0",
    ),
  },
  layers: [
    { id: "satellite", type: "raster", source: "satellite" },
    { id: "streets", type: "raster", source: "streets", layout: { visibility: "none" } },
  ],
};

export type Feature = GeoJSON.Feature<GeoJSON.Geometry, Record<string, any>>;

export default function MapView({ features, onClick, fit }: {
  features: Feature[];
  onClick?: (lon: number, lat: number) => void;
  fit?: string; // change this key to re-zoom to the features
}) {
  const node = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const click = useRef(onClick);
  const [ready, setReady] = useState(false);
  const [hidden, setHidden] = useState<string[]>([]);
  const [base, setBase] = useState("satellite");
  click.current = onClick;

  useEffect(() => {
    const instance = new maplibregl.Map({ container: node.current!, style, center: [76.1, 11.6], zoom: 8 });
    instance.addControl(new maplibregl.NavigationControl());
    instance.addControl(new maplibregl.ScaleControl());
    instance.on("load", () => {
      instance.addSource("data", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      for (const [kind, k] of Object.entries(KINDS)) {
        const filter: maplibregl.FilterSpecification = ["==", ["get", "kind"], kind];
        if (kind !== "potential_corridor" && kind !== "occurrence") {
          instance.addLayer({ id: `${kind}-fill`, type: "fill", source: "data", filter,
            paint: { "fill-color": k.color, "fill-opacity": kind === "region" ? 0.04 : 0.35 } });
        }
        instance.addLayer({ id: `${kind}-line`, type: "line", source: "data", filter,
          paint: { "line-color": k.color, "line-width": 2, "line-dasharray": k.dash } });
        instance.addLayer({ id: `${kind}-point`, type: "circle", source: "data",
          filter: ["all", filter, ["==", ["geometry-type"], "Point"]],
          paint: { "circle-color": k.color, "circle-radius": 4, "circle-stroke-width": 1 } });
      }
      setReady(true);
    });
    instance.on("click", (e) => {
      if (click.current) return click.current(e.lngLat.lng, e.lngLat.lat);
      const hit = instance.queryRenderedFeatures(e.point).find((f) => f.source === "data");
      if (!hit) return;
      const text = Object.entries(hit.properties).map(([k, v]) => `${label(k)}: ${v}`).join("\n");
      const content = document.createElement("pre");
      content.textContent = text; // textContent: feature properties are untrusted
      new maplibregl.Popup().setLngLat(e.lngLat).setDOMContent(content).addTo(instance);
    });
    map.current = instance;
    return () => instance.remove();
  }, []);

  useEffect(() => {
    if (!ready) return;
    const shown = features.filter((f) => !hidden.includes(f.properties.kind));
    (map.current!.getSource("data") as GeoJSONSource).setData({ type: "FeatureCollection", features: shown });
  }, [features, hidden, ready]);

  useEffect(() => {
    if (!ready || !fit) return;
    const bounds = new maplibregl.LngLatBounds();
    const walk = (c: any): void => (typeof c[0] === "number" ? void bounds.extend(c as [number, number]) : c.forEach(walk));
    features.forEach((f) => walk((f.geometry as any).coordinates));
    if (!bounds.isEmpty()) map.current!.fitBounds(bounds, { padding: 40, duration: 600, maxZoom: 14 });
  }, [fit, ready]);

  useEffect(() => {
    if (!ready) return;
    map.current!.setLayoutProperty("satellite", "visibility", base === "satellite" ? "visible" : "none");
    map.current!.setLayoutProperty("streets", "visibility", base === "streets" ? "visible" : "none");
  }, [base, ready]);

  const present = [...new Set(features.map((f) => f.properties.kind as string))];
  return (
    <div className="grid gap-2">
      <div className="map" style={{ height: 520 }} ref={node} />
      <div className="flex flex-wrap items-center gap-4 text-sm">
        <select className="input !w-auto" value={base} onChange={(e) => setBase(e.target.value)} aria-label="Basemap">
          <option value="satellite">Satellite basemap (2016 mosaic)</option>
          <option value="streets">Street basemap</option>
        </select>
        {present.map((kind) => (
          <label key={kind} className="flex items-center gap-1.5">
            <input type="checkbox" checked={!hidden.includes(kind)}
              onChange={() => setHidden((h) => (h.includes(kind) ? h.filter((x) => x !== kind) : [...h, kind]))} />
            <span style={{ color: KINDS[kind]?.color }} aria-hidden="true">{KINDS[kind]?.symbol}</span>
            {label(kind)}
          </label>
        ))}
      </div>
    </div>
  );
}
