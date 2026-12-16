"""Habitat patches, fragmentation, connectivity graph and least-cost corridor."""
from __future__ import annotations

import heapq

import networkx as nx
import numpy as np
from scipy import ndimage
from shapely.geometry import LineString, mapping

from ..geospatial.geometry import reproject
from ..geospatial.raster import Grid
from ..geospatial.vectorize import mask_to_features

VERSION = "habitat-graph-1.0"
EIGHT = np.ones((3, 3), int)


def patches(habitat: np.ndarray, grid: Grid, min_area_ha: float = 5.0):
    labels, n = ndimage.label(habitat, structure=EIGHT)
    if not n:
        return labels, []
    sizes = ndimage.sum_labels(habitat, labels, index=range(1, n + 1)) * grid.pixel_area_ha
    keep = [(int(i + 1), float(a)) for i, a in enumerate(sizes) if a >= min_area_ha]
    return labels, sorted(keep, key=lambda item: -item[1])


def connectivity_graph(labels: np.ndarray, kept: list[tuple[int, float]], grid: Grid,
                       max_gap_m: float = 300.0, max_patches: int = 60) -> nx.Graph:
    """Patches are linked when their edge-to-edge distance is within `max_gap_m`."""
    graph = nx.Graph()
    selected = kept[:max_patches]
    for label, area in selected:
        graph.add_node(label, area_ha=area)
    for i, (a, _) in enumerate(selected):
        distance = ndimage.distance_transform_edt(labels != a) * grid.resolution
        for b, _ in selected[i + 1:]:
            gap = float(distance[labels == b].min())
            if gap <= max_gap_m:
                graph.add_edge(a, b, gap_m=gap)
    return graph


def connectivity_index(graph: nx.Graph) -> float:
    """Share of habitat-area pairs that are mutually reachable (0..1)."""
    total = sum(nx.get_node_attributes(graph, "area_ha").values())
    if not total:
        return 0.0
    return sum(sum(graph.nodes[n]["area_ha"] for n in c) ** 2
               for c in nx.connected_components(graph)) / total**2


def least_cost_path(resistance: np.ndarray, sources: np.ndarray,
                    targets: np.ndarray) -> list[tuple[int, int]] | None:
    """Dijkstra over an 8-connected resistance surface (NaN is impassable)."""
    h, w = resistance.shape
    cost = np.full((h, w), np.inf)
    previous: dict[tuple[int, int], tuple[int, int]] = {}
    queue = [(0.0, (int(r), int(c))) for r, c in zip(*np.nonzero(sources), strict=False)]
    for _, cell in queue:
        cost[cell] = 0.0
    while queue:
        value, (r, c) = heapq.heappop(queue)
        if value > cost[r, c]:
            continue
        if targets[r, c]:
            path = [(r, c)]
            while path[-1] in previous:
                path.append(previous[path[-1]])
            return path[::-1]
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                nr, nc = r + dr, c + dc
                if (dr or dc) and 0 <= nr < h and 0 <= nc < w and np.isfinite(resistance[nr, nc]):
                    step = (1.41421356 if dr and dc else 1.0) * (
                        resistance[r, c] + resistance[nr, nc]) / 2
                    if value + step < cost[nr, nc]:
                        cost[nr, nc] = value + step
                        previous[(nr, nc)] = (r, c)
                        heapq.heappush(queue, (value + step, (nr, nc)))
    return None


def corridor(labels: np.ndarray, kept: list, ndvi: np.ndarray, grid: Grid,
             inside: np.ndarray) -> dict | None:
    """Least-resistance route between the two largest patches, as a GeoJSON line."""
    if len(kept) < 2:
        return None
    step = max(1, int(np.ceil(max(labels.shape) / 300)))
    small = labels[::step, ::step]
    # Resistance falls as vegetation rises: 1 (dense) to 10 (bare or unknown).
    resistance = 1 + 9 * (1 - np.clip(np.nan_to_num(ndvi[::step, ::step], nan=0.0), 0, 0.7) / 0.7)
    resistance[~inside[::step, ::step]] = np.nan
    path = least_cost_path(resistance, small == kept[0][0], small == kept[1][0])
    if not path or len(path) < 2:
        return None
    line = LineString([grid.transform * (c * step + 0.5, r * step + 0.5) for r, c in path])
    return {"type": "Feature", "geometry": mapping(reproject(line, grid.epsg, 4326)),
            "properties": {"kind": "potential_corridor", "length_m": round(line.length)}}


def analyse(ndvi: np.ndarray, grid: Grid, inside: np.ndarray, ndvi_threshold: float = 0.6,
            min_area_ha: float = 5.0, max_gap_m: float = 300.0) -> dict:
    observed = inside & np.isfinite(ndvi)
    if not observed.any():
        return {"status": "insufficient_data", "reason": "no cloud-free imagery"}
    habitat = observed & (np.nan_to_num(ndvi, nan=-1.0) >= ndvi_threshold)
    labels, kept = patches(habitat, grid, min_area_ha)
    graph = connectivity_graph(labels, kept, grid, max_gap_m)
    area = sum(a for _, a in kept)
    keep_mask = np.isin(labels, [label for label, _ in kept])
    line = corridor(labels, kept, ndvi, grid, inside)
    features = mask_to_features(keep_mask, grid, min_area_ha, max_features=60,
                                properties={"kind": "habitat_patch"})
    return {
        "status": "ok",
        "metrics": {
            "habitat_area_ha": round(area, 2),
            "patch_count": len(kept),
            "largest_patch_ha": round(kept[0][1], 2) if kept else 0.0,
            "largest_patch_share": round(kept[0][1] / area, 4) if area else None,
            "connected_components": nx.number_connected_components(graph),
            "connectivity_index": round(connectivity_index(graph), 4),
            "observed_fraction": round(float(observed.sum()) / max(1, int(inside.sum())), 4),
        },
        "features": features + ([line] if line else []),
        "parameters": {"ndvi_threshold": ndvi_threshold, "min_patch_ha": min_area_ha,
                       "max_gap_m": max_gap_m, "version": VERSION},
        "limitations": ["'Habitat' here means dense green vegetation by NDVI, which includes "
                        "plantations; it is not species-specific.",
                        "Corridors are model suggestions, not observed animal movement."],
    }
