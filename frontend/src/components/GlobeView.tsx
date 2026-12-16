import { useEffect, useRef, useState } from "react";
import Globe, { type GlobeMethods } from "react-globe.gl";

export type GlobeRegion = { id: string; name: string; area_ha: number; geometry: { coordinates: number[][][] } };
type Site = { id: string; name: string; area_ha: number; lat: number; lng: number; ring: number[][] };

const ACCENT = "#41E8FF";
const ACTIVE = "#B6FF73";
// The globe library inserts labels as HTML, and region names are user input.
const escape = (s: string) => s.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

function toSite(r: GlobeRegion): Site {
  const ring = r.geometry.coordinates[0];
  const points = ring.slice(0, -1);
  const mean = (i: number) => points.reduce((a, p) => a + p[i], 0) / points.length;
  return { id: r.id, name: r.name, area_ha: r.area_ha, lng: mean(0), lat: mean(1), ring };
}

export default function GlobeView({ regions, selected, onSelect }: {
  regions: GlobeRegion[];
  selected: string;
  onSelect: (id: string) => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  const globe = useRef<GlobeMethods | undefined>(undefined);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [ready, setReady] = useState(false);
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sites = regions.map(toSite);
  const active = sites.find((s) => s.id === selected);
  const focus = active ?? sites[0];

  useEffect(() => {
    const observer = new ResizeObserver(([e]) => setSize({ w: e.contentRect.width, h: e.contentRect.height }));
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  // Fly to the selected region (or the first one).
  useEffect(() => {
    if (!ready || !focus) return;
    globe.current?.pointOfView({ lat: focus.lat, lng: focus.lng, altitude: active ? 0.7 : 1.9 }, reduced ? 0 : 1400);
  }, [ready, selected, focus?.id]);

  // Idle rotation, stopped while a region is focused or motion is reduced.
  useEffect(() => {
    const controls = ready ? globe.current?.controls() : undefined;
    if (!controls) return;
    controls.autoRotate = !reduced && !active;
    controls.autoRotateSpeed = 0.35;
  });

  return (
    <div ref={box} className="map relative overflow-hidden" style={{ height: 520, background: "#04060f" }}>
      {size.w > 0 && (
        <Globe
          ref={globe}
          onGlobeReady={() => setReady(true)}
          width={size.w}
          height={size.h}
          globeImageUrl="/textures/earth-night.jpg"
          bumpImageUrl="/textures/earth-topology.png"
          backgroundColor="rgba(0,0,0,0)"
          atmosphereColor={ACCENT}
          atmosphereAltitude={0.2}
          pointsData={sites}
          pointLat="lat"
          pointLng="lng"
          pointAltitude={(p) => ((p as Site).id === selected ? 0.04 : 0.02)}
          pointRadius={(p) => ((p as Site).id === selected ? 0.3 : 0.45)}
          pointColor={(p) => ((p as Site).id === selected ? ACTIVE : ACCENT)}
          pointLabel={(p) => {
            const s = p as Site;
            return `<div style="font:12px ui-monospace,monospace;background:#061525ee;border:1px solid #41e8ff55;padding:6px 8px;border-radius:10px;color:#eaf7ff">${escape(s.name)}<br/>${s.area_ha.toLocaleString()} ha · ${s.lat.toFixed(2)}°, ${s.lng.toFixed(2)}°</div>`;
          }}
          onPointClick={(p) => onSelect((p as Site).id)}
          pathsData={sites}
          pathPoints="ring"
          pathPointLat={(p) => (p as number[])[1]}
          pathPointLng={(p) => (p as number[])[0]}
          pathPointAlt={0.002}
          pathColor={() => ACTIVE}
          pathTransitionDuration={0}
          ringsData={active ? [active] : []}
          ringLat="lat"
          ringLng="lng"
          ringColor={() => (t: number) => `rgba(182,255,115,${1 - t})`}
          ringMaxRadius={4}
          ringPropagationSpeed={reduced ? 0 : 2}
          ringRepeatPeriod={900}
        />
      )}
      <p className="pointer-events-none absolute bottom-2 left-3 text-xs" style={{ color: "#9aa6c4" }}>
        Drag to rotate · scroll to zoom · click a region. Night-lights image (NASA) for orientation only, not analysis data.
      </p>
    </div>
  );
}
