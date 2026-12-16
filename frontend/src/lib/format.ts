export const label = (s: string) => s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());

export const day = (s?: string | null) => (s ? s.slice(0, 10) : "—");

export const value = (v: unknown): string =>
  v === null || v === undefined ? "—" : typeof v === "object" ? JSON.stringify(v) : String(v);

/** Bounding box [minx, miny, maxx, maxy] of a GeoJSON polygon. */
export function bbox(geometry: { coordinates: number[][][] }): [number, number, number, number] {
  const ring = geometry.coordinates[0];
  const xs = ring.map((p) => p[0]);
  const ys = ring.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}

export function previewUrl(collection: string, item: string, box: number[]) {
  const q = new URLSearchParams({ collection, item, rescale: "0,2000" });
  ["B04", "B03", "B02"].forEach((b) => q.append("assets", b));
  return `https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/${box.join(",")}.png?${q}`;
}
